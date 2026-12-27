#!/usr/bin/env python3
"""Search a program that ghidra.sh has decompiled by what its functions touch.

  codemap.py NAME fn ADDRESS...    one line each: size, callers, calls, database tables, text, tables that point to it
  codemap.py NAME tag WORD         functions that use a four-letter name (database table, column, message), either byte order
  codemap.py NAME text REGEX       functions that use matching text
  codemap.py NAME global ADDRESS   functions that read (r) or write (w) a global
  codemap.py NAME near ADDRESS [N] N functions either side, one line each (functions from one source file sit together)
  codemap.py NAME path A B         shortest call chain from A to B
  codemap.py NAME tree A [DEPTH]   what A calls
  codemap.py NAME up A [DEPTH]     who calls A
  codemap.py NAME c ADDRESS[-END]...   the C, squeezed: no declarations or casts, one line per short block, known names filled in
  codemap.py NAME parts            parts of the program by address, with how many functions each has. The list is yours to write:
                                   $PS2_TOOLS/work/NAME/parts.tsv (nfl-street-3/ghidra/parts.tsv shows the form)
  codemap.py NAME top [N]          most-called functions without a name

The index is built on first use from $PS2_TOOLS/work/NAME/all.c and rebuilt when that changes (a few seconds).
The program must be beside it or in work/ (PS2_PROGRAM overrides). Stays outside git: it is made from game code.
"""
import sys, os, re, pickle, struct, bisect, collections
T = os.environ.get('PS2_TOOLS') or os.path.expanduser('~/ps2-tools')
def elf(path):
    b = open(path, 'rb').read(); ph, n = struct.unpack_from('<I', b, 28)[0], struct.unpack_from('<H', b, 44)[0]; S = []
    for i in range(n):
        ty, off, va, _, fs, ms = struct.unpack_from('<6I', b, ph + 32 * i)
        if ty == 1: S.append((va, off, fs))
    return b, S
def build(name):
    W = f'{T}/work/{name}'; src = W + '/all.c'; idx = W + '/index.pkl'
    if os.path.exists(idx) and os.path.getmtime(idx) > max(os.path.getmtime(src), os.path.getmtime(__file__)): return pickle.load(open(idx, 'rb'))
    prog = os.environ.get('PS2_PROGRAM') or next(f'{T}/work/{x}' for x in sorted(os.listdir(T + '/work')) if re.match(r'S[A-Z]{3}_\d', x))
    b, S = elf(prog)
    F = {}; order = []
    t = open(src).read(); parts = re.split(r'^// ==== (.+?) @ ([0-9a-f]+) ====$', t, flags=re.M)
    for i in range(1, len(parts), 3):
        a = int(parts[i + 1], 16); F[a] = dict(name=parts[i], code=parts[i + 2], calls=set(), by=set(), tags=set(), text=set(), ptr=[], gr=set(), gw=set()); order.append(a)
    order.sort(); byname = {f['name']: a for a, f in F.items()}
    size = {}
    for l in open(W + '/functions.tsv'):
        a, _, z = l.split('\t')
        if re.fullmatch('[0-9a-f]+', a): size[int(a, 16)] = int(z)
    def rd(v):
        for va, off, fs in S:
            if va <= v < va + fs: return off + v - va
    for a, f in F.items():
        f['size'] = size.get(a, 0); c = f['code']
        for w in set(re.findall(r'\b([A-Za-z_]\w*)\b', c)):
            if w in byname and byname[w] != a: f['calls'].add(byname[w])
        for m in re.finditer(r'0x([0-9a-f]{8})\b', c):
            x = int(m[1], 16).to_bytes(4, 'big')
            if all(48 <= k <= 57 or 65 <= k <= 90 or 97 <= k <= 122 for k in x): f['tags'].add(x.decode()[::-1])
        for m in re.finditer(r'\bs_\w*?_([0-9a-f]{8})\b', c):
            o = rd(int(m[1], 16))
            if o is not None: f['text'].add((int(m[1], 16), b[o:b.index(b'\0', o)][:300].decode('latin1')))
        for m in re.finditer(r'"((?:[^"\\]|\\.)+)"', c): f['text'].add((0, m[1]))
        for m in re.finditer(r'\b0x([0-9a-f]{6})\b', c):   # text passed by plain address, such as database queries
            o = rd(int(m[1], 16))
            if o is not None and o < len(b):
                e = b.find(b'\0', o, o + 600)
                if e - o > 5 and all(k in (9, 10, 13) or 32 <= k < 127 or 0x80 <= k < 0x90 for k in b[o:e]) and (o == 0 or b[o - 1] == 0): f['text'].add((int(m[1], 16), b[o:e].decode('latin1')))
        for m in re.finditer(r'\b_?(?:DAT|PTR|g|[a-z]*RAM|FLOAT|UNK|LAB)_(?:\w*_)?([0-9a-f]{8})\b(\s*=(?!=))?', c):
            (f['gw'] if m[2] else f['gr']).add(int(m[1], 16))
    for a, f in F.items():
        for x in f['calls']: F[x]['by'].add(a)
    for va, off, fs in S:
        for i in range(0, fs - 3, 4):
            w = struct.unpack_from('<I', b, off + i)[0]
            if w in F: F[w]['ptr'].append(va + i)
    r = dict(F=F, order=order, byname=byname); pickle.dump(r, open(idx, 'wb')); return r
