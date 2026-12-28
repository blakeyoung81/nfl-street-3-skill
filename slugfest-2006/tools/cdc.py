#!/usr/bin/env python3
"""SLUGFEST.CDC archive. Index SLUGFEST.CDD: 0x38 count, then 28-byte rows: last 19 letters of the path + NUL, offset, size.

  cdc.py ls [text]        cdc.py get NAME OUT        cdc.py all FOLDER"""
import struct, sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.environ.get('SLUG_ISO', R + '/original/MLB SlugFest 2006.iso')
class Iso:
    def __init__(s, p=ISO):
        s.f = open(p, 'rb'); d = s.at(16 * 2048, 2048); s.files = {}; s.walk(*struct.unpack_from('<I4xI', d, 158), '')
    def at(s, o, n): s.f.seek(o); return s.f.read(n)
    def walk(s, lba, size, pre):
        d = s.at(lba * 2048, size); p = 0
        while p < size:
            n = d[p]
            if not n: p = (p // 2048 + 1) * 2048; continue
            e, z = struct.unpack_from('<I4xI', d, p + 2); nm = d[p + 33:p + 33 + d[p + 32]]
            if nm not in (b'\0', b'\1'):
                nm = nm.decode().split(';')[0]
                s.files[pre + nm] = (e * 2048, z, p + lba * 2048)
                if d[p + 25] & 2: s.walk(e, z, pre + nm + '/')
            p += n
class Cdc:
    def __init__(s, iso=None):
        s.iso = iso or Iso(); o, z, _ = s.iso.files['SLUGFEST.CDD']; s.idx = s.iso.at(o, z); s.base = s.iso.files['SLUGFEST.CDC'][0]
        n, = struct.unpack_from('<I', s.idx, 0x38); s.e = []
        for i in range(n):
            r = s.idx[0x40 + 28 * i:0x40 + 28 * i + 28]
            s.e.append((r[:20].split(b'\0')[0].decode('latin1'),) + struct.unpack_from('<II', r, 20))
        s.by = {}
        for e in s.e: s.by.setdefault(e[0], e)
    def read(s, name):
        k = name.upper().replace('/', '\\')[-19:]
        for nm in s.by:
            if nm == k or nm.endswith(k): return s.iso.at(s.base + s.by[nm][1], s.by[nm][2])
        raise KeyError(name)
if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    c = Cdc()
    if a[0] == 'ls':
        for nm, o, z in c.e:
            if len(a) < 2 or a[1].upper() in nm: print(f'{o:10x} {z:9d} {nm}')
    elif a[0] == 'get': open(a[2], 'wb').write(c.read(a[1]))
    elif a[0] == 'all':
        for nm, o, z in c.e:
            p = os.path.join(a[1], nm.replace('\\', '#')); open(p, 'wb').write(c.iso.at(c.base + o, z))
