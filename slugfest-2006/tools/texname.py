#!/usr/bin/env python3
"""The file name PCSX2 gives a texture, worked out from the picture itself, for texture replacements. Needs numpy and a C compiler (cc).

  name(index_picture, palette, bpp)      index_picture: numpy array (rows, columns) of palette numbers; palette: raw bytes from the disc, 4 a color
  unswizzle(raw, w, h)                   an 8-bit picture stored in upload order (as a 32-bit picture half as wide and high) -> index picture
  nibbles(raw, w, h)                     a 4-bit picture in rows -> index picture

  texname.py W H BPP PIXELS PALETTE [swizzled]      both files raw, without a header

How PCSX2 (2.x) names one: XXH3-64 of the pixels, XXH3-64 of the palette, then format and size.
- Sides that are powers of two: the pixels are hashed in the console's memory block order. Other sizes (a 640x448 screen): plain rows, and the name gets r<W>x<H>.
- 256 colors: the palette is hashed after swapping entries 8-15 with 16-23 in every 32. This expects the usual palette on the disc, which is stored swapped. 16 colors: as it is, 64 bytes.
- A texture used with smaller copies may be hashed together with them: compare with a real dump.
Checked against dumps of one game: 58 four-bit and 17 eight-bit names. Not checked: 4-bit pictures under 32 wide or 16 high. Always compare a few names with real dumps first."""
import ctypes, os, subprocess, sys, tempfile
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); _lib = None
def _x(b):
    """XXH3 for more than 240 bytes"""
    global _lib
    if _lib is None:
        d = tempfile.mkdtemp(); o = d + '/xxh3.so'; subprocess.run(['cc', '-O2', '-shared', '-fPIC', '-o', o, H + '/xxh3.c'], check=True)
        _lib = ctypes.CDLL(o); _lib.xxh3.restype = ctypes.c_uint64; _lib.xxh3.argtypes = [ctypes.c_char_p, ctypes.c_size_t]; os.remove(o); os.rmdir(d)
    assert len(b) > 240, 'the picture is too small for this hash'; return _lib.xxh3(b, len(b))
_M = (1 << 64) - 1; _S = bytes.fromhex('b8fe6c3923a44bbe7c01812cf721ad1cded46de9839097db7240a4a4b7b3671fcb79e64eccc0e578825ad07dccff7221b8084674f743248ee03590e6813a264c')
def _x64(b):
    """XXH3 of exactly 64 bytes"""
    r = lambda x, o: int.from_bytes(x[o:o + 8], 'little'); a = 64 * 0x9E3779B185EBCA87
    for i, k in ((16, 32), (32, 48), (0, 0), (48, 16)): m = (r(b, i) ^ r(_S, k)) * (r(b, i + 8) ^ r(_S, k + 8)); a += (m & _M) ^ (m >> 64)
    a &= _M; a ^= a >> 37; a = a * 0x165667919E3779F9 & _M; return a ^ a >> 32
SWAP = np.array([(i & ~0x18) | ((i & 8) << 1) | ((i & 16) >> 1) for i in range(256)])
C32 = np.array([[0, 1, 4, 5, 8, 9, 12, 13], [2, 3, 6, 7, 10, 11, 14, 15]]); C32 = np.vstack([C32 + 16 * k for k in range(4)])
_a = np.array([0, 8, 32, 40, 64, 72, 96, 104]); _r = np.concatenate([_a + k for k in (0, 2, 4, 6)]); _s = np.concatenate([np.roll(_a, 4) + k for k in (1, 3, 5, 7)])
_u = np.concatenate([np.roll(_a, 4) + k for k in (0, 2, 4, 6)]); _v = np.concatenate([_a + k for k in (1, 3, 5, 7)])
T4 = np.stack([_r, _r + 16, _s, _s + 16, _u + 128, _u + 144, _v + 128, _v + 144]); T4 = np.concatenate([T4, T4 + 256])
def order(w, h):
    """place in the upload of each pixel of an 8-bit picture"""
    y, x = np.mgrid[0:h, 0:w]; blk = (y & ~15) * w + (x & ~15) * 2; sw = (((y + 2) >> 2) & 1) * 4; py = (((y & ~3) >> 1) + (y & 1)) & 7
    return blk + py * w * 2 + (((x + sw) & 7) * 4) + ((y >> 1) & 1) + ((x >> 2) & 2)
def unswizzle(raw, w, h): return np.frombuffer(raw, 'u1', w * h)[order(w, h)]
def nibbles(raw, w, h): a = np.frombuffer(raw, 'u1', w * h // 2); return np.stack([a & 15, a >> 4], 1).reshape(h, w)
def _pad(ix, bw, bh): h, w = ix.shape; a = np.zeros((-(-h // bh) * bh, -(-w // bw) * bw), 'u1'); a[:h, :w] = ix; return a
def pixels(ix, bpp):
    if bpp == 8:
        a = _pad(ix, 16, 16); H_, W = a.shape; o = np.zeros(W * H_, 'u1'); o[order(W, H_)] = a
        q = o.view('<u4').reshape(H_ // 16, 8, W // 16, 8).transpose(0, 2, 1, 3); z = np.zeros((H_ // 16, W // 16, 64), '<u4'); z[:, :, C32] = q; return _x(z.tobytes())
    a = _pad(ix, 32, 16); H_, W = a.shape; b = a.reshape(H_ // 16, 16, W // 32, 32).transpose(0, 2, 1, 3).reshape(-1, 512); n = np.zeros_like(b); n[:, T4.reshape(-1)] = b
    return _x((n[:, 0::2] | n[:, 1::2] << 4).tobytes())
def name(ix, palette, bpp):
    h, w = ix.shape; part = bool(w & (w - 1) or h & (h - 1)); lg = lambda v: max(0, (v - 1).bit_length())
    t = _x(np.ascontiguousarray(ix, 'u1').tobytes()) if part and bpp == 8 else pixels(ix, bpp)
    p = _x64(palette[:64]) if bpp == 4 else _x(np.frombuffer(palette[:1024], '<u4')[SWAP].tobytes())
    return f"{t:x}-{p:x}-{f'r{w}x{h}-' if part else ''}{(0x13 if bpp == 8 else 0x14) | lg(w) << 6 | lg(h) << 10:08x}"
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 5: sys.exit(__doc__)
    w, h, bpp = map(int, a[:3]); raw, pal = (open(f, 'rb').read() for f in a[3:5])
    print(name(nibbles(raw, w, h) if bpp == 4 else unswizzle(raw, w, h) if a[5:] == ['swizzled'] else np.frombuffer(raw, 'u1', w * h).reshape(h, w), pal, bpp) + '.png')
