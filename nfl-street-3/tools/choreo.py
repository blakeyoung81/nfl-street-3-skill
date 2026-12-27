"""Our own dance moves, made from key poses: where the hands are (metres from the chest: x to his left, y up, z ahead), how the body leans, where the feet are.
Arms and legs are solved from that on the game's skeleton. No outside motion is used apart from the standing pose.   dances() -> {name: (ang, yaw, pos)}"""
import os,sys,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../../world/tools']; WORK=H+'/../work/'
from kimodo import *; from anim import *; from pose import *
FPS=30; R3=lambda yaw=0,pitch=0,roll=0:rot(1,np.radians(np.asarray(yaw,float)))@rot(0,np.radians(np.asarray(pitch,float)))@rot(2,np.radians(np.asarray(roll,float)))
sk=Skel(load(58)); unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
DOWN=dict(r=(-.33,-.50,.10),l=(.33,-.50,.10)); HINT=dict(r=(-.6,-.5,-.6),l=(.6,-.5,-.6))
def keys(ks,name,T,default):
    """ks: [(second, {name: value})]; eased between the keys that name it"""
    t=np.arange(T)/FPS; K=[(s,np.atleast_1d(np.asarray(d[name],float))) for s,d in ks if name in d] or [(0,np.atleast_1d(np.asarray(default,float)))]
    out=np.repeat(K[0][1][None],T,0)
    for (a,u),(b,v) in zip(K,K[1:]):
        x=np.clip((t-a)/max(b-a,1e-6),0,1); x=x*x*(3-2*x); m=t>=a; out[m]=(u+(v-u)*x[:,None])[m]
    m=t>=K[-1][0]; out[m]=K[-1][1]; return out
def swing(h,u,most=17.):
    """elbow direction round the shoulder-hand line: follows the hint, but turns at most `most` degrees a frame, both ways in time, so it never flips"""
    raw=h-(h*u).sum(1,keepdims=True)*u; w=np.linalg.norm(raw,axis=1); o=unit(raw)
    e1=np.zeros_like(u); e=unit(np.cross(u[0],[0,0,1.])); 
    for t in range(len(u)): e=unit(e-(e@u[t])*u[t]); e1[t]=e                       # a frame carried along without twist
    e2=np.cross(u,e1); a=np.unwrap(np.arctan2((o*e2).sum(1),(o*e1).sum(1))); k=np.radians(most); ws=np.clip(w,.02,1)**2
    x=a.copy()
    for _ in range(400):                                                           # smooth it, trusting the hint less where it nearly lines up with the arm
        m=np.pad(x,1,mode='edge'); x=(ws*a*.12+(m[:-2]+m[2:])/2)/(ws*.12+1)
    return e1*np.cos(x)[:,None]+e2*np.sin(x)[:,None]
