"""Add move groups to an NFL Street 3 animation bank that keeps one frame set per group (flag 4; ANIMDATA 74 is the small one).
Only appends: every old byte except the header stays where it was, so old clips cannot change."""
import struct, numpy as np
from anim import *
SW=list(range(26))
for a,b in ((1,5),(14,20)):
    for k in range(4 if a==1 else 6): SW[a+k],SW[b+k]=b+k,a+k
wrap=lambda v:(np.asarray(v).astype(int)+32768&65535)-32768
def table(A,step=48,most=11):
    """A [t,26,3] int16 -> base, scale, bits per number, so that no angle is off by more than about step/65536 of a turn"""
    A=A.reshape(len(A),-1); base=np.zeros(78,int); scale=np.zeros(78,int); bits=np.zeros(78,int)
    for i in range(78):
        v=A[:,i]; c=wrap(np.angle(np.exp(1j*v*np.pi/32768).mean())*32768/np.pi) if np.ptp(v) else v[0]; d=wrap(v-c); lo,hi=d.min(),d.max(); m=(lo+hi)//2; base[i]=wrap(c+m); h=max(hi-m,m-lo)
        if h<=step: continue
        n=1
        while n<most and (h/2**(n-1))>2*step: n+=1
        n=max(n,2); bits[i]=n; scale[i]=min(32767,int(np.ceil(h*2**(n-1)/(2**(n-1)-1)))+1)
    for i in range(74): assert bits[i:i+5].sum()<=57,(i,bits[i:i+5])
    return base,scale,bits
def pack_angles(a,base,scale,bits):
    v=0; at=0; e=[]
    for i,x in enumerate(a.reshape(-1)):
        n=int(bits[i])
        if not n: continue
        r=int(round(wrap(x-base[i])*32768/scale[i]/2**(16-n))); r=max(-2**(n-1),min(2**(n-1)-1,r)); v|=(r&((1<<n)-1))<<at; at+=n
    return v.to_bytes((at+7)//8,'little')
def frame(a,yaw,pos,T):
    x,y,z=[int(round(p*4096)) for p in pos]; assert abs(y)<32768
    ext=0 if abs(x)<32768 and abs(z)<32768 else 1; assert not ext,'long travel not written'
    return struct.pack('<BBhHhH',26,0,int(wrap(yaw)),x&65535,y,z&65535)+pack_angles(a,*T)
MOVES=6      # script header, +2: bit 0 mirrored, 4 the clip's travel moves the player (0x3b36a0). Every body clip of the game has 4 set; it is not the bank's number
def add_groups(b,groups):
    """groups: [(group id, [(tags 4 bytes, ticks per frame, end word, A [t,26,3] int16, yaw [t] int16, pos [t,3])])] -> new bank bytes, {group id: [clip numbers]}"""
    B=Bank(b); assert B.fl&4 and B.fl&1 and B.fl&8; ns,=U('I',b,B.pn); assert ns==len(B.groups); out=bytearray(b); out+=bytes(-len(out)%4)
    def put(x): out.extend(bytes(-len(out)%4)); o=len(out); out.extend(x); return o
    tag0=b[U('I',b,B.groups[0][2]+8)[0]:][:60]; ginfo=[]; sets=[]; scripts=list(B.scripts); made={}
    for gid,clips in groups:
        assert gid not in [g[0] for g in B.groups]; T=table(np.concatenate([wrap(c[3]) for c in clips])); base,scale,bits=T
        sgn=np.tile([1,-1,-1],26); sw=np.array([3*SW[i//3]+i%3 for i in range(78)]); h=lambda v:put(struct.pack('<78h',*[int(x) for x in v]))
        p=[h(base),h(scale),h(wrap(base[sw]*sgn)),h(scale[sw]*sgn)]; bp=put(b''.join(bytes((int(sw[i]),int(bits[i]))) for i in range(78))); meta=put(struct.pack('<6I',78,*p,bp))
        frames=[]; lst=[]; made[gid]=[]
        for tags,rate,end,A,yaw,pos,*ev in clips:            # ev: optional {frame index: [script words to put before it]}
            n0=len(frames)
            for t in range(len(A)): frames.append(len(out)); out+=frame(wrap(A[t]),yaw[t],pos[t],T)
            w=[n0+t for t in range(len(A))]; k=max(1,round(12/rate)); ev=ev[0] if ev else {}; ev={**ev,len(A)-k:ev.get(len(A)-k,[])+[0xC004]}; w=[y for t,x in enumerate(w) for y in ev.get(t,[])+[x]]; w.append(end); assert len(w)<256
            scripts.append(put(struct.pack('<BBH',int(rate*16),len(w),MOVES)+struct.pack(f'<{len(w)}H',*w))); c=len(scripts)-1; made[gid].append(c)
            lst.append((c,put(tag0[:4]+bytes(tags)+tag0[8:])))
        fp=put(struct.pack(f'<{len(frames)}I',*frames)); sets.append((len(frames),fp,meta)); cl=put(struct.pack('<2H',len(lst),0)+b''.join(struct.pack('<2HI',c,0,t) for c,t in lst)); ex=put(struct.pack('<2I',1,0)); ginfo.append((gid,B.groups[0][1],cl,ex,ex+4))
    pg=put(struct.pack('<I',len(B.groups)+len(ginfo))+b[B.pg+4:B.pg+4+16*len(B.groups)]+b''.join(struct.pack('<2H3I',*g) for g in ginfo))
    ps=put(struct.pack(f'<{len(scripts)+1}I',len(scripts),*scripts)); pset=put(b[B.pset:B.pset+12*ns]+b''.join(struct.pack('<3I',*s) for s in sets)); pn=put(struct.pack('<I',ns+len(sets)))
    struct.pack_into('<2I',out,8,pg,ps); struct.pack_into('<2I',out,0x18,pn,pset); return bytes(out),made
def add_hand_clips(b,clips):
    """clips: [(ticks per frame, end word, [frame index into F], F [n,17,3] degrees)] -> bank bytes with the clips at the end of its one group's list (ANIMDATA 79 right, 80 left)"""
    B=Bank(b); assert B.type==4 and B.fl==8 and len(B.groups)==1; out=bytearray(b); off=list(U(f'{B.nf}I',b,B.pf)); scripts=list(B.scripts); lst=list(B.clips(0)); tag=lst[0][2]
    def put(x): out.extend(bytes(-len(out)%4)); o=len(out); out.extend(x); return o
    seen={}
    for rate,end,ix,F in clips:
        n=[]
        for i in ix:
            k=np.round(np.asarray(F[i])*65536/360).astype(int); k=(k+32768&65535)-32768; k=struct.pack('<51h',*k.reshape(-1).tolist())
            if k not in seen: seen[k]=len(off); off.append(put(b[off[0]:off[0]+2]+k))
            n.append(seen[k])
        assert len(n)<255; scripts.append(put(struct.pack('<BBH',int(rate*16),len(n)+1,0)+struct.pack(f'<{len(n)+1}H',*n,end))); lst.append((len(scripts)-1,0,tag))
    gid,gf,_,x,y=B.groups[0]; cl=put(struct.pack('<2H',len(lst),0)+b''.join(struct.pack('<2HI',*c) for c in lst))
    pg=put(struct.pack('<I2H3I',1,gid,gf,cl,x,y)); ps=put(struct.pack(f'<{len(scripts)+1}I',len(scripts),*scripts)); pf=put(struct.pack(f'<{len(off)}I',*off))
    struct.pack_into('<H',out,4,len(off)); struct.pack_into('<3I',out,8,pg,ps,pf); return bytes(out)
