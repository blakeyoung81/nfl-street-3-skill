"""Read and write EA TDB databases (the format inside NFL Street 3 saves)."""
import struct
_T = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8): _c = ((_c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if _c & 0x80000000 else _c << 1
    _T.append(_c)
def crc(b):
    c = 0xFFFFFFFF
    for x in b:
        c = ((c << 8) & 0xFFFFFFFF) ^ _T[(c >> 24) ^ x]
    return c
class Table: pass
class DB:
    def __init__(s, buf, at=0):
        s.b = buf; s.at = at
        s.magic, s.ver, s.unk, s.size, s.z, s.n, s.crc = struct.unpack_from('<HHIIIII', buf, at)
        s.t = {}; base = at + 24 + 8 * s.n; s.base = base; order = []
        for i in range(s.n):
            nm, off = struct.unpack_from('<4sI', buf, at + 24 + 8 * i)
            t = Table(); t.name = nm.decode(); t.off = base + off; o = t.off
            (t.pcrc, t.unk, t.rlen, t.rbits, t.z, t.cap, t.cur, t.u2, t.nf, t.nidx, t.z2, t.z3, t.hcrc) = struct.unpack_from('<IIIIIHHIBBHII', buf, o)
            t.f = {}
            for k in range(t.nf):
                ty, bo, fn, bits = struct.unpack_from('<II4sI', buf, o + 40 + 16 * k)
                t.f[fn.decode('latin1')] = (ty, bo, bits)
            t.data = o + 40 + 16 * t.nf; s.t[t.name] = t
    # EA packs fields least-significant-bit first inside little-endian records
    def raw(s, t, r, f):
        ty, bo, bits = t.f[f]; rec = s.b[t.data + r * t.rlen: t.data + (r + 1) * t.rlen]
        if ty in (0, 1, 13, 14): x = bytes(rec[bo // 8:(bo + bits) // 8]); return x.split(b'\0')[0].decode('latin1') if ty == 0 else x
        return (int.from_bytes(rec, 'little') >> bo) & ((1 << bits) - 1)
    def row(s, name, r): t = s.t[name]; return {f: s.raw(t, r, f) for f in t.f}
    def set(s, name, r, f, v):
        t = s.t[name]; ty, bo, bits = t.f[f]; at = t.data + r * t.rlen
        if ty in (0, 1, 13, 14):
            v = v.encode('latin1') if isinstance(v, str) else v; n = bits // 8
            if ty == 0 and len(v) > n - 1: raise ValueError(f'{f}: at most {n - 1} characters')
            s.b[at + bo // 8: at + bo // 8 + n] = v.ljust(n, b'\0'); return
        v = int(v)
        if not 0 <= v < 1 << bits: raise ValueError(f'{f}: must be 0-{(1 << bits) - 1}')
        x = int.from_bytes(s.b[at:at + t.rlen], 'little'); x = x & ~(((1 << bits) - 1) << bo) | v << bo; s.b[at:at + t.rlen] = x.to_bytes(t.rlen, 'little')
    def seal(s):
        """Recompute every checksum the game checks."""
        struct.pack_into('<I', s.b, s.at + 20, crc(s.b[s.at:s.at + 20])); prev = crc(s.b[s.at + 24:s.base])
        for t in s.t.values():
            struct.pack_into('<I', s.b, t.off, prev); struct.pack_into('<I', s.b, t.off + 36, crc(s.b[t.off + 4:t.off + 36]))
            end = t.data + t.cap * t.rlen; prev = crc(s.b[t.off + 40:end])
        struct.pack_into('<I', s.b, end, prev); return bytes(s.b)
