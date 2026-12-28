"""Makes a ball park from shapes: pictures (TXD), a world (RP2), loose models (clumps) and the walls and ground the ball meets (COL).
Feet; home plate at 0,0,0; y up; centre field toward -z; first base side +x."""
import struct,sys,os; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H+'/tools']
import numpy as np, rw, texedit
from PIL import Image
VER=0x1803ffff
def ck(t,b): return struct.pack('<III',t,len(b),VER)+b
def rstr(s): b=s.encode()+b'\0'; return ck(2,b+bytes(-len(b)%4))
# ---- pictures
_tmpl={}
def template(cdc,w,h):
    """an empty 256-colour picture of this size, taken from one of the game's own"""
    if not _tmpl:
        for f in ('CLE\\CLE_N.TXD','DC\\DC_N.TXD','EMP\\EMP_N.TXD','KC\\KC_N.TXD','RP\\RP_N.TXD'):
            for c in rw.parse(cdc.read(f))[0].all(0x15):
                T=rw.texture(c)
                if T['depth']==8 and T['raster']==0x2a504: _tmpl.setdefault((T['w'],T['h']),c)
    return _tmpl[w,h]
def picture(cdc,name,a):
    """name, rgba array (64/128/256 sizes) -> TEXNATIVE chunk"""
    a=np.asarray(a); h,w=a.shape[:2]; c=template(cdc,w,h); k=c.kids; body=[x for x in k if x.t==1]
    b=ck(0x15,ck(1,body[0].data)+rstr(name)+ck(2,bytes(4))+ck(1,body[1].data)+ck(3,k[-1].data)); return texedit.put(b,name,a)
def txd(cdc,donor,keep,new):
    """donor file, {names to keep: replacement array or None}, {new name: array}"""
    root=rw.parse(cdc.read(donor))[0]; out=[]; 
    for c in root.all(0x15):
        n=rw.texture(c)['name']
        if n.lower() in keep:
            b=ck(0x15,c.data); a=keep[n.lower()]; out.append(texedit.put(b,n,a) if a is not None else b)
    out+=[picture(cdc,n,a) for n,a in new.items()]
    return ck(0x16,ck(1,struct.pack('<HH',len(out),struct.unpack_from('<HH',root.kids[0].data)[1]))+b''.join(out)+ck(3,b''))
def mip(donor,groups,pics):
    """the distance setting of every picture (.MIP: name, K). K = log2(picture points per foot) - 10.6, as in five of the game's own parks; without it far pictures turn to mush"""
    n=struct.unpack_from('<I',donor,8)[0]; rows=[donor[12+40*i:52+40*i] for i in range(n)]; own={}
    for t,V,F,U,_ in groups:
        if t not in pics: continue
        h,w=np.asarray(pics[t]).shape[:2]; P=V[F]; q=U[F]*[w,h]; a=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1).sum(); e,g=q[:,1]-q[:,0],q[:,2]-q[:,0]; b=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0]).sum()
        o=own.setdefault(t,[1e-9,1e-9]); o[0]+=a; o[1]+=b
    rows=[r for r in rows if r[:32].split(b'\0')[0].decode().lower() not in {k.lower() for k in own}]
    rows+=[k.encode().ljust(32,b'\0')+struct.pack('<fI',float(np.clip(np.log2(np.sqrt(b/a))-10.6,-10,-4)),0) for k,(a,b) in own.items()]
    return donor[:8]+struct.pack('<I',len(rows))+b''.join(rows)
