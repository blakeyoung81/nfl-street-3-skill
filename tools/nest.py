"""Walk nested archives. walk(bytes) yields (path tuple, bytes) of every leaf."""
from terf import Terf; from huff import unpack
def walk(b,path=()):
    if b[:4]==b'TERF':
        t=Terf(b)
        for i in range(t.n):
            r=t.raw(i)
            if t.comp[i][0]==5: r=unpack(r,t.comp[i][1])[0]
            yield from walk(r,path+(i,))
    else: yield path,b
