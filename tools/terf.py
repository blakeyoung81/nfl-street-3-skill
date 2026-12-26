"""Read EA Tiburon TERF archives and QL01 preload packs (NFL Street 3, PS2)."""
import struct
class Terf:
    def __init__(s, path):
        s.b = b = open(path, 'rb').read() if isinstance(path, str) else path
        assert b[:4] == b'TERF'
        s.hdr, = struct.unpack_from('<I', b, 4); s.align, s.n = struct.unpack_from('<HH', b, 12)
        p = s.hdr; s.ch = {}
        while True:
            t, sz = struct.unpack_from('<4sI', b, p); s.ch[t.decode()] = (p, sz)
            if t == b'DATA' or sz == 0: break
            p += sz
        d = s.ch['DIR1'][0]; s.data = s.ch['DATA'][0]
        s.ent = [struct.unpack_from('<II', b, d + 8 + 8 * i) for i in range(s.n)]
        c = s.ch.get('COMP'); s.comp = [struct.unpack_from('<II', b, c[0] + 8 + 8 * i) for i in range(s.n)] if c else [(0, 0)] * s.n
    def raw(s, i): o, z = s.ent[i]; return s.b[s.data + o:s.data + o + z]
    def rebuild(s, items):
        """Same archive with items = [((type, rawsize), bytes)] per entry."""
        A = s.align; first = min(o for o, z in s.ent); data = bytearray(s.b[s.data:s.data + first]); order = sorted(range(s.n), key=lambda i: (s.ent[i][0], i)); E = [None] * s.n; shared = {}
        for i in order:
            c, b = items[i]
            if s.ent[i] in shared and s.ent[i][1] and items[shared[s.ent[i]]][1] == b: E[i] = E[shared[s.ent[i]]]; continue
            shared[s.ent[i]] = i; data += bytes(-len(data) % A); E[i] = (len(data), len(b)); data += b
        data += bytes(-len(data) % A); head = bytearray(s.b[:s.data])
        for i in range(s.n):
            struct.pack_into('<II', head, s.ch['DIR1'][0] + 8 + 8 * i, *E[i])
            if 'COMP' in s.ch: struct.pack_into('<II', head, s.ch['COMP'][0] + 8 + 8 * i, *items[i][0])
        struct.pack_into('<I', data, 4, len(data)); return bytes(head) + bytes(data)
class Qkl:
    def __init__(s, path):
        s.b = b = open(path, 'rb').read() if isinstance(path, str) else path; s.files = []; s.ch = {}
        p, tot = struct.unpack_from('<II', b, 4); end = tot
        while p < tot:
            t, sz = struct.unpack_from('<4sI', b, p); s.ch[t] = (p, sz); p += sz
            if sz == 0: break
        p, _ = s.ch[b'FILS']; n, = struct.unpack_from('<I', b, p + 8)
        s.files = [b[p + 12 + 48 * i:p + 60 + 48 * i].split(b'\0')[0].decode() for i in range(n)]
        p, _ = s.ch[b'DTLS']; n, = struct.unpack_from('<I', b, p + 8)
        s.ent = [struct.unpack_from('<HHII', b, p + 12 + 12 * i) for i in range(n)]