# ---- shapes
class Shapes:
    """groups of triangles by picture. Colours 0-255, 255 = the picture as it is."""
    def __init__(s): s.g={}
    def add(s,tex,V,F,U,C=(255,255,255,255)):
        V=np.asarray(V,float).reshape(-1,3); U=np.asarray(U,float).reshape(-1,2); F=np.asarray(F,int).reshape(-1,3); C=np.broadcast_to(np.asarray(C,float),(len(V),4)).copy()
        s.g.setdefault(tex,[]).append((V,F,U,C)); return V,F
    def quad(s,tex,P,uv=((0,1),(1,1),(1,0),(0,0)),C=(255,255,255,255),n=(1,1)):
        """corners a b c d around; default picture upright when a-b is the bottom edge"""
        P=np.asarray(P,float); T=np.asarray(uv,float); C=np.broadcast_to(np.asarray(C,float),(4,4)); a,b=n; V=[];U=[];K=[]
        for j in range(b+1):
            for i in range(a+1): u,v=i/a,j/b; w=np.array([(1-u)*(1-v),u*(1-v),u*v,(1-u)*v]); V.append(w@P);U.append(w@T);K.append(w@C)
        F=[t for j in range(b) for i in range(a) for q in [j*(a+1)+i] for t in ((q,q+1,q+a+2),(q,q+a+2,q+a+1))]
        return s.add(tex,V,F,U,K)
    def wall(s,tex,p,q,y0,y1,rep=None,uv=None,C=(255,)*4,cell=30):
        """upright from (x,z) to (x,z). rep: feet one picture covers (across, up)"""
        L=np.hypot(q[0]-p[0],q[1]-p[1]); u0,v0,u1,v1=uv or (0,0,L/rep[0],(y1-y0)/rep[1])
        return s.quad(tex,[(p[0],y0,p[1]),(q[0],y0,q[1]),(q[0],y1,q[1]),(p[0],y1,p[1])],[(u0,v1),(u1,v1),(u1,v0),(u0,v0)],C,(max(1,int(np.ceil(L/cell))),max(1,int(np.ceil((y1-y0)/cell)))))
    def box(s,tex,lo,hi,rep=(8,8),C=(255,)*4,top=None,cell=30):
        (a,b,c),(d,e,f)=lo,hi; k=np.asarray(C,float); sh=lambda v:np.append(k[:3]*v,k[3])
        s.wall(tex,(a,f),(d,f),b,e,rep,None,sh(1),cell); s.wall(tex,(d,f),(d,c),b,e,rep,None,sh(.82),cell); s.wall(tex,(d,c),(a,c),b,e,rep,None,sh(.7),cell); s.wall(tex,(a,c),(a,f),b,e,rep,None,sh(.82),cell)
        s.quad(top or tex,[(a,e,f),(d,e,f),(d,e,c),(a,e,c)],[(0,(f-c)/rep[1]),((d-a)/rep[0],(f-c)/rep[1]),((d-a)/rep[0],0),(0,0)],sh(1.05).clip(0,255),(max(1,int((d-a)/40)),max(1,int((f-c)/40))))
    def card(s,tex,x,z,w,h,y=0,yaw=0,C=(255,)*4,cross=False,foot=.5,n=(1,1),flip=False):
        for a in ([yaw,yaw+90] if cross else [yaw]):
            d=np.array([np.cos(np.radians(a)),-np.sin(np.radians(a))]); A=np.array([x,z])-d*w*foot; B=A+d*w; uv=[(1,.99),(0,.99),(0,.01),(1,.01)] if flip else [(0,.99),(1,.99),(1,.01),(0,.01)]
            s.quad(tex,[(A[0],y,A[1]),(B[0],y,B[1]),(B[0],y+h,B[1]),(A[0],y+h,A[1])],uv,C,n)
    def tube(s,tex,p,r0,r1,h,N=6,rep=(1,1),C=(255,)*4,cap=False):
        x,y,z=p; k=np.asarray(C,float)
        for i in range(N):
            a,b=2*np.pi*i/N,2*np.pi*(i+1)/N; f=lambda t,r,Y:(x+np.cos(t)*r,Y,z-np.sin(t)*r); l=.72+.28*np.clip(np.cos((a+b)/2+1.15),-.6,1)
            s.quad(tex,[f(a,r0,y),f(b,r0,y),f(b,r1,y+h),f(a,r1,y+h)],[(i/N*rep[0],rep[1]),((i+1)/N*rep[0],rep[1]),((i+1)/N*rep[0],0),(i/N*rep[0],0)],np.append(k[:3]*l,k[3]))
            if cap: s.add(tex,[f(a,r1,y+h),f(b,r1,y+h),(x,y+h,z)],[(0,1,2)],[(0,0),(1,0),(.5,.5)],C)
    def merge(s,only=None):
        """[(picture, V, F, U, C)] with equal corners joined"""
        out=[]
        for n,g in s.g.items():
            if only and n not in only: continue
            V=[];F=[];U=[];C=[];o=0
            for v,f,u,c in g: V.append(v);F.append(f+o);U.append(u);C.append(c);o+=len(v)
            V,F,U,C=np.vstack(V),np.vstack(F),np.vstack(U),np.vstack(C); k=np.round(np.hstack([V*50,U*1000,C]),0); _,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); F=inv.reshape(-1)[F]
            F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]; out.append((n,V[ix],F,U[ix],np.clip(np.round(C[ix]),0,255).astype('u1')))
        return out
    def tris(s): return sum(len(f) for g in s.g.values() for _,f,_,_ in g)
