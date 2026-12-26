"""Minimal ISO9660 editor: replace files inside a (cloned) disc image, in place when they fit, else appended at the end."""
import struct, os
S=2048
# the original game disc (only ever read). Set NFLS3_ISO if yours is somewhere else.
SRC=os.environ.get('NFLS3_ISO') or os.path.expanduser('~/Downloads/NFL Street 3/NFL Street 3.iso')
class Iso:
    def __init__(s,path,ro=False): s.f=open(path,'rb' if ro else 'r+b'); s.f.seek(16*S); s.pvd=bytearray(s.f.read(S)); assert s.pvd[1:6]==b'CD001'; s.files={}; s.dirs={}; s.walk(*struct.unpack_from('<I4xI',s.pvd,156+2),'')
    def walk(s,lba,size,pre):
        s.f.seek(lba*S); d=s.f.read(size); p=0
        while p<size:
            n=d[p]
            if n==0: p=(p//S+1)*S; continue
            e,z=struct.unpack_from('<I4xI',d,p+2); fl=d[p+25]; nm=d[p+33:p+33+d[p+32]]
            if nm not in(b'\0',b'\1'):
                name=pre+nm.decode().split(';')[0]
                if fl&2: s.dirs[name+'/']=[(e,z),lba*S+p]; s.walk(e,z,name+'/')
                else: s.files[name]=[e,z,lba*S+p]
            p+=n
    def read(s,name): e,z,_=s.files[name]; s.f.seek(e*S); return s.f.read(z)
    def slack(s,name):
        e,z,_=s.files[name]; nx=min([x[0] for x in s.files.values() if x[0]>e] or [1<<31]); return (nx-e)*S
    def write(s,name,data):
        e,z,rec=s.files[name]
        if len(data)>s.slack(name) or (len(data)>z and (len(data)+S-1)//S>(z+S-1)//S):
            e=s.alloc(len(data))
        s.f.seek(e*S); s.f.write(data); s.f.write(bytes(-len(data)%S)); s.f.seek(0,2); tot=(s.f.tell()+S-1)//S
        s.f.seek(rec+2); s.f.write(struct.pack('<I',e)+struct.pack('>I',e)+struct.pack('<I',len(data))+struct.pack('>I',len(data)))
        s.f.seek(16*S+80); s.f.write(struct.pack('<I',tot)+struct.pack('>I',tot)); s.files[name]=[e,len(data),rec]
    GAP=(1000000,1600000)   # inside the disc's blank padding, clear of every file
    def alloc(s,n):
        k=(n+S-1)//S; a=getattr(s,'nxt',s.GAP[0]); assert a+k<s.GAP[1]; s.f.seek(a*S); d=s.f.read(k*S); assert d.count(0)==len(d),'padding is not blank'; s.nxt=a+k+16; return a
    def patch(s,name,off,data): e,z,_=s.files[name]; assert off+len(data)<=z; s.f.seek(e*S+off); s.f.write(data)
    def add(s,folder,new):
        """Add files to a folder: its directory is rewritten at the end of the image with the new records in name order."""
        import re
        par,rec=s.dirs[folder]; e,z=par; s.f.seek(e*S); d=s.f.read(z); recs=[]; p=0
        while p<z:
            n=d[p]
            if n==0: p=(p//S+1)*S; continue
            recs.append(bytearray(d[p:p+n])); p+=n
        tmpl=next(r for r in recs if not r[25]&2 and r[32]>1)
        for name,data in new.items():
            lba=s.alloc(len(data)); s.f.seek(lba*S); s.f.write(data); s.f.write(bytes(-len(data)%S))
            nm=(name+';1').encode(); su=tmpl[33+tmpl[32]+(1-tmpl[32]%2):]; r=bytearray(tmpl[:33]); r[32]=len(nm); r+=nm
            if len(nm)%2==0: r+=b'\0'
            r+=su; r[0]=len(r); struct.pack_into('<I',r,2,lba); struct.pack_into('>I',r,6,lba); struct.pack_into('<I',r,10,len(data)); struct.pack_into('>I',r,14,len(data)); recs.append(r)
        recs=recs[:2]+sorted(recs[2:],key=lambda r:bytes(r[33:33+r[32]])); out=bytearray()
        for r in recs:
            if len(out)%S+len(r)>S: out+=bytes(-len(out)%S)
            out+=r
        out+=bytes(-len(out)%S); assert len(out)<=s.dirslack(e,z), 'directory needs more room'
        struct.pack_into('<I',out,10,len(out)); struct.pack_into('>I',out,14,len(out)); s.f.seek(e*S); s.f.write(out)
        s.f.seek(rec+10); s.f.write(struct.pack('<I',len(out))+struct.pack('>I',len(out)))
        s.f.seek(0,2); tot=s.f.tell()//S; s.f.seek(16*S+80); s.f.write(struct.pack('<I',tot)+struct.pack('>I',tot))
        s.files={}; s.dirs={}; s.walk(*struct.unpack_from('<I4xI',s.pvd,156+2),'')
    def dirslack(s,e,z):
        used=[v[0] for v in s.files.values()]+[v[0][0] for v in s.dirs.values()]; nx=min(x for x in used if x>e); s.f.seek(e*S+z); return z if any(s.f.read((nx-e)*S-z)) else (nx-e)*S

_src=None
def original(name):
    """bytes of one file on the original disc, for example DATA/PLATEX.DAT"""
    global _src; _src=_src or Iso(SRC,ro=True); return _src.read(name)
def disc(name):
    from terf import Terf; return Terf(original('DATA/'+name))
