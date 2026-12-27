"""What one picture of a match costs the PS2's own processor, routine by routine, worked out from a saved match without starting a game.
  frame.py STATE.p2s [FRAMES 8] [--top N] [--misses] [--keep FILE]        frame.py all [...]  every saved match in work/states.txt (one path a line)
eesim.c runs the game's own program from the wait at the end of a frame, where every saved match was taken, to the same wait one frame later, with the PS2's cache sizes.
It is a model: counts of instructions, calls, bytes sent and cache misses are exact for the frame it ran; milliseconds come from simple timing rules (see eesim.c) and are for comparing.
Not in it: the picture chip's own drawing time, the second vector unit, sound and disc threads."""
import os, re, struct, subprocess, sys, tempfile, zipfile
H = os.path.dirname(os.path.abspath(__file__)); GP = 0x555BF0
FUNCS = os.path.expanduser('~/ps2-tools/work/nfl3/functions.tsv')
def functions():
    f = {}
    for l in open(FUNCS):
        a, n, z = l.rstrip('\n').split('\t')
        if re.fullmatch('[0-9a-f]+', a) and int(a, 16) < 0x4a0000: f[int(a, 16)] = n
    for a in range(0x80000, 0x100000, 0x100): f.setdefault(a, 'ours')
    return dict(sorted(f.items()))
def prepare(state, d, patch=None):
    z = zipfile.ZipFile(state); ee = bytearray(z.read('eeMemory.bin')); s = z.read('PCSX2 Internal Structures.dat')[:200000]
    if patch: patch(ee)
    for n, m in (('sp', 'Scratchpad.bin'), ('vu0c', 'vu0MicroMem.bin'), ('vu0d', 'vu0Memory.bin')): open(f'{d}/{n}.bin', 'wb').write(z.read(m))
    open(f'{d}/ee.bin', 'wb').write(ee); g = [0] * 1024; o = s.find(struct.pack('<I', GP)) - 28 * 16; assert o > 0, 'registers not found'
    g[:136] = struct.unpack_from('<136I', s, o); t = o + 34 * 16 + 32 * 4; g[136] = struct.unpack_from('<I', s, t + 8)[0]
    assert 0x3CA7CC <= g[136] < 0x3CA800, f'saved at {g[136]:x}, not in the wait at the end of a frame'
    v = -1; one = struct.pack('<4I', 0, 0, 0, 0x3f800000)
    while (v := s.find(one, v + 1)) >= 0:
        I = [struct.unpack_from('<4I', s, v + 512 + 16 * k) for k in range(32)] if v + 1024 <= len(s) else [(1, 1, 1, 1)]
        if I[0][0] == 0 and all(x[1] == x[2] == x[3] == 0 for x in I[:16]) and all(x[0] < 65536 for x in I[:16]): g[192:320] = struct.unpack_from('<128I', s, v); g[324:356] = [x[0] for x in I]; break
    else: raise SystemExit('vector registers not found')
    open(f'{d}/regs.bin', 'wb').write(struct.pack('<1024I', *(x & 0xffffffff for x in g))); f = list(functions()); open(f'{d}/fns.bin', 'wb').write(struct.pack(f'<{len(f) + 1}I', len(f), *f)); return ee
def build():
    os.makedirs(H + '/work', exist_ok=True); exe = H + '/work/eesim'; src = H + '/eesim.c'
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src): subprocess.run(['cc', '-O2', '-w', '-o', exe, src, '-lm'], check=True)
    return exe
def run(state, frames=8, warm=2, miss=40, patch=None, keep=None):
    exe = build()
    with tempfile.TemporaryDirectory() as d:
        prepare(state, d, patch); r = subprocess.run([exe, d, str(frames), str(warm), str(miss)] + ([keep] if keep else []), capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{state}: {r.stderr.strip()}\n{r.stdout[-600:]}')
    out = dict(frames=[], fn={}, dma={}, region={}, pc={}, sys={})
    for l in r.stdout.splitlines():
        w = l.split()
        if w[0] == 'frame': out['frames'].append((int(w[3]), int(w[5]), float(w[7]), int(w[9])))
        elif w[0] == 'total': out['vu0'] = tuple(int(w[k]) for k in (9, 11, 13)); out['cycles'] = float(w[4])
        elif w[0] == 'fn': out['fn'][int(w[1], 16)] = tuple(map(float, w[2:]))      # calls, instructions, cycles, code misses, data misses, cycles with all it calls, VU0 cycles
        elif w[0] == 'dma': out['dma'][int(w[1])] = (float(w[3]), float(w[5]))
        elif w[0] in ('region', 'pc'): out[w[0]][int(w[1], 16)] = float(w[2])
        elif w[0] == 'sys': out['sys'][int(w[1])] = float(w[2])
    return out
def live(state, ticks=120, draw=5.0, spike=None, patch=None, miss=40):
    """against the clock: for every tick of the screen (new picture?, its step, ms from the start of that step to the tick that begins to draw it, still drawing?)"""
    run_ = [H + '/work/eesim']; build()
    with tempfile.TemporaryDirectory() as d:
        prepare(state, d, patch); r = subprocess.run(run_ + [d, str(ticks), '0', str(miss), '-', str(draw)] + ([str(x) for x in spike] if spike else []), capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{state}: {r.stderr.strip()}')
    return [(int(w[1]), int(w[2]), float(w[3]), int(w[4])) for w in map(str.split, r.stdout.splitlines()) if w[0] == 'tick']
MS = 294912.0
def show(o, top=25, misses=False, names=None):
    N = names or functions(); F = o['fn']; n = sum(v[1] for v in F.values()); im = sum(v[3] for v in F.values()); dm = sum(v[4] for v in F.values())
    print(f"a frame: {n:,.0f} instructions, {o['cycles'] / MS:.2f} ms by the model (worst {max(x[2] for x in o['frames']):.2f}), code misses {im:,.0f}, data misses {dm:,.0f}, VU0 {o['vu0'][1] / MS:.2f} ms, waited for VU0 {o['vu0'][2] / MS:.2f} ms")
    print('sent a frame:', ', '.join(f"{ {0: 'VU0', 1: 'drawing list', 2: 'picture list', 8: 'from scratchpad', 9: 'to scratchpad'}.get(k, k)} {b:,.0f} bytes in {c:.0f}" for k, (c, b) in o['dma'].items()))
    print('  own ms  share  calls  instr  code-miss data-miss   routine'); T = o['cycles']
    for a, v in sorted(F.items(), key=lambda x: -x[1][2])[:top]: print(f'{v[2] / MS:8.3f} {v[2] / T:6.1%} {v[0]:6.0f} {v[1]:7.0f} {v[3]:8.0f} {v[4]:8.0f}   {a:x} {N.get(a, "")}')
    if misses:
        for a, m in sorted(o['pc'].items(), key=lambda x: -x[1])[:top]: print(f'   miss {m:7.1f} at {a:x}')
        for a, m in sorted(o['region'].items(), key=lambda x: -x[1])[:12]: print(f'   miss {m:7.1f} in {a:07x}-{a + 0x7ffff:07x}')
if __name__ == '__main__':
    a = sys.argv[1:]; top = int(a[a.index('--top') + 1]) if '--top' in a else 25; fr = int(a[1]) if len(a) > 1 and a[1].isdigit() else 8
    S = [l.strip() for l in open(H + '/work/states.txt') if l.strip()] if a[0] == 'all' else [a[0]]
    for s in S: print('==', s); o = run(s, fr, keep=a[a.index('--keep') + 1] if '--keep' in a else None); show(o, top, '--misses' in a)
