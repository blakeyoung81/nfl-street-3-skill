"""where.py STATE...  where the processor was when a moment was saved: program place, then likely callers found on the stack"""
import sys,os,struct,zipfile,bisect; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,H+'/speed'); import frame
F=[]
for l in open(os.path.expanduser('~/ps2-tools/work/slugfest/functions.tsv')):
    q=l.split('\t')
    try: F.append((int(q[0],16),int(q[2])))
    except: pass
def regs(s):
    q=zipfile.ZipFile(s).read('PCSX2 Internal Structures.dat')[:200000]; o=q.find(struct.pack('<I',frame.GP))-28*16; g=struct.unpack_from('<136I',q,o); return dict(sp=g[29*4],ra=g[31*4],pc=struct.unpack_from('<I',q,o+34*16+32*4+8)[0])
F.sort(); K=[a for a,_ in F]
def fn(a):
    i=bisect.bisect_right(K,a)-1
    return '%x+%x'%(F[i][0],a-F[i][0]) if i>=0 and a<F[i][0]+F[i][1]+16 else ('mod %x'%a if 0xa0000<=a<0xfd000 else '? %x'%a)
if __name__=='__main__':
    for s in sys.argv[1:]:
        z=zipfile.ZipFile(s); ee=z.read('eeMemory.bin'); r=regs(s); W=lambda a: struct.unpack_from('<I',ee,a&0x1ffffff)[0]
        sp=r['sp']; out=[]
        for a in range(sp,sp+0x700,4):
            w=W(a)
            if (0xa0000<=w<0xfd000 or 0x100000<=w<0x3c0000) and w%4==0 and W(w-8)>>26 in(3,) or ((0x100000<=w<0x3c0000) and w%4==0 and W(w-8)&0xfc00003f==9 and W(w-8)>>26==0): out.append(fn(w))
        print(os.path.basename(s),'pc',fn(r['pc']),'ra',fn(r['ra']),'stack',' < '.join(out[:16]))
