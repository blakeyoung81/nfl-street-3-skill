"""How much match memory a field's shapes take: every part of it without its pictures. Shapes stay in memory for the whole match, pictures do not.
fieldsize.py [DISC.iso] [field number ...]       original fields 0 to 9 by their menu number; 10 and up are added fields, nine entries each from 117"""
import struct, sys
FIRST = [0, 9, 27, 54, 63, 18, 45, 36, 72, 81]      # first entry in ENVRNMT: not in the order of the field numbers
NAME = 'Florida,Washington,Michigan,Colorado,California,Georgia,Illinois,New York,Ohio,Texas'.split(',')
def shapes(b):
    if b[:4] != b'SMF\0': return 0
    t = struct.unpack_from('<9I', b, 0x24)[2]; n, = struct.unpack_from('<I', b, t); return len(b) - sum(16 + struct.unpack_from('<I', b, x + 12)[0] for x in struct.unpack_from(f'<{n}I', b, t + 4))
def main(a):
    from huff import unpack; from iso import Iso, SRC; from terf import Terf
    disc = a.pop(0) if a and not a[0].isdigit() else SRC; T = Terf(Iso(disc, ro=True).read('DATA/ENVRNMT.DAT'))
    def part(i): r = T.raw(i); return unpack(r, T.comp[i][1])[0] if T.comp and T.comp[i][0] == 5 else r
    for f in map(int, a or range(10 + (T.n - 117) // 9)): b = FIRST[f] if f < 10 else 117 + 9 * (f - 10); S = [shapes(part(b + k)) for k in range(9)]; print(f'{f:2} {NAME[f] if f < 10 else "added":11} {sum(S):9,}  ', *S)
if __name__ == '__main__': main(sys.argv[1:])
