"""TERF compression type 5: deflate-like blocks, MSB-first. 1 flag bit, 285 literal/length and 30 distance code lengths (4 bits each), then the stream."""
LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227]; LX=[0]*8+[1]*4+[2]*4+[3]*4+[4]*4+[5]*3+[0]
DB=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577]; DX=[0,0,0,0]+[i//2 for i in range(2,28)]
def _table(L):
    M=max(L) or 1; T=[None]*(1<<M); c=0; prev=0
    for l,s in sorted((l,s) for s,l in enumerate(L) if l):
        c<<=l-prev; prev=l
        for i in range(c<<(M-l),(c+1)<<(M-l)): T[i]=(s,l)
        c+=1
    return T,M
def unpack(b,n,dbg=False):
    v=int.from_bytes(b,'big'); N=len(b)*8; p=0
    def get(k):
        nonlocal p
        s=N-p-k; r=(v>>s if s>=0 else v<<-s)&((1<<k)-1); p+=k; return r
    # work on a sliding window for speed
    out=bytearray(); buf=b+bytes(8)
    def bits(pos,k): B=pos>>3; return (int.from_bytes(buf[B:B+5],'big')>>(40-(pos&7)-k))&((1<<k)-1)
    pos=0
    while len(out)<n:
        flag=bits(pos,1); pos+=1
        L=[bits(pos+4*i,4) for i in range(315)]; pos+=1260
        T,M=_table(L[:285]); D,Q=_table(L[285:])
        while len(out)<n:
            s,l=T[bits(pos,M)]; pos+=l
            if s<256: out.append(s); continue
            if s==256: break
            s-=257; ln=LB[s]+(bits(pos,LX[s]) if LX[s] else 0); pos+=LX[s]
            d,l=D[bits(pos,Q)]; pos+=l; dist=DB[d]+(bits(pos,DX[d]) if DX[d] else 0); pos+=DX[d]
            if dbg and dist>len(out): raise ValueError((len(out),s,ln,d,dist,bytes(out)))
            for _ in range(ln): out.append(out[-dist])
    return bytes(out[:n]),pos,flag

def _lengths(F,maxlen=15):
    """Length-limited complete Huffman code lengths."""
    import heapq
    S=[i for i,f in enumerate(F) if f]
    for i in range(len(F)):
        if len(S)>=2: break
        if i not in S: S.append(i)
    f=[max(F[i],1) for i in S]
    while True:
        h=[(c,k,(k,)) for k,c in enumerate(f)]; heapq.heapify(h); d=[0]*len(f); n=len(f)
        while len(h)>1:
            a=heapq.heappop(h); b=heapq.heappop(h)
            for k in a[2]+b[2]: d[k]+=1
            heapq.heappush(h,(a[0]+b[0],n,a[2]+b[2])); n+=1
        if max(d)<=maxlen: break
        f=[(c+1)//2+1 for c in f]
    L=[0]*len(F)
    for k,s in enumerate(S): L[s]=d[k]
    return L
def _codes(L):
    c=prev=0; C={}
    for l,s in sorted((l,s) for s,l in enumerate(L) if l): c<<=l-prev; prev=l; C[s]=format(c,f'0{l}b'); c+=1
    return C
_LS=[0]*228
for _i,_b in enumerate(LB):
    for _n in range(_b,228): _LS[_n]=_i
def pack(b,chain=24,block=40000):
    """Compress to type 5."""
    import zlib,bisect
    n=len(b); H={}; toks=[]; i=0
    while i<n:
        best=0; bd=0; k=b[i:i+3]
        if len(k)==3:
            q=H.get(k)
            if q:
                lim=min(227,n-i)
                for j in q[-chain:][::-1]:
                    if i-j>32768: break
                    if best and b[j+best:j+best+1]!=b[i+best:i+best+1]: continue
                    m=3
                    while m<lim and b[j+m]==b[i+m]: m+=1
                    if m>best: best=m; bd=i-j
                    if m==lim: break
        step=1
        if best>=3 and not(best==3 and bd>4096): toks.append((best,bd)); step=best
        else: toks.append((b[i],0))
        for j in range(i,min(i+step,n-2)): 
            q=H.setdefault(b[j:j+3],[]); q.append(j)
            if len(q)>4*chain: del q[:2*chain]
        i+=step
    out=[]
    for z in range(0,max(len(toks),1),block):
        T=toks[z:z+block]; F=[0]*285; G=[0]*30; F[256]=1
        for a,d in T:
            if d: F[257+_LS[a]]+=1; G[bisect.bisect_right(DB,d)-1]+=1
            else: F[a]+=1
        L=_lengths(F); D=_lengths(G); C=_codes(L); E=_codes(D)
        out.append('0'+''.join(format(x,'04b') for x in L+D))
        for a,d in T:
            if d:
                s=_LS[a]; out.append(C[257+s]); 
                if LX[s]: out.append(format(a-LB[s],f'0{LX[s]}b'))
                s=bisect.bisect_right(DB,d)-1; out.append(E[s])
                if DX[s]: out.append(format(d-DB[s],f'0{DX[s]}b'))
            else: out.append(C[a])
        out.append(C[256])
    s=''.join(out)+'1'+format(zlib.adler32(b),'032b'); s+='0'*(-len(s)%8)
    return int(s,2).to_bytes(len(s)//8,'big')
