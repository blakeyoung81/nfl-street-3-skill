"""RenderWare 3.x (PS2) files: chunks, pictures (TXD/RTD), models and worlds (RP2/RWS). Reader."""
import struct
import numpy as np
CONT = {0x10,0x1a,0xf,0xb,0xa,0x9,3,0x14,0xe,8,7,6,0x16,0x15}
NAMES = {1:'STRUCT',2:'STRING',3:'EXT',6:'TEXTURE',7:'MATERIAL',8:'MATLIST',9:'SECTOR',0xa:'PLANE',0xb:'WORLD',0xe:'FRAMES',0xf:'GEOM',0x10:'CLUMP',0x14:'ATOMIC',0x15:'TEXNATIVE',0x16:'TXD',0x1a:'GEOMLIST',0x12:'LIGHT',0x29:'GROUP',0x2a:'GROUPEND',0x50e:'BINMESH',0x510:'NATIVE',0x110:'SKYMIP',0x11f:'USERDATA',0x1f:'RIGHTS',0x116:'SKIN',0x11e:'HANIM'}
class Chunk:
    def __init__(s, t, v, off, data): s.t, s.v, s.off, s.data, s.kids = t, v, off, data, []
    def all(s, t):
        for k in s.kids:
            if k.t == t: yield k
            yield from k.all(t)
    def one(s, t):
        for k in s.kids:
            if k.t == t: return k
def parse(b, o=0, end=None):
    end = len(b) if end is None else end; out = []
    while o + 12 <= end:
        t, z, v = struct.unpack_from('<III', b, o)
        if t == 0 or o + 12 + z > end: break
        c = Chunk(t, v, o, b[o+12:o+12+z])
        if t in CONT: c.kids = parse(b, o+12, o+12+z)
        out.append(c); o += 12 + z
    return out
def dump(cs, d=0, mx=9):
    for c in cs:
        s = c.data.split(b'\0')[0].decode('latin1') if c.t == 2 else c.data[:32].hex(' ', 4) if c.t in (1,0x110,0x1f) else ''
        print('  '*d + NAMES.get(c.t, hex(c.t)), len(c.data), s)
        if d < mx: dump(c.kids, d+1, mx)
# ---- pictures
def unpal(p):                                              # 256 colours: 8-15 and 16-23 swapped in each 32
    q = p.reshape(-1, 32, 4).copy(); q[:, 8:16], q[:, 16:24] = p.reshape(-1,32,4)[:, 16:24], p.reshape(-1,32,4)[:, 8:16]; return q.reshape(-1, 4)
def texture(c):
    """TEXNATIVE chunk -> dict(name, mask, w, h, depth, raster, rgba)"""
    k = c.kids; st = [x for x in k if x.t == 2]; body = [x for x in k if x.t == 1][1].data
    nm, mask = (x.data.split(b'\0')[0].decode('latin1') for x in st[:2])
    hd = struct.unpack_from('<III', body, 0); h = body[12:12+64]
    w, hh, dep, ras = struct.unpack_from('<4I', h, 0); q = struct.unpack_from('<4Q', h, 16); gz, pz, gpu, mip = struct.unpack_from('<4I', h, 48)
    d = body[12+64+12:]
    return dict(name=nm, mask=mask, w=w, h=hh, depth=dep, raster=ras, tex0=q[0], tex1=q[1], mips=q[2:], gsize=gz, psize=pz, gpu=gpu, skymip=mip, data=d, flt=k[0].data)
def h_unswizzle8(d, w, h):
    i = np.arange(w*h, dtype=np.int64); y, x = np.divmod(i, w)
    bl = (y & ~15)*w + (x & ~15)*2; sw = (((y+2) >> 2) & 1)*4; py = (((y & ~3) >> 1) + (y & 1)) & 7
    s = bl + py*w*2 + ((x+sw) & 7)*4 + ((y >> 1) & 1) + ((x >> 2) & 2)
    return np.frombuffer(d, np.uint8)[s].reshape(h, w)
from texname import order as _o8, T4 as _T4, SWAP as _SWAP
_c16 = np.array([[0,2,8,10,16,18,24,26,1,3,9,11,17,19,25,27],[4,6,12,14,20,22,28,30,5,7,13,15,21,23,29,31]]); _C16 = np.concatenate([_c16+32*k for k in range(4)]).reshape(-1)
_T4f = _T4.reshape(-1)
def _pad8(raw, w, h):
    W, H = max(w, 16), max(h, 8); return np.frombuffer(raw, 'u1', W*H)[_o8(W, H)][:h, :w]
