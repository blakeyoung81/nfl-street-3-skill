#!/usr/bin/env python3
"""Talk to a running TEST copy of PCSX2 or ARMSX2 through its PINE socket. One client at a time.

  pine.py SOCKET status
  pine.py SOCKET read  ADDRESS BYTES          hex view of memory
  pine.py SOCKET dump  OUT                    all 32 MB of memory
  pine.py SOCKET write ADDRESS WORD...        data only: writing over code kills the emulator
  pine.py SOCKET wait  TEXT [seconds]         until TEXT is somewhere in memory
  pine.py SOCKET shot  OUT.png STATES_FOLDER  picture, taken through save slot 9

SOCKET is <TMPDIR of the emulator>/pcsx2.sock (slot 28011) or pcsx2.sock.PORT. Also usable as a module: Pine(path)."""
import fcntl, glob, os, socket, struct, sys, time, zipfile

class Pine:
    # PCSX2 on a Mac dies if a client asks something while another is connected and then gives up. So a second client is
    # refused here, and the first question has no time limit. After one answer, hanging up is safe.
    def __init__(s, path):
        s.lock = open(path + '.lock', 'w'); s.s = socket.socket(socket.AF_UNIX)
        try: fcntl.flock(s.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: raise ConnectionError(f'another program is already using {path}') from None
        s.s.connect(path)
    def get(s, n):
        b = b''
        while len(b) < n:
            c = s.s.recv(n - len(b))
            if not c: raise ConnectionError('the emulator closed the connection')
            b += c
        return b
    def tx(s, m):
        s.s.sendall(struct.pack('<I', len(m) + 4) + m); r = s.get(struct.unpack('<I', s.get(4))[0] - 4); s.s.settimeout(20)
        if r[0]: raise RuntimeError('the emulator refused the request (no game running?)')
        return r[1:]
    def status(s): return ('running', 'paused', 'stopped')[struct.unpack('<I', s.tx(b'\x0f'))[0]]
    def read(s, a, n):
        a0 = a & ~7; n0 = n + a - a0; out = b''
        for o in range(0, n0, 32000): k = min(4000, (n0 - o + 7) // 8); out += s.tx(b''.join(struct.pack('<BI', 3, a0 + o + 8 * i) for i in range(k)))
        return out[a - a0:a - a0 + n]
    def write(s, a, *v): s.tx(b''.join(struct.pack('<BII', 6, a + 4 * i, x & 0xffffffff) for i, x in enumerate(v)))
    def wait(s, t, secs=60):
        end = time.time() + secs
        while time.time() < end:
            p = s.read(0x80000, 0x1f80000).find(t)
            if p >= 0: return p + 0x80000
            time.sleep(.5)
        raise TimeoutError(f'{t!r} did not appear in {secs} seconds')
    def shot(s, out, states):
        if s.status() != 'running': raise RuntimeError('the game is not running')
        old = {f: os.path.getmtime(f) for f in glob.glob(states + '/*.09.p2s')}; s.tx(struct.pack('<BB', 9, 9))
        for _ in range(150):
            time.sleep(.1)
            for f in glob.glob(states + '/*.09.p2s'):
                if old.get(f) != os.path.getmtime(f):
                    try: open(out, 'wb').write(zipfile.ZipFile(f).read('Screenshot.png')); return out
                    except (zipfile.BadZipFile, KeyError, EOFError): pass      # still being written
        raise TimeoutError('no picture after 15 seconds')

if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    p = Pine(a[0]); c = a[1]
    if c == 'status': print(p.status())
    elif c == 'read':
        x = int(a[2], 16); b = p.read(x, int(a[3], 0))
        for i in range(0, len(b), 16): r = b[i:i + 16]; print(f'{x + i:08x}  {r.hex(" "):47}  {"".join(chr(k) if 32 <= k < 127 else "." for k in r)}')
    elif c == 'dump': open(a[2], 'wb').write(p.read(0, 1 << 25)); print(a[2])
    elif c == 'write': p.write(int(a[2], 16), *(int(v, 16) for v in a[3:]))
    elif c == 'wait': print(hex(p.wait(a[2].encode('latin1'), float(a[3]) if len(a) > 3 else 60)))
    elif c == 'shot': print(p.shot(a[2], a[3]))
    else: sys.exit(__doc__)
