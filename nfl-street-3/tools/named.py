"""Add pictures and models to PLATEX, PLAFACE, PLARHAIR, PLAHAIR or PLAHAT under real names, so the game finds them by itself.

    from named import append
    new_file, numbers = append(file_bytes, [('PLATEX_GBSTAR_TORSO', picture_bytes), ...])

file_bytes is the archive as it stands now, so several threads can add one after the other. Names may be in any case; they must be new, without spaces.
numbers are the entry numbers, always consecutive and in the order given. Existing entries keep their numbers and bytes. The name table grows when it is full:
the loader (0x3e85f8 in the file, 0x3e8b98 in memory, code read, not yet seen in a running game) walks the parts by their stored sizes and takes memory for as many entries as the header says.
Limits checked here: 65535 entries, and 39 letters for a PLATEX name (the game cuts longer ones off at 0x34ecb8).
A player with PRTY 0 or 2 is looked up as player_name(first, last): PLATEX_FACE_x, HEAD_MODEL_x_2700, HAIR_MODEL_x_2700 / _1500 / xHAT_2700 / xHAT_1500."""
import pathlib, struct, sys
R = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(R)]
from terf import Terf
from huff import pack, unpack
def up(n, a): return (n + a - 1) // a * a
def key(name, m):
    """The game's own name number (0x3ee3b0)."""
    v = 0
    for c in name.upper().encode('ascii'): v = (v * m + c) & 0xffffffff
    return v
def player_name(first, last): return ''.join(c for c in (last[:15] + first[:13]).upper() if 'A' <= c <= 'Z')[:27]
def table(t):
    h = t.ch['HSH1'][0]; kind, a, b, m = struct.unpack_from('<4I', t.b, h + 8); assert (kind, a, b) == (1, 4, 4), 'another kind of name table'
    return m, list(struct.unpack_from(f'<{t.n}I', t.b, h + 0x18))
def find(t, name): m, L = table(t); k = key(name, m); return L.index(k) if k in L else None
def read(t, i): r = t.raw(i); return unpack(r, t.comp[i][1])[0] if t.comp[i][0] == 5 else r
def append(b, items):
    t = Terf(bytes(b)); A = t.align; m, old = table(t); have = set(old); keys = []; items = list(items)
    if 'COMP' not in t.ch: raise ValueError('this archive has no COMP table')
    if t.n + len(items) > 65535: raise ValueError(f'{t.n} + {len(items)} entries: 65535 is the most an archive holds')
    for name, blob in items:
        if not name or ' ' in name: raise ValueError(f'{name!r}: the game cuts a name at the first space')
        if name.upper().startswith('PLATEX_') and len(name) > 39: raise ValueError(f'{name}: longer than 39 letters')
        k = key(name, m)
        if k in have: raise ValueError(f'{name}: already in the archive, or shares its number with another name')
        have.add(k); keys.append(k)
    data = bytearray(t.b[t.data:]); data += bytes(-len(data) % A); ent = list(t.ent); comp = list(t.comp); at = {}
    for _, blob in items:
        blob = bytes(blob)
        if blob not in at:
            c = pack(blob); k = (5, len(blob)) if len(c) < len(blob) else (0, len(blob)); c = c if k[0] else blob
            at[blob] = ((len(data), len(c)), k); data += c + bytes(-len(c) % A)
        ent.append(at[blob][0]); comp.append(at[blob][1])
    n = len(ent); struct.pack_into('<I', data, 4, len(data)); head = bytearray(t.b[:t.hdr]); struct.pack_into('<H', head, 14, n)
    def chunk(tag, body): z = up(8 + len(body), A); return tag + struct.pack('<I', z) + body + bytes(z - 8 - len(body))
    pairs = lambda L: b''.join(struct.pack('<II', *x) for x in L); h = t.ch['HSH1'][0]
    body = {'HSH1': t.b[h + 8:h + 0x18] + struct.pack(f'<{n}I', *old, *keys), 'DIR1': pairs(ent), 'COMP': pairs(comp)}
    if set(t.ch) != set(body) | {'DATA'}: raise ValueError(f'unknown parts {list(t.ch)}')
    out = bytes(head) + b''.join(chunk(k.encode(), body[k]) for k in t.ch if k != 'DATA') + bytes(data)
    q = Terf(out); assert q.n == n and all(q.raw(i) == t.raw(i) and q.comp[i] == t.comp[i] for i in range(t.n)), 'an old entry changed'
    for i, (name, blob) in enumerate(items): assert find(q, name) == t.n + i and read(q, t.n + i) == bytes(blob), name
    return out, list(range(t.n, n))
if __name__ == '__main__':
    from iso import original
    for a in ('PLATEX', 'PLAFACE', 'PLARHAIR', 'PLAHAT'):
        b = original(f'DATA/{a}.DAT'); t = Terf(b); x = read(t, 5); new, L = append(b, [(f'{a}_TEST_{i}', x + bytes([i & 255, i >> 8])) for i in range(12)]); new, L2 = append(new, [(f'{a}_MORE_{i}', x) for i in range(300)])
        q = Terf(new); print(a, t.n, '->', q.n, L, L2[0], L2[-1], 'name table', t.ch['HSH1'][1], '->', q.ch['HSH1'][1], 'tables now', q.data, 'bytes, were', t.data)
        for bad in ([(f'{a}_test_3', x)], [('A B', x)], [('X1', x), ('x1', x)]):
            try: append(new, bad); print('NOT REFUSED', bad[0][0])
            except ValueError as e: print('  refused:', e)
