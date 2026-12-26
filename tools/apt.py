"""Read EA "APT" menu movies (version 6: 'Apt Data:6').  python apt.py MOVIE CONST [tree|code|all]   prints the pieces and the script, in our own notation."""
import struct, sys
ONE = {0x00:'end',4:'nextFrame',5:'prevFrame',6:'play',7:'stop',9:'stopSounds',0x0a:'add',0x0b:'sub',0x0c:'mul',0x0d:'div',0x0e:'eq',0x0f:'lt',0x10:'and',0x11:'or',0x12:'not',0x13:'streq',0x14:'strlen',0x15:'substr',0x17:'pop',0x18:'int',0x1c:'getvar',0x1d:'setvar',0x20:'setTarget2',0x21:'concat',0x22:'getprop',0x23:'setprop',0x24:'clone',0x25:'removeSprite',0x26:'trace',0x30:'random',0x34:'getTimer',0x3a:'delete',0x3b:'delete2',0x3c:'deflocal=',0x3d:'callfunc',0x3e:'return',0x3f:'mod',0x40:'new',0x41:'deflocal',0x42:'array',0x43:'object',0x44:'typeof',0x45:'targetPath',0x46:'enumerate',0x47:'add2',0x48:'lt2',0x49:'eq2',0x4a:'tonum',0x4b:'tostr',0x4c:'dup',0x4d:'swap',0x4e:'getmember',0x4f:'setmember',0x50:'inc',0x51:'dec',0x52:'callmethod',0x53:'newmethod',0x54:'instanceof',0x55:'enumerate2',0x56:'this',0x58:'_global',0x59:'0',0x5a:'1',0x5b:'callfuncpop',0x5c:'callfunc!',0x5d:'callmethodpop',0x5e:'callmethod!',0x60:'band',0x61:'bor',0x62:'bxor',0x63:'shl',0x64:'shr',0x66:'===',0x67:'gt',0x69:'extends',0x70:'thisvar',0x71:'globalvar',0x72:'zerovar',0x73:'true',0x74:'false',0x75:'null',0x76:'undefined'}
CONSTB = {0xa2:'push',0xae:'var',0xaf:'.get',0xb0:'callfuncpop',0xb1:'callfunc',0xb2:'callmethodpop',0xb3:'callmethod'}
STR = {0xa1:'pushstr',0xa4:'getvar',0xa5:'getmember',0xa6:'setvar',0xa7:'setmember',0x8b:'setTarget',0x8c:'gotoLabel'}
class Apt:
    def __init__(s, d, c):
        s.d, s.c = d, c; s.movie, n, p = struct.unpack_from('<3I', c, 0x14); s.const = []
        for i in range(n):
            t, v = struct.unpack_from('<2I', c, p + 8 * i); s.const.append(repr(s.str(v, c)) if t == 1 else str(v) if t in (4, 7) else f'reg{v}' if t == 4 else str(struct.unpack('<f', struct.pack('<I', v))[0]) if t == 6 else f'<{t}:{v}>')
        s.pool = []; s.nchar, s.chars = s.u(s.movie + 0x14, 2)
    def u(s, a, n=1): r = struct.unpack_from(f'<{n}I', s.d, a); return r if n > 1 else r[0]
    def f(s, a, n=1): r = struct.unpack_from(f'<{n}f', s.d, a); return r if n > 1 else r[0]
    def str(s, a, b=None): b = b or s.d; return b[a:b.index(0, a)].decode('latin1') if a else ''
    def code(s, a, end=None, ind=4, out=print, labels=None):
        d = s.d; P = ' ' * ind; start = a; ends = []
        while end is None or a < end:
            o = d[a]; at = a; a += 1; al = lambda x: (x + 3) & ~3
            if o == 0: out(f'{P}{at:x} end'); break
            if o in ONE: out(f'{P}{at:x} {ONE[o]}'); continue
            if o in CONSTB: k = s.pool[d[a]] if d[a] < len(s.pool) else f'c{d[a]}'; a += 1; out(f'{P}{at:x} {CONSTB[o]} {k}'); continue
            if o == 0xb5: out(f'{P}{at:x} push {d[a]}'); a += 1; continue
            if o == 0xb6: out(f'{P}{at:x} push {struct.unpack_from("<H", d, a)[0]}'); a += 2; continue
            if o == 0xb4: a = al(a) if 0 else a; out(f'{P}{at:x} push {struct.unpack_from("<f", d, a)[0]}'); a += 4; continue
            if o == 0xa3: k = struct.unpack_from('<H', d, a)[0]; a += 2; out(f'{P}{at:x} push {s.pool[k]}'); continue
            if o == 0xb7: out(f'{P}{at:x} push {struct.unpack_from("<i", d, a)[0]}'); a += 4; continue
            if o == 0xb9: out(f'{P}{at:x} reg {d[a]}'); a += 1; continue
            a = al(a)
            if o == 0x88:
                n, p = s.u(a, 2); a += 8; s.pool = [s.const[x] for x in struct.unpack_from(f'<{n}I', d, p)]; out(f'{P}{at:x} pool {n}')
            elif o in STR: out(f'{P}{at:x} {STR[o]} {s.str(s.u(a))!r}'); a += 4
            elif o in (0x99, 0x9d, 0xb8): v = struct.unpack_from('<i', d, a)[0]; a += 4; out(f'{P}{at:x} {dict([(0x99,"jump"),(0x9d,"iftrue"),(0xb8,"iffalse")])[o]} -> {a + v:x}')
            elif o == 0x81: out(f'{P}{at:x} gotoFrame {s.u(a)}'); a += 4
            elif o == 0x87: out(f'{P}{at:x} storereg {s.u(a)}'); a += 4
            elif o == 0x9f: out(f'{P}{at:x} gotoFrame2 {s.u(a)}'); a += 4
            elif o == 0x83: x = s.u(a, 2); a += 8; out(f'{P}{at:x} getURL {s.str(x[0])!r} {s.str(x[1])!r}')
            elif o == 0x9a: out(f'{P}{at:x} getURL2 {s.u(a)}'); a += 4
            elif o == 0x96:
                n, p = s.u(a, 2); a += 8; v = [s.const[x] if x < len(s.const) else x for x in struct.unpack_from(f'<{n}I', d, p)]; out(f'{P}{at:x} push {", ".join(map(str, v))}')
            elif o == 0x8e:
                nm, np, fl, pp, size = s.u(a, 5); a += 28; pr = [(s.u(pp + 8 * i), s.str(s.u(pp + 8 * i + 4))) for i in range(np)]
                out(f'{P}{at:x} function2 {s.str(nm)!r} args {pr} regs {fl & 255} flags {fl >> 8:x} size {size:x} -> {a + size:x}'); s.code(a, a + size, ind + 3, out); a += size
            elif o == 0x9b:
                nm, np, pp, size = s.u(a, 4); a += 24; pr = [s.str(s.u(pp + 4 * i)) for i in range(np)]
                out(f'{P}{at:x} function {s.str(nm)!r} args {pr} size {size:x} -> {a + size:x}'); s.code(a, a + size, ind + 3, out); a += size
            else: out(f'{P}{at:x} ??? {o:02x}  {d[at:at + 16].hex()}'); break
    def item(s, p, ind, code):
        P = ' ' * ind; t = s.u(p)
        if t == 1:
            print(f'{P}action @{s.u(p + 4):x}')
            if code: s.code(s.u(p + 4), None, ind + 3)
        elif t == 2: print(f'{P}label {s.str(s.u(p + 4))!r}')
        elif t == 3:
            fl, dep, ch = struct.unpack_from('<Iii', s.d, p + 4); m = s.f(p + 16, 6); mul, add = s.u(p + 40, 2); rat = s.f(p + 48); nm, clip, ca = s.u(p + 52, 3)
            print(f'{P}place @{p:x} fl {fl:x} depth {dep}' + (f' char {ch}' if fl & 2 else '') + (f' m [{" ".join(f"{x:.4g}" for x in m)}]' if fl & 4 else '') + (f' col {mul:08x}/{add:08x}' if fl & 8 else '') + (f' name {s.str(nm)!r}' if fl & 32 else '') + (f' clip {clip}' if fl & 64 else '') + (f' acts {ca:x}' if fl & 128 else ''))
            if fl & 128 and code:
                n, q = s.u(ca, 2)
                for i in range(n): e = s.u(q + 12 * i, 3); print(f'{P}   on {e[0]:x} key {e[1]}'); s.code(e[2], None, ind + 6)
        elif t == 4: print(f'{P}remove depth {s.u(p + 4)}')
        elif t == 8:
            print(f'{P}init sprite {s.u(p + 4)} @{s.u(p + 8):x}')
            if code: s.code(s.u(p + 8), None, ind + 3)
        else: print(f'{P}item {t} {s.u(p + 4, 3)}')
    def frames(s, n, p, ind, code):
        for i in range(n):
            k, q = s.u(p + 8 * i, 2); print(f'{" " * ind}frame {i} ({k})'); [s.item(s.u(q + 4 * j), ind + 2, code) for j in range(k)]
    def dump(s, code=True):
        M = s.movie; w = s.u(M, 16); print('movie', [hex(x) for x in w]); ni, pi, ne, pe = s.u(M + 0x28, 4)
        imp = {s.u(pi + 16 * i + 8): (s.str(s.u(pi + 16 * i)), s.str(s.u(pi + 16 * i + 4))) for i in range(ni)}
        for i in range(ne): print('export', s.str(s.u(pe + 8 * i)), s.u(pe + 8 * i + 4))
        for i in range(s.nchar):
            c = s.u(s.chars + 4 * i)
            if not c: print(f'#{i} import', imp.get(i)); continue
            t = s.u(c)
            if t == 9: print(f'#{i} movie'); s.frames(*s.u(c + 8, 2), 2, code)
            elif t == 5: print(f'#{i} sprite @{c:x}'); s.frames(*s.u(c + 8, 2), 2, code)
            elif t == 1: print(f'#{i} shape box {[round(x, 1) for x in s.f(c + 8, 4)]} geo {s.u(c + 24)}')
            elif t == 2: x = s.u(c + 24, 9); print(f'#{i} text box {[round(v, 1) for v in s.f(c + 8, 4)]} font {x[0]} align {x[1]} color {x[2]:08x} size {s.f(c + 36):.4g} flags {x[4:7]} text {s.str(x[7])!r} var {s.str(x[8])!r}')
            elif t == 7: print(f'#{i} image tex {s.u(c + 8)}')
            elif t == 3: print(f'#{i} font {s.str(s.u(c + 8))!r} {s.u(c + 12, 2)}')
            elif t == 4: print(f'#{i} button @{c:x} {[hex(x) for x in s.u(c + 8, 12)]}')
            else: print(f'#{i} type {t} @{c:x} {[hex(x) for x in s.u(c + 8, 8)]}')
if __name__ == '__main__': Apt(*(open(x, 'rb').read() for x in sys.argv[1:3])).dump((sys.argv + ['all'])[3] != 'tree')
