"""NFL Street 3 animation banks (ANIMDATA.DAT) and skeletons: reader. Format notes: references/animation.md in the nfl-street-3 skill."""
import struct, os, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); DEC=HERE+'/../../world/work/dec/ANIMDATA/'
U=lambda f,b,o:struct.unpack_from('<'+f,b,o)
def load(i):
    """entry i of ANIMDATA.DAT, unpacked: from world/work/dec when it is there, else from the disc"""
    if os.path.exists(DEC+f'{i:04d}.bin'): return open(DEC+f'{i:04d}.bin','rb').read()
    from iso import original; from terf import Terf; from huff import unpack
    t=Terf(original('DATA/ANIMDATA.DAT')); r=t.raw(i); return unpack(r,t.comp[i][1])[0] if t.comp[i][0]==5 else r
class Skel:
    def __init__(s,b):
        s.b=b; s.n=b[6]; r=[U('3f4b',b,16+16*k) for k in range(s.n)]; s.off=np.array([x[:3] for x in r]); s.par=[x[3] for x in r]; s.tag=[x[4:] for x in r]
class Bank:
    """groups: {group id: [(clip number, tags u16, ptr)]}, scripts, sets (frame offsets + the packing table)"""
    def __init__(s,b):
        s.b=b; s.type,s.id,s.nf,s.fl,s.pg,s.ps,s.pf,s.meta,s.pn,s.pset=U('4H6I',b,0)
        n,=U('I',b,s.pg); s.groups=[U('2H3I',b,s.pg+4+16*k) for k in range(n)]      # id, flags, clip list, name/extra, table
        n,=U('I',b,s.ps); s.scripts=list(U(f'{n}I',b,s.ps+4)); s.sets=[]
        if s.fl&4:
            ns,=U('I',b,s.pn)
            for k in range(ns): c,t,m=U('3I',b,s.pset+12*k); s.sets.append((list(U(f'{c}I',b,t)) if t else [],m))
        else: s.sets=[(list(U(f'{s.nf}I',b,s.pf)),s.meta if s.fl&1 else 0)]
    def clips(s,k): p=s.groups[k][2]; n,h=U('2H',s.b,p); return [U('2HI',s.b,p+4+8*i) for i in range(n)]
    def script(s,c):
        """-> (ticks per frame in 60ths, [frame numbers], [raw words])"""
        o=s.scripts[c]; rate=s.b[o]/16; w=[]; f=[]; p=o+4
        while True:
            x,=U('H',s.b,p); p+=2; w.append(x)
            if x<0x8000: f.append(x)
            elif x in(0x8000,0x8001) or len(w)>4000: break
            elif x&0x4000==0 and x in(0x8003,0x8004) or x&0x1000 and x>=0xa000:
                y,=U('H',s.b,p); p+=2; w.append(y)
                if x in(0x8003,0x8004) and y&0x1000: w.append(U('H',s.b,p)[0]); p+=2
        return rate,f,w
    def table(s,m):
        b=s.b; n,b0,s0,b1,s1,bits=U('6I',b,m); g=lambda p:np.array(U(f'{n}h',b,p)); return dict(n=n,base=g(b0+0),scale=g(s0),mbase=g(b1),mscale=g(s1),bits=[U('2B',b,bits+2*i) for i in range(n)],ptr=(b0,s0,b1,s1,bits))
    def frame(s,o,T):
        """-> dict(yaw, pos, va, vb, ang[n,3] int16)"""
        b=s.b; n=b[o]&63; f=b[o]>>6; e=b[o+1]; yaw,x,y,z=U('hHhH',b,o+2); p=o+10; va=vb=None
        if e&0x80:
            x|=(e&3)<<16; z|=(e&0x18)<<13
            if e&4 and x: x-=1<<18
            if e&0x20 and z: z-=1<<18
        else: x=(x^0x8000)-0x8000; z=(z^0x8000)-0x8000
        if f&1: va=U('3h',b,p); p+=6
        if f&2: vb=U('3h',b,p); p+=6
        if T is None: a=np.array(U(f'{3*n}h',b,p)); size=p+6*n-o
        else:
            tot=sum(k for _,k in T['bits']); size=p-o+(tot+7)//8; v=int.from_bytes(b[p:p+(tot+7)//8],'little'); a=np.zeros(T['n'],int)
            for i,(_,k) in enumerate(T['bits']):
                r=v&((1<<k)-1); v>>=k; r=(r<<(16-k))&0xffff if k else 0; r=(r^0x8000)-0x8000; a[i]=((r*int(T['scale'][i])>>15)+int(T['base'][i])+0x8000&0xffff)-0x8000
        return dict(yaw=yaw,pos=np.array([x,y,z])/4096,va=va,vb=vb,ang=a.reshape(-1,3),n=n,size=size,ext=e)
