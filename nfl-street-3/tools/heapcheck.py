"""How much memory the running game has left, read from a save state (no emulator needed).  Python 3.14: heapcheck.py STATE.p2s ...
Every block has 16 bytes in front: previous block, flags (0x1000c used, 0xc free), heap record 0x672f90, next block. The record's word at +0x2c is the free total.
Field shapes stay in this heap for the whole match, their pictures do not. A match that went on had 327 KB free, largest 265 KB; one whose play menu never came had 137 KB, largest 57 KB."""
import struct, sys, zipfile
for p in sys.argv[1:]:
    M = zipfile.ZipFile(p).read('eeMemory.bin'); a = M.find(b'SMF\0\x04\x06', 0x640000) - 16; used = 0; free = []; field = 0
    while 0 < a < len(M) - 16:
        _, f, h, n = struct.unpack_from('<4I', M, a)
        if n <= a or h != 0x672f90: break
        z = n - a; free += [z] if f == 0xc else []; used += z * (f != 0xc); t = M[a + 24:a + 40]; field += z * (M[a + 16:a + 20] == b'SMF\0' and t.startswith((b'rField', b'FieldPass'))); a = n
    print(p.split('/')[-1], '| free', sum(free), '| largest', max(free or [0]), '| game says', struct.unpack_from('<I', M, 0x672f90 + 0x2c)[0], '| field shapes', field)
