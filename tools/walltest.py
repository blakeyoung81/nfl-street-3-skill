"""Run a ball carrier at each wall in a test match and report what he does (move c8 = off the wall). Start it at the line, before the snap of a running play.
usage: walltest.py out.png name:x,y,dx,dy ...   start place and direction, for example left:-12,0,-1,0. A fifth number: press jump only this far out from the middle, for example ownend:3,-41,0,-1,49"""
import sys,struct,time; import emu
from PIL import Image, ImageDraw
B=0x6414b0; ST=0x1520; ACT=0x34c                                    # player records: place at +0x198, current action at +0x34c
UP,DN,LF,RT=0x00808080,0xff808080,0x80008080,0x80ff8080
fl=lambda x:struct.unpack('<I',struct.pack('<f',x))[0]
class Test:
    def __init__(s): s.e=emu.Emu().conn(); s.e.hook()
    def tick(s): return s.e.r32(0x54e2bc)                           # frames, so a busy Mac that runs the game slowly does not matter
    def wait(s,n):
        a=s.tick()
        while s.tick()-a<n: time.sleep(.005)
    def tap(s,b,n=8,stick=0): s.e.w32(emu.MB,0xffff&~(1<<emu.BT[b]),stick); s.wait(n); s.e.w32(emu.MB,0xffff,stick)
    def pos(s,k): return struct.unpack('<3f',s.e.read(B+k*ST+0x198,12))
    def act(s,k): q=s.e.read(s.e.r32(B+k*ST+ACT),12); return q[4],q[2]
    def put(s,k,x,y):
        for o in(0x198,0x1a4): s.e.w32(B+k*ST+o,fl(x),fl(y))
    def park(s,keep):
        for k in range(14):
            if k!=keep: s.put(k,(k-7)*1.5,s.far)
    def carrier(s,wait=400):
        """hand the ball off after the snap: the player whose action is 07 (running with the ball)"""
        t=s.tick(); n=dict.fromkeys(range(7),0)
        while s.tick()-t<wait:
            for k in (1,):      # the halfback
                n[k]=n.get(k,0)+1 if s.act(k)[0]==7 else 0
                if n[k]>4: return k
            s.wait(1)
        raise SystemExit('nobody is running with the ball: '+str([('%02x/%02x'%s.act(k)) for k in range(7)]))
if __name__=='__main__':
    t=Test(); t.far=-44; t.tap('x'); c=t.carrier(); t.e.w32(emu.MB,0xffff,UP); t.wait(45)          # let the hand-off finish
    print('runner',c,[round(x,1) for x in t.pos(c)]); fs=[]
    for a in sys.argv[2:]:
        n,_,v=a.partition(':'); x,y,dx,dy,*near=map(float,v.split(',')); t.far=-44 if y>-30 else 30
        goal=RT if dx>0 else LF if dx<0 else UP if dy>0 else DN      # places are measured from the offence: +y is downfield, +x its right
        t.put(c,x,y); t.park(c); log=[]; tr=[]; old=None; t0=t.tick(); shots=0
        while t.tick()-t0<200:
            t.park(c); p=t.pos(c); q=t.act(c); T=t.tick()-t0
            if T//20>=len(tr): tr.append((round(p[0],1),round(p[1],1)))
            if q!=old: log.append(('%02x/%02x'%q,round(p[0],1),round(p[1],1))); old=q
            t.e.w32(emu.MB,0xffff&~(1<<emu.BT['x']) if ((t.tick()-t0)%16<8 if not near else (p[0]*dx+p[1]*dy>near[0] and (t.tick()-t0)%16<8)) else 0xffff,goal)
            if q[1]==0xc8 and shots<2: f=f'{sys.argv[1]}.{len(fs)}.png'; t.e.shot(f); fs.append((n,f)); shots+=1
        p=t.pos(c); print(n,'WALL MOVE' if any(l[0].endswith('c8') for l in log) else 'no wall move','end',round(p[0],1),round(p[1],1),log[:9],tr,flush=True)
    t.e.w32(emu.MB,0xffff,0)
    if fs:
        W=Image.new('RGB',(3*640,(len(fs)+2)//3*480))
        for i,(l,f) in enumerate(fs): im=Image.open(f).convert('RGB').resize((640,480)); ImageDraw.Draw(im).text((8,60),l,fill=(255,255,0)); W.paste(im,(i%3*640,i//3*480))
        W.save(sys.argv[1])