def elbow(j,W,u,L,h,l1,l2,N=72,pin=None):
    """Best way for the elbow to point at every frame: near the hint `h`, smooth in time, and with no more shoulder twist than the game's own moves have (twist.py).
    j = upper arm joint (15 right, 21 left), u, L = direction and distance shoulder to wrist. A shortest path through N elbow directions a frame."""
    import twist; G=twist.game()[j]; T=len(u); e=unit(np.cross(u[0],[0,0,1.])); e1=np.zeros_like(u)
    for t in range(T): e=unit(e-(e@u[t])*u[t]); e1[t]=e
    e2=np.cross(u,e1); ph=np.arange(N)*2*np.pi/N; H_=e1[:,None]*np.cos(ph)[None,:,None]+e2[:,None]*np.sin(ph)[None,:,None]
    ca=np.clip((l1*l1+L*L-l2*l2)/(2*l1*L),-1,1); t_=u[:,None]*ca[:,None,None]+H_*np.sqrt(1-ca*ca)[:,None,None]; f=unit((u*L[:,None])[:,None]-t_*l1); n=unit(np.cross(t_,f)); F=np.stack([n,t_,np.cross(n,t_)],-1)
    tt,_,d=twist.tw(np.stack([np.repeat(W[:,None,j-1],N,1).reshape(-1,3,3),F.reshape(-1,3,3)],1),0,1); ex=twist.excess(G,tt,d).reshape(T,N)
    raw=h-(h*u).sum(1,keepdims=True)*u; wt=np.clip(np.linalg.norm(raw,axis=1)/np.linalg.norm(h,axis=1),0,1); dev=np.degrees(np.arccos(np.clip((H_*unit(raw)[:,None]).sum(-1),-1,1)))
    cost=(np.maximum(ex-15,0)/12)**2+wt[:,None]*(dev/70)**2; step=np.abs((np.arange(N)[:,None]-np.arange(N)[None]+N//2)%N-N//2)*360/N; mv=(step/9)**2*.6
    acc=cost[0].copy(); back=[]
    for t in range(1,T): m=acc[:,None]+mv; b=m.argmin(0); back.append(b); acc=m[b,np.arange(N)]+cost[t]
    q=[int(acc.argmin())]
    for b in back[::-1]: q.append(int(b[q[-1]]))
    a=np.unwrap(ph[np.array(q[::-1])]); 
    for _ in range(6): m=np.pad(a,1,mode='edge'); a=(m[:-2]+2*a+m[2:])/4
    return e1*np.cos(a)[:,None]+e2*np.sin(a)[:,None]
def arms(W,P,C,hand,hint):
    """solve both arms on W (changed in place): wrist targets hand[b] [T,3], elbow hints hint[b], b = 14 right, 20 left"""
    l1,l2=np.linalg.norm(sk.off[16]),np.linalg.norm(sk.off[17])+np.linalg.norm(sk.off[18])
    for b in (14,20):
        S=P[:,b+1]; d=hand[b]-S; L=np.clip(np.linalg.norm(d,axis=1),.12,(l1+l2)*.992); u=unit(d); h=elbow(b+1,W,u,L,hint[b],l1,l2)
        ca=np.clip((l1*l1+L*L-l2*l2)/(2*l1*L),-1,1); t=u*ca[:,None]+h*np.sqrt(1-ca*ca)[:,None]; f=unit(S+u*L[:,None]-(S+t*l1)); n=unit(np.cross(t,f))
        fr=lambda y:np.stack([n,y,np.cross(n,y)],-1); W[:,b+1]=fr(t); W[:,b+2]=fr(f); W[:,b+3]=W[:,b+2]
def build(ks,secs,stand):
    T=int(round(secs*FPS)); W=np.repeat(stand['W'][None],T,0).copy(); g=lambda n,d:keys(ks,n,T,d)
    hip=g('hip',(0,0,0)); root=stand['P'][0]+hip; yaw,pitch,roll=g('turn',(0,0,0)).T; hy=g('hipturn',0)[:,0]; H=R3(hy); W[:,0]=H@stand['W'][0]
    for j,k in ((9,.33),(10,.66),(11,1.)): W[:,j]=R3(hy+(yaw-hy)*k,pitch*k,roll*k)@stand['W'][j]
    ny,np_,nr=g('head',(0,0,0)).T
    for j,k in ((12,.5),(13,1.)): W[:,j]=R3(yaw+ny*k,pitch*.6+np_*k,roll*.6+nr*k)@stand['W'][j]
    for j,z in ((14,95.),(20,-95.)): W[:,j]=W[:,11]@rot(2,np.radians(z))      # level collar bones, the game's own usual angle (the standing pose has one shoulder hunched)
    def fk(upto=sk.n):
        P=np.zeros((T,sk.n,3)); P[:,0]=root
        for i in range(1,sk.n): P[:,i]=P[:,sk.par[i]]+np.einsum('tij,j->ti',W[:,sk.par[i]],sk.off[i])
        return P
    C=W[:,11]@stand['W'][11].T; P=fk(); S11=P[:,11]; hand={}; hint={}
    for s,b in (('r',14),('l',20)):
        hand[b]=S11+np.einsum('tij,tj->ti',C,g(s,DOWN[s])); hint[b]=np.einsum('tij,tj->ti',C,g(s+'e',HINT[s]))
        up=np.clip((hand[b][:,1]-P[:,b+1,1])/.35,0,1)*22; W[:,b]=C@R3(np.zeros(T),0,-up if b==14 else up)@C.swapaxes(-1,-2)@W[:,b]      # a raised arm lifts the collar bone, as in the game's moves
    P=fk(); arms(W,P,C,hand,hint)
    for s,b in (('r',14),('l',20)):
        tw=g(s+'t',0)[:,0]; fl=g(s+'x',0)[:,0]; W[:,b+4]=W[:,b+2]@rot(1,np.radians(tw))@rot(0,np.radians(fl)); W[:,b+5]=W[:,b+4]
    P=fk()
    for s,hipj in (('rf',1),('lf',5)):
        o=g(s,(0,0,0)); W=ik(sk,W,P,hipj,stand['P'][hipj+2]+o); tip=np.clip(o[:,1]*160,0,28)
        for j in (hipj+2,hipj+3): W[:,j]=R3(np.zeros(T),tip)@stand['W'][j]
    ang=np.zeros((T,26,3)); r=yzx(W[:,0]); y=r[:,1].copy(); ang[:,0]=r; ang[:,0,1]=0
    for i in range(1,26): ang[:,i]=near(zyx(np.swapaxes(W[:,sk.par[i]],-1,-2)@W[:,i]),1)
    for e,t,h in ((16,17,18),(22,23,24)):
        q=near(yzx(np.swapaxes(W[:,e],-1,-2)@W[:,h]),2); ang[:,t]=0; ang[:,t,1]=q[:,1]; ang[:,h]=q; ang[:,h,1]=0
    return ang,y,root-[root[0,0],0,root[0,2]]
def refit(a16,y16,p):
    """a finished dance with its arms solved again: hands stay where they are, elbows move so that the shoulders are not twisted further than in the game's moves"""
    W,P=world(sk,a16,y16,p); W=np.array(W).copy(); T=len(W); hand={}; hint={}; keep={}
    for b in (14,20): hand[b]=P[:,b+4]; hint[b]=P[:,b+2]-(P[:,b+1]+P[:,b+4])/2; keep[b]=W[:,b+4].copy()
    arms(W,P,None,hand,hint); ang=a16*np.pi/32768.
    for b in (14,20):
        for i in (b+1,b+2): ang[:,i]=near(zyx(np.swapaxes(W[:,sk.par[i]],-1,-2)@W[:,i]),1)
        q=near(yzx(np.swapaxes(W[:,b+2],-1,-2)@keep[b]),2); ang[:,b+3]=0; ang[:,b+3,1]=q[:,1]; ang[:,b+4]=q; ang[:,b+4,1]=0
    return ang,y16*np.pi/32768.,p
def stand():
    ang,yaw,pos=retarget(sk,load_npz(WORK+'kimodo/a1.npz'),692,694,1); W,P=world(sk,to16(ang),to16(yaw).astype(int),pos); return dict(W=W[0],P=P[0])
mir=lambda v:(-v[0],v[1],v[2])
def both(v,**k): return dict(r=mir(v),l=v,**k)
def moves():
    M={}; Bt=.45
    # raise the roof: palms up beside the head, pushing up on the beat
    k=[(0,{**both(DOWN['l']),'hip':(0,0,0),'re':(-.8,-1,.1),'le':(.8,-1,.1),'turn':(0,0,0)})]; t=.45
    for i in range(5):
        x=.04*(-1)**i; k+=[(t,{**both((.33,.26,.14)),'hip':(x,-.085,0),'turn':(0,2,3*(-1)**i),'rx':-65,'lx':-65}),(t+Bt*.55,{**both((.31,.62,.10)),'hip':(x*.5,-.005,0),'turn':(0,-6,0),'rx':-75,'lx':-75})]; t+=Bt*1.25
    k+=[(t+.35,{**both(DOWN['l']),'hip':(0,0,0),'turn':(0,0,0)})]; k[0][1].update(rx=0,lx=0); k[-1][1].update(rx=0,lx=0); M['roof']=(k,t+.45)
    # dab, one side then the other
    A=dict(r=(.16,.17,.26),re=(-.7,.3,.6),l=(.62,.42,.10),le=(.2,-1,-.2),turn=(12,16,-10),head=(24,26,0),hip=(-.05,-.10,0)); mA=dict(l=mir(A['r']),le=mir(A['re']),r=mir(A['l']),re=mir(A['le']),turn=(-12,16,10),head=(-24,26,0),hip=(.05,-.10,0))
    S=dict(**both((.32,-.36,.22)),turn=(0,0,0),head=(0,0,0),hip=(0,-.03,0),re=HINT['r'],le=HINT['l']); E=dict(**both(DOWN['l']),turn=(0,0,0),head=(0,0,0),hip=(0,0,0),re=HINT['r'],le=HINT['l'])
    M['dab']=([(0,E),(.3,S),(.52,A),(1.15,A),(1.45,S),(1.67,mA),(2.3,mA),(2.55,S),(2.77,A),(3.5,A),(3.95,E)],4.05)
    # chest pound, then arms wide
    k=[(0,E)]; t=.35
    for i in range(6):
        a=(.08,-.03,.31); o=(.27,-.12,.42); r,l=(a,o) if i%2==0 else (o,a); k.append((t,dict(r=mir(r),l=l,re=(-1,-.3,.1),le=(1,-.3,.1),turn=(7*(-1)**i,4,0),hip=(.03*(-1)**i,-.05,0),head=(0,4,0)))); t+=.25
    k+=[(t+.25,dict(**both((.68,.12,.10)),re=(0,-1,-.4),le=(0,-1,-.4),turn=(0,-14,0),head=(0,-16,0),hip=(0,-.03,.02))),(t+1.1,dict(**both((.70,.16,.08)),turn=(0,-15,0),head=(0,-18,0),hip=(0,-.02,.02))),(t+1.55,E)]; M['pound']=(k,t+1.65)
    # sprinkler: one hand behind the head, the other arm sweeps round in ticks
    B=dict(l=(.25,.27,.05),le=(1,.1,.15),re=(0,-1,-.2)); k=[(0,E),(.4,dict(**B,r=(-.40,.13,.46),turn=(38,2,0),head=(0,0,0),hip=(0,-.06,0)))]; t=.4
    for y in (38,20,2,-16,-34,-34): k.append((t+.10,dict(turn=(y,2,0),hip=(0,-.03,0),head=(0,3,0)))); k.append((t+.26,dict(turn=(y,2,0),hip=(0,-.07,0),head=(0,0,0)))); t+=.30
    k+=[(t+.25,dict(**B,r=(-.40,.13,.46),turn=(38,2,0),hip=(0,-.05,0)))]; t+=.25
    for y in (20,2,-16,-34): k.append((t+.14,dict(turn=(y,2,0),hip=(0,-.03,0)))); k.append((t+.26,dict(turn=(y,2,0),hip=(0,-.07,0)))); t+=.30
    k.append((t+.45,E)); M['sprinkler']=(k,t+.55)
    # cabbage patch: fists together, stirring a big pot, hips the other way
    n=int(round(4.6*FPS)); k=[(0,E)]
    for i in range(0,33):
        t=.45+i*.11; a=2*np.pi*i*.11/1.05; x,z=.20*np.cos(a),.36+.10*np.sin(a); k.append((t,dict(r=(x-.05,-.10,z),l=(x+.05,-.10,z),re=(-1,-.35,-.2),le=(1,-.35,-.2),turn=(18*np.cos(a),6+5*np.sin(a),0),hip=(-.06*np.cos(a),-.08,-.04*np.sin(a)),head=(-10*np.cos(a),0,0))))
    k.append((t+.45,E)); M['cabbage']=(k,t+.55)
    # first down: step up, chop the arm forward and hold the point
    U=dict(r=(-.14,.36,.18),re=(-1,-.2,.2),l=(.24,-.30,.02),le=(1,0,-.4),turn=(-12,-4,0),hip=(0,-.02,-.02),head=(8,0,0)); F=dict(r=(-.10,.12,.64),re=(-.4,-1,0),l=(.24,-.30,.02),le=(1,0,-.4),turn=(14,8,0),hip=(0,-.09,.07),head=(-10,0,0))
    V=dict(r=(-.42,-.02,.36)); M['firstdown']=([(0,E),(.2,V),(.42,U),(.62,F),(1.05,F),(1.3,U),(1.5,F),(1.93,F),(2.18,U),(2.38,F),(3.3,F),(3.8,E)],3.9)
    # salute with marching feet
    Q=dict(r=(-.10,.29,.14),re=(-1,-.1,.1),turn=(0,-3,0),head=(0,-3,0)); k=[(0,E)]; t=.25
    for i in range(4):
        s=i%2; a=(-.20,-.30,.36); b=(.32,-.46,-.12); k+=[(t,dict(r=a if s else mir(b),l=b if s else mir(a),rf=(0,0,0),lf=(0,0,0),hip=(0,0,0))),(t+.2,{('lf' if s else 'rf'):(0,.26,.12),('rf' if s else 'lf'):(0,0,0),'r':a if s else mir(b),'l':b if s else mir(a),'hip':(.05*(-1 if s else 1),0,0)})]; t+=.42
    k+=[(t,{**E,'rf':(0,0,0),'lf':(0,0,0)}),(t+.2,dict(r=(-.46,.0,.30))),(t+.42,dict(**Q,l=DOWN['l'])),(t+1.35,dict(**Q,l=DOWN['l'])),(t+1.58,dict(r=(-.36,.0,.42),turn=(0,2,0),head=(0,0,0))),(t+1.9,E)]; M['salute']=(k,t+2.0)
    return M
def dances():
    s=stand(); return {n:build(k,secs,s) for n,(k,secs) in moves().items()}
def measure(a,y,p,step=1):
    """worst joint error in cm half way between two stored frames when each angle is blended on its own, and the fastest joint in m/s"""
    A=a[::step]; Yw=y[::step]; Q=p[::step]; w=lambda d:(d+np.pi)%(2*np.pi)-np.pi; to=lambda v:to16(v).astype(int)
    P=world(sk,to(a),to(y),p)[1]; H=world(sk,to(A[:-1]+w(np.diff(A,axis=0))/2),to(Yw[:-1]+w(np.diff(Yw))/2),(Q[:-1]+Q[1:])/2)[1]; T=(world(sk,to(A[:-1]),to(Yw[:-1]),Q[:-1])[1]+world(sk,to(A[1:]),to(Yw[1:]),Q[1:])[1])/2
    if step==2: T=P[1::2][:len(H)]
    e=np.linalg.norm(H-T,axis=-1)*100; v=np.linalg.norm(np.diff(P,axis=0),axis=-1)*30; i=np.unravel_index(e.argmax(),e.shape); return e.max(),tuple(int(x) for x in i),v.max(),tuple(int(x) for x in np.unravel_index(v.argmax(),v.shape))
if __name__=='__main__':
    rows=[]
    for n,(a,y,p) in dances().items():
        P=world(sk,to16(a).astype(int),to16(y).astype(int),p)[1]; rows.append((n,P)); e=measure(a,y,p); f=measure(a,y,p,2)
        head=P[:,13]+[0,.09,0]; near_=min(np.linalg.norm(q-head,axis=-1).min() for b in (14,20) for q in (P[:,b+2],P[:,b+4],(P[:,b+2]+P[:,b+4])/2))
        print(f'{n:10s} {len(a)/30:.1f} s  between frames: 30/s {e[0]:.1f} cm at {e[1]}, 15/s {f[0]:.1f} cm; fastest {e[2]:.1f} m/s at {e[3]}; arm to head centre {near_:.2f} m')
    sheet(rows,WORK+'choreo.png',cols=14,size=112,view=.45)
