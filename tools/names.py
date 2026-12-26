"""PCSX2 replacement names for 4-bit and 8-bit pictures stored as plain rows (field scenery, loose objects, menu art).
name(w,h,bpp,pixels,palette) -> 'texturehash-palettehash-bits'. Checked against real dumps by check()."""
import os, sys, numpy as np
R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path[:0] = [R + '/world/tools']
import texname; from mmaptex import SW, swz
lg = lambda v: max(0, (v - 1).bit_length())
# where each pixel of a 32x16 4-bit block sits in the console's memory, in half bytes
_a = np.array([0, 8, 32, 40, 64, 72, 96, 104]); _r = np.concatenate([_a + k for k in (0, 2, 4, 6)]); _s = np.concatenate([np.roll(_a, 4) + k for k in (1, 3, 5, 7)])
_u = np.concatenate([np.roll(_a, 4) + k for k in (0, 2, 4, 6)]); _v = np.concatenate([_a + k for k in (1, 3, 5, 7)])
T4 = np.stack([_r, _r + 16, _s, _s + 16, _u + 128, _u + 144, _v + 128, _v + 144]); T4 = np.concatenate([T4, T4 + 256])
def indices(px, w, h, bpp):
    a = np.frombuffer(px[:w * h * bpp // 8], 'u1')
    return (np.stack([a & 15, a >> 4], 1).reshape(-1) if bpp == 4 else a).reshape(h, w)
def tex(ix, bpp):
    h, w = ix.shape
    if bpp == 8:
        W, H = -(-w // 16) * 16, -(-h // 16) * 16; a = np.zeros((H, W), 'u1'); a[:h, :w] = ix; o = np.zeros(W * H, 'u1'); o[swz(W, H)] = a; return texname.tex(o.tobytes(), W, H)
    W, H = -(-w // 32) * 32, -(-h // 16) * 16; a = np.zeros((H, W), 'u1'); a[:h, :w] = ix
    b = a.reshape(H // 16, 16, W // 32, 32).transpose(0, 2, 1, 3).reshape(-1, 512); n = np.zeros_like(b); n[:, T4.reshape(-1)] = b
    return texname.h((n[:, 0::2] | n[:, 1::2] << 4).tobytes())
_M = (1 << 64) - 1; _S = bytes.fromhex('b8fe6c3923a44bbe7c01812cf721ad1cded46de9839097db7240a4a4b7b3671fcb79e64eccc0e578825ad07dccff7221b8084674f743248ee03590e6813a264c')
def h64(b):
    """XXH3 of exactly 64 bytes, a 16-colour palette (texname.h is only right above 240 bytes)"""
    r = lambda x, o: int.from_bytes(x[o:o + 8], 'little'); a = 64 * 0x9E3779B185EBCA87
    for i, k in ((16, 32), (32, 48), (0, 0), (48, 16)): m = (r(b, i) ^ r(_S, k)) * (r(b, i + 8) ^ r(_S, k + 8)); a += (m & _M) ^ (m >> 64)
    a &= _M; a ^= a >> 37; a = a * 0x165667919E3779F9 & _M; return a ^ a >> 32
def pal(c, bpp):
    if bpp == 4: return h64(c[:64])
    return texname.h(np.frombuffer(c[:1024], '<u4')[SW].tobytes())
def name(w, h, bpp, px, c, mode='block'):
    ix = indices(px, w, h, bpp); t = tex(ix, bpp) if mode == 'block' else texname.h(ix.tobytes())
    return f'{t:x}-{pal(c, bpp):x}-{(0x13 if bpp == 8 else 0x14) | lg(w) << 6 | lg(h) << 10:08x}'
