#!/usr/bin/env python3
"""Read a PCSX2 save state (.p2s) without starting the emulator. Needs Python 3.14 or newer (the file is a zip packed with zstd).

  state.py mem   STATE OUT                    the console's 32 MB of memory; the offset in it is the address
  state.py shot  STATE OUT.png                the picture stored in the state
  state.py read  STATE ADDRESS [BYTES]        hex view
  state.py words STATE ADDRESS [COUNT]        each word as hex, whole number and decimal number
  state.py find  STATE TEXT|0xBYTES           every address that holds it
  state.py ptr   STATE ADDRESS [ROOM]         words that point to ADDRESS, or up to ROOM bytes before it (start of a record)
  state.py split YES... -- NO...              words that are the same in every YES state, the same in every NO state, and different between them
  state.py diff  A B [START END]              runs of memory that changed

Finding a value: save several moments with it (YES) and several without it (NO) and use split. The more moments, the shorter the list.
Everything it prints or writes is game data: keep it out of git. Usable as a module: memory(path) -> bytes."""
import array, struct, sys, zipfile

def part(path, name):
    try: return zipfile.ZipFile(path).read(name)
    except NotImplementedError: sys.exit('this Python cannot unpack zstd: use Python 3.14 or newer')
def memory(path): return part(path, 'eeMemory.bin')
def needle(t): return bytes.fromhex(t[2:]) if t.startswith('0x') else t.encode('latin1')
def spots(b, k):
    p = b.find(k)
    while p >= 0: yield p; p = b.find(k, p + 1)
def words(b): a = array.array('I'); a.frombytes(b[:len(b) & ~3]); return a if sys.byteorder == 'little' else (a.byteswap(), a)[1]
def split(yes, no):
    """-> [(address, value in yes, value in no)]"""
    Y = [words(memory(p)) for p in yes]; N = [words(memory(p)) for p in no]; y, n = Y[0], N[0]
    return [(4 * i, y[i], n[i]) for i in range(0x20000, len(y)) if y[i] != n[i] and all(a[i] == y[i] for a in Y[1:]) and all(a[i] == n[i] for a in N[1:])]
def runs(a, b, lo=0, hi=None):
    A, B = words(a), words(b); out = []
    for i in range(lo // 4, (hi or len(a)) // 4):
        if A[i] != B[i]:
            if out and 4 * i - out[-1][1] <= 16: out[-1][1] = 4 * i
            else: out.append([4 * i, 4 * i])
    return out

def main(a):
    if len(a) < 2: sys.exit(__doc__)
    c, p = a[0], a[1]; n = lambda k, d: int(a[k], 0) if len(a) > k else d
    if c == 'mem': open(a[2], 'xb').write(memory(p))
    elif c == 'shot': open(a[2], 'xb').write(part(p, 'Screenshot.png'))
    elif c == 'read':
        x = int(a[2], 16); b = memory(p)[x:x + n(3, 256)]
        for i in range(0, len(b), 16): r = b[i:i + 16]; print(f'{x + i:08x}  {r.hex(" "):47}  {"".join(chr(k) if 32 <= k < 127 else "." for k in r)}')
    elif c == 'words':
        x = int(a[2], 16); b = memory(p)
        for i in range(n(3, 16)): w = b[x + 4 * i:x + 4 * i + 4]; print(f'{x + 4 * i:08x}  +{4 * i:<#6x} {struct.unpack("<I", w)[0]:08x}  {struct.unpack("<i", w)[0]:>12}  {struct.unpack("<f", w)[0]:.6g}')
    elif c == 'find': [print(hex(o)) for o in spots(memory(p), needle(a[2]))]
    elif c == 'ptr':
        x, room = int(a[2], 16), n(3, 0)
        for i, w in enumerate(words(memory(p))):
            if x - room <= w <= x: print(f'{4 * i:#x}  -> {w:#x}' + (f'  (+{x - w:#x})' if w != x else ''))
    elif c == 'split':
        k = a.index('--'); r = split(a[1:k], a[k + 1:]); [print(f'{x:08x}  yes {y:08x}  no {z:08x}') for x, y, z in r[:400]]; print(len(r), 'words')
    elif c == 'diff':
        r = runs(memory(p), memory(a[2]), *(int(v, 16) for v in a[3:5])); [print(f'{x:08x}-{y + 3:08x}') for x, y in r[:400]]; print(len(r), 'runs')
    else: sys.exit(__doc__)
if __name__ == '__main__':
    try: main(sys.argv[1:])
    except BrokenPipeError: pass
