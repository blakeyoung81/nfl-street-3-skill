"""Finger shapes for the dances: 17 joints a hand (wrist, little 4, ring 3, middle 3, index 3, thumb 3). Curl is angle 3: + right, - left."""
import os,sys,struct,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../../world/tools']
import anim
L=[(1,2,3,4),(5,6,7),(8,9,10),(11,12,13)]          # little, ring, middle, index
def base(e): b=anim.load(e); s=anim.Bank(b); return np.array(struct.unpack_from('<51h',b,s.sets[0][0][0]+2)).reshape(17,3)*360/65536
def shape(side,curls,thumb=(0,0)):
    """curls: total bend of (little, ring, middle, index) in degrees, spread over the knuckles; None keeps the game's own"""
    sg=1 if side=='r' else -1; a=base(79 if side=='r' else 80)
    for J,c in zip(L,curls):
        if c is None: continue
        J=J[-3:]
        for j,w in zip(J,(.36,.38,.26)): a[j,2]=sg*c*w
    a[15,2]+=sg*thumb[0]; a[16,2]+=sg*thumb[1]; return a
SHAPES=dict(rest=((None,)*4,(0,0)),fist=((235,)*4,(35,45)),open=((8,)*4,(0,0)),point=((235,235,235,5),(35,45)),pick=((150,150,150,120),(20,25)))
FIRST=12                    # clips the hand banks already have
USED=['fist','open','point','pick']; TICKS=4.; RENEW=1.; STAY=1.4      # each hand clip lasts STAY seconds and is renewed every RENEW, so a dance that is cut short lets go of the hands soon after
WEAR=dict(hiphop=('pick','pick'),runningman=('fist','fist'),robot=('open','open'),bodywave=('open','open'),highstep=('fist','fist'),hype=('fist','fist'),disco=('point','fist'),airguitar=('pick','pick'),flex=('fist','fist'),
     roof=('open','open'),dab=('open','open'),pound=('fist','fist'),sprinkler=('open','open'),cabbage=('fist','fist'),firstdown=('point','fist'),salute=('open','open'),brush=('open','open'))   # right, left
def bank(b,side):
    from animw import add_hand_clips
    r=base(79 if side=='r' else 80); out=[]; n=round(STAY*60/TICKS)
    for s in USED:
        c,t=SHAPES[s]; f=shape(side,c,t); F=[r+(f-r)*k for k in (0,.25,.6,.9,1)]
        out+=[(TICKS,0x8000,[0,1,2,3]+[4]*(n-4),F),(TICKS,0x8000,[4]*n,F),(TICKS,0x8000,[4,3,2,1,0],F)]      # close, hold, let go
    return add_hand_clips(b,out)
def events(name,frames,ticks):
    """script words that set both hands during a dance: {frame index: words}"""
    if name not in WEAR: return {}
    cmd=lambda part:[w for hand,s in zip((1,0),WEAR[name]) for w in (0xC013,0xA000|hand,0xA000|FIRST+3*USED.index(s)+part)]
    per=round(RENEW*60/ticks); last=frames-round(5*TICKS/ticks)-1; e={t:cmd(1) for t in range(0,last-per//3,per)}; e[0]=cmd(0); e[last]=cmd(2); return e
