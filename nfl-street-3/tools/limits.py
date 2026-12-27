"""Refuses a disc whose player files are bigger than the room the game has for them. A bigger file writes over match memory, and the match crashes while loading or later.
    limits.check(read)      read('DATA/PLATEX.DAT') gives that file as it will be on the disc. Raises with a list of what is too big.
    limits.py DISC.iso      looks at a finished disc
Room for pictures: the sizes the game itself reserves per body part (0x34e220). Room for heads and hair: the largest original of that kind that a player can wear, near and far apart. Hats: the two numbers in the program (0x5503A0).
A name without a file is printed, not refused.
Every player and every thing to wear in the database is looked at, not only those of a new team. Names come from the database as in named.py."""
import os, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); sys.path[:0] = [R + '/world/tools', R + '/tools', R + '/team']
from iso import Iso, SRC as ORIGINAL; from terf import Terf; from tdb import DB
from named import key, table, player_name
ELF, OFF, HATS = 'SLUS_214.82', 0xFF000, 0x5503A0
ROOM = dict(TORSO=83068, BICEP=11388, ELBOW=6268, FOREARM=21628, THIGH=21628, KNEE=6268, UPPERSHIN=6268, LOWERSHIN=6268, SHOE=3708, HAT=6268, FACE=42108)
WEAR = {0: ('HAT',), 8: ('SHOE',), 9: ('TORSO', 'BICEP', 'ELBOW', 'FOREARM'), 10: ('THIGH', 'KNEE', 'UPPERSHIN', 'LOWERSHIN')}
HAIR = ('_2700', '_1500', 'HAT_2700', 'HAT_1500')
class Files:
    """An archive looked up by name; sizes as they are in memory."""
    def __init__(s, b): s.t = t = Terf(b); s.m, L = table(t); s.at = {v: i for i, v in enumerate(L)}
    def find(s, name): return s.at.get(key(name, s.m))
    def size(s, i): return s.t.comp[i][1] if s.t.comp and s.t.comp[i][0] == 5 else s.t.ent[i][1]
def rows(d, t): return [d.row(t, r) for r in range(d.t[t].cur)]
def wanted(db):
    """(archive, kind, file name, how many entries further) for everything the database can put on a player"""
    for r in rows(db, 'PLAY'):
        if r['PRTY'] not in (0, 2): continue
        n = player_name(r['PFNA'], r['PLNA']); yield 'PLATEX', 'FACE', 'PLATEX_FACE_' + n, 0
        yield 'PLAFACE', 'near head', f'HEAD_MODEL_{n}_2700', 0; yield 'PLAFACE', 'far head', f'HEAD_MODEL_{n}_2700', 1
        for h in HAIR: yield 'PLARHAIR', 'hair ' + h, f'HAIR_MODEL_{n}{h}', 0
    for r in rows(db, 'GEAR'):
        for q in WEAR.get(r['GRTI'], ()): yield 'PLATEX', q, f"PLATEX_{r['GBST']}_{q}", 0
def sizes(read):
    F = {k: Files(read(f'DATA/{k}.DAT')) for k in ('PLATEX', 'PLAFACE', 'PLARHAIR')}; out = {}
    for k, kind, name, more in wanted(DB(bytearray(Terf(read('DATA/TEMPLATE.DAT')).raw(2)))):
        i = F[k].find(name)
        if i is not None and i + more < F[k].t.n: out[kind, name] = F[k].size(i + more)
        else: out.setdefault('missing', set()).add((kind, name))
    return out
def check(read, original=None):
    first = original or Iso(ORIGINAL, ro=True).read; old = sizes(first); room = dict(ROOM); new = sizes(read); most = {}; gone = sorted(new.pop('missing', set()) - old.pop('missing', set()))
    for (kind, _), z in old.items():
        if kind not in ROOM: room[kind] = max(room.get(kind, 0), z)
        else: assert z <= room[kind], f'the original {kind} has {z} bytes: the room written here is wrong'
    for (kind, _), z in new.items(): most[kind] = max(most.get(kind, 0), z)
    bad = [f'{name} ({kind}): {z:,} bytes, room for {room[kind]:,}' for (kind, name), z in sorted(new.items()) if z > room[kind]]
    print(len(new), 'player files looked at; largest / room:', ', '.join(f'{k} {most[k]:,}/{room[k]:,}' for k in most))
    if gone: print(len(gone), 'names in the database without a file, which the original does not lack:', ', '.join(f'{n} ({k})' for k, n in gone[:12]))
    if bad: raise ValueError(f'{len(bad)} files are too big for the game and would crash a match:\n  ' + '\n  '.join(bad[:30]))
def hats(read, elf):
    """near and far hat shapes against the numbers in the program"""
    t = Terf(read('DATA/PLAHAT.DAT')); near, far = struct.unpack_from('<2I', elf, HATS - OFF); z = [t.comp[i][1] if t.comp and t.comp[i][0] == 5 else t.ent[i][1] for i in range(t.n)]
    a, b = max(z[1::2]), max(z[2::2]); print(f'hat shapes, largest / room: near {a:,}/{near:,}, far {b:,}/{far:,}')
    if a > near or b > far: raise ValueError('a hat shape is too big for the game')
if __name__ == '__main__':
    I = Iso(sys.argv[1], ro=True); check(I.read); hats(I.read, I.read(ELF))