def matlist(names):
    m=b''.join(ck(7,ck(1,struct.pack('<I4B2I3f',0,255,255,255,255,0,1 if n else 0,1,1,1))+(ck(6,ck(1,struct.pack('<I',0x1106))+rstr(n)+ck(2,bytes(4))+ck(3,b'')) if n else b'')+ck(3,b'')) for n in names)
    return ck(8,ck(1,struct.pack('<I',len(names))+b'\xff\xff\xff\xff'*len(names))+m)
def binmesh(F,M):
    ms=[(m,F[M==m]) for m in np.unique(M)]; return ck(0x50e,struct.pack('<III',0,len(ms),3*len(F))+b''.join(struct.pack('<II',3*len(f),m)+f.astype('<u4').tobytes() for m,f in ms))
def clump(g):
    """g: merge() output -> a loose model file"""
    n=len(g); V=np.vstack([x[1] for x in g]); U=np.vstack([x[3] for x in g]); C=np.vstack([x[4] for x in g]); o=np.cumsum([0]+[len(x[1]) for x in g]); F=np.vstack([x[2]+o[i] for i,x in enumerate(g)]); M=np.concatenate([np.full(len(x[2]),i) for i,x in enumerate(g)])
    assert len(V)<65536; c=(V.min(0)+V.max(0))/2; r=np.sqrt(((V-c)**2).sum(1).max()); T=np.stack([F[:,1],F[:,0],M,F[:,2]],1).astype('<u2')
    geo=struct.pack('<4I',0x1000e,len(F),len(V),1)+C.tobytes()+U.astype('<f4').tobytes()+T.tobytes()+struct.pack('<4f2I',*c,r,1,0)+V.astype('<f4').tobytes()
    ident=(1,0,0,0,1,0,0,0,1,0,0,0); fr=struct.pack('<I',2)+struct.pack('<12fiI',*ident,-1,0)+struct.pack('<12fiI',*ident,0,3)
    b=ck(1,struct.pack('<III',1,0,0))+ck(0xe,ck(1,fr)+ck(3,b'')*2)+ck(0x1a,ck(1,struct.pack('<I',1))+ck(0xf,ck(1,geo)+matlist([x[0] for x in g])+ck(3,binmesh(F,M))))
    b+=ck(0x14,ck(1,struct.pack('<4I',1,0,5,0))+ck(3,b''))+ck(3,b''); return ck(0x10,b)
