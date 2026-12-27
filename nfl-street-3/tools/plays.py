"""Print the game's plays: who does what, step by step.
plays.py            offensive plays        plays.py 8        defensive plays        plays.py 9 "Go Long"        one play
A step is a player state (first byte) and its three values; the state table is in references/rules.md.
Reads the original disc only. Its output is game data: keep it out of git."""
import sys, collections
import dbdump as D
NAME = {0x01: 'run with ball', 0x02: 'chase ball', 0x03: 'go to', 0x12: 'pass', 0x13: 'route', 0x14: 'cut', 0x15: 'get open', 0x16: 'cover man', 0x19: 'pitch', 0x1a: 'hand off',
        0x1b: 'take handoff', 0x1e: 'rush', 0x1f: 'pass block', 0x21: 'run block', 0x28: 'zone', 0x2f: 'lead block', 0x30: 'wait', 0x33: 'wait', 0x34: 'wait for the ball', 0x44: 'go catch pitch', 0x55: 'read play',
        0x5a: 'option take', 0x5b: 'option give', 0x5c: 'zone'}
def load(i=9):
    r = next(r for n, r in D.dbs() if n == f'IGDATA:{i}'); d = D.DB(bytearray(r)); T = {t: D.rows(d, t) for t in ('PLYL', 'PLYS', 'PSAL', 'SETP', 'SETL')}
    P = collections.defaultdict(list)
    for x in sorted(T['PSAL'], key=lambda x: (x['PSAL'], x['step'])): P[x['PSAL']].append((x['code'], x['val1'], x['val2'], x['val3']))
    return T, P
def step(c, a, b, e):
    if c in (3, 4, 0x13, 0x44): return f'{NAME.get(c, f"{c:02x}")} {a / 8:.1f}yd {(b & 127) * 360 / 128:.0f}deg {e / 255:.0%}'
    return f'{NAME.get(c, f"{c:02x}")}' + ('' if c == 255 else f' ' + ('fake ' if c == 0x1a and b & 1 else '') + f'{a},{b},{e}')
if __name__ == '__main__':
    i = int(sys.argv[1]) if len(sys.argv) > 1 else 9; want = sys.argv[2].lower() if len(sys.argv) > 2 else ''
    T, P = load(i); pos = {(x['SETL'], x['poso']): x['EPos'] for x in T['SETP']}; S = {x['SETL']: x['name'] for x in T['SETL']}
    for p in T['PLYL']:
        if want not in p['name'].lower(): continue
        print(f"\n{p['name']}  (play {p['PLYL']}, set {p['SETL']} {S.get(p['SETL'])}, type {p['PLYT']})")
        for x in sorted((x for x in T['PLYS'] if x['PLYL'] == p['PLYL']), key=lambda x: x['poso']):
            print(f"  {x['poso']} pos {pos.get((p['SETL'], x['poso']))}: " + ' > '.join(step(*s) for s in P[x['PSAL']] if s[0] != 255))
