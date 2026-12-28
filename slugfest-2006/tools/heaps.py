"""heaps.py [ee.bin]  heap table: name, start, size, used now, peak. Without a file it reads the running test game."""
import sys,struct,os
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load():
    if len(sys.argv)>1: return open(sys.argv[1],'rb').read()
    sys.path.insert(0,os.path.expanduser('~/Desktop/Coding/nfl-street-3-skill/ps2-games/scripts')); from pine import Pine
    return Pine(H+'/work/emu/tmp/pcsx2.sock.28063').read(0,0x2000000)
m=load(); w=lambda a:struct.unpack_from('<I',m,a)[0]
def s(a): return m[a:m.find(b'\0',a)].decode('latin1') if 0x100000<a<0x2000000 else '?'
seen=set()
for a in range(0x518cf8,0x518d50,4):
    h=w(a)
    if h in seen or not 0x100000<h<0x2000000: continue
    seen.add(h); print('%x -> %07x %-24s size %8d used %8d peak %8d free-at-peak %8d'%(a,h,s(w(h+0x30))[:24],w(h+0x34),w(h+0x48),w(h+0x4c),w(h+0x34)-w(h+0x4c)))
