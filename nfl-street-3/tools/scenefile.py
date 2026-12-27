"""Read and write the scene files of NFL Street 3 (ANIMDATA entries 135-252): camera path, and one animation bank per cast member.
  s = Scene(bytes)   s.cam (list of 9 tracks), s.body (bank bytes per cast member), s.face      s.build() -> bytes
  bank(old, A, yaw, pos, script, rate) -> a scene bank with new motion       camera(old, shots) -> the 9 tracks"""
import os, sys, struct, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (H + '/../moves/tools', H + '/../world/tools') if p not in sys.path]
from anim import Bank
from animw import pack_angles, wrap, SW
U = lambda f, b, o: struct.unpack_from('<' + f, b, o)
FPS = 30; SAY = 0xC020       # script word: the game's cue for a scene's speech; followed by 0xA000 + n it is our line n (see linehook.py)
class Scene:
    def __init__(s, b):
        s.b = b; s.end, = U('I', b, 0); s.head = b[:16]; s.tail = []; s.cam = []
        for i in range(15):
            a, n, z, dur, off = U('HHIfI', b, 16 + 16 * i); s.cam.append((a, z, dur, off, np.array([U('7f', b, off + 28 * j) for j in range(n)], np.float32)))
        c = s.end + 4; assert b[c:c + 4] == b'BFME'; s.word = U('2I', b, c + 4); n, = U('I', b, c + 12); s.body = []; s.face = []; s.kinds = [U('I', b, c + 16 + 32 * i)[0] for i in range(n)]
        for i in range(n):
            for k, tag, to in ((1, b'MCFB', s.body), (3, b'MFFB', s.face)):
                kind, t, size, off = U('I4sII', b, c + 16 + 32 * i + (16 if k == 3 else 0)); assert t == tag and kind in (0, k); to.append(b[off:off + size])
        s.first = min(t[3] for t in s.cam if len(t[4])); s.pre = b[:s.first]
    def build(s):
        out = bytearray(s.pre); 
        for i, (a, z, dur, off, K) in enumerate(s.cam):
            if not len(K): continue
            o = len(out); out += b''.join(struct.pack('<7f', *k) for k in K); struct.pack_into('<HHIfI', out, 16 + 16 * i, a, len(K), z, dur, o)
        gap = s.gap(); out += gap; struct.pack_into('<I', out, 0, len(out) - 4); c = len(out); n = len(s.body)
        out += b'BFME' + struct.pack('<3I', *s.word, n) + bytes(32 * n)
        for i in range(n):
            for k, tag, x in ((0, b'MCFB', s.body[i]), (1, b'MFFB', s.face[i])):
                at = 0
                if x: out += bytes(-len(out) % 4); at = len(out); out += x
                struct.pack_into('<I4sII', out, c + 16 + 32 * i + 16 * k, (3 if k else 1) if s.kinds[i] else 0, tag, len(x), at)
        return bytes(out)
    def gap(s):
        a = max(t[3] + 28 * len(t[4]) for t in s.cam if len(t[4])); return s.b[a:s.end + 4]
def table(A, step=48, most=11):
    """as animw.table, for any number of joints"""
    A = A.reshape(len(A), -1); n = A.shape[1]; base, scale, bits = (np.zeros(n, int) for _ in range(3))
    for i in range(n):
        v = A[:, i]; c = wrap(np.angle(np.exp(1j * v * np.pi / 32768).mean()) * 32768 / np.pi) if np.ptp(v) else v[0]; d = wrap(v - c); lo, hi = d.min(), d.max(); m = (lo + hi) // 2; base[i] = wrap(c + m); h = max(hi - m, m - lo)
        if h <= step: continue
        k = 1
        while k < most and h / 2 ** (k - 1) > 2 * step: k += 1
        k = max(k, 2); bits[i] = k; scale[i] = min(32767, int(np.ceil(h * 2 ** (k - 1) / (2 ** (k - 1) - 1))) + 1)
    for i in range(n - 4): assert bits[i:i + 5].sum() <= 57
    return base, scale, bits
def motion(b):
    """-> angles [t, joints, 3], yaw [t], pos [t, 3] of a scene bank"""
    B = Bank(b); f, m = B.sets[0]; T = B.table(m); F = [B.frame(o, T) for o in f]; return np.array([x['ang'] for x in F]), np.array([x['yaw'] for x in F]), np.array([x['pos'] for x in F])
