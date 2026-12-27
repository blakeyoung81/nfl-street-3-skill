#!/usr/bin/env python3
"""Make a changed copy of a PS2 disc image. The original is only read.

  iso_edit.py ORIGINAL.iso OUT.iso NAME=FILE [NAME=FILE ...] [--spare ADDRESS]

NAME is the file on the disc (DATA/MENU.DAT). A file that fits its place stays there. A longer one goes into the blank padding inside the image,
if there is any, or behind its end; only its start and size in the disc's file list change, so no other file moves.
--spare ADDRESS: when the program is among the files, one unused 4-byte word of it (address as the console sees it) is set so that
PCSX2's checksum stays the same. Settings and patches are filed under that checksum.
The result is written under a temporary name and renamed when it is complete. Plain ISO 9660 images only (2,048 bytes a sector)."""
import os, re, struct, subprocess, shutil, sys
S = 2048
def crc(b):
    x = 0
    for v in struct.unpack(f'<{len(b) // 4}I', b[:len(b) // 4 * 4]): x ^= v
    return x
def offset(elf, a):
    """address in the console -> place in the program file"""
    o, = struct.unpack_from('<I', elf, 28); z, n = struct.unpack_from('<HH', elf, 42)
    for i in range(n):
        t, off, v, _, fs = struct.unpack_from('<5I', elf, o + z * i)
        if t == 1 and v <= a < v + fs: return off + a - v
    sys.exit(f'{a:#x} is not inside the program')
class Iso:
    """files: name -> [first sector, bytes, place of its record in the image]"""
    def __init__(s, path, write=False):
        s.f = open(path, 'r+b' if write else 'rb'); p = s.at(16 * S, S); s.files = {}; s.taken = [(0, 24)]
        if p[1:6] != b'CD001': sys.exit(f'{path} is not a plain ISO image')
        s.f.seek(0, 2); s.end = s.f.tell() // S; s.walk(*struct.unpack_from('<I4xI', p, 158), '')
    def at(s, o, n): s.f.seek(o); return s.f.read(n)
    def walk(s, lba, size, pre):
        d = s.at(lba * S, size); s.taken.append((lba, lba + -(-size // S))); p = 0
        while p < size:
            n = d[p]
            if not n: p = (p // S + 1) * S; continue
            e, z = struct.unpack_from('<I4xI', d, p + 2); nm = d[p + 33:p + 33 + d[p + 32]]
            if nm not in (b'\0', b'\1'):
                name = pre + nm.decode('latin1').split(';')[0]
                if d[p + 25] & 2: s.walk(e, z, name + '/')
                else: s.files[name] = [e, z, lba * S + p]; s.taken.append((e, e + -(-z // S)))
            p += n
    def read(s, name): e, z, _ = s.files[name]; return s.at(e * S, z)
    def room(s, need):
        """first sector of a blank place clear of every file, else the end of the image"""
        t = sorted(s.taken); hi = 0; gaps = []
        for a, b in t:
            if a - hi >= need + 32: gaps.append((hi + 16, a - 16))
            hi = max(hi, b)
        for a, b in gaps:
            while b - a >= need:
                d = s.at(a * S, need * S)
                if d.count(0) == len(d): return a
                a += -(-(len(d.rstrip(b'\0'))) // S) + 1
        return s.end
    def write(s, name, data):
        e, z, rec = s.files[name]; need = -(-len(data) // S); old = -(-z // S)
        if need > old: e = s.room(need); s.taken.append((e, e + need))
        s.f.seek(e * S); s.f.write(data + bytes(-len(data) % S)); s.end = max(s.end, e + need); s.files[name] = [e, len(data), rec]
        s.f.seek(rec + 2); s.f.write(struct.pack('<I', e) + struct.pack('>I', e) + struct.pack('<I', len(data)) + struct.pack('>I', len(data)))
        s.f.seek(16 * S + 80); s.f.write(struct.pack('<I', s.end) + struct.pack('>I', s.end)); return e
def clone(a, b):
    """a copy that takes no time or space where the file system can do that"""
    for c in (['cp', '-c', a, b], ['cp', '--reflink=auto', a, b]):
        if subprocess.run(c, capture_output=True).returncode == 0: break
    else: shutil.copyfile(a, b)
    os.chmod(b, 0o644)
def main(a):
    spare = None
    if '--spare' in a: k = a.index('--spare'); spare = int(a[k + 1], 16); del a[k:k + 2]
    if len(a) < 3 or not all('=' in x for x in a[2:]): sys.exit(__doc__)
    src, out = a[:2]
    if os.path.exists(out): sys.exit(f'{out} exists: choose another name')
    new = {n: open(f, 'rb').read() for n, f in (x.split('=', 1) for x in a[2:])}; I = Iso(src)
    for n in new:
        if n not in I.files: sys.exit(f'no file called {n} on the disc')
    prog = re.search(rb'BOOT2\s*=\s*cdrom0:\\+([^;\s]+)', I.read('SYSTEM.CNF'))[1].decode().replace('\\', '/')
    if prog in new:
        b = bytearray(new[prog]); want = crc(I.read(prog))
        if spare is not None: o = offset(b, spare); struct.pack_into('<I', b, o, struct.unpack_from('<I', b, o)[0] ^ crc(b) ^ want); new[prog] = bytes(b)
        print(f'checksum {want:08X} -> {crc(new[prog]):08X}' + ('' if crc(new[prog]) == want else '   settings and patches need the new name'))
    tmp = f'{out}.{os.getpid()}.part'
    try:
        clone(src, tmp); J = Iso(tmp, True)
        for n, b in new.items(): e = J.files[n][0]; x = J.write(n, b); print(f'{n}: {I.files[n][1]:,} -> {len(b):,} bytes', '' if e == x else f'moved to sector {x:,}')
        J.f.close(); K = Iso(tmp)
        for n, b in new.items(): assert K.read(n) == b, n
        os.rename(tmp, out)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
if __name__ == '__main__': main(sys.argv[1:])
