"""MSLASSET.MS2 on the SlugFest 2006 disc: 13,540 sounds (20-byte header + PS2 ADPCM) and 3,048 named event banks (.mst)."""
import sys, struct, collections
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from cdc import Iso
class Msl:
    def __init__(s, iso=None):
        s.i=iso or Iso(); s.o=s.i.files['MSLASSET.MS2'][0]; s.h=s.i.at(s.o,12+struct.unpack('<3I',s.i.at(s.o,12))[2]); n,=struct.unpack_from('<I',s.h,4)
        s.rows=[struct.unpack_from('<III',s.h,12+12*k) for k in range(n)]
        nm=s.h[12+12*n:].split(b'\0')
        while nm and not nm[0]: nm.pop(0)
        s.snd={r[0]&0xffffff:(r[1],r[2]) for r in s.rows[1:] if r[0]>>24==0x20}
        s.names=[x.decode() for x in nm if x]
        s.bank={}
        s.brow=[s.rows[0]]+[r for r in s.rows if not r[0]>>24 and r is not s.rows[0]]
    def raw(s,row): return s.i.at(s.o+row[0],row[1])
    def bankraw(s,k): r=s.brow[k]; return s.i.at(s.o+r[1],r[2])
    def items(s,k):
        """sound ids of bank k (row number in the bank list), in order"""
        b=s.bankraw(k); n,=struct.unpack_from('<H',b,10); p=0x68
        return [struct.unpack_from('<I',b,p+36*i)[0]&0xffffff for i in range(n)]
    def info(s,i):
        h=s.i.at(s.o+s.snd[i][0],32); return struct.unpack_from('<II',h,12)  # rate, bytes
    def secs(s,i): r,z=s.info(i); return z/16*28/r
    def pcm(s,i):
        """(rate, int16 array) of sound i. 20-byte header, then ADPCM frames."""
        import numpy as np
        b=s.raw(s.snd[i]); rate,z=struct.unpack_from('<II',b,12); return rate, decode(b[20:20+z])
F=((0,0),(60,0),(115,-52),(98,-55),(122,-60))
def decode(d):
    import numpy as np
    out=[]; a=b=0
    for p in range(0,len(d)-15,16):
        h=d[p]; f1,f2=F[min(h>>4,4)]; sh=12-(h&15)
        for x in d[p+2:p+16]:
            for n in (x&15,x>>4):
                v=(n-16 if n>7 else n); v=(v<<sh if sh>=0 else v>>-sh)+((a*f1+b*f2+32)>>6)
                v=-32768 if v<-32768 else 32767 if v>32767 else v; b=a; a=v; out.append(v)
    return np.array(out,dtype=np.int16)
