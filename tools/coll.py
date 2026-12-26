"""Decode NFL Street 3 field collision files (layout taken from the game's own loader at 0x203a38)."""
import struct, numpy as np
SZ=[8,0x24,0x18,0x18,0x18,0x18,0x18,0x18,0x38,0x24,0x24,0x24,0x24,0x30,0x30,0x3c,4,0x1c]
class Coll:
    def __init__(s,b):
        s.b=b; s.magic,=struct.unpack_from('<I',b,0); s.cen=struct.unpack_from('<3f',b,4)
        s.n=[struct.unpack_from('<I',b,0x10+8*i)[0] for i in range(18)]; s.xa0=struct.unpack_from('<I',b,0xa0)[0]
        p=0xa4; s.t=[]
        for n,z in zip(s.n,SZ): s.t.append(b[p:p+n*z]); p+=n*z
        s.treeoff=p; s.nodes=[]; s.end=s.walk(p,0)
    def walk(s,p,d):
        w=struct.unpack_from('<8I',s.b,p); f=struct.unpack_from('<2f',s.b,p); me=len(s.nodes); p+=32
        node=[d,w,f,(),me]; s.nodes.append(node)
        if w[6]: node[3]=struct.unpack_from('<%dI'%w[6],s.b,p); return p+4*w[6]
        if w[2]: p=s.walk(p,d+1)
        if w[3]: p=s.walk(p,d+1)
        return p
    def recs(s,i): z=SZ[i]; return [s.t[i][k*z:k*z+z] for k in range(s.n[i])]