def squeeze(c):
    L = []
    for l in c.split('\n'):
        s = l.rstrip()
        if not s.strip() or re.match(r'  (?:unsigned |const )?(?:void|bool|byte|sbyte|char|short|ushort|int|uint|long|ulong|float|double|code|undefined\d*|\w+)\s*(?:\(?\*+)?\s*\(?\*?\w+\)?\s*(?:\[\d+\]\s*)*;$', s) and 'return' not in s: continue
        L.append(s)
    c = '\n'.join(L)
    for _ in range(3): c = re.sub(r'\((?:undefined\d*|uint|int|char|byte|short|ushort|long|ulong|float|code|sbyte|undefined) \*+\)', '', c)
    c = re.sub(r'\((?:undefined\d*|uint|int|ulong|long|undefined)\)(?=[\w(*&])', '', c)
    c = re.sub(r'\bFUN_00([0-9a-f]{6})', r'f\1', c); c = re.sub(r'\b_?DAT_00([0-9a-f]{6})', r'g\1', c); c = re.sub(r'\bparam_(\d)', r'a\1', c); c = re.sub(r'\b([a-z]+)Var(\d+)', r'\1\2', c)
    c = re.sub(r'\*\((\w+) \+ (0x[0-9a-f]+|\d+)\)', r'\1[+\2]', c); c = re.sub(r'\bundefined\d* ', '', c)
    def four(m):
        x = int(m[1], 16).to_bytes(4, 'little')
        return "'" + x.decode() + "'" if all(48 <= k <= 57 or 65 <= k <= 90 or 97 <= k <= 122 for k in x) else m[0]
    c = re.sub(r'0x([0-9a-f]{8})\b', four, c)
    def flt(m):
        v = struct.unpack('<f', struct.pack('<I', int(m[1], 16)))[0]
        return f'{v:.6g}f' if 1e-4 < abs(v) < 1e6 else m[0]
    c = re.sub(r'0x([34bc][0-9a-f]{7})\b', flt, c)
    c = re.sub(r'\{\n\s*(.*;)\n\s*\}', r'{ \1 }', c); c = re.sub(r'\)\n\{', ') {', c); c = re.sub(r'\)\n\s+\{', ') {', c); c = re.sub(r'\n\s*\{', ' {', c); c = re.sub(r'\}\n\s*else', '} else', c); c = re.sub(r'(  )+', lambda m: ' ' * (len(m[0]) // 2), c)
    return c.strip()
def main():
    a = sys.argv[1:]
    if len(a) < 2: print(__doc__); return
    R = build(a[0]); F, order, byname = R['F'], R['order'], R['byname']; a0, cmd, a = a[0], a[1], a[2:]
    def at(q):
        if q in byname: return byname[q]
        x = int(q, 16); return order[bisect.bisect(order, x) - 1]
    def sh(x): f = F[x]; return f['name'] if not f['name'].startswith('FUN_') else f'{x:06x}'
    q = [f'{T}/work/{a0}/parts.tsv'] + ([os.path.dirname(os.path.realpath(__file__)) + '/../../nfl-street-3/ghidra/parts.tsv'] if a0 == 'nfl3' else []); q = next((x for x in q if os.path.exists(x)), None); P = [l.rstrip('\n').split('\t') for l in open(q)] if q else []
    PA = [int(p[0], 16) for p in P]
    def part(x): i = bisect.bisect(PA, x) - 1; return P[i][1] if i >= 0 else '?'
    def line(x, full=False):
        f = F[x]; k = 99 if full else 5
        s = f"{x:06x} {f['name'] if not f['name'].startswith('FUN_') else '-':24} {f['size']:5}b by {len(f['by']):3} calls {len(f['calls']):3}"
        if f['tags']: s += ' | tags ' + ' '.join(sorted(f['tags'])[:40 if full else 8])
        if f['text']: s += ' | text ' + ' / '.join(repr(t[:60]) for _, t in sorted(f['text'])[:k])
        if f['ptr']: s += ' | in tables ' + ' '.join(f'{p:x}' for p in f['ptr'][:k])
        if full and P: s += '\n    part: ' + part(x)
        if full: s += '\n    called by ' + ' '.join(sh(y) for y in sorted(f['by'])[:40]) + '\n    calls ' + ' '.join(sh(y) for y in sorted(f['calls'])[:60])
        return s
    if cmd == 'fn': [print(line(at(q), True)) for q in a]
    elif cmd == 'c':
        for q in a:
            if '-' in q: s, e = (int(v, 16) for v in q.split('-')); X = [x for x in order if s <= x <= e]
            else: X = [at(q)]
            for x in X: print(f'// {x:06x}'); print(squeeze(F[x]['code']))
    elif cmd == 'tag': [print(line(x)) for x in order if a[0] in F[x]['tags'] or a[0][::-1] in F[x]['tags']]
    elif cmd == 'text': r = re.compile(a[0], re.I); [print(line(x)) for x in order if any(r.search(t) for _, t in F[x]['text'])]
    elif cmd == 'global':
        g = int(a[0], 16); [print('w' if g in F[x]['gw'] else 'r', line(x)) for x in order if g in F[x]['gr'] or g in F[x]['gw']]
    elif cmd == 'near':
        i = order.index(at(a[0])); n = int(a[1]) if len(a) > 1 else 12; [print('>' if j == i else ' ', line(order[j])) for j in range(max(0, i - n), min(len(order), i + n + 1))]
    elif cmd == 'path':
        s, e = at(a[0]), at(a[1]); P = {s: None}; q = collections.deque([s])
        while q and e not in P:
            x = q.popleft()
            for y in F[x]['calls']:
                if y not in P: P[y] = x; q.append(y)
        o = []; x = e if e in P else None
        while x is not None: o.append(sh(x)); x = P[x]
        print(' > '.join(o[::-1]) or 'no chain')
    elif cmd in ('tree', 'up'):
        k = 'calls' if cmd == 'tree' else 'by'; D = int(a[1]) if len(a) > 1 else 2; seen = set()
        def go(x, d):
            print('  ' * d + line(x)[:170]); 
            if x in seen or d >= D: return
            seen.add(x); [go(y, d + 1) for y in sorted(F[x][k])]
        go(at(a[0]), 0)
    elif cmd == 'parts':
        for v, k in zip(PA, P): print(f"{v:06x} {sum(1 for x in order if part(x) == k[1] and x >= v):5} {k[1]}")
    elif cmd == 'top':
        n = int(a[0]) if a else 40; [print(line(x)) for x in sorted((x for x in order if F[x]['name'].startswith('FUN_')), key=lambda x: -len(F[x]['by']))[:n]]
    else: print(__doc__)
if __name__ == '__main__': main()