def world(g,name,cells=3):
    """g -> a world file: blocks in a tree so parts out of sight are skipped"""
    names=[x[0] for x in g]; o=np.cumsum([0]+[len(x[1]) for x in g]); V=np.vstack([x[1] for x in g]); U=np.vstack([x[3] for x in g]); C=np.vstack([x[4] for x in g]); F=np.vstack([x[2]+o[i] for i,x in enumerate(g)]); M=np.concatenate([np.full(len(x[2]),i) for i,x in enumerate(g)])
    lo,hi=V.min(0),V.max(0); cnt=[0,0]
    def leaf(ix):
        f=F[ix]; u,inv=np.unique(f,return_inverse=True); f=inv.reshape(-1,3); v=V[u]; cnt[1]+=1; m=M[ix]
        st=struct.pack('<iii6fii',0,len(f),len(u),*v.min(0),*v.max(0),0,0)+v.astype('<f4').tobytes()+C[u].tobytes()+U[u].astype('<f4').tobytes()+np.column_stack([f,m]).astype('<u2').tobytes()
        return ck(9,ck(1,st)+ck(3,binmesh(f,m)))
    def tree(ix,d):
        if d==0 or len(ix)<120: return True,leaf(ix)
        c=V[F[ix]]; mid=c.mean(1); ax=int(np.argmax([np.ptp(mid[:,0]),0,np.ptp(mid[:,2])])); s=float(np.median(mid[:,ax])); L=ix[mid[:,ax]<s]; R=ix[mid[:,ax]>=s]
        if not len(L) or not len(R): return True,leaf(ix)
        a,b=tree(L,d-1),tree(R,d-1); cnt[0]+=1
        return False,ck(0xa,ck(1,struct.pack('<Ifiiff',ax*4,s,a[0],b[0],float(V[F[L]][:,:,ax].max()),float(V[F[R]][:,:,ax].min())))+a[1]+b[1])
    root=tree(np.arange(len(F)),cells)
    b=ck(1,struct.pack('<I3f',int(root[0]),0,0,0)+struct.pack('<5iI',len(F),count_v(root[1]),cnt[0],cnt[1],0,0x4001000c)+struct.pack('<6f',*hi,*lo))+matlist(names)+root[1]+ck(3,b'')
    return ck(0x29,struct.pack('<I',1)+rstr(name))+ck(0xb,b)+ck(0x2a,b'')
def count_v(b):
    n=0
    for c in rw.parse(b): n+=sum(struct.unpack_from('<iii',s.kids[0].data)[2] for s in ([c] if c.t==9 else c.all(9)))
    return n
# ---- walls and ground
HD=0xfc
def col_read(b):
    cx=struct.unpack_from('<3f',b,0); sp=np.frombuffer(b,'<f4',16,0x10).reshape(8,2); nt,nv,na,nb,nc,ot,ov,on,oa,ob,oc=struct.unpack_from('<11I',b,0x50); L=[]
    for o in struct.unpack_from('<32I',b,0x7c):
        l=[]
        while True:
            i,=struct.unpack_from('<i',b,o); o+=4
            if i<0: break
            l.append(i)
        L.append(l)
    tab=lambda o,n:[struct.unpack_from('<ffi',b,o+12*i) for i in range(n)]
    return dict(c=cx,split=sp,T=np.frombuffer(b,'<u4',nt*4,ot).reshape(-1,4),V=np.frombuffer(b,'<f4',nv*4,ov).reshape(-1,4)[:,:3],N=np.frombuffer(b,'<f4',nt*4,on).reshape(-1,4),A=tab(oa,na),B=tab(ob,nb),cells=L,nc=nc,off=(ot,ov,on,oa,ob,oc))
