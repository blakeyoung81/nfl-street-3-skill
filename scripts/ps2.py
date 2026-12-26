#!/usr/bin/env python3
"""Look inside any PS2 game disc. Read-only.

  ps2.py info    GAME.iso                     serial, emulator checksum, program, biggest files
  ps2.py ls      GAME.iso [text]              every file with its size and first bytes
  ps2.py get     GAME.iso NAME OUT            copy one file off the disc
  ps2.py peek    GAME.iso NAME [offset] [n]   hex view
  ps2.py find    GAME.iso TEXT|0xBYTES        which files hold it, and where
  ps2.py text    GAME.iso TEXT                addresses of a string in the program
  ps2.py refs    GAME.iso ADDRESS             code and tables that point to an address
  ps2.py callers GAME.iso ADDRESS             calls to a function
  ps2.py dis     GAME.iso ADDRESS [n]         disassemble (needs: pip install capstone)
  ps2.py diff    A.iso B.iso                  changed files, and changed words in the program

Addresses are hex, as the console sees them. Compressed archives hide text from `find`."""
import re, struct, sys
S = 2048

class Disc:
    def __init__(s, path):
        s.f = open(path, 'rb'); p = s.at(16 * S, S)
        if p[1:6] != b'CD001': sys.exit(f'{path} is not a plain ISO disc image')
        s.files = {}; s.walk(*struct.unpack_from('<I4xI', p, 158), '')
    def at(s, o, n): s.f.seek(o); return s.f.read(n)
    def walk(s, lba, size, pre):
        d = s.at(lba * S, size); p = 0
        while p < size:
            n = d[p]
            if not n: p = (p // S + 1) * S; continue
            e, z = struct.unpack_from('<I4xI', d, p + 2); nm = d[p + 33:p + 33 + d[p + 32]]
            if nm not in (b'\0', b'\1'):
                name = pre + nm.decode('latin1').split(';')[0]
                if d[p + 25] & 2: s.walk(e, z, name + '/')
                else: s.files[name] = (e, z)
            p += n
    def read(s, name, off=0, n=None):
        hit = name if name in s.files else next((f for f in s.files if f.lower().split('/')[-1] == name.lower()), None)
        if not hit: sys.exit(f'no file called {name}')
        e, z = s.files[hit]; return s.at(e * S + off, z - off if n is None else min(n, z - off))
    def program(s):
        m = re.search(rb'BOOT2\s*=\s*cdrom0:\\+([^;\s]+)', s.read('SYSTEM.CNF'))
        if not m: sys.exit('no BOOT2 line in SYSTEM.CNF: is this a PS2 game?')
        return m[1].decode().replace('\\', '/')

class Elf:
    def __init__(s, b):
        s.b = b; s.w = struct.unpack(f'<{len(b) // 4}I', b[:len(b) // 4 * 4])
        o, = struct.unpack_from('<I', b, 28); z, n = struct.unpack_from('<HH', b, 42); s.entry, = struct.unpack_from('<I', b, 24)
        s.seg = [(v, off, fs) for t, off, v, _, fs, *_ in (struct.unpack_from('<8I', b, o + z * i) for i in range(n)) if t == 1 and fs]
    def va(s, o): return next((v + o - f for v, f, z in s.seg if f <= o < f + z), None)
    def off(s, a):
        r = next((f + a - v for v, f, z in s.seg if v <= a < v + z), None)
        if r is None: sys.exit(f'{a:#x} is not inside the program')
        return r

def crc(b):
    x = 0
    for v in struct.unpack(f'<{len(b) // 4}I', b[:len(b) // 4 * 4]): x ^= v
    return x
def needle(t): return bytes.fromhex(t[2:]) if t.startswith('0x') else t.encode('latin1')
def spots(b, t):
    p = b.find(t)
    while p >= 0: yield p; p = b.find(t, p + 1)
def hexdump(b, base=0):
    for i in range(0, len(b), 16): r = b[i:i + 16]; print(f'{base + i:08x}  {r.hex(" "):47}  {"".join(chr(c) if 32 <= c < 127 else "." for c in r)}')

def info(iso):
    d = Disc(iso); p = d.program(); b = d.read(p); e = Elf(b); serial = p.split('/')[-1].replace('_', '-').replace('.', '')
    print(f'serial    {serial}\nchecksum  {crc(b):08X}\nsettings  gamesettings/{serial}_{crc(b):08X}.ini   patches/{serial}_{crc(b):08X}.pnach\nHD art    textures/{serial}/replacements')
    print(f'program   {p}  {len(b):,} bytes, starts at {e.entry:#x}'); [print(f'  part    address {v:#x} = file offset + {v - f:#x}, {z:,} bytes') for v, f, z in e.seg]
    print(f'files     {len(d.files)}'); [print(f'  {z:>13,}  {n}') for n, (_, z) in sorted(d.files.items(), key=lambda x: -x[1][1])[:15]]
def ls(iso, t=''):
    d = Disc(iso)
    for n, (e, z) in sorted(d.files.items()):
        if t.lower() in n.lower(): h = d.at(e * S, min(z, 8)); print(f'{z:>13,}  {n:34} {h.hex(" "):23}  {"".join(chr(c) if 32 <= c < 127 else "." for c in h)}')
def get(iso, name, out): b = Disc(iso).read(name); open(out, 'xb').write(b); print(f'{len(b):,} bytes to {out}')
def peek(iso, name, off='0', n='256'): off = int(off, 0); hexdump(Disc(iso).read(name, off, int(n, 0)), off)
def find(iso, t):
    d = Disc(iso); k = needle(t); C = 1 << 24
    for n, (e, z) in d.files.items():
        hits = []
        for o in range(0, z, C): hits += [o + p for p in spots(d.at(e * S + o, min(C + len(k) - 1, z - o)), k)]
        if hits: print(f'{n}: {len(hits)} at', ', '.join(map(hex, hits[:8])), '…' if len(hits) > 8 else '')
def prog(iso): d = Disc(iso); return Elf(d.read(d.program()))
def text(iso, t):
    e = prog(iso)
    for o in spots(e.b, t.encode('latin1')):
        if e.va(o): z = e.b.index(b'\0', o); print(f'{e.va(o):#x}  {e.b[o:min(z, o + 90)].decode("latin1")!r}')
def refs(iso, a):
    e = prog(iso); a = int(a, 16); hi, lo = (a + 0x8000) >> 16, a & 0xffff; use = {9, 0x19, 0x1a, 0x1b, 0x1e, 0x1f, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2b, 0x31, 0x37, 0x39, 0x3f}
    seen = set()
    for i, w in enumerate(e.w):
        if w == a and e.va(4 * i): print(f'{e.va(4 * i):#x}  table or stored pointer')
        if w >> 26 == 15 and w & 0xffff == hi:
            r = w >> 16 & 31
            for j in range(i + 1, min(i + 24, len(e.w))):
                x = e.w[j]
                if x & 0xffff == lo and x >> 21 & 31 == r and x >> 26 in use:
                    if j not in seen: seen.add(j); print(f'{e.va(4 * j):#x}  code')
                    break
def callers(iso, a):
    e = prog(iso); t = 0x0c000000 | int(a, 16) >> 2
    for i, w in enumerate(e.w):
        if w == t: print(f'{e.va(4 * i):#x}')
def dis(iso, a, n='40'):
    try: from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS64, CS_MODE_LITTLE_ENDIAN
    except ImportError: sys.exit('needs capstone; NFL-Street-3/world/work/venv/bin/python has it')
    e = prog(iso); a = int(a, 16); o = e.off(a); m = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN); m.skipdata = True
    for i in m.disasm(e.b[o:o + 4 * int(n)], a): print(f'{i.address:08x}  {i.mnemonic:8} {i.op_str}')
def diff(a, b):
    A, B = Disc(a), Disc(b)
    for n in sorted(A.files.keys() | B.files.keys()):
        if n not in A.files or n not in B.files: print('only in', 'B' if n in B.files else 'A', n); continue
        (ea, za), (eb, zb) = A.files[n], B.files[n]
        if za != zb or any(A.at(ea * S + o, 1 << 24) [:za - o] != B.at(eb * S + o, 1 << 24)[:za - o] for o in range(0, za, 1 << 24)): print(f'changed   {n}  {za:,} -> {zb:,} bytes')
    p, q = A.read(A.program()), B.read(B.program()); e = Elf(p); w = [i for i in range(0, min(len(p), len(q)) - 3, 4) if p[i:i + 4] != q[i:i + 4]]
    runs = []
    for i in w:
        if runs and i - runs[-1][1] <= 16: runs[-1][1] = i
        else: runs.append([i, i])
    print(f'program   {len(w)} words changed; checksum {crc(p):08X} -> {crc(q):08X}'); [print(f'  {e.va(x) or 0:#x}-{(e.va(y) or 0) + 3:#x}') for x, y in runs[:80]]

if __name__ == '__main__':
    c = {f.__name__: f for f in (info, ls, get, peek, find, text, refs, callers, dis, diff)}
    if len(sys.argv) < 3 or sys.argv[1] not in c: sys.exit(__doc__)
    try: c[sys.argv[1]](*sys.argv[2:])
    except TypeError as x: sys.exit(f'{x}\n\n{__doc__}')
    except BrokenPipeError: pass
