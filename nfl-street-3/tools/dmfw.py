"""Write a rigid head-worn model (hat slot) in the game's DMF format."""
import struct, collections, numpy as np
from dmf import Dmf, tris
W0={3:7,6:10,7:11,8:12,9:13,10:13,11:14,12:15,13:16,14:17,15:18,16:19,17:20,19:21,20:22,21:23,22:24,23:25,24:26,25:27,26:27,27:28,28:29,29:30,30:31,31:32,32:33,33:34,34:34,35:35,36:36,37:37,39:39,40:40,41:41,42:41,43:42,44:43,45:44,46:45}
def w0(n): k=min(W0,key=lambda x:abs(x-n)); return W0[k]
def strips(T):
    """T: triangles of hashable corners -> strips (lists of corners)"""
    T=[tuple(t) for t in T]
    E=collections.defaultdict(list)
    for i,t in enumerate(T):
        for a in range(3): E[frozenset((t[a],t[(a+1)%3]))].append(i)
    used=[False]*len(T); deg=lambda i:sum(1 for a in range(3) for j in E[frozenset((T[i][a],T[i][(a+1)%3]))] if j!=i and not used[j])
    faces=lambda j,t:tuple(t) in (T[j],T[j][1:]+T[j][:1],T[j][2:]+T[j][:2])
    def grow(s,mark,last):
        s=list(s); got=[]; up=faces(last,s[-3:])
        while True:                                        # every next triangle must face the other way in strip order
            c=[j for j in E.get(frozenset(s[-2:]),()) if not used[j] and j not in mark and any(faces(j,s[-2:]+[x])!=up for x in T[j] if x not in s[-2:])]
            if not c: return s,got
            j=min(c,key=deg); o=[x for x in T[j] if x not in s[-2:]]
            if len(o)!=1: return s,got
            s.append(o[0]); mark.add(j); got.append(j); up=not up
    left=set(range(len(T))); out=[]; last=None
    while left:
        near=[j for a in (last or []) for j in E.get(a,()) if j in left]; i=min(near or left,key=deg); best=None
        for r in range(3):
            t=T[i]; s=[t[r],t[(r+1)%3],t[(r+2)%3]]; mark={i}; f,g=grow(s,mark,i); b,h=grow(f[::-1],mark,i)
            if best is None or len(b)>len(best[0]): best=(b,[i]+g+h)
        for j in best[1]: used[j]=True; left.discard(j)
        s=best[0]; rot={(tuple(T[j][r%3] for r in range(a,a+3))) for j in best[1] for a in range(3)}
        if tuple(s[:3]) not in rot: s=s[:1]+s                    # first triangle must face outwards: a repeated corner shifts the count by one
        out.append(s); last=[frozenset(best[0][k:k+2]) for k in range(len(best[0])-1)][-6:]
    return out
def packets(S, maxv=44, maxn=72):
    """strips -> packets, each a list of (corner, draw?)"""
    out=[]; cur=[]
    def cost(c):
        by=collections.defaultdict(list)
        for (v,uv),_ in c: by[v].append(uv)
        A=sum(max(0,len(u)-min(2,sum(x==u[0] for x in u))) for u in by.values()); return len(by),A
    fits=lambda c:len(c)<=maxn and cost(c)[0]<=maxv and 1+3*(cost(c)[0]+2)+cost(c)[1]+2<=150
    for s in S:
        i=0
        while i<len(s)-2:
            j=len(s)
            while j-i>=3 and not fits(cur+[(c,k>1) for k,c in enumerate(s[i:j])]): j-=1
            if j<len(s) and (j-i)&1: j-=1                        # cut after an even count so the facing carries on correctly
            if j-i<3 or (j<len(s) and j-i<6 and cur): out.append(cur); cur=[]; continue
            cur=cur+[(c,k>1) for k,c in enumerate(s[i:j])]
            if j<len(s): out.append(cur); cur=[]; i=j-2
            else: break
    if cur: out.append(cur)
    return out
