"""Write SMF v4.6 static models from triangle soups. Scene collects textured triangles; Scene.write() gives file bytes."""
import struct, numpy as np
from PIL import Image
def kmeans(px, k, it=10, seed=1):
    """px float (n,d) -> centers, labels. Palette search on a sample."""
    r=np.random.default_rng(seed); u=np.unique(px.round().astype(int),axis=0).astype(np.float32)
    if len(u)<=k: c=np.vstack([u,np.repeat(u[:1],k-len(u),0)])
    else:
        s=px[r.choice(len(px),min(len(px),12000),False)].astype(np.float32); n=k; box=[s]          # median cut start
        while len(box)<n:
            j=max(range(len(box)),key=lambda q:np.ptp(box[q],0).max()*len(box[q])**.5 if len(box[q])>1 else -1); b=box.pop(j); a=np.ptp(b,0).argmax(); b=b[b[:,a].argsort()]; m=len(b)//2; box+= [b[:m],b[m:]]
        c=np.array([b.mean(0) for b in box],np.float32)
        for _ in range(it):
            l=near(s,c); cnt=np.bincount(l,minlength=k); 
            for d in range(c.shape[1]): 
                t=np.bincount(l,s[:,d],k); c[:,d]=np.where(cnt>0,t/np.maximum(cnt,1),c[:,d])
    return c,near(px.astype(np.float32),c)
def near(p,c):
    out=np.empty(len(p),np.int64); cc=(c*c).sum(1)
    for i in range(0,len(p),65536): out[i:i+65536]=(cc-2*p[i:i+65536]@c.T).argmin(1)
    return out
def encode_tex(im, bpp, mip=False):
    """PIL RGBA -> (tex block, clut block)"""
    a=np.asarray(im.convert('RGBA')).astype(np.float32); h,w=a.shape[:2]; k=1<<bpp; p=a.reshape(-1,4).copy(); clear=p[:,3]<8
    if clear.any() and not clear.all():
        c,l=kmeans(p[~clear],k-1); L=np.zeros(len(p),int); L[~clear]=l+1; edge=p[~clear][:,:3].mean(0); c=np.vstack([[*edge,0],c])
    else: c,L=kmeans(p,k)
    C0=c.astype(np.float32); c=c.clip(0,255).round().astype(np.uint8); c[:,3]=(c[:,3].astype(int)*128+127)//255
    if bpp==8:
        q=c.copy()
        for i in range(0,256,32): q[i+8:i+16],q[i+16:i+24]=c[i+16:i+24].copy(),c[i+8:i+16].copy()
        c=q; px=L.astype(np.uint8).tobytes()
    else: L=L.astype(np.uint8); px=(L[0::2]|L[1::2]<<4).tobytes()
    T=struct.pack('<4I',w,h,0 if bpp==4 else 1,len(px))+px; m=None
    if mip:                                                       # half-size copy with the same palette
        pa=np.asarray(im.convert('RGBA').resize((w//2,h//2),Image.BOX)).astype(np.float32).reshape(-1,4); pc=C0.copy(); L2=near(pa,pc).astype(np.uint8); L2=L2 if bpp==8 else (L2[0::2]|L2[1::2]<<4); m=struct.pack('<4I',w//2,h//2,0 if bpp==4 else 1,L2.nbytes)+L2.tobytes()
    if mip is not False: return T,m,struct.pack('<4I',0 if bpp==4 else 1,3,len(c)*4,0)+c.tobytes()
    return T, struct.pack('<4I',0 if bpp==4 else 1,3,len(c)*4,0)+c.tobytes()
def stripify(F):
    """Greedy strips over an indexed triangle list -> list of index lists."""
    F=[tuple(f) for f in F if len(set(f))==3]; E={}
    for i,f in enumerate(F):
        for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])): E.setdefault((min(a,b),max(a,b)),[]).append(i)
    used=[False]*len(F); out=[]
    def grow(i,order,mark):
        s=list(order); m=[i]; seen={i}
        while len(s)<48:
            e=(min(s[-2:]),max(s[-2:])); j=next((j for j in E[e] if not used[j] and j not in seen),None)
            if j is None: break
            s.append(next(x for x in F[j] if x not in e)); m.append(j); seen.add(j)
        return s,m
    for i,f in enumerate(F):
        if used[i]: continue
        s,m=max((grow(i,o,0) for o in ((f[0],f[1],f[2]),(f[1],f[2],f[0]),(f[2],f[0],f[1]))),key=lambda x:len(x[0]))
        for j in m: used[j]=True
        out.append(s)
    return out