def pix_dec(raw, w, h, dep, sw):
    if dep == 32: return np.frombuffer(raw, 'u1', w*h*4).reshape(h, w, 4)
    if dep == 8: return _pad8(raw, w, h) if sw else np.frombuffer(raw, 'u1', w*h).reshape(h, w)
    if not sw: a = np.frombuffer(raw, 'u1', w*h//2); return np.stack([a & 15, a >> 4], 1).reshape(h, w)
    W, H = max(w, 32), max(h, 16)
    if (W, H) != (w, h): return None
    a = np.frombuffer(raw, '<u2', w*h//4).reshape(h//16, 8, w//32, 16).transpose(0,2,1,3).reshape(-1, 128); m = np.zeros_like(a); m[:, _C16] = a
    m = m.view('u1').reshape(-1, 256); n = np.stack([m & 15, m >> 4], 2).reshape(-1, 512); return n[:, _T4f].reshape(h//16, w//32, 16, 32).transpose(0,2,1,3).reshape(h, w)
def pix_enc(ix, dep, sw):
    h, w = ix.shape[:2]
    if dep == 32: return ix.astype('u1').tobytes()
    if dep == 8:
        if not sw: return ix.astype('u1').tobytes()
        W, H = max(w, 16), max(h, 8); a = np.zeros((H, W), 'u1'); a[:h, :w] = ix; o = np.zeros(W*H, 'u1'); o[_o8(W, H)] = a; return o.tobytes()      # tiny sizes sit in the corner of a 16 x 8 block
    if not sw: a = ix.reshape(-1, 2); return (a[:,0] | a[:,1] << 4).astype('u1').tobytes()
    b = ix.reshape(h//16, 16, w//32, 32).transpose(0,2,1,3).reshape(-1, 512); n = np.zeros_like(b); n[:, _T4f] = b
    m = (n[:, 0::2] | n[:, 1::2] << 4).astype('u1').copy().view('<u2').reshape(-1, 128)[:, _C16]
    return m.reshape(h//16, w//32, 8, 16).transpose(0,2,1,3).tobytes()
def tex_parts(T):
    """places in T['data']: [(offset,w,h) of each picture size], palette offset. Each block is 80 bytes of GIF header + data when raster & 0x20000."""
    hd = 80 if T['raster'] & 0x20000 else 0; o = 0; w, h = T['w'], T['h']; L = []; d = T['depth']; g = T['gsize']
    while o + hd < g and w and h:
        n = (max(w, 16)*max(h, 8) if d == 8 and hd else w*h*d//8)
        if o + hd + n > g: break
        L.append((o + hd, w, h)); o += hd + n; w //= 2; h //= 2
        o = (o + 15) & ~15
        if not T['raster'] & 0x8000: break
    return L, g + hd
def tex_rgba(T, lev=0):
    L, p = tex_parts(T); o, w, h = L[lev]; ix = pix_dec(T['data'][o:], w, h, T['depth'], T['raster'] & 0x20000)
    if ix is None or T['depth'] == 32: return ix
    n = 256 if T['depth'] == 8 else 16; pal = np.frombuffer(T['data'], 'u1', n*4, p).reshape(-1, 4)
    if n == 256: pal = pal[_SWAP]
    r = pal[ix].copy(); r[..., 3] = np.minimum(r[..., 3].astype(int)*255//128, 255); return r
# ---- models
def matlist(c):
    """[(texture name, rgba)]"""
    out = []
    for m in [k for k in c.kids if k.t == 7]:
        t = m.one(6); nm = next((x.data.split(b'\0')[0].decode('latin1') for x in t.kids if x.t == 2), None) if t else None
        out.append((nm, tuple(m.kids[0].data[4:8])))
    return out
def native(d, nmesh_mats, strip=0):
    """0x510 data -> [(material number, pos[n,3], uv[n,2] or None, colour[n,4] or None, tris[m,3])]"""
    o = 0; out = []; hz, = struct.unpack_from('<I', d, 0) if 0 else (0,)
    o = 12 if struct.unpack_from('<I', d, 0)[0] == 1 else 0; end = len(d); assert struct.unpack_from('<I', d, o)[0] == 4; o += 4
    for mat in nmesh_mats:
        z, flag = struct.unpack_from('<II', d, o); o += 8; b = d[o:o+z]; o += z; out.append((mat,) + vif(b, strip))
    return out
def vif(b, strip=0):
    """Follow a DMA chain with VIF codes; every batch is one strip with repeats."""
    P = []; T = []; C = []; tri = []; n0 = 0; p = 0; batch = {}
    def flush():
        nonlocal n0, batch
        if 'p' in batch:
            v = batch['p']; n = len(v); P.append(v); T.append(batch.get('t', np.zeros((n,2)))[:n]); C.append(batch.get('c', np.full((n,4),128))[:n])
            for i in range(0, n-2, 1 if strip else 3):
                a, q, r = v[i], v[i+1], v[i+2]
                if (a == q).all() or (q == r).all() or (a == r).all(): continue
                tri.append((n0+i, n0+i+1, n0+i+2) if i % 2 == 0 or not strip else (n0+i+1, n0+i, n0+i+2))
            n0 += n
        batch = {}
    SZ = {0:(1,4),1:(1,2),2:(1,1),4:(2,4),5:(2,2),6:(2,1),8:(3,4),9:(3,2),10:(3,1),12:(4,4),13:(4,2),14:(4,1),15:(1,2)}
    cur = b[16:]; i = 0                                           # one tag, then plain VIF codes to the end
    while i + 4 <= len(cur):
        imm, num, cmd = struct.unpack_from('<HBB', cur, i); i += 4; k = cmd & 0x7f
        if k >= 0x60:
            cnt, by = SZ.get(k & 15, (1, 2)); num = num or 256; n = num*cnt*by; raw = cur[i:i+n]; i += (n+3) & ~3
            if len(raw) < n: break
            if (k & 15) == 8:
                if 'p' in batch: flush()
                batch['p'] = np.frombuffer(raw, '<f4').reshape(-1, 3)
            elif (k & 15) == 4: batch['t'] = np.frombuffer(raw, '<f4').reshape(-1, 2)
            elif (k & 15) == 12: batch['t4'] = np.frombuffer(raw, '<f4').reshape(-1, 4); batch['t'] = batch['t4'][:, :2]
            elif (k & 15) == 14: batch['c'] = np.frombuffer(raw, 'u1').reshape(-1, 4)
        elif k in (0x14, 0x15, 0x17): flush()
        elif k == 0x20: i += 4
        elif k in (0x30, 0x31): i += 16
        elif k == 0x4a: i += (num or 256)*8
        elif k in (0x50, 0x51): i += imm*16
    flush()
    if not P: return np.zeros((0,3)), None, None, np.zeros((0,3), int)
    return np.concatenate(P), np.concatenate(T), np.concatenate(C), np.array(tri, int).reshape(-1, 3)
def plain(g):
    d = g.kids[0].data; fl, nt, nv, nm = struct.unpack_from('<4I', d, 0); o = 16; col = uv = None
    if fl & 8: col = np.frombuffer(d, 'u1', nv*4, o).reshape(-1, 4); o += nv*4
    k = fl >> 16 & 255
    for i in range(k):
        t = np.frombuffer(d, '<f4', nv*2, o).reshape(-1, 2); o += nv*8; uv = t if uv is None else uv
    t = np.frombuffer(d, '<u2', nt*4, o).reshape(-1, 4); o += nt*8; tri = t[:, [1,0,3]].astype(int); mt = t[:, 2]
    o += 24; pos = np.frombuffer(d, '<f4', nv*3, o).reshape(-1, 3)
    return [(int(m), pos, uv, col, tri[mt == m]) for m in np.unique(mt)]
def binmesh_mats(c):
    d = c.data; f, n, t = struct.unpack_from('<III', d, 0); o = 12; out = []
    nat = None
    for i in range(n):
        k, m = struct.unpack_from('<II', d, o); out.append(m); o += 8
        if len(d) >= 12 + 8*n + 4*t: o += 4*k
    return out
def meshes(chunks):
    """every mesh of a file: [(name, texture, colour, pos, uv, col, tris)]"""
    out = []; name = ''
    for c in chunks:
        if c.t == 0x29: name = next((x.data for x in parse(c.data, 0) if x.t == 2), c.data).split(b'\0')[0].decode('latin1') if 0 else ''
        gs = list(c.all(0xf)) if c.t == 0x10 else []
        M = []
        if c.t == 0x10:
            fr = frames(c); at = [struct.unpack_from('<II', a.kids[0].data) for a in c.kids if a.t == 0x14]
            for fi, gi in at: M.append((gs[gi], fr[fi], None))
        elif c.t == 0xb:
            ml = matlist(c.one(8))
            for s in c.all(9): M.append((s, None, ml))
        for g, x, ml in M:
            ext = [e for k in g.kids if k.t == 3 for e in parse(k.data)]; bm = [e for e in ext if e.t == 0x50e]; na = [e for e in ext if e.t == 0x510]
            base = struct.unpack_from('<I', g.kids[0].data)[0] if g.t == 9 else 0
            mats = ml if ml is not None else matlist(g.one(8))
            ms = native(na[0].data, binmesh_mats(bm[0]), struct.unpack_from('<I', bm[0].data)[0] & 1) if na else plain(g) if g.t == 0xf else []
            for m, p, uv, col, tri in ms:
                p = p if x is None else p @ x[0] + x[1]; t = mats[base+m] if base+m < len(mats) else (None, (255,)*4); out.append((name, t[0], t[1], p, uv, col, tri))
    return out
def frames(c):
    d = c.one(0xe).kids[0].data; n, = struct.unpack_from('<I', d, 0); out = []
    for i in range(n):
        f = struct.unpack_from('<12fiI', d, 4 + 56*i); R = np.array(f[:9]).reshape(3,3); T = np.array(f[9:12]); par = f[12]
        if par >= 0: R0, T0 = out[par]; R, T = R @ R0, T @ R0 + T0
        out.append((R, T))
    return out