def slope(p): return p[0]/(p[2]+128) if abs(p[2]+128)>1e-4 else np.sign(p[0])*1e4*np.sign(p[2]+128 or 1)
def col_write(V,T,A,B):
    """V n,3; T n,4 (corners, flags); A, B: [(slope at the start, slope at the end, triangle)] going round from the left, behind home, to the right, and from the right over centre field to the left"""
    V=np.asarray(V,'<f4'); T=np.asarray(T,'<u4'); P=V[T[:,:3]]; c=np.median(P.reshape(-1,3),0); c[1]=40.; mid=P.mean(1); lo,hi=P.min(1),P.max(1); sp=[];cells=[]
    for o in range(8):
        bx=[(-1e9,c[k]) if o>>k&1 else (c[k],1e9) for k in range(3)]; ok=np.ones(len(T),bool)
        for k in range(3): ok&=(hi[:,k]>=bx[k][0]-.01)&(lo[:,k]<=bx[k][1]+.01)
        ix=np.nonzero(ok)[0]; m=mid[ix] if len(ix) else c[None]; s=(float(np.clip(np.median(m[:,0]),max(bx[0][0],V[:,0].min()),min(bx[0][1],V[:,0].max()))),float(np.clip(np.median(m[:,2]),max(bx[2][0],V[:,2].min()),min(bx[2][1],V[:,2].max())))); sp.append(s)
        for k in range(4):
            a=(hi[ix,0]>=s[0]-.01) if not k&1 else (lo[ix,0]<=s[0]+.01); b=(hi[ix,2]>=s[1]-.01) if not k&2 else (lo[ix,2]<=s[1]+.01); cells.append(ix[a&b])
    out=bytearray(HD); off=[]
    for l in cells: off.append(len(out)); out+=np.append(l,-1).astype('<i4').tobytes()
    out+=bytes(-len(out)%16); ov=len(out); out+=np.hstack([V,np.zeros((len(V),1),'<f4')]).astype('<f4').tobytes(); on=len(out); n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]; out+=np.hstack([n,np.zeros((len(n),1))]).astype('<f4').tobytes()
    tab=lambda L:b''.join(struct.pack('<ffi',*x) for x in L)
    oa=len(out); out+=tab(A); ob=len(out); out+=tab(B); oc=len(out); out+=bytes(-len(out)%16); ot=len(out); out+=T.tobytes()
    struct.pack_into('<3f',out,0,*c); struct.pack_into('<16f',out,0x10,*[x for s in sp for x in s]); struct.pack_into('<11I',out,0x50,len(T),len(V),len(A),len(B),0,ot,ov,on,oa,ob,oc); struct.pack_into('<32I',out,0x7c,*off); return bytes(out)

class Solid:
    """the walls. fence(): the ring round the field, in order from the left at the mound's height, behind home, right, centre and back; star-shaped seen from 0,-128"""
    def __init__(s): s.V=[]; s.T=[]; s.A=[]; s.B=[]
    def tri(s,a,b,c,f): k=len(s.V); s.V+=[a,b,c]; s.T.append((k,k+1,k+2,f)); return len(s.T)-1
    def face(s,P,f,both=True):
        a,b,c,d=P; s.tri(a,b,c,f); s.tri(a,c,d,f)
        if both: s.tri(c,b,a,f); s.tri(d,c,a,f)
    def fence(s,pts,f=0x8002,over=60):
        """pts: (x, z, height) round the ring. The screen above the wall keeps players in; the ball flies over."""
        n=len(pts)
        for i in range(n):
            (x0,z0,h0),(x1,z1,_)=pts[i],pts[(i+1)%n]; L=np.hypot(x1-x0,z1-z0); k=max(1,int(np.ceil(L/60)))
            for j in range(k):
                q=lambda t,y:(x0+(x1-x0)*t,y,z0+(z1-z0)*t); a,b=j/k,(j+1)/k; p0,p1,p2,p3=q(a,0),q(b,0),q(b,h0),q(a,h0)
                nn=np.cross(np.subtract(p1,p0),np.subtract(p3,p0)); mid=np.array(p0)-(0,0,-128); assert nn@mid>0,('fence runs the wrong way',i,p0)
                t=s.tri(p0,p1,p3,f|0x4000); s.tri(p1,p2,p3,f); s.tri(p3,p1,p0,f); s.tri(p3,p2,p1,f); e=(slope(p0),slope(p1),t)
                if max(p0[2],p1[2])>-128: s.A.append(e)
                if min(p0[2],p1[2])<-128: s.B.append(e)
        ang=lambda e:np.degrees(np.arctan2(*[(s.V[s.T[e[2]][0]][k]+(128 if k==2 else 0)) for k in (0,2)]))
        s.A.sort(key=ang); s.B.sort(key=lambda e:ang(e)%360)
        s.A=[e for e in s.A if ang(e)<-90]+[e for e in s.A if ang(e)>=-90]
    def donor(s,d,flags=(0x103,0x403)):
        for t in d['T']:
            if t[3] in flags: s.tri(*(tuple(d['V'][k]) for k in t[:3]),int(t[3]))
    def write(s): return col_write(s.V,s.T,s.A,s.B)
