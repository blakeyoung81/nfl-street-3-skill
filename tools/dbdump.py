"""List every table in the game's EA databases, with sample values.
dbdump.py                 tables, row counts and columns of every database on the disc
dbdump.py TEMPLATE:2 PLAY  every row of one table as tab-separated text
Reads the original disc only. Its output is game data: keep it out of git."""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + '/../world/tools', H + '/../team']
from iso import original; from terf import Terf; from huff import unpack; from tdb import DB
def dbs():
    for f in ('TEMPLATE', 'DB_TEAMS', 'IGDATA'):   # IGDATA 8 defensive plays, 9 offensive plays, 12 the conversion or kick set
        t = Terf(original(f'DATA/{f}.DAT'))
        for i in range(t.n):
            if f == 'IGDATA' and i not in (8, 9, 12): continue
            r = t.raw(i)
            if t.comp[i][0] == 5: r = unpack(r, t.comp[i][1])[0]
            if r[:2] == b'DB': yield f'{f}:{i}', r
    yield 'STREAMED', original('DATA/STREAMED.DB')
def rows(d, t): return [{f: d.raw(d.t[t], r, f) for f in d.t[t].f} for r in range(d.t[t].cur)]
if __name__ == '__main__':
    a = sys.argv[1:]
    for n, r in dbs():
        if a and n != a[0]: continue
        d = DB(bytearray(r))
        if len(a) > 1:
            R = rows(d, a[1]); c = list(d.t[a[1]].f); print('\t'.join(c))
            for x in R: print('\t'.join(str(x[k]) for k in c))
            continue
        print(f'\n## {n}  ({len(r)} bytes, {len(d.t)} tables)')
        for k, t in d.t.items():
            print(f'{k}  rows {t.cur}/{t.cap}, {t.rlen} bytes: ' + ' '.join(f'{f}:{["str","bin","int","uint"][v[0]] if v[0]<4 else v[0]}{v[2]}' for f, v in t.f.items()))