def bank(old, A, yaw, pos, words, rate):
    """A [t, 26 or 30, 3] int16 angles; words: the script (frame numbers and events) without its end word"""
    B = Bank(old); J = 30; assert B.fl == 9 and len(B.scripts) == 1 and B.pf == 0x54
    a0 = motion(old)[0][0]; A = np.asarray(A).astype(int)
    if A.shape[1] < J: A = np.concatenate([A, np.repeat(a0[None, A.shape[1]:], len(A), 0)], 1)      # the four extra joints keep their place
    A = wrap(A); T = table(A); n = len(A); out = bytearray(old[:0x54]) + bytes(4 * n)
    def put(x): out.extend(bytes(-len(out) % 4)); o = len(out); out.extend(x); return o
    w = list(words) + [0x8000]; sc = put(struct.pack('<BBH', int(rate * 16), len(w) & 255, 0) + struct.pack(f'<{len(w)}H', *w)); ps = put(struct.pack('<2I', 1, sc))
    ob = B.table(B.sets[0][1]); sw = [x for x, _ in ob['bits']]; base, scale, bits = T; O = np.concatenate([np.array(sw)]); sg = np.sign(ob['mscale']); sg = np.where(sg == 0, np.tile([1, -1, -1], J), sg)
    h = lambda v: put(struct.pack(f'<{3 * J}h', *[int(x) for x in v])); p = [h(base), h(scale), h(wrap(base[O] * sg)), h(scale[O] * sg)]; bp = put(b''.join(bytes((int(sw[i]), int(bits[i]))) for i in range(3 * J)))
    meta = put(struct.pack('<6I', 3 * J, *p, bp)); fr = []
    for t in range(n):
        x, y, z = [int(round(v * 4096)) for v in pos[t]]; e = 0
        if max(abs(x), abs(z)) >= 32768: e = 0x80 | (x >> 16 & 3) | (z >> 16 & 3) << 3 | (4 if x < 0 else 0) | (0x20 if z < 0 else 0); assert max(abs(x), abs(z)) < 1 << 17
        fr.append(len(out)); out += struct.pack('<BBhHhH', J, e, int(wrap(yaw[t])), x & 65535, y, z & 65535) + pack_angles(A[t], base, scale, bits)
    struct.pack_into(f'<{n}I', out, 0x54, *fr); struct.pack_into('<H', out, 4, n); struct.pack_into('<I', out, 0xc, ps); struct.pack_into('<I', out, 0x14, meta); out += bytes(-len(out) % 4); return bytes(out)
def camera(old, shots, step=.1):
    """shots: [(seconds, f)], f(t) -> (camera xyz, looks at xyz) with t from the start of the shot; y is up. Straight lines between keys, a clean cut between shots. -> 9 tracks in the place of old"""
    T = []; P = []; at = 0
    for sec, f in shots:
        n = max(1, int(np.ceil(sec / step - 1e-6)))
        for i in range(n + 1):
            u = sec * i / n
            c, t = (np.array(v, float) for v in f(u)); d = (t - c) / np.linalg.norm(t - c); r = np.cross(d, [0, 1, 0]); r /= np.linalg.norm(r); T.append(at + u); P.append(np.concatenate([c, t, c + 4 * np.cross(r, d)]))
        at += sec
    T, P = np.array(T), np.array(P); out = []
    for k in range(9):
        a, z, dur, off, q = old[k]; v = P[:, k]      # a key: 0, value, time, then the cubic that leads up to it, a b c d, with time counted from the key before
        K = [(0, v[0], 0, 0, 0, 0, v[0])]
        for i in range(1, len(T)):
            if T[i] - T[i - 1] > 1e-6: K.append((0, v[i], T[i], 0, 0, (v[i] - v[i - 1]) / (T[i] - T[i - 1]), v[i - 1]))      # a new shot has no key at its start: its first cubic starts at its own place, so no picture falls between two shots
        out.append((a, z, at, off, np.array(K, np.float32)))
    return out + old[9:]
if __name__ == '__main__':      # every scene: read, write, compare; then rewrite each body and read it back
    from anim import load
    same = n = 0; worst = 0; big = {}
    for k in range(137, 253):      # 135 and 136, the Gamebreaker set-up, have a second camera path and are not handled
        b = load(k); s = Scene(b); out = s.build(); same += out == b; n += 1; g = 'after' if 166 <= k < 236 else 'pre' if 236 <= k < 250 else 'post' if k >= 250 or k == 165 else 'gb'; big[g] = max(big.get(g, 0), len(b))
        if out != b: print(k, len(b), len(out), next((i for i in range(min(len(b), len(out))) if b[i] != out[i]), None))
        for x in [x for x in s.body if x][:1]:
            A, y, p = motion(x); A2, y2, p2 = motion(bank(x, A, y, p, range(len(A)), 2)); worst = max(worst, np.abs(wrap(A2 - A)).max(), np.abs(p2 - p).max() * 4096)
    print(same, 'of', n, 'scenes come out the same byte for byte; worst rewritten angle', worst * 360 / 65536, 'degrees; largest files', big)
