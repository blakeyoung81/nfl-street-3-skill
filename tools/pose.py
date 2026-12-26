"""Joint positions from decoded frames, and stick-figure sheets to check them by eye."""
import numpy as np
from anim import *
S16=np.pi/32768
def rot(ax,a):
    c,s=np.cos(a),np.sin(a); m=np.zeros(np.shape(a)+(3,3)); i,j=[(1,2),(2,0),(0,1)][ax]; m[...,ax,ax]=1; m[...,i,i]=c; m[...,j,j]=c; m[...,i,j]=-s; m[...,j,i]=s; return m
def local(ang,yaw):
    """ang (...,n,3) int16, yaw (...) -> rotation matrices. Joints Rz.Ry.Rx; the root Ry(yaw).Rz.Rx"""
    a=np.asarray(ang)*S16; R=rot(2,a[...,2])@rot(1,a[...,1])@rot(0,a[...,0]); R[...,0,:,:]=rot(1,np.asarray(yaw)*S16)@rot(2,a[...,0,2])@rot(0,a[...,0,0]); return R
def world(sk,ang,yaw,pos):
    R=local(ang,yaw); n=sk.n; k=R.shape[-3]; W=[None]*n; P=[None]*n
    for i in range(n):
        r=R[...,i,:,:] if i<k else np.broadcast_to(np.eye(3),R.shape[:-3]+(3,3))
        if i==0: W[0]=r; P[0]=np.asarray(pos,float)
        else: p=sk.par[i]; P[i]=P[p]+(W[p]@sk.off[i]); W[i]=W[p]@r
    return np.stack(W,-3),np.stack(P,-2)
def clip(B,c,set=0):
    rate,f,w=B.script(c); fr,m=B.sets[set]; T=B.table(m) if m else None; F=[B.frame(fr[x],T) for x in f]
    return rate,np.array([x['ang'] for x in F]),np.array([x['yaw'] for x in F]),np.array([x['pos'] for x in F])
def sheet(items,out,cols=10,size=130,view=None):
    """items: [(label, P[t,n,3])] one row each"""
    from PIL import Image,ImageDraw
    sk=Skel(load(58)); im=Image.new('RGB',(cols*size+90,len(items)*size),'white'); d=ImageDraw.Draw(im)
    for r,(lab,P) in enumerate(items):
        d.text((4,r*size+10),lab,fill='black')
        for c,t in enumerate(np.linspace(0,len(P)-1,cols).astype(int)):
            p=P[t]; q=p-[p[0,0],0,p[0,2]]; a=view if view is not None else .6
            x=q[:,0]*np.cos(a)+q[:,2]*np.sin(a); ox=90+c*size+size/2; oy=r*size+size-12; s=size/2.45
            for i in range(1,sk.n):
                j=sk.par[i]; col=(210,40,40) if 1<=i<=4 or 14<=i<=19 else (40,70,210) if 5<=i<=8 or 20<=i<=25 else (30,30,30)
                d.line([(ox+s*x[i],oy-s*q[i,1]),(ox+s*x[j],oy-s*q[j,1])],fill=col,width=3)
    im.save(out)
