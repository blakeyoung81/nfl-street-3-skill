"""Minimal PS2 memory card (.ps2 image with ECC) reader and writer."""
import os, struct, time
PAR = [bin(i).count('1') & 1 for i in range(256)]
CPM = []
for _b in range(256):
    m = 0
    for bit, mask in enumerate((0x55, 0x33, 0x0F)): m |= PAR[_b & mask] << bit
    for bit, mask in enumerate((0xAA, 0xCC, 0xF0)): m |= PAR[_b & mask] << (bit + 4)
    CPM.append(m)
def ecc(chunk):
    col, l0, l1 = 0x77, 0x7F, 0x7F
    for i, x in enumerate(chunk):
        col ^= CPM[x]
        if PAR[x]: l0 ^= ~i & 0x7F; l1 ^= i
    return bytes((col, l0 & 0x7F, l1))
USED = 0x80000000
class Card:
    def __init__(s, path):
        s.path = path
        with open(path, 'rb') as f: s.img = bytearray(f.read())
        assert s.img[:28] == b'Sony PS2 Memory Card Format ', 'not a formatted PS2 card'
        s.psz, s.ppc = struct.unpack_from('<HH', s.img, 0x28)
        s.clusters, s.alloc, s.aend, s.root = struct.unpack_from('<IIII', s.img, 0x30)
        s.ifc = struct.unpack_from('<32I', s.img, 0x50); s.csz = s.psz * s.ppc
        pages = s.clusters * s.ppc; s.stride = len(s.img) // pages; s.spare = s.stride - s.psz
    def rd(s, c):
        return b''.join(bytes(s.img[p * s.stride:p * s.stride + s.psz]) for p in range(c * s.ppc, (c + 1) * s.ppc))
    def wr(s, c, data):
        data = data.ljust(s.csz, b'\0'); assert len(data) == s.csz
        for i in range(s.ppc):
            d = data[i * s.psz:(i + 1) * s.psz]; o = (c * s.ppc + i) * s.stride
            s.img[o:o + s.psz] = d
            if s.spare:
                e = b''.join(ecc(d[k:k + 128]) for k in range(0, s.psz, 128)); s.img[o + s.psz:o + s.stride] = e.ljust(s.spare, b'\0')
    def fatpos(s, n):
        k = s.csz // 4; a, off = divmod(n, k); i, j = divmod(a, k)
        return struct.unpack_from('<I', s.rd(s.ifc[i]), j * 4)[0], off
    def fat(s, n):
        c, o = s.fatpos(n); return struct.unpack_from('<I', s.rd(c), o * 4)[0]
    def setfat(s, n, v):
        c, o = s.fatpos(n); d = bytearray(s.rd(c)); struct.pack_into('<I', d, o * 4, v); s.wr(c, bytes(d))
    def chain(s, n):
        out = []
        while n != 0x7FFFFFFF and n != 0xFFFFFFFF:
            out.append(n); assert len(out) <= s.clusters, 'looped chain'
            v = s.fat(n); assert v & USED, 'broken chain'; n = v & 0x7FFFFFFF
        return out
    def data(s, first, size): return b''.join(s.rd(s.alloc + c) for c in s.chain(first))[:size]
    def ents(s, first, n):
        raw = s.data(first, n * 512); return [raw[i * 512:(i + 1) * 512] for i in range(n)]
    @staticmethod
    def info(e):
        mode, _, ln = struct.unpack_from('<HHI', e, 0); cl, de = struct.unpack_from('<II', e, 16)
        return dict(mode=mode, len=ln, cluster=cl, name=e[64:96].split(b'\0')[0].decode('latin1'))
    def rootents(s):
        n = s.info(s.rd(s.alloc + s.root)[:512])['len']; return s.ents(s.root, n)
    def saves(s): return [i for i in map(s.info, s.rootents()) if i['mode'] & 0x8000 and i['mode'] & 0x20 and i['name'] not in ('.', '..')]
    def files(s, save):
        d = next(i for i in s.saves() if i['name'] == save)
        return {i['name']: s.data(i['cluster'], i['len']) for i in map(s.info, s.ents(d['cluster'], d['len'])) if i['mode'] & 0x8000 and i['mode'] & 0x10}
    def freelist(s): return [c for c in range(s.aend) if not s.fat(c) & USED]
    def put(s, blob, free):
        n = max(1, -(-len(blob) // s.csz)); assert len(free) >= n, 'memory card is full'
        cs = [free.pop(0) for _ in range(n)]
        for i, c in enumerate(cs):
            s.wr(s.alloc + c, blob[i * s.csz:(i + 1) * s.csz]); s.setfat(c, USED | (cs[i + 1] if i + 1 < n else 0x7FFFFFFF))
        return cs[0]
    @staticmethod
    def stamp(): t = time.gmtime(time.time() + 9 * 3600); return struct.pack('<BBBBBBH', 0, t.tm_sec, t.tm_min, t.tm_hour, t.tm_mday, t.tm_mon, t.tm_year)
    def ent(s, mode, ln, cl, name, de=0):
        t = s.stamp(); return (struct.pack('<HHI', mode, 0, ln) + t + struct.pack('<II', cl, de) + t).ljust(64, b'\0') + name.encode('latin1').ljust(448, b'\0')
    def replace(s, save, name, blob):
        """Overwrite one existing file with new contents of the same size."""
        d = next(i for i in s.saves() if i['name'] == save)
        f = next(i for i in map(s.info, s.ents(d['cluster'], d['len'])) if i['name'] == name); assert f['len'] == len(blob)
        for k, c in enumerate(s.chain(f['cluster'])): s.wr(s.alloc + c, blob[k * s.csz:(k + 1) * s.csz])
    def add(s, save, files, modes=None):
        """Create a new save folder. Never touches other saves."""
        assert save not in [i['name'] for i in s.saves()], 'save already exists'
        free = s.freelist(); root = s.chain(s.root); rn = s.info(s.rd(s.alloc + s.root)[:512])['len']
        ents = [s.ent(0x8497, len(blob), s.put(blob, free), nm) for nm, blob in files.items()]
        slot = rn
        for k, e in enumerate(s.rootents()):
            if k > 1 and not s.info(e)['mode'] & 0x8000: slot = k; break
        dirblob = s.ent(0x8427, 0, 0, '.', slot) + s.ent(0x8427, 0, 0, '..') + b''.join(ents)
        first = s.put(dirblob, free); per = s.csz // 512
        if slot // per >= len(root):
            c = free.pop(0); s.wr(s.alloc + c, b'\0' * s.csz); s.setfat(c, USED | 0x7FFFFFFF); s.setfat(root[-1], USED | c); root.append(c)
        def edit(k, e):
            c = s.alloc + root[k // per]; d = bytearray(s.rd(c)); d[k % per * 512:(k % per + 1) * 512] = e; s.wr(c, bytes(d))
        edit(slot, s.ent(0x8427, 2 + len(files), first, save))
        if slot == rn: r = bytearray(s.rd(s.alloc + s.root)[:512]); struct.pack_into('<I', r, 4, rn + 1); edit(0, bytes(r))
    def save(s, path=None):
        """Write a full copy next to the card, then swap it in, so a crash or a full disk can't leave half a card."""
        to = os.path.realpath(path or s.path); tmp = f'{to}.{os.getpid()}.new'
        try:
            with open(tmp, 'wb') as f: f.write(s.img); f.flush(); os.fsync(f.fileno())
            if os.path.exists(to): os.chmod(tmp, os.stat(to).st_mode & 0o777)
            os.replace(tmp, to)
        finally:
            if os.path.exists(tmp): os.remove(tmp)
def blank():
    """Return a freshly formatted, empty 8 MB card image."""
    c = Card.__new__(Card); c.path = None; c.psz, c.ppc, c.csz, c.spare, c.stride = 512, 2, 1024, 16, 528
    c.clusters, c.alloc, c.aend, c.root = 8192, 41, 8095, 0; c.ifc = (8,) + (0,) * 31
    c.img = bytearray(b'\xff' * (16384 * 528))
    sb = bytearray(512); sb[:40] = b'Sony PS2 Memory Card Format 1.2.0.0'.ljust(40, b'\0')
    struct.pack_into('<HHHHIIIIII', sb, 0x28, 512, 2, 16, 0xFF00, 8192, 41, 8135, 0, 1023, 1022)
    struct.pack_into('<32I', sb, 0x50, *c.ifc); struct.pack_into('<32I', sb, 0xD0, *[0xFFFFFFFF] * 32); sb[0x150] = 2; sb[0x151] = 0x2B
    struct.pack_into('<I', sb, 0x154, 1024)
    struct.pack_into('<I', sb, 0x158, 256)
    c.wr(0, bytes(sb)); c.wr(8, struct.pack('<256I', *(list(range(9, 41)) + [0xFFFFFFFF] * 224)))
    for i in range(32): c.wr(9 + i, struct.pack('<256I', *[0x7FFFFFFF if i * 256 + k < 8135 else 0xFFFFFFFF for k in range(256)]))
    c.setfat(0, 0xFFFFFFFF); c.wr(41, c.ent(0x8427, 2, 0, '.') + c.ent(0xA426, 0, 0, '..')); c.aend = 8135
    return c
