"""Every menu, effect and prop picture (MMAP) outside the player archives, with its PCSX2 name.   python mmaps.py -> counts, and work/mm.pkl with every name and place
mmaps.py REPLACEMENTS_FOLDER [DUMPS_FOLDER]   also counts how many of them already have a replacement, and how many a dump has seen"""
import os, sys, struct, pickle, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
import names, texname, mmaptex; from iso import Iso, SRC; from nest import walk; from terf import Terf; from collections import Counter, defaultdict
W = H + '/../work/'; SKIP = ('PLATEX', 'CHATDATA', 'MUSIC', 'MOVIEDAT', 'AMB', 'ANIMDATA', 'FIELDSFX', 'UISOUND', 'PLAFACE', 'PLARHAIR', 'SON', 'ONLINE', 'LONLINE', 'DB_TEAMS', 'TEMPLATE')
def pictures(b):
    """(level, w, h, bpp, index picture, raw palette)"""
    if b[:4] != b'MMAP': return
    e, = struct.unpack_from('<I', b, 0x1c)
    for lv, (w, h, f, z, o) in enumerate(mmaptex.info(b)):
        raw = np.frombuffer(b, 'u1', z, o)
        if f == 6: ix = raw[mmaptex.swz(w, h)]; bpp = 8
        elif f == 1: ix = raw[:w * h].reshape(h, w); bpp = 8
        elif f in (0, 5):
            q = np.stack([raw & 15, raw >> 4], 1).reshape(-1); r = next((r for r in (w, (w + 1) // 2 * 2) if len(q) >= r * h), 0)      # odd widths: packed tight or a whole byte a row
            if not r: yield lv, w, h, f, None, None; continue
            ix = q[:r * h].reshape(h, r)[:, :w]; bpp = 4
        else: yield lv, w, h, f, None, None; continue
        yield lv, w, h, bpp, ix, b[e + 16:e + 16 + (64 if bpp == 4 else 1024)]
def nm(w, h, bpp, ix, p, rows=False):
    part = w & (w - 1) or h & (h - 1); t = texname.h(ix.tobytes()) if part and bpp == 8 else names.tex(ix, bpp)
    return f"{t:x}-{names.pal(p, bpp):x}-{f'r{w}x{h}-' if part else ''}{(0x13 if bpp == 8 else 0x14) | names.lg(w) << 6 | names.lg(h) << 10:08x}"
def rgba(ix, p, bpp):
    k = np.frombuffer(p, 'u1').reshape(-1, 4).astype(int); k = (k[mmaptex.SW] if bpp == 8 else k).copy(); k[:, 3] = np.minimum(255, k[:, 3] * 2); return k.astype('u1')[ix]
def main():
    I = Iso(SRC, ro=True); C = {}; odd = Counter()
    for f in sorted(I.files):
        k = f[5:-4]
        if not f.endswith('.DAT') or k.startswith(SKIP): continue
        for path, b in walk(I.read(f), (k,)):
            for lv, w, h, bpp, ix, p in pictures(b):
                if ix is None or len(p) < (64 if bpp == 4 else 1024): odd[k, w, h, bpp] += 1; continue
                n = nm(w, h, bpp, ix, p); C.setdefault(n, dict(w=w, h=h, bpp=bpp, lv=lv, where=[], im=rgba(ix, p, bpp)))['where'].append(path + (lv,))
    os.makedirs(W, exist_ok=True); pickle.dump(C, open(W + 'mm.pkl', 'wb')); print('unread', odd.most_common(12))
    have, D = ({x[:-4] for x in os.listdir(p)} if p else set() for p in (sys.argv[1:] + [None, None])[:2])
    T = defaultdict(lambda: [0, 0, 0])
    for n, e in C.items():
        for k in {w[0] for w in e['where']}: T[k][0] += 1; T[k][1] += n in have; T[k][2] += n in D
    print('archive: pictures, replaced, seen in dumps'); [print(f'  {k:10}', *v) for k, v in sorted(T.items())]
if __name__ == '__main__': main()
