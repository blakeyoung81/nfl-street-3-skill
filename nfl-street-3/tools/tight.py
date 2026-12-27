"""Pack a field's shapes tighter without changing them: the same triangles, corners, colours and picture places, in longer strips and fuller batches. Fewer points to store and to draw.

The disc keeps about 1.85 points for every triangle; better strips need fewer. Nothing is rounded: every corner keeps its own bytes, and check() proves that the set of triangles is the same.
See-through pieces are only repacked inside their own batch, so what lies over what stays the same.
new(raw) -> {entry in ENVRNMT.DAT: new bytes} for the ten original fields. raw(i) gives an entry as it is so far. ondisc.new() already does it for them; call new(raw, fields=[117, ...]) for our own fields and objects(archive) for OBJMODEL.DAT. NFLS3_TIGHT=0 leaves it out of ondisc.new().

python tight.py [FIRST ...]     sizes before and after"""
import collections, os, random, struct, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../fields/tools', H + '/../world/tools']
from smf import Smf
from smfw import mesh_bytes, smf_bytes
CAP = 48
def strips(F, tries, seed=1):
    """triangles (corner numbers) -> strips. The console draws both sides, so which way a strip turns does not matter"""
    E = collections.defaultdict(list)
    for i, f in enumerate(F):
        for a in range(3): E[frozenset((f[a], f[a - 1]))].append(i)
    best = None; R = random.Random(seed)
    for t in range(tries):
        left = set(range(len(F))); deg = lambda i: sum(j != i and j in left for a in range(3) for j in E[frozenset((F[i][a], F[i][a - 1]))]); out = []; heap = {i: deg(i) for i in left}
        def run(s, seen):          # lengthen s at its end
            s = list(s); got = []
            while len(s) < CAP:
                c = [j for j in E[frozenset(s[-2:])] if j in left and j not in seen]
                if not c: break
                j = c[0] if len(c) == 1 else min(c, key=lambda j: (heap[j], R.random())); x = [v for v in F[j] if v not in s[-2:]]
                if len(x) != 1: break
                s.append(x[0]); seen.add(j); got.append(j)
            return s, got
        while left:
            low = min(heap[i] for i in left); c = [i for i in left if heap[i] == low]; pick = [c[0]] if t == 0 else R.sample(c, min(3, len(c))); top = None
            for i in pick:
                a, b, d = F[i]
                for o in ((a, b, d), (b, d, a), (d, a, b), (b, a, d), (d, b, a), (a, d, b)):
                    seen = {i}; s, g = run(o, seen); s2, g2 = run(s[::-1], seen) if len(s) < CAP else (s, [])
                    k = (len(s2), R.random())
                    if top is None or k > top[0]: top = (k, s2, [i] + g + g2)
            _, s, used = top; out.append(s); left.difference_update(used); touched = {j for i in used for a in range(3) for j in E[frozenset((F[i][a], F[i][a - 1]))] if j in left}
            for j in touched: heap[j] = deg(j)
        n = sum(map(len, out))
        if best is None or n < best[0]: best = (n, out)
    return best[1]
def batches(S, mid):
    """strips -> groups of at most 48 points, near each other where there is a choice"""
    S = sorted(S, key=len, reverse=True); out = []
    while S:
        run = [S.pop(0)]; n = len(run[0]); c = mid(run[0])
        while n < CAP:
            fit = [i for i, s in enumerate(S) if len(s) <= CAP - n]
            if not fit: break
            big = len(S[fit[0]]); near = min((i for i in fit if len(S[i]) >= big - 2), key=lambda i: np.abs(mid(S[i]) - c).sum()); run.append(S.pop(near)); n += len(run[-1])
        out.append(run)
    return out