def encode(pk,P,N):
    by=collections.OrderedDict()
    for k,((v,uv),dr) in enumerate(pk): by.setdefault(v,[]).append((uv,(1+3*k)|(0 if dr else 0x8000)))
    ver=[];A=[]
    for v,l in by.items():
        u0=l[0][0]; same=[x for x in l if x[0]==u0]; a=same[0][1]; b=same[1][1] if len(same)>1 else a; ver.append((*u0,a,b))
        A+=[(*x[0],a&0x7fff,x[1]) for x in l if x not in same[:2]]
    if A: A+=[A[-1]]*(2 if len(A)%2==0 else 1)
    n=len(ver); ver+=[(len(A),0,0x7fff,0x7fff)]*2; s16=lambda x:(int(x)&0xffff)
    pos=b''.join(struct.pack('<3hH',*P[v],0) for v in by)+bytes(16); nor=b''.join(struct.pack('<3h',*N[v]) for v in by)+bytes(12); nor+=bytes(-len(nor)%4)
    q4=lambda L:b''.join(struct.pack('<4H',*map(s16,x)) for x in L)
    o=struct.pack('<III4I',w0(n),0x01000101,0x6c018000,0x8000|len(pk),0x300e4000,0x512,n)+struct.pack('<II',0x01000103,0x6d008001|(n+2)<<16)+pos+struct.pack('<I',0x69008002|(n+2)<<16)+nor
    o+=bytes(-len(o)%16)+struct.pack('<I',0x6d008003|(n+2)<<16)+q4(ver)+struct.pack('<I',0x01000101)
    if A: o+=struct.pack('<I',0x6d008000|(1+3*(n+2))|len(A)<<16)+q4(A)
    o+=struct.pack('<I',0x17000000); return o+bytes(-len(o)%16),n
def hat(template,P,N,T):
    """template: a one-group hat file. P int16 positions, N unit normals, T [((v,(u,v)),..x3)] with uv 4096 = whole texture"""
    d=Dmf(template); assert d.ng==1; Q=[tuple(int(np.clip(round(c*32767),-32767,32767)) for c in n) for n in N]; P=[tuple(int(round(c)) for c in p) for p in P]
    pk=packets(strips(T)); out=bytearray(template[:0x700]); tab=b''; nv=0
    for p in pk: b,n=encode(p,P,Q); out+=b; nv+=n; tab+=struct.pack('<HH16x',len(b)//16,1)
    t0=len(out); out+=tab; g=len(out); out+=struct.pack('<4IHHIIII',0,0,0,0,nv,d.g[0][5],1,len(pk),t0,0x700); sh=len(out)-(d.grp+36); out+=template[d.grp+36:]
    struct.pack_into('<I',out,0x1c+16,g)
    for h in (6,8,9,10): struct.pack_into('<I',out,0x1c+4*h,d.H[h]+sh)
    r=Dmf(bytes(out)); assert r.bones==d.bones and r.b[r.parts:]==d.b[d.parts:]
    p2,n2,m2,t2=tris(r,0); rot=lambda k:min(k,k[1:]+k[:1],k[2:]+k[:2]); key=lambda t,P:rot(tuple((tuple(P[v]),tuple(uv)) for v,uv in t)); good=lambda t:len({v for v,_ in t})==3
    a=collections.Counter(key(t,P) for t in T if good(t)); b=collections.Counter(key(t,p2) for t in t2); assert a==b,(sum(a.values()),sum(b.values()),len(a-b),len(b-a))
    return bytes(out),dict(tris=len(T),packets=len(pk),verts=nv,out=sum(map(len,pk)),bytes=len(out))
if __name__=='__main__':
    import glob
    tp=open('../work/dec/PLAHAT/0240.bin','rb').read()
    for f in (239,240,169,1,211,225):     # originals decoded, re-encoded, decoded again
        d=Dmf(open(f'../work/dec/PLAHAT/{f:04d}.bin','rb').read()); P,N,M,T=tris(d,d.ng-1); w=collections.OrderedDict(); m=[w.setdefault(tuple(p)+tuple(n),len(w)) for p,n in zip(P,N)]; K=list(w)
        T=[tuple((m[v],uv) for v,uv in t) for t in T]; T=[t for t in T if len({v for v,_ in t})==3]; T=list(dict.fromkeys(T)); b,i=hat(tp,[k[:3] for k in K],[np.array(k[3:])/32767 for k in K],T); print(f,d.name,i,'original',len(d.b))
