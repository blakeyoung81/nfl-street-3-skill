"""Put new pictures into the game's texture files, same size and format.  put(filebytes, name, rgba) -> filebytes"""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent)); import rw
import numpy as np
from PIL import Image
def chunks(d): return [c for t in rw.parse(d) for c in ([t] if t.t==0x15 else t.all(0x15))]
def names(d): return [rw.texture(c)['name'] for c in chunks(d)]
def get(d,name=None):
    for c in chunks(d):
        T=rw.texture(c)
        if name is None or T['name'].lower()==name.lower(): return rw.tex_rgba(T)
    raise KeyError(name)
def quant(a,n):
    """rgba -> index, palette. Alpha counts as a colour, so soft edges stay soft."""
    f=a.reshape(-1,4).astype('f4'); u,inv,cnt=np.unique(a.reshape(-1,4)//(1 if n==256 else 1),axis=0,return_inverse=True,return_counts=True); inv=inv.reshape(-1)
    if len(u)<=n: p=np.zeros((n,4),'u1'); p[:len(u)]=u; return inv.reshape(a.shape[:2]).astype('u1'),p
    u=u.astype('f4'); boxes=[np.arange(len(u))]                # median cut, then a few rounds of k-means
    while len(boxes)<n:
        s=[(np.ptp(u[b],0).max()*np.sqrt(cnt[b].sum()) if len(b)>1 else -1) for b in boxes]; k=int(np.argmax(s))
        if s[k]<=0: break
        b=boxes.pop(k); ax=int(np.argmax(np.ptp(u[b],0))); o=b[np.argsort(u[b,ax])]; cs=np.cumsum(cnt[o]); m=int(np.clip(np.searchsorted(cs,cs[-1]/2),1,len(o)-1)); boxes+=[o[:m],o[m:]]
    P=np.array([np.average(u[b],0,cnt[b]) for b in boxes],'f4')
    def near(): return np.concatenate([((u[i:i+4096,None]-P[None])**2).sum(2).argmin(1) for i in range(0,len(u),4096)])
    for _ in range(4):
        L=near(); w=np.bincount(L,cnt,len(P)); ok=w>0
        for ch in range(4): P[ok,ch]=np.bincount(L,u[:,ch]*cnt,len(P))[ok]/w[ok]
    L=near(); p=np.zeros((n,4),'u1'); p[:len(P)]=np.clip(np.round(P),0,255); return L[inv].reshape(a.shape[:2]).astype('u1'),p
def put(d,name,a):
    """a: h,w,4 with alpha 0-255"""
    for c in chunks(d):
        T=rw.texture(c)
        if name is None or T['name'].lower()==name.lower(): break
    else: raise KeyError(name)
    L,p=rw.tex_parts(T); n=256 if T['depth']==8 else 16; assert a.shape[:2]==(T['h'],T['w']),(a.shape,T['h'],T['w'])
    if T['depth']==32:                       # no palette
        D=bytearray(T['data']); k=d.find(T['data'],c.off); assert k>0
        for o,w,h in L: b=np.asarray(Image.fromarray(a).resize((w,h),Image.LANCZOS)).copy(); b[...,3]=(b[...,3].astype(int)*128+127)//255; D[o:o+w*h*4]=b.tobytes()
        return d[:k]+bytes(D)+d[k+len(D):]
    ix,pal=quant(a,n); D=bytearray(T['data']); sw=T['raster']&0x20000
    for o,w,h in L:
        if (w,h)!=(T['w'],T['h']):
            b=np.asarray(Image.fromarray(a).resize((w,h),Image.LANCZOS)); f=b.reshape(-1,4).astype('f4')
            i2=np.concatenate([((f[k:k+4096,None]-pal[None].astype('f4'))**2).sum(2).argmin(1) for k in range(0,len(f),4096)]).reshape(h,w).astype('u1')
        else: i2=ix
        if T['depth']==4 and sw and (w<32 or h<16): continue      # tiny far-away sizes stay as they are
        e=rw.pix_enc(i2,T['depth'],sw); D[o:o+len(e)]=e
    q=pal.copy(); q[:,3]=(pal[:,3].astype(int)*128+127)//255; q=q[rw._SWAP] if n==256 else q; D[p:p+n*4]=q.tobytes()
    k=d.find(T['data'],c.off); assert k>0; return d[:k]+bytes(D)+d[k+len(D):]
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read()
    for n in names(d):
        a=get(d,n); b=put(d,n,a); r=get(b,n); print(n,a.shape,'same size',len(b)==len(d),'biggest difference',int(np.abs(a.astype(int)-r).max()))