class Pack:
    def __init__(s, raw):
        s.m = m = Smf(raw); s.raw = raw; s.b = [raw[o:o + 16 + m.mesh[i][0][2] * 16] for i, o in enumerate(m.off)]; s.ok = s.file(s.b) == raw; s.soft = {}
    def file(s, M): m = s.m; return smf_bytes(m.name, M, m.mats, [struct.pack('<4I', *t[:4]) + t[4] for t in m.tex], [struct.pack('<4I', *c[:4]) + c[4] for c in m.clut], None if m.floatpos else np.array(m.scale))
    def corners(s, i):
        """each corner of batch i as its own bytes: place, picture place, colour"""
        h, uv, c, p = s.m.mesh[i]; q = p.copy() if s.m.floatpos else p.astype('<i2').copy()
        if s.m.floatpos: q = q.astype('<f4'); skip = (q[:, 3].copy().view('<u4') & 0x8000) != 0; q[:, 3] = 0
        else: skip = (q[:, 3].view('<u2') & 0x8000) != 0; q[:, 3] = 0
        return [a.tobytes() + b.tobytes() + d.tobytes() for a, b, d in zip(q, uv.astype('<f4'), c)], skip
    def tris(s, i): k, skip = s.corners(i); return [(k[j - 2], k[j - 1], k[j]) for j in range(2, len(k)) if not skip[j]]
    def write(s, mat, K, adc):
        z = 16 if s.m.floatpos else 8; P = np.frombuffer(b''.join(k[:z] for k in K), '<f4' if s.m.floatpos else '<i2').reshape(-1, 4)[:, :3]; u = np.frombuffer(b''.join(k[z:z + 8] for k in K), '<f4').reshape(-1, 2); c = np.frombuffer(b''.join(k[z + 8:] for k in K), 'u1').reshape(-1, 4)
        return mesh_bytes(mat, P, u, c, np.array(adc), None if s.m.floatpos else np.ones(3))
    def thru(s, i):
        """see-through: a blended material, faint corners, or a picture with holes or soft edges (fences, leaves)"""
        m = s.m; h, _, c, _ = m.mesh[i]; f, t, k = struct.unpack_from('<IHH', m.mats[h[1]])
        if h[1] not in s.soft: s.soft[h[1]] = bool(f >> 29 & 1) or t < len(m.tex) and np.asarray(m.image(t, k if k < len(m.clut) else 0).convert('RGBA'))[..., 3].min() < 250
        return s.soft[h[1]] or c[:, 3].max() < 120
    def groups(s):
        """neighbouring batches with the same material go together, see-through ones stay alone"""
        g = []
        for i in range(s.m.nm):
            t = s.thru(i); mat = s.m.mesh[i][0][1]
            if g and not t and g[-1][0] == mat and not g[-1][2]: g[-1][1].append(i)
            else: g.append((mat, [i], t))
        return g
    def tight(s, tries=24):
        if not s.ok: return s.raw
        M = []
        for mat, I, t in s.groups():
            old = [s.b[i] for i in I]; T = [x for i in I for x in s.tris(i)]
            if any(s.write(mat, *s.corners(i)) != s.b[i] for i in I) or not T: M += old; continue          # a batch with something unusual in it stays as it is
            seen = set(); F = []
            for x in T:
                k = frozenset(x)
                if len(k) == 3 and (t or k not in seen): seen.add(k); F.append(x)          # flat triangles and exact doubles draw nothing new
            names = {k: n for n, k in enumerate(dict.fromkeys(v for x in F for v in x))}; K = list(names); z = 16 if s.m.floatpos else 8; P = np.array([np.frombuffer(k[:z], '<f4' if s.m.floatpos else '<i2')[:3] for k in K], float).reshape(-1, 3); new = []
            if F:
                S = strips([tuple(names[v] for v in x) for x in F], tries)
                for r in batches(S, lambda q: P[q].mean(0)): new.append(s.write(mat, [K[v] for q in r for v in q], [f for q in r for f in [True, True] + [False] * (len(q) - 2)]))
            M += new if new and sum(map(len, new)) < sum(map(len, old)) else old
        r = s.file(M); check(s.raw, r); return r
def check(a, b):
    """the same triangles in every material, in the same order of materials, and the same pictures"""
    A, B = Pack(a), Pack(b)
    def all_(p):
        d = collections.OrderedDict()
        for i in range(p.m.nm): d.setdefault(p.m.mesh[i][0][1], set()).update(frozenset(x) for x in p.tris(i) if len(set(x)) == 3)
        return d
    x, y = all_(A), all_(B); assert list(x) == list(y) and x == y, 'triangles changed'; assert A.m.mats == B.m.mats and A.m.tex == B.m.tex and A.m.clut == B.m.clut and A.m.scale == B.m.scale; assert max(len(q[3]) for q in B.m.mesh) <= max(CAP, max(len(q[3]) for q in A.m.mesh))
def _one(a): i, r = a; return i, Pack(r).tight()
def new(raw, say=print, fields=range(0, 90, 9)):
    from multiprocessing import get_context
    J = [(b + k, raw(b + k)) for b in fields for k in (0, 2, 3, 4, 5, 6, 7)]; old = dict(J)
    with get_context('fork').Pool(4) as p: X = dict(p.imap_unordered(_one, J))
    for b in fields: say('field', b, 'shapes', *(f'{sum(shapes(q[b + k]) for k in (0, 2, 3, 4, 5, 6, 7))}' for q in (old, X)), 'points', *(sum(points(q[b + k]) for k in (0, 2, 3, 4, 5, 6, 7)) for q in (old, X)))
    return {i: x for i, x in X.items() if x != old[i]}
def objects(b, say=print):
    """OBJMODEL.DAT as it is so far -> the same props (parked cars, trains, boat) with tighter shapes"""
    from terf import Terf; from huff import pack, unpack
    t = Terf(b); out = []; was = now = 0
    for i in range(t.n):
        r, c = t.raw(i), t.comp[i]; f = unpack(r, c[1])[0] if c[0] == 5 else r
        if f[:3] == b'SMF':
            x = Pack(f).tight()
            if x != f: was += len(f); now += len(x); r, c = (pack(x), (5, len(x))) if c[0] == 5 else (x, c)
        out.append((c, r))
    say('props', was, '->', now, 'bytes'); r = t.rebuild(out); q = Terf(r); assert q.n == t.n; return r
def shapes(b): return len(b) - sum(t[3] for t in Smf(b).tex)          # what stays in match memory: all but the pictures
def points(b): return sum(len(x[3]) for x in Smf(b).mesh)
if __name__ == '__main__':
    from iso import disc; from huff import unpack
    t = disc('ENVRNMT.DAT'); new(lambda i: unpack(t.raw(i), t.comp[i][1])[0] if t.comp[i][0] == 5 else t.raw(i), fields=[int(x) for x in sys.argv[1:]] or range(0, 90, 9))
