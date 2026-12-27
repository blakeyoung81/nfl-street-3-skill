#!/usr/bin/env python3
"""Run one routine of a game on the memory of a save state, on this computer, without an emulator. Uses runcode.c, a small model of the PS2's main processor.
Good for: what does this routine return, what does it read and write, how much work is it, does my new code give the same result as the old.

  runcode.py STATE.p2s GP ADDRESS [ARGUMENT ...]      whole numbers (0x.. or decimal) go to a0, a1 ...; numbers with a point go to the float registers

GP is the value the program puts in register gp at its start. As a module:
  e = EE('state.p2s', gp=0x555bf0)
  e.call(0x3d1a30, 1, 64)             -> v0. e.u(a) reads a word, e.f(a, n) floats, e.w(a, ...) and e.fw(a, ...) write them
  e.stub[0x123456] = lambda a: 0      replaces a routine: a = its eight whole-number arguments. Use it for disc, sound and drawing calls
  e.watch('', lo, hi); e.seen()       who wrote there: (code address, address, size). 'r' instead of '' for reads
  e.cost()                            instructions, code misses, data misses since the start
A model, not a PS2: one instruction at a time; no interrupts, no threads, no second processor, no graphics chip and no transfers. A system call does nothing and is
noted in e.log. Code that waits for hardware runs for ever and stops at `most` instructions. The vector unit works only when the main processor calls it directly;
programs sent to it by a transfer are missing, so replace their routine with a stub. Check it first: run something whose result is already in the saved memory.
Needs Python 3.14 or newer (save states are packed with zstd) and a C compiler. One EE runs at a time, but several can exist."""
import ctypes as C, os, struct, subprocess, sys, tempfile, zipfile
H = os.path.dirname(os.path.abspath(__file__)); STOP = 0x1fffff0; _lib = None
def build():
    global _lib
    if _lib is None:
        d = tempfile.mkdtemp(); o = d + '/runcode.so'; cc = os.environ.get('CC', 'cc')
        subprocess.run([cc, '-O2', '-w', '-ffp-contract=off', '-frounding-math', '-shared', '-fPIC', '-o', o, H + '/runcode.c', '-lm'], check=True); _lib = C.CDLL(o); os.remove(o); os.rmdir(d)
    return _lib
class Q(C.Union): _fields_ = [('d', C.c_uint64 * 2), ('w', C.c_uint32 * 4), ('f', C.c_float * 4)]
class EE:
    now = None      # the model has one processor: whoever runs puts its own memory and registers in first
    PARTS = (('spr', 16384), ('hw', 65536), ('vu0', 4096), ('micro', 4096), ('R', 512), ('F', 128), ('VF', 512))
    def __init__(s, state, gp):
        s.l = L = build(); z = zipfile.ZipFile(state); s.gp = gp; s.stub = {}; s.log = []; at = lambda n, k: (C.c_ubyte * k).in_dll(L, n)
        if EE.now: EE.now.kept = [bytes(at(*x)) for x in EE.PARTS]
        EE.now = s; s.m = bytearray(z.read('eeMemory.bin')); s.buf = (C.c_ubyte * len(s.m)).from_buffer(s.m); L.setram(s.buf)
        for n, f, k in (('spr', 'Scratchpad.bin', 16384), ('hw', 'eeHwRegs.bin', 65536), ('vu0', 'vu0Memory.bin', 4096), ('micro', 'vu0MicroMem.bin', 4096)): b = z.read(f)[:k]; C.memmove(at(n, k), b, len(b))
        s.R, s.F, s.count, s.why, s.PC = ((Q * 32).in_dll(L, 'R'), (C.c_uint32 * 32).in_dll(L, 'F'), C.c_uint64.in_dll(L, 'count'), (C.c_char * 200).in_dll(L, 'why'), C.c_uint32.in_dll(L, 'PC'))
        (C.c_ubyte * 512).in_dll(L, 'VF')[12:16] = struct.pack('<f', 1); L.run.argtypes = [C.c_uint32, C.c_uint32, C.c_uint64]; L.clearcost()
    def u(s, a): return struct.unpack_from('<I', s.m, a & 0x1ffffff)[0]
    def f(s, a, n=1): v = struct.unpack_from(f'<{n}f', s.m, a & 0x1ffffff); return v[0] if n == 1 else v
    def w(s, a, *v): struct.pack_into(f'<{len(v)}I', s.m, a & 0x1ffffff, *(x & 0xffffffff for x in v))
    def fw(s, a, *v): struct.pack_into(f'<{len(v)}f', s.m, a & 0x1ffffff, *v)
    def _v(s, n): return C.c_uint32.in_dll(s.l, n)
    def watch(s, kind, lo, hi): s._v(kind + 'watch_lo').value, s._v(kind + 'watch_hi').value, s._v('n' + (kind or 'w')).value = lo, hi, 0
    def seen(s, kind=''): a = (C.c_uint32 * 3 * 65536).in_dll(s.l, (kind or 'w') + 'log'); return [tuple(a[i]) for i in range(s._v('n' + (kind or 'w')).value)]
    def cost(s): g = lambda n: C.c_uint64.in_dll(s.l, n).value; return dict(instructions=g('count'), code_misses=g('imiss'), data_misses=g('dmiss'))
    def mine(s):
        o, EE.now = EE.now, s; at = lambda n, k: (C.c_ubyte * k).in_dll(s.l, n)
        if o is s: return
        if o: o.kept = [bytes(at(*x)) for x in EE.PARTS]
        if hasattr(s, 'kept'): [C.memmove(at(n, k), b, k) for (n, k), b in zip(EE.PARTS, s.kept)]
        s.l.setram(s.buf)
    def call(s, fn, *a, f=(), most=30_000_000, sp=0x1fd0000):
        s.mine(); s.R[28].d[0], s.R[29].d[0], s.R[31].d[0], s.R[0].d[0] = s.gp, sp, STOP, 0
        for i, x in enumerate(a): s.R[4 + i].d[0] = x & 2**64 - 1
        for i, x in enumerate(f): s.F[12 + i] = struct.unpack('<I', struct.pack('<f', x))[0]
        st = (C.c_uint32 * 256).in_dll(s.l, 'stubs')
        for i, k in enumerate(s.stub): st[i] = k
        C.c_int.in_dll(s.l, 'nst').value = len(s.stub); pc = fn
        while True:
            r = s.l.run(pc, STOP, most)
            if r == 1:
                v = s.stub[s.PC.value]([s.R[4 + i].w[0] for i in range(8)])
                if v is not None: s.R[2].d[0] = v & 2**64 - 1
                pc = s.R[31].w[0]; continue
            if r or s.why.value: s.log.append((('', '', 'stopped', 'too long')[r] or 'note', s.why.value.decode(), hex(s.PC.value))); s.why.value = b''
            if r: raise RuntimeError(s.log[-1])
            return s.R[2].w[0]
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 3: sys.exit(__doc__)
    e = EE(a[0], int(a[1], 16)); before = bytes(e.m); v = e.call(int(a[2], 16), *(int(x, 0) for x in a[3:] if '.' not in x), f=[float(x) for x in a[3:] if '.' in x])
    print(f'v0 = {v:#x} ({v}), f0 = {struct.unpack("<f", struct.pack("<I", e.F[0]))[0]:.6g}', e.cost(), *e.log)
    ch = [i for i in range(0, 0x1fc0000, 4) if before[i:i + 4] != e.m[i:i + 4]] if before != e.m else []; print(len(ch), 'words of memory changed', ' '.join(map(hex, ch[:20])))