def mesh_bytes(mat, pos, uv, rgba, adc, scale):
    n=len(pos); b=struct.pack('<II',0x01000101,0x6c018008)+struct.pack('<4I',n|0x8000,0x30024000,0x412,0)
    b+=struct.pack('<IHBB',0x01000103,0x8009,n,0x64)+np.asarray(uv,'<f4').tobytes()
    b+=struct.pack('<HBB',0xc00a,n,0x6e)+np.asarray(rgba,np.uint8).tobytes()
    if scale is None:
        v=np.zeros((n,4),'<f4'); v[:,:3]=pos; v[:,3]=np.where(adc,0x8000,0).astype('<u4').view('<f4'); b+=struct.pack('<HBB',0x800b,n,0x6c)+v.tobytes()
    else:
        v=np.zeros((n,4),'<i2'); v[:,:3]=np.round(np.asarray(pos)/scale).clip(-32767,32767); v[:,3]=np.where(adc,-32768,0); b+=struct.pack('<HBB',0x800b,n,0x6d)+v.tobytes()
    b+=struct.pack('<I',0x17000000); b+=bytes(-len(b)%16); return struct.pack('<4I',0xd,mat,len(b)//16,0)+b
def smf_bytes(name, meshes, mats, texs, cluts, scale, extra=None):
    """meshes: [bytes]; everything else already encoded."""
    f=scale is None; h=bytearray(0x68); h[:8]=b'SMF\0'+bytes((4,6,0,0 if f else 8)); nm=name.encode()[:27]; h[8:8+len(nm)]=nm
    out=bytearray(h)+struct.pack('<HH',len(meshes),0xffff)+bytes(4*len(meshes)); out+=bytes(-len(out)%16); off=[]
    for m in meshes: off.append(len(out)); out+=m
    struct.pack_into('<%dI'%len(off),out,0x6c,*off)
    if extra: out+=extra(out)                                                                 # must sit before the pictures: the game reuses that memory once they are loaded
    pm=len(out); out+=struct.pack('<I',len(mats))+b''.join(mats); z=len(out); out+=bytes(8)
    def table(items):
        nonlocal out
        p=len(out); out+=struct.pack('<I',len(items))+bytes(4*len(items)); out+=bytes(-len(out)%16); o=[]
        for x in items: o.append(len(out)); out+=x; out+=bytes(-len(out)%16)
        struct.pack_into('<%dI'%len(o),out,p+4,*o); return p
    pt=table(texs); pc=table(cluts); struct.pack_into('<4I',out,0x24,0x68,pm,pt,pc); struct.pack_into('<I',out,0x34,z); struct.pack_into('<I',out,0x44,z+4)
    if not f: struct.pack_into('<3f',out,0x50,*scale)
    return bytes(out)
def material(tex, clut, mode='opaque', mip=None):
    if tex is None: return struct.pack('<6I',0,0xffffffff,0x01000000,0,0xffff0000 if mode!='opaque' else 0xffff,0)
    m,e={'opaque':(6,0xffffffff),'alpha':(6,0xffffffff),'blend':(0x206,0xffff),'blend2':(0x406,0xffff)}[mode]
    return struct.pack('<IHHIIII',m,tex,clut,0x01000000|(mip is not None),0xffffffff if mip is None else 0xffffff00|mip,e,0)
TURN=np.array([-1.,-1.,1.])          # the worlds are modelled looking north (+y); player one attacks south, so they are turned half round to put the landmark in view
class Scene:
    def __init__(s): s.tex={}; s.g={}; s.hd={}
    def texture(s, name, im, size=None, bpp=8, mode='opaque', mip=False):
        """im: full-resolution PIL picture; size: size on the disc."""
        size=size or im.size; assert all(x in (8,16,32,64,128,256,512) for x in size),size
        s.tex[name]=(im.convert('RGBA').resize(size,Image.LANCZOS) if size!=im.size else im.convert('RGBA'),bpp,mode,mip); s.hd[name]=im
    def add(s, tex, V, F, UV, C=None):
        """V (n,3), F (m,3), UV (n,2), C (n,4) 0..255 where 128 is unchanged brightness (the game doubles field colours, so they are stored halved; set gain=1 for a sky), alpha 128 is solid"""
        V=np.asarray(V,float).reshape(-1,3); UV=np.asarray(UV,float).reshape(-1,2); F=np.asarray(F,int).reshape(-1,3)
        C=np.full((len(V),4),128.) if C is None else np.broadcast_to(np.asarray(C,float),(len(V),4)).copy(); C[:,:3]=np.minimum(C[:,:3]*getattr(s,'gain',.5),127*(1 if getattr(s,'gain',.5)<1 else 2)); s.g.setdefault(tex,[]).append((V,F,UV,C))
    def quad(s, tex, P, UV=((0,1),(1,1),(1,0),(0,0)), C=None, n=(1,1)):
        """P: 4 corners (a,b,c,d) around; split into n[0] x n[1] cells"""
        P=np.asarray(P,float); U=np.asarray(UV,float); a,b=n; V=[];T=[];K=[]; Cc=None if C is None else np.broadcast_to(np.asarray(C,float),(4,4))
        for j in range(b+1):
            for i in range(a+1):
                u,v=i/a,j/b; w=np.array([(1-u)*(1-v),u*(1-v),u*v,(1-u)*v]); V.append(w@P); T.append(w@U); K.append(w@Cc if C is not None else [128]*4)
        F=[]
        for j in range(b):
            for i in range(a): q=j*(a+1)+i; F+=[(q,q+1,q+a+1),(q+1,q+a+2,q+a+1)]
        s.add(tex,V,F,T,K)
    def tris(s): return sum(len(f) for g in s.g.values() for _,f,_,_ in g)
    def write(s, name, floats=False, cell=60., order=None,walker=None):
        """walker: a walker.Walker, a figure whose places the game code rewrites every frame"""
        allv=np.vstack([v for g in s.g.values() for v,_,_,_ in g]); scale=None if floats else np.maximum(np.abs(allv).max(0),.01)/32760.
        if walker: scale[:2]=scale[:2].max()                                                      # one unit both ways, so a turn stays a turn
        names=[n for n in (order or list(s.g)) if n in s.g]; mats=[];tx=[];cl=[];M=[]
        for k,nm in enumerate(names):
            im,bpp,mode,mip=s.tex[nm]; a,m2,b=encode_tex(im,bpp,mip or None); tx.append(a); cl.append(b); mats.append(material(len(tx)-1,k,mode,len(tx) if mip else None)); tx+=[m2] if mip else []
            if walker and nm in walker.parts: walker.batches(nm,k,M,scale,mesh_bytes); continue
            V=[];F=[];U=[];C=[]; o=0
            for v,f,u,c in s.g[nm]: V.append(v);F.append(f+o);U.append(u);C.append(c);o+=len(v)
            V=np.vstack(V)*TURN;F=np.vstack(F);U=np.vstack(U);C=np.vstack(C)
            key=np.round(np.hstack([V*500,U*2000,C]),0); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); F=inv.reshape(-1)[F]; V,U,C=V[ix],U[ix],C[ix]
            ce=np.floor(V[F].mean(1)[:,:2]/cell).astype(int)                                      # spatial cells keep the game's culling useful
            for cc in np.unique(ce,axis=0):
                run=[];adc=[]
                def flush():
                    if run: M.append(mesh_bytes(k,V[run],U[run],C[run].clip(0,255).round(),np.array(adc),scale)); run.clear(); adc.clear()
                for st in sorted(stripify(F[(ce==cc).all(1)]),key=len,reverse=True):
                    if len(run)+len(st)>48: flush()
                    run+=st; adc+=[True,True]+[False]*(len(st)-2)
                flush()
        return smf_bytes(name,M,mats,tx,cl,scale,(lambda b:walker.tables(b,scale)) if walker else None)
