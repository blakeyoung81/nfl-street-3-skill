"""Films on the disc (DATA/MOVIEDAT.DAT, 16 of them): read the pieces, and put a new one in place of an old one.
usage: film.py FRAMESFOLDER SOUND.wav OUT.mpc     makes a film from PNGs named 0000.png up (a multiple of 5 of them) and 48 kHz stereo sound, 8008 samples per 5 pictures

A film is chunks of (4-letter name, u32 size with these 8 bytes, body): MPCh = one MPEG-2 picture, SCHl = sound header, SCCl = number of
sound blocks, SCDl = one sound block, SCEl = end. New films follow film 5, the EA Sports BIG logo at startup: its order, sound header, block lengths and first header."""
import os, struct, subprocess, sys, wave
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H] if os.path.exists(H + '/iso.py') else [os.path.expanduser('~/.claude/skills/nfl-street-3/tools')]
from iso import original
from terf import Terf
LOGO = 5; READY = {**dict.fromkeys((0, 1, 2, 3, 4, 6, 11), 'opening.mpc'), 5: 'ghetto_ball.mpc', **dict.fromkeys(range(12, 16), 'reward.mpc')}      # finished films to put on the disc, by number; not in the public repo

def chunks(b):
    p = 0; o = []
    while p < len(b): t, z = struct.unpack_from('<4sI', b, p); assert 8 <= z <= len(b) - p; o.append((t, b[p + 8:p + z])); p += z
    return o
def join(c): return b''.join(t + struct.pack('<I', len(d) + 8) + d for t, d in c)

# ---- sound: EA ADPCM "R2", 28 samples in 15 bytes, or 0xEE + the last two samples + 28 plain ones
K = ((0, 0), (240, 0), (460, -208), (392, -220)); clip = lambda v: max(-32768, min(32767, v))
def pack28(s, st):
    best = None
    for k, (a, b) in enumerate(K):
        for sh in range(13):
            c, p = st; n = []; err = 0; step = 1 << (20 - sh)
            for v in s:
                g = c * a + p * b; q = max(-8, min(7, (v * 256 - g + 128 + step // 2) // step)); d = clip((q * step + g) >> 8); err += (d - v) ** 2; n.append(q & 15); p, c = c, d
                if best and err >= best[0]: break
            else: best = err, bytes([k << 4 | sh]) + bytes(n[i] << 4 | n[i + 1] for i in range(0, 28, 2)), (c, p)
    return best[1], best[2]
def sound(chan, counts):
    out = []; st = [(0, 0)] * len(chan); at = 0
    for j, n in enumerate(counts):
        body = b''; off = []
        for c, x in enumerate(chan):
            off.append(len(body)); d = b''
            for i in range(0, n, 28):
                s = x[at + i:at + i + 28]
                if j == 0 and i < 84: d += b'\xEE' + struct.pack('>30h', s[27], s[26], *s); st[c] = s[27], s[26]      # the old film also starts with three plain groups
                else: b, st[c] = pack28(s, st[c]); d += b
            body += d + bytes(len(d) & 1)
        out.append(struct.pack(f'<{1 + len(off)}I', n, *off) + body); at += n
    return out

def pictures(folder, frames, limit):
    """MPEG-2 like the old films: a full picture every 10, no backward ones, 5.2 Mbit/s at most; fades out at the end"""
    vf = f"vignette=PI/5.5,eq=contrast=1.06:saturation=1.12,scale=640:448:flags=lanczos:out_color_matrix=bt601:out_range=tv,fade=out:st={(frames - 9) / 29.97}:d=0.3,format=yuv420p"; os.makedirs(H + '/work', exist_ok=True); tmp = H + '/work/film'
    a = ['ffmpeg', '-v', 'error', '-y', '-framerate', '30000/1001', '-i', folder + '/%04d.png', '-frames:v', str(frames), '-vf', vf, '-c:v', 'mpeg2video', '-threads', '1', '-g', '10', '-bf', '0', '-sc_threshold', '1000000000',
         '-b:v', str(int(limit * 8 * 29.97 / frames)), '-maxrate', '5200000', '-bufsize', '1835008', '-passlogfile', tmp]
    subprocess.check_call(a + ['-pass', '1', '-f', 'null', '-'], stdin=subprocess.DEVNULL); subprocess.check_call(a + ['-pass', '2', '-f', 'mpeg2video', tmp + '.m2v'], stdin=subprocess.DEVNULL)
    b = open(tmp + '.m2v', 'rb').read(); at = []; p = -1                 # cut before each picture, or before the group header in front of it
    while (p := b.find(b'\0\0\1\0', p + 1)) >= 0: g = b.rfind(b'\0\0\1\xb8', 0, p); at.append(g if g >= 0 and p - g < 16 else p)
    assert len(at) == frames, len(at); out = []
    for s, e in zip(at, at[1:] + [len(b)]):
        d = b[s:e]; q = d.find(b'\0\0\1\xb3'); d = d[:q] if q > 0 else d; d = d[:-4] if d.endswith(b'\0\0\1\xb7') else d; out.append(d)
    return out

def make(folder, wav, out):
    old = chunks(Terf(original('DATA/MOVIEDAT.DAT')).raw(LOGO)); first = old[0][1]; head = first[:first.find(b'\0\0\1\xb8')]; tone = next(d for t, d in old if t == b'SCHl')
    n = len([x for x in os.listdir(folder) if x.endswith('.png')]); assert n and n % 5 == 0, n; counts = [1624, 1596, 1596, 1596, 1596] * (n // 5); total = sum(counts)
    i = tone.index(b'\x85\3'); assert int.from_bytes(tone[i + 2:i + 5], 'big') == 192192; tone = tone[:i + 2] + total.to_bytes(3, 'big') + tone[i + 5:]      # the header holds the number of samples
    w = wave.open(wav); assert (w.getframerate(), w.getnchannels(), w.getnframes()) == (48000, 2, total), (w.getnframes(), total); s = struct.unpack(f'<{2 * total}h', w.readframes(total))
    snd = sound([s[0::2], s[1::2]], counts); pic = pictures(folder, n, int(17600 * n)); pic[0] = head + pic[0]; pic = [d + bytes(-len(d) % 4) for d in pic]
    new = [(b'MPCh', pic[0]), (b'SCHl', tone), (b'MPCh', pic[1]), (b'SCCl', struct.pack('<I', n))]
    for i in range(n): new += ([(b'MPCh', pic[i + 2])] if i + 2 < n else []) + [(b'SCDl', snd[i])]
    new = join(new + [(b'SCEl', b'')]); open(out, 'wb').write(new); print(len(new), 'bytes,', n, 'pictures, biggest', max(map(len, pic)))

def moviedat(films=None):
    """the whole film archive with films swapped, {number: file}. Same length, nothing else moved: for `files` in combine/make_disc.py"""
    b = bytearray(original('DATA/MOVIEDAT.DAT')); t = Terf(bytes(b))
    for i, name in (films or READY).items():
        d = open(os.path.join(H, name), 'rb').read(); o, z = t.ent[i]; assert len(d) <= z and t.comp[i][0] == 0, (i, len(d), z)
        p = t.data + o; b[p:p + z] = d + bytes(z - len(d)); struct.pack_into('<I', b, t.ch['DIR1'][0] + 12 + 8 * i, len(d))
    return bytes(b)
if __name__ == '__main__': make(*sys.argv[1:4])
