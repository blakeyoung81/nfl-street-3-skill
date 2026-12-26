"""Add to an EA APT v6 menu movie: strings, texts, imports, sprites, placements and script. Everything new goes behind the old data, the old bytes stay where they are."""
import struct
SIG = 0x9876543
class Movie:
    def __init__(s, data): s.a = bytearray(data); s.names = {}; s.m = None
    def open(s, at): s.m = at; n, p = s.u(at + 0x14, 2); s.chars = list(s.u(p, n)); n, p = s.u(at + 0x28, 2); s.imps = [s.u(p + 16 * i, 4) for i in range(n)]; return s
    def u(s, o, n=1): r = struct.unpack_from(f'<{n}I', s.a, o); return r if n > 1 else r[0]
    def align(s, k=4): s.a += bytes(-len(s.a) % k)
    def put(s, *v):
        """whole numbers and decimals, 4 bytes each -> where they are"""
        s.align(); o = len(s.a); s.a += b''.join(struct.pack('<f', x) if isinstance(x, float) else struct.pack('<I', x & 0xffffffff) for x in v); return o
    def str(s, t):
        if t not in s.names: s.align(); s.names[t] = len(s.a); s.a += t.encode('latin1') + b'\0'
        return s.names[t]
    def char(s, *v): s.chars.append(s.put(*v)); return len(s.chars) - 1
    def imp(s, name, lib='../../../../GameSDK/Flash/Libs/Common/Common'):
        s.chars.append(0); s.imps.append((s.str(lib), s.str(name), len(s.chars) - 1, 0)); return len(s.chars) - 1
    def text(s, font, size, w, h=22., align=0, color=0xffffffff, text=''): t = s.str(text); v = s.str(''); return s.char(2, SIG, -2., -2., float(w), float(h), font, align, color, float(size), 1, 0, 0, t, v)
    def place(s, depth, ch, m=(1, 0, 0, 1, 0, 0), name=None, color=None, init=None):
        fl = 6 | (8 if color is not None else 0) | (32 if name else 0) | (128 if init else 0); n = s.str(name) if name else 0; ac = 0
        if init: c = s.code(init); ac = s.put(1, len(s.a) + 8 if len(s.a) % 4 == 0 else (len(s.a) + 3 & ~3) + 8, 0x200, 0, c)
        return s.put(3, fl, depth, ch, *map(float, m), 0xffffffff if color is None else color, 0, 0, n, 0xffffffff, ac)
    def action(s, prog): c = s.code(prog); return s.put(1, c)
    def sprite(s, frames):
        fr = []
        for items in frames: fr += [len(items), s.put(*items) if items else 0]
        return s.char(5, SIG, len(frames), s.put(*fr), 0)
    def close(s):
        """write the grown tables"""
        s.align(16); s.a[s.m + 0x14:s.m + 0x1c] = struct.pack('<2I', len(s.chars), s.put(*s.chars)); p = s.put(*(v for i in s.imps for v in i)); s.a[s.m + 0x28:s.m + 0x30] = struct.pack('<2I', len(s.imps), p); s.align(16); return bytes(s.a)
    # script -----------------------------------------------------------------------------------------------------------------------------------
    ONE = dict(end=0, stop=7, sub=0x0b, mul=0x0c, div=0x0d, mod=0x3f, add=0x47, eq=0x49, lt=0x48, gt=0x67, not_=0x12, pop=0x17, getvar=0x1c, setvar=0x1d, local=0x3c, member=0x4e, setmember=0x4f, call=0x3d, callpop=0x5b, method=0x52, methodpop=0x5d, ret=0x3e, this=0x70, glob=0x71, true=0x73, false=0x74, undefined=0x76, dup=0x4c, num=0x4a, tostr=0x4b)
    def code(s, prog):
        """prog: ('op',), ('s', text), ('n', number), ('lab', name), ('jump'|'if', name), ('fun', name, args, prog)"""
        for t in s.strings(prog): s.str(t)
        funs = {}
        s.prep(prog, funs); s.align(); base = len(s.a); s.a += s.emit(prog, base, funs) + b'\0'; s.align(); return base
    def strings(s, prog):
        for p in prog:
            if p[0] in ('s', 'v', 'm'): yield p[1]
            if p[0] == 'fun': yield p[1]; yield from p[2]; yield from s.strings(p[3])
    def prep(s, prog, funs):
        for p in prog:
            if p[0] == 'fun': funs[id(p)] = s.put(*(s.str(x) for x in p[2])) if p[2] else 0; s.prep(p[3], funs)
    def emit(s, prog, base, funs):
        o = bytearray(); lab = {}; fix = []; al = lambda: o.extend(bytes(-(base + len(o)) % 4))
        for p in prog:
            k = p[0]
            if k in s.ONE: o.append(s.ONE[k])
            elif k in ('s', 'v', 'm'): o.append({'s': 0xa1, 'v': 0xa4, 'm': 0xa5}[k]); al(); o += struct.pack('<I', s.str(p[1]))
            elif k == 'n':
                v = p[1]
                if v in (0, 1): o.append(0x59 + v)
                elif 0 < v < 256: o += bytes([0xb5, v])
                elif 0 < v < 65536: o += b'\xb6' + struct.pack('<H', v)
                else: o += b'\xb7' + struct.pack('<i', v)
            elif k == 'lab': lab[p[1]] = len(o)
            elif k in ('jump', 'if'): o.append({'jump': 0x99, 'if': 0x9d}[k]); al(); fix.append((len(o), p[1])); o += bytes(4)
            elif k == 'fun':
                o.append(0x9b); al(); h = len(o); o += bytes(24); body = s.emit(p[3], base + len(o), funs); struct.pack_into('<6I', o, h, s.str(p[1]), len(p[2]), funs[id(p)], len(body), 0x98765432, 0x12345678); o += body
            else: raise ValueError(p)
        for at, l in fix: struct.pack_into('<i', o, at, lab[l] - at - 4)
        return bytes(o)
