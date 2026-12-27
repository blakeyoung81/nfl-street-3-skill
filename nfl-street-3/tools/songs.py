"""Songs on the disc (DATA/MUSIC.DAT, 15 of them, and their names in DATA/TEMPLATE.DAT): read them, and put new ones in.
usage: songs.py decode FILE.asf OUT.wav   |   songs.py encode SONG.wav NUMBER OUT.asf   (22050 Hz stereo, as long as the old song; NUMBER from 1)

A song is chunks: SCHl header, SCCl number of blocks, SCDl blocks, SCEl end. Block = u32 samples, u32 start of each channel, then per channel
the last two samples before the block (newest first, s16) and 15 bytes for every 28 samples (EA-XA: filter and shift, then 28 four-bit steps).
A new song keeps every header and block length of the one it replaces, so nothing else in the archive moves."""
import ctypes, os, struct, subprocess, sys, wave, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (H, H + '/../world/tools', H + '/../team') if os.path.exists(p)]
from iso import original
from terf import Terf
from tdb import DB, crc
NAMES = 2                                            # the entry of TEMPLATE.DAT with table EATX
def lib():
    so = H + '/work/eaxa.dylib'; src = H + '/eaxa.c'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): os.makedirs(H + '/work', exist_ok=True); subprocess.check_call(['clang', '-O3', '-shared', '-o', so, src])
    return ctypes.CDLL(so)
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
def blocks(b):
    p = 0
    while p < len(b):
        t, z = struct.unpack_from('<4sI', b, p); assert z >= 8
        if t == b'SCDl': n, x, y = struct.unpack_from('<3I', b, p + 8); yield n, p + 20 + x, p + 20 + y
        p += z
def length(b): return sum(n for n, _, _ in blocks(b))
def decode(b, stored=False):
    """The sound as (samples, 2). stored: start each block from the two samples written in it, else run straight on. Both must agree in our songs."""
    L = lib(); h = np.zeros((2, 2), 'i4'); out = []
    for n, *at in blocks(b):
        g = (n + 27) // 28; o = np.zeros((2, g * 28), 'i2')
        for c, a in enumerate(at):
            if stored: h[c] = struct.unpack_from('<2h', b, a)
            L.decode(b[a + 4:a + 4 + g * 15], g, ptr(o[c]), ptr(h[c]))
        out.append(o[:, :n].T)
    return np.concatenate(out)
def encode(x, old):
    L = lib(); b = bytearray(old); assert x.shape == (length(old), 2) and x.dtype == np.int16, (x.shape, length(old)); h = np.zeros((2, 2), 'i4'); i = 0
    for n, *at in blocks(old):
        g = (n + 27) // 28; s = np.zeros((2, g * 28), 'i2'); s[:, :n] = x[i:i + n].T; i += n
        for c, a in enumerate(at):
            struct.pack_into('<2h', b, a, *map(int, h[c])); d = ctypes.create_string_buffer(g * 15); y = np.ascontiguousarray(s[c]); L.encode(ptr(y), g, d, ptr(h[c]), 0); b[a + 4:a + 4 + g * 15] = d.raw
    return bytes(b)
def musicdat(new, old=None):
    """The whole archive with new = {number from 1: song bytes}."""
    old = old or original('DATA/MUSIC.DAT'); T = Terf(old); b = bytearray(old)
    for k, d in new.items(): o, z = T.ent[k - 1]; assert len(d) == z, (k, len(d), z); b[T.data + o:T.data + o + z] = d
    return bytes(b)
def names(new, old=None):
    """TEMPLATE.DAT with new = {number: (title, album, artist)}. Pass the TEMPLATE.DAT you already changed as old."""
    old = old or original('DATA/TEMPLATE.DAT'); T = Terf(old); o, z = T.ent[NAMES]; d = DB(bytearray(T.raw(NAMES)))
    for r in range(d.t['EATX'].cur):
        k = d.row('EATX', r)['SNID']
        if k in new:
            for f, v in zip(('SNTI', 'SNAL', 'SNAR'), new[k]): d.set('EATX', r, f, v)
    t = d.t['EATX']; end = t.data + t.cap * t.rlen; struct.pack_into('<I', d.b, end, crc(d.b[t.off + 40:end]))      # only this table's checksum; the disc's own copy has another one that is off, and the game takes it
    n = bytes(d.b); assert len(n) == z; b = bytearray(old); b[T.data + o:T.data + o + z] = n; return bytes(b)
def readwav(p): w = wave.open(p); assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (22050, 2, 2); return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2)
def savewav(p, x, r=22050): w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(r); w.writeframes(x.astype('<i2').tobytes()); w.close()
if __name__ == '__main__':
    if sys.argv[1] == 'decode': savewav(sys.argv[3], decode(open(sys.argv[2], 'rb').read()))
    else: open(sys.argv[4], 'wb').write(encode(readwav(sys.argv[2]), Terf(original('DATA/MUSIC.DAT')).raw(int(sys.argv[3]) - 1)))
