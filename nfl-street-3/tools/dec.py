"""Decompress every type-5 entry of the archives into work/dec/<ARCHIVE>/<index>.bin (parallel)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from terf import *; from huff import unpack; from multiprocessing import Pool
from iso import disc; O=os.path.dirname(os.path.abspath(__file__))+'/../work/dec/'
def one(a):
    f,i=a; t=T[f]; r=t.raw(i)
    try: b=unpack(r,t.comp[i][1])[0] if t.comp[i][0]==5 else r
    except Exception as e: return (f,i,repr(e)[:60])
    open(f'{O}{f}/{i:04d}.bin','wb').write(b)
names=sys.argv[1:]; T={f:disc(f+'.DAT') for f in names}
if __name__=='__main__':
    import multiprocessing; multiprocessing.set_start_method('fork',True)
    for f in names: os.makedirs(O+f,exist_ok=True)
    with Pool(6) as p: bad=[x for x in p.map(one,[(f,i) for f in names for i in range(T[f].n)],chunksize=4) if x]
    print('done',{f:T[f].n for f in names},'bad',bad[:5])
