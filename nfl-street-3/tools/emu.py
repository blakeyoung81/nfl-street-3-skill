"""Drive the private WorldTest copy of PCSX2 over its PINE socket: launch, press buttons, screenshots."""
import fcntl, socket, struct, glob, os, sys, subprocess, time, zipfile, io, tempfile
WK=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','work')); HOME=WK+'/home'; SS=HOME+'/Library/Application Support/PCSX2/sstates'
EXE=WK+'/emu/WorldTest.app/Contents/MacOS/PCSX2'; PORT='28066'
MB=0xF8010
BT=dict(select=0,l3=1,r3=2,start=3,up=4,right=5,down=6,left=7,l2=8,r2=9,l1=10,r1=11,tri=12,cir=13,x=14,sq=15)
class Emu:
    def start(s, iso=WK+'/iso/s3w.iso', state=None):
        s.stop(); [os.remove(x) for x in s.socks()]
        a=[EXE,'-batch','-fastboot']+(['-statefile',state] if state else [])+['--',iso]
        s.p=subprocess.Popen(a,env=dict(os.environ,HOME=HOME,CFFIXED_USER_HOME=HOME),stdout=open(WK+'/emu/log.txt','w'),stderr=subprocess.STDOUT,start_new_session=True); open(WK+'/emu/pid','w').write(str(s.p.pid))
        for _ in range(360):
            time.sleep(.5)
            try:
                s.conn(); s.status() == 0 and s.r32(0x100000)
                if s.status() == 0: return s
            except Exception: pass
        raise SystemExit('no emulator socket')
    def stop(s):
        r=subprocess.run(['pgrep','-f',EXE],capture_output=True,text=True).stdout.split()
        for p in r: os.kill(int(p),15)
        for _ in range(20):
            if not subprocess.run(['pgrep','-f',EXE],capture_output=True).stdout: return
            time.sleep(.3)
        for p in r: os.kill(int(p),9)
    def socks(s): return [x for d in {'/tmp',os.environ.get('TMPDIR','/tmp').rstrip('/')} for x in glob.glob(d+'/pcsx2.sock.'+PORT)]
    lock=None
    def conn(s):
        """PCSX2 on a Mac dies if a client asks something while another is connected, then gives up. So one script at a time (the
        next waits up to 20 seconds for its turn), and no time limit until the first answer. After that, hanging up is safe."""
        path=s.socks()[0]
        if s.lock: s.s.close(); s.lock.close(); s.lock=None      # connecting again
        f=open(path+'.lock','w'); end=time.time()+20
        while True:
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); break
            except BlockingIOError:
                if time.time()>end: f.close(); raise ConnectionError('another script is using '+path) from None
                time.sleep(.2)
        s.lock=f; s.s=socket.socket(socket.AF_UNIX); s.s.connect(path); return s
    def tx(s,m):
        s.s.sendall(struct.pack('<I',len(m)+4)+m); n,=struct.unpack('<I',s.rx(4)); r=s.rx(n-4); s.s.settimeout(20); assert r[0]==0,'PINE fail'; return r[1:]
    def rx(s,n):
        b=b''
        while len(b)<n: c=s.s.recv(n-len(b)); assert c; b+=c
        return b
    def status(s): return struct.unpack('<I',s.tx(b'\x0f'))[0]
    def read(s,a,n):
        out=b''
        for o in range(0,n,8*4000): k=min(4000,(n-o+7)//8); out+=s.tx(b''.join(struct.pack('<BI',3,a+o+8*i) for i in range(k)))
        return out[:n]
    def r32(s,a): return struct.unpack('<I',s.tx(struct.pack('<BI',2,a)))[0]
    def w32(s,a,*v): s.tx(b''.join(struct.pack('<BII',6,a+4*i,x&0xffffffff) for i,x in enumerate(v)))
    def hook(s):
        s.w32(MB,0,0); assert s.r32(0x3dc14c)>>26==3
    def press(s,b='',t=.045,after=.5,stick=None):
        m=0xffff
        for k in b.split(): m&=~(1<<BT[k])
        s.w32(MB,m,stick or 0); time.sleep(t); s.w32(MB,0xffff,0); time.sleep(after)
    def quickgame(s):
        """From boot to the Quick Game Settings page, watching memory instead of the clock."""
        t=time.time()
        while time.time()-t<70:
            for b in ('start','x'):
                if b'MsgQuickGameGetFieldName' in s.read(0x1080000,0x1c0000): time.sleep(1.5); return
                try: s.press(b,after=1.2)
                except Exception: time.sleep(1)
        raise SystemExit('Quick Game page not reached')
    def save(s,slot=9): 
        for f in glob.glob(SS+f'/*.0{slot}.p2s*'): os.remove(f)
        s.tx(struct.pack('<BB',9,slot))
        for _ in range(360):
            f=glob.glob(SS+f'/*.0{slot}.p2s')
            if f and not glob.glob(SS+'/*.tmp'):
                try: zipfile.ZipFile(f[0]).namelist(); return f[0]
                except Exception: pass
            time.sleep(.1)
        raise RuntimeError('state not saved')
    def load(s,slot): s.tx(struct.pack('<BB',10,slot)); time.sleep(1)
    def shot(s,out):
        if s.status()!=0: raise SystemExit("emulator is paused or stopped")
        for _ in range(8):
            z=zipfile.ZipFile(s.save(9))
            if 'Screenshot.png' in z.namelist(): open(out,'wb').write(z.read('Screenshot.png')); return out
            time.sleep(1)
def sheet(files,out,cols=3,w=480):
    from PIL import Image
    n=len(files); h=w*3//4; W=Image.new('RGB',(cols*w,(n+cols-1)//cols*h))
    for i,f in enumerate(files): W.paste(Image.open(f).convert('RGB').resize((w,h)),(i%cols*w,i//cols*h))
    W.save(out)
def run(seq,out,cols=3,w=480):
    if os.path.exists(out): os.remove(out)
    """seq: 'x:2 down:.5 shot start:3' = button:wait-after; 'shot' takes a picture, 'w:3' waits. Works on the running emulator."""
    import tempfile
    e=Emu(); e.start() if seq.startswith('boot') else e.conn(); fs=[]; seq=seq.replace('boot','')
    if e.r32(0x3dc14c)>>26==3: e.hook()
    for t in seq.split():
        b,_,d=t.partition(':'); d=float(d or .5)
        if b=='shot': f=tempfile.mktemp(suffix='.png'); e.shot(f); fs.append(f)
        elif b=='w': time.sleep(d)
        elif b=='quick': e.quickgame()
        elif b.startswith('save'): p=e.save(int(b[4:]))
        elif b.startswith('load'): e.load(int(b[4:])); e.hook()
        else: e.press(b.replace('+',' '),after=d)
    if fs: sheet(fs,out,cols,w)
if __name__=='__main__': run(sys.argv[1],sys.argv[2],*(int(x) for x in sys.argv[3:]))
