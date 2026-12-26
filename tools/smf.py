"""Decode/encode SMF static meshes (fields, skies) and MMAP pictures from NFL Street 3."""
import struct, numpy as np
from PIL import Image
def pal(b, n):
    c = np.frombuffer(b[:n*4], np.uint8).reshape(-1, 4).astype(np.uint16).copy(); c[:, 3] = np.minimum(255, c[:, 3] * 255 // 128)
    return c.astype(np.uint8)
def unswizzle_clut(p):
    q = p.copy()
    for i in range(0, 256, 32): q[i+8:i+16], q[i+16:i+24] = p[i+16:i+24].copy(), p[i+8:i+16].copy()
    return q
def pixels(b, w, h, bpp):
    a = np.frombuffer(b[:w*h*bpp//8], np.uint8)
    if bpp == 4: a = np.stack([a & 15, a >> 4], 1).reshape(-1)
    return a.reshape(h, w)
class Smf:
    def __init__(s, b):
        s.floatpos = False; s.b = b; s.name = b[8:0x28].split(b'\0')[0].decode(); s.flags = b[4:8]
        s.o = struct.unpack_from('<9I', b, 0x24); s.scale = struct.unpack_from('<3f', b, 0x50); s.extra = struct.unpack_from('<4I', b, 0x5c)
        n, = struct.unpack_from('<H', b, 0x68); s.nm = n
        off = [x + 0x0 for x in struct.unpack_from('<%dI' % n, b, 0x6c)]; s.off = off
        s.mesh = [s.parse(o) for o in off]
        m = s.o[1]; k, = struct.unpack_from('<I', b, m); s.mats = [b[m+4+24*i:m+28+24*i] for i in range(k)]
        s.tex = []; t = s.o[2]; k, = struct.unpack_from('<I', b, t); to = struct.unpack_from('<%dI' % k, b, t+4)
        for o in to:
            w, h, f, z = struct.unpack_from('<4I', b, o); s.tex.append((w, h, f, z, b[o+16:o+16+z]))
        s.clut = []; t = s.o[3]; k, = struct.unpack_from('<I', b, t); to = struct.unpack_from('<%dI' % k, b, t+4)
        for o in to: a, c, z, d = struct.unpack_from('<4I', b, o); s.clut.append((a, c, z, d, b[o+16:o+16+z]))
    def parse(s, o):
        b = s.b; h = struct.unpack_from('<4I', b, o); p = o + 16; uv = rgba = pos = None; end = o + 16 + h[2] * 16
        while p < end:
            imm, num, cmd = struct.unpack_from('<HBB', b, p); p += 4; c = cmd & 0x7f
            if c >= 0x60:
                sz = {0x6c: 16, 0x64: 8, 0x6e: 4, 0x6d: 8, 0x68: 12, 0x65: 4}[c]; d = b[p:p+sz*num]; p += (sz*num + 3) & ~3
                if c == 0x64: uv = np.frombuffer(d, '<f4').reshape(-1, 2)
                elif c == 0x6e: rgba = np.frombuffer(d, np.uint8).reshape(-1, 4)
                elif c == 0x6d: pos = np.frombuffer(d, '<i2').reshape(-1, 4)
                elif c == 0x6c:
                    if imm & 0x3ff != 8: a = np.frombuffer(d, '<f4').reshape(-1, 4); pos = a; s.floatpos = True
                else: raise ValueError(hex(c))
            elif c not in (0, 1, 0x17, 0x14): raise ValueError(hex(cmd))
        return h, uv, rgba, pos
    def tris(s, i):
        h, uv, rgba, pos = s.mesh[i]
        if pos.dtype == np.float32 or pos.dtype == np.dtype('<f4'): v = pos[:, :3].copy(); skip = pos[:, 3].view('<u4') & 0x8000 if False else (np.ascontiguousarray(pos[:, 3]).view('<u4') & 0x8000)
        else: v = pos[:, :3] * np.array(s.scale); skip = pos[:, 3].astype(np.uint16) & 0x8000
        T = [(k-2, k-1, k) if k % 2 == 0 else (k-1, k-2, k) for k in range(2, len(v)) if not skip[k]]
        return h[1], v, uv, rgba, np.array(T, int).reshape(-1, 3)
    def image(s, i, j=None):
        w, h, f, z, d = s.tex[i]; a, c, cz, _, cd = s.clut[i if j is None else j]
        bpp = z * 8 // (w * h)
        if bpp >= 16: return Image.fromarray(np.frombuffer(d, np.uint8).reshape(h, w, -1)[:, :, :3].copy())
        if cz < (64 if bpp == 4 else 1024): cd = cd + bytes(1024); cz = 1024
        if bpp == 4 and cz > 64: cz = 64
        if 0: 0
        p = pal(cd, cz//4)
        if bpp == 8: p = unswizzle_clut(p)
        return Image.fromarray(p[pixels(d, w, h, bpp)], 'RGBA')
