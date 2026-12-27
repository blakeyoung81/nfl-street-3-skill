"""The game's particle effects: dust, sparks, smoke, confetti. 78 descriptions in STATMOD.DAT (entries 24 to 100 and 110), their pictures in 101 to 109.

read(raw) -> list of [name, kind, value, offset] in file order. Order and sizes come from the game's own reader at 0x3d9ac8; names in capitals are our words for it.
python psf.py        prints every effect, one column per number that differs"""
import os, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../world/tools']
S = ('version s8,name s32,a4c f,a50 f,a54 f,a58 f,a5c f,a60 f,b3c b,v64 v,v70 v,q7c q,b3d b,t0 f,keys h').split(',')
E_ = ('f90 f,f94 f,f98 f,b3e b,f9c f,fa0 f,fa4 f,fa8 f,fac f,fb0 f,b3f b,fb4 f,fb8 f,fbc f,b40 b,fc0 f,h46 h,fc4 f,fc8 f,fcc f,fd0 f,fd4 f,fd8 f,fdc f,fe0 f,b41 b,fe4 f,b42 b,fe8 f,fec f,shape i,area x256,b43 b,v1f4 v,'
      'b44 b,f200 f,form i,body x128,texid i,texture s32,h48 h').split(',')
Z = dict(f=4, i=4, b=1, h=2, v=12, q=16)
def fields(d):
    o = 0; r = []
    def take(n, k):
        nonlocal o; z = Z.get(k) or int(k[1:]); b = d[o:o + z]
        v = b.split(b'\0')[0].decode('latin1') if k[0] == 's' else struct.unpack({'f': '<f', 'i': '<i', 'b': '<B', 'h': '<H', 'v': '<3f', 'q': '<4f'}[k], b) if k in Z else b
        r.append([n, k, v[0] if isinstance(v, tuple) and len(v) == 1 else v, o]); o += z; return r[-1][2]
    for x in S: v = take(*x.split())
    for i in range(v): take(f'key{i}_at', 'f'); take(f'key{i}', 'v')
    for x in E_: take(*x.split())
    return r, o
FIRST, LAST = 24, 100          # entries that are effects; 110 is the birds
WORDS = dict(color='q7c', size='fa8', vary='fac', speed='fb8', rate='fb0', most='fb4', own='b3f', life='fdc', life_to='fe0', fade_in='fe8', fade_out='fec', spread='v1f4', burst='a54')
# Life and burst are in 60ths of a second, size in yards, rate in bits a second.
# `most` is how many bits one burst may have alive. The game sets 88 bytes aside for each of them, for every burst it prepares, for the whole match;
# with own = 0 it ignores `most` and sets aside 70. Bursts it prepares (0x56b44c, seen in our saved states): 14 for steps on a field with one kind of ground
# (28 with only dust), 3 or 6 for hits, 8 fireworks, 14 breaths, 1 each of 84, 85 and 86. A foot starts no new puff while its last one is still there, and when
# all bursts are busy the next is skipped. So steps must not last longer than before: make them fuller, not longer.
# Which effect belongs to which ground (0x328af8 steps, 0x328b58 hits): grass 35/36, ground kinds 3 and 9 24/25, dirt 28/29, 6 31/32 (white: snow), 7 33/34 (water).
BETTER = {
    24: dict(size=.36, vary=.12, speed=1.3, most=3, life=40, life_to=72, color=(.466, .46, .404, .30)),       # PSF_DUST_FOOTSTEP: one flat puff became three uneven ones
    25: dict(size=.8, vary=.35, rate=96., most=14, life=30, life_to=130, color=(.466, .46, .404, .28)),       # dust of a fall or a hit: 2 puffs became 8
    28: dict(size=.12, vary=.05), 29: dict(rate=540., most=64, life=14, life_to=42),          # dirt: step, hit
    31: dict(size=.35, vary=.12, rate=30., most=8, life=8, life_to=12), 32: dict(rate=90., own=1, most=24, vary=.09, life=16, life_to=44, color=(1., 1., 1., .28)),          # snow
    33: dict(rate=60., vary=.03), 34: dict(life_to=60),          # water: drops, splash
    35: dict(most=14, size=.11, vary=.04, color=(1., 1., 1., .4)), 36: dict(most=28, life=14, life_to=42, color=(1., 1., 1., .4)),          # blades of grass were nearly invisible
    87: dict(own=1, most=150),          # PSF_FIREWORK4 wants to make about 130 sparks, but only 70 fitted
    84: dict(most=64), 85: dict(most=280),          # room for 400 and 1000 was set aside, though they never make more than about 50 and 270: this pays for the rest
}
def change(d, how):
    at = {x[0]: x for x in fields(d)[0]}; b = bytearray(d)
    for w, v in how.items():
        n, k, was, o = at[WORDS[w]]; v = v if isinstance(v, tuple) else (v,)
        struct.pack_into('<%d%s' % (len(v), 'i' if w in ('most', 'life', 'life_to') else 'B' if k == 'b' else 'f'), b, o, *v)
    return bytes(b)
def new(archive):
    """STATMOD.DAT as it is so far -> with better effects. Every entry keeps its size, so nothing else in the archive moves"""
    from terf import Terf
    t = Terf(archive); b = bytearray(archive)
    for i, how in BETTER.items():
        assert t.comp[i][0] == 0, i; o, z = t.ent[i]; d = t.raw(i); r, end = fields(d); assert end == z and d[:4] == b'1.0b', i; b[t.data + o:t.data + o + z] = change(d, how)
    return bytes(b)
if __name__ == '__main__':
    from iso import disc
    t = disc('STATMOD.DAT')
    for i in [*range(FIRST, LAST + 1), 110]:
        d = t.raw(i); at = {x[0]: x for x in fields(d)[0]}; I = lambda n: struct.unpack_from('<i', d, at[n][3])[0]
        print(i, at['texture'][2], *(f'{w} {I(n) if w in ("most", "life", "life_to") else [round(v, 2) for v in at[n][2]] if isinstance(at[n][2], tuple) else round(at[n][2], 3)}' for w, n in WORDS.items()))
