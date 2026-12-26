"""MMAP textures (players, gear, UI): decode and re-encode."""
import struct, numpy as np
from PIL import Image
SW=np.array([(i&~0x18)|((i&8)<<1)|((i&16)>>1) for i in range(256)])
def info(b):
    m,=struct.unpack_from('<H',b,14); L=[]; p=0x28
    for i in range(m):
        w,h,f,z,o=struct.unpack_from('<HHIII',b,p); L.append((w,h,f,z,o)); p+=16
    return L
def swz(w,h):
    """byte position in the file of each 8-bit pixel (the GS upload order)"""
    y,x=np.mgrid[0:h,0:w]; blk=(y&~15)*w+(x&~15)*2; sw=(((y+2)>>2)&1)*4; py=(((y&~3)>>1)+(y&1))&7
    return blk+py*w*2+(((x+sw)&7)*4)+((y>>1)&1)+((x>>2)&2)
def encode(im,lv=2):
    """RGB(A) picture -> 8-bit MMAP with one half-size mip"""
    im=im.convert('RGB'); w,h=im.size; q=im.quantize(256,method=Image.MEDIANCUT,dither=Image.FLOYDSTEINBERG); P=np.array(q.getpalette()+[0]*768)[:768].reshape(256,3); pal=np.concatenate([P,np.full((256,1),128)],1).astype('u1')[SW]
    half=im.resize((w//2,h//2),Image.LANCZOS).quantize(palette=q,dither=Image.FLOYDSTEINBERG); L=[]
    for k in (q,half): a=np.array(k); o=np.zeros(a.size,'u1'); o[swz(*k.size)]=a; L.append(o.tobytes())
    z=len(L[0])+len(L[1]); e=0x50+z; f=e+0x410
    b=b'MMAP'+struct.pack('<I4BHHI',2,0,1,2,3,1,2,1)+struct.pack('<IIII',f+0x10,0x28,e,f)+struct.pack('<I',0)
    b+=struct.pack('<HHIII',w,h,6,len(L[0]),0x50)+struct.pack('<HHIII',w//2,h//2,6,len(L[1]),0x50+len(L[0]))
    b+=bytes(0x50-len(b)); return b+L[0]+L[1]+struct.pack('<HHIII',1,3,1024,e+16,0)+pal.tobytes()+bytes(16)+struct.pack('<HHII',1,2,0,0)
def decode(b,lv=0):
    w,h,f,z,o=info(b)[lv]; end=struct.unpack_from('<I',b,0x1c)[0]; raw=np.frombuffer(b,'u1',z,o)
    if f==5: ix=np.stack([raw&15,raw>>4],1).reshape(h,w)
    elif f==6: ix=raw[swz(w,h)]
    else: return np.frombuffer(raw,'u1').reshape(h,w,-1)
    c=pal(b,16 if f==5 else 256); return c[ix]
def o0(b,lv):
    o=0x50
    for i in range(lv): o+=info(b)[i][3]
    return o
def pal(b,n):
    e=struct.unpack_from('<I',b,0x1c)[0]; k=np.frombuffer(b,'u1',4*n,e+0x10).reshape(n,4).astype(int); k=k[SW] if n==256 else k; k=k.copy(); k[:,3]=np.minimum(255,k[:,3]*2); return k.astype('u1')
if __name__=='__main__':
    import sys; from iso import disc; from huff import unpack
    t=disc('PLATEX.DAT'); S=Image.new('RGB',(256*6,256*2),(90,90,90))
    for k,i in enumerate(map(int,sys.argv[2:])):
        r=t.raw(i); r=unpack(r,t.comp[i][1])[0] if t.comp[i][0]==5 else r; L=info(r); print(i,len(r),L,r[0x28:0x50].hex(' ',4),r[struct.unpack_from('<I',r,0x1c)[0]:][:32].hex(' ',4)); a=decode(r); im=Image.fromarray(a[...,:3]) if a.ndim==3 else Image.fromarray(a); im.thumbnail((256,256)); S.paste(im,(256*(k%6),256*(k//6)))
    S.save(sys.argv[1])
