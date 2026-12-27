"""Upper arm against the chest: how far it is twisted about its own length and how far it is swung, new dances against the game's own moves"""
from choreo import *
def tw(W,sh,j):
    R=np.swapaxes(W[:,sh],-1,-2)@W[:,j]; y=R[...,:,1]                       # bone direction in the shoulder's space
    c=np.clip(y[:,1],-1,1); ax=np.stack([y[:,2],0*c,-y[:,0]],-1); s=np.linalg.norm(ax,axis=1); ax=ax/(s[:,None]+1e-9); a=np.arccos(c)
    K=np.zeros((len(R),3,3)); K[:,0,1]=-ax[:,2];K[:,0,2]=ax[:,1];K[:,1,0]=ax[:,2];K[:,1,2]=-ax[:,0];K[:,2,0]=-ax[:,1];K[:,2,1]=ax[:,0]
    S=np.eye(3)+np.sin(a)[:,None,None]*K+(1-np.cos(a))[:,None,None]*(K@K); T=np.swapaxes(S,-1,-2)@R; return np.degrees(np.arctan2(T[:,0,2],T[:,0,0])),np.degrees(a),y
from choreo import H as TOOLS      # choreo's build() uses H for something else
def game():
    """arm directions and twists in the game's own moves: {15 right, 21 left: [n,5] twist, swing, direction}"""
    f=TOOLS+'/../work/twist-game.npz'      # made from your own disc, not in git
    os.makedirs(os.path.dirname(f),exist_ok=True)
    if os.path.exists(f): z=np.load(f); m=np.array([-1,1,-1,1,1]); return {15:np.r_[z['r'],z['l']*m],21:np.r_[z['l'],z['r']*m]}      # the body is symmetrical: each arm may do what the other does
    A=[]
    for k in range(65,74):
        B=Bank(load(k))
        for fr,m in B.sets:
            T=B.table(m) if m else None
            for o in fr[::17]:
                x=B.frame(o,T)
                if x['ang'].shape==(26,3): A.append(x['ang'])
    A=np.array(A); W,_=world(sk,A,np.zeros(len(A),int),np.zeros((len(A),3))); G={}
    for j in (15,21): t,s,d=tw(W,j-1,j); G[j]=np.c_[t,s,d]
    np.savez(f,r=G[15],l=G[21]); return game()
def excess(G,t,d,k=40):
    """degrees of twist beyond the game's nearest `k` poses with the arm pointing the same way; bone direction further than about 25 degrees from any game pose counts too"""
    o=np.zeros(len(t))
    for a in range(0,len(t),2000):
        q=((d[a:a+2000,None]-G[None,:,2:5])**2).sum(-1); i=np.argpartition(q,k,1)[:,:k]; near_=G[i,0]; w=np.sort(np.abs((near_-t[a:a+2000,None]+180)%360-180),1)[:,2]      # third nearest: one odd pose does not count
        o[a:a+2000]=w+np.degrees(np.sqrt(np.take_along_axis(q,i,1).min(1)))*.5
    return o
def report(n,A,Y,P,G):
    W,_=world(sk,A,Y,P); o=[]
    for j,nm in ((15,'right'),(21,'left')): t,s,d=tw(W,j-1,j); x=excess(G[j],t,d); o.append(f'{nm} worst {x.max():3.0f} at {x.argmax():3d}, {(x>25).mean()*100:2.0f}% over 25')
    print(f'{n:11s}',' | '.join(o))
if __name__=='__main__':
    G=game(); print({j:len(g) for j,g in G.items()}); Z=np.load(TOOLS+'/../dances.npz')
    for n in Z['names']: n=str(n); report(n,Z[n+'_ang'].astype(int),Z[n+'_yaw'].astype(int),Z[n+'_pos'],G)
