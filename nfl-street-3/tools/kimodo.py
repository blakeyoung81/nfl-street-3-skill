"""Kimodo motion (NPZ, SOMA 77 joints, 30 fps, metres, Y up, facing +Z) onto NFL Street 3's player skeleton (ANIMDATA 58).
Each game joint copies the world rotation of the matching SOMA joint, turned by a fixed amount A because the two rest poses differ
(the game rests with arms straight up and toes up). Hinge directions were measured from the game's own clips: elbows and knees bend about +X."""
import numpy as np
from pose import *
X,Y,Z=np.eye(3); cols=lambda x,y,z:np.stack([x,y,z],1); rx=lambda d:rot(0,np.radians(d)); I=np.eye(3)
AL,AR=cols(-Y,X,Z),cols(Y,-X,Z)                                    # left / right arm: game bone +Y, elbow +X
MAP={0:(0,I),1:(72,I),2:(73,I),3:(74,rx(111)),4:(75,rx(84)),5:(67,I),6:(68,I),7:(69,rx(111)),8:(70,rx(84)),9:(1,I),10:(2,I),11:(3,I),12:(4,rx(17)),13:(6,I),
     14:(39,AR),15:(40,AR),16:(41,AR),18:(42,AR),20:(11,AL),21:(12,AL),22:(13,AL),24:(14,AL)}
def zyx(M):
    """-> x,y,z for M=Rz.Ry.Rx"""
    y=np.arcsin(np.clip(-M[...,2,0],-1,1)); return np.stack([np.arctan2(M[...,2,1],M[...,2,2]),y,np.arctan2(M[...,1,0],M[...,0,0])],-1)
def yzx(M):
    """-> x,y,z for M=Ry.Rz.Rx"""
    z=np.arcsin(np.clip(M[...,1,0],-1,1)); return np.stack([np.arctan2(-M[...,1,2],M[...,1,1]),np.arctan2(-M[...,2,0],M[...,0,0]),z],-1)
def near(a,k):
    """the same turns written the other way round (x+180, the middle angle mirrored, z+180) wherever that is closer to the frame before,
    so that the game, which blends angle by angle, does not swing an arm the wrong way. a [t,3], k = which angle is the middle one"""
    a=a.copy(); d=lambda u,v:np.abs((u-v+np.pi)%(2*np.pi)-np.pi).sum()
    for t in range(1,len(a)):
        o=a[t]+np.pi; o[k]=np.pi-a[t,k]; a[t]=o if d(o,a[t-1])<d(a[t],a[t-1])-1e-9 else a[t]
    return a
def ik(sk,W,P,hip,target):
    """bend hip and knee so the ankle lands on target; the knee keeps its side"""
    k,a=hip+1,hip+2; l1,l2=np.linalg.norm(sk.off[k]),np.linalg.norm(sk.off[a]); out=W.copy()
    d=target-P[:,hip]; L=np.linalg.norm(d,axis=-1); L2=np.clip(L,abs(l1-l2)+1e-3,(l1+l2)*.9995); u=d/L[:,None]
    n=W[:,k]@X; n=n-(n*u).sum(-1,keepdims=True)*u; n/=np.linalg.norm(n,axis=-1,keepdims=True)                  # hinge axis
    f=np.cross(-u,n); ca=np.clip((l1*l1+L2*L2-l2*l2)/(2*l1*L2),-1,1); sa=np.sqrt(1-ca*ca); f=np.where(((np.einsum('tij,j->ti',W[:,hip],-Y)*f).sum(-1)<0)[:,None],-f,f)
    t=u*ca[:,None]+f*sa[:,None]; knee=P[:,hip]+t*l1; s=(P[:,hip]+u*L2[:,None]-knee)/l2
    for j,b in ((hip,t),(k,s)): y=-b; z=np.cross(n,y); out[:,j]=np.stack([n,y,z],-1)
    return out
def load_npz(f): z=np.load(f,allow_pickle=False); return dict(G=z['global_rot_mats'].astype(float),p=z['posed_joints'].astype(float),c=z['foot_contacts'])
def retarget(sk,m,a,b,step=2):
    """frames a..b of a motion -> game angles (radians) [t,26,3], yaw, pos. step 2 = 15 fps"""
    s=slice(a,b,step); G,p=m['G'][s],m['p'][s]; T=len(G); W=np.tile(I,(T,sk.n,1,1))
    for j,(q,A) in MAP.items(): W[:,j]=G[:,q]@A
    W[:,17]=W[:,16]; W[:,19]=W[:,18]; W[:,25]=W[:,24]
    leg=(np.linalg.norm(sk.off[2])+np.linalg.norm(sk.off[3]))/(np.linalg.norm(p[0,68]-p[0,67])+np.linalg.norm(p[0,69]-p[0,68]))
    root=p[:,0]*leg; root[:,[0,2]]-=root[0,[0,2]]; root[:,1]=p[:,0,1]*leg+.06
    def fk(W):
        P=np.zeros((T,sk.n,3)); P[:,0]=root
        for i in range(1,sk.n): P[:,i]=P[:,sk.par[i]]+np.einsum('tij,j->ti',W[:,sk.par[i]],sk.off[i])
        return P
    # ankles: the same path as the source, scaled, with the game's own ankle height over the ground
    P=fk(W)
    for hip,q in ((1,74),(5,69)):
        t=p[:,q]*leg; o=p[0,0]*leg; t[:,0]-=o[0]; t[:,2]-=o[2]; t[:,1]=p[:,q,1]*leg+.095; W=ik(sk,W,P,hip,t)
    ang=np.zeros((T,26,3)); r=yzx(W[:,0]); yaw=r[:,1].copy(); ang[:,0]=r; ang[:,0,1]=0
    for i in range(1,26): ang[:,i]=near(zyx(np.swapaxes(W[:,sk.par[i]],-1,-2)@W[:,i]),1)
    for e,t,h in ((16,17,18),(22,23,24)):
        q=near(yzx(np.swapaxes(W[:,e],-1,-2)@W[:,h]),2); ang[:,t]=0; ang[:,t,1]=q[:,1]; ang[:,h]=q; ang[:,h,1]=0
    return ang,yaw,root
def to16(a): return (np.round(np.asarray(a)*32768/np.pi).astype(int)+32768&65535)-32768
