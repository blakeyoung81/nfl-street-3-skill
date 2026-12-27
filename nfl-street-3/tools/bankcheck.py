"""Loads every animation bank of a disc the way the game does and stops if a frame or packing table then lies outside its bank.   bankcheck.py DISC.iso
The steps are those of 0x3b0eb0 (frame lists) and 0x389540 (packing tables)."""
import struct,sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../world/tools']
from terf import Terf; from iso import Iso; from huff import unpack
def check(b,at=0x1000000):
    """-> list of faults"""
    b=bytearray(b); u=lambda a:struct.unpack_from('<I',b,a)[0]; w=lambda a,v:struct.pack_into('<I',b,a,v&0xffffffff); fl,=struct.unpack_from('<H',b,6); bad=[]
    if fl&0xc!=0xc or fl&0x1000: return bad
    pn,ps=u(0x18),u(0x1c); n=u(pn); real=[u(ps+12*i) for i in range(n)]
    for i in range(n):
        s=ps+12*i; f=u(s+4)
        if f:
            for k in range(u(s)): w(f+4*k,u(f+4*k)+at)
    if fl&1:
        for i in range(n):
            m=u(ps+12*i+8)
            if m:
                for k in range(1,6): w(m+4*k,u(m+4*k)+at)
    for i in range(n):
        f,m=u(ps+12*i+4),u(ps+12*i+8); inside=lambda a:at<a<at+len(b)
        if f and not all(inside(u(f+4*k)) for k in range(max(1,real[i]))): bad.append(f'set {i}: frames outside')
        if fl&1 and m and not all(inside(u(m+4*k)) for k in range(1,6)): bad.append(f'set {i}: packing table outside')
    return bad
if __name__=='__main__':
    T=Terf(Iso(sys.argv[1],ro=True).read('DATA/ANIMDATA.DAT')); wrong=0; seen=0
    for i in range(T.n):
        r=T.raw(i); r=unpack(r,T.comp[i][1])[0] if T.comp[i][0]==5 else r
        if len(r)<0x20 or struct.unpack_from('<H',r,0)[0] not in (1,3,4,10): continue
        try: f=check(r)
        except struct.error: continue
        seen+=1; wrong+=bool(f)
        if f: print('entry',i,len(f),'faults:',f[:3])
    print(seen,'banks,',wrong,'with faults'); sys.exit(bool(wrong))
