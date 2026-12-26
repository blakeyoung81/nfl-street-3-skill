"""Unlock everything in an NFL Street 3 save on a PS2 memory card.

    unlock.py [memory card]      default: PCSX2 memory card 1

Backs the card up first and refuses to run while the game has it open. Players, stats, records and
progress are kept; only the lock switches and store credits change."""
import pathlib, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'team'))
import tdb, ps2card, game

RICH = 9_999_999
# table, field, the value that means "open"
OPEN = (('LTEM', 'TVIS', 1),   # NFL Legends, the eight all-star teams, The Trio
        ('LKEN', 'ENLK', 0),   # bonus fields
        ('LGER', 'GLCK', 0),   # gear
        ('HLCK', 'HLCK', 0),   # hair
        ('TLCK', 'TLCK', 0),   # tattoos
        ('LFBS', 'LFBL', 0),   # footballs
        ('LDCL', 'DCLL', 0),   # decals
        ('LKLG', 'LGLK', 0),   # logos
        ('CHTS', 'CHUL', 1))   # cheats listed in the Cheats menu, all left switched off

def in_use(card):
    """True if anything has the card open, or PCSX2 is running. Test copies inside this project have cards of their own."""
    if subprocess.run(['lsof', '-t', str(card)], capture_output=True, text=True).stdout.strip(): return True
    if card.resolve().parent != game.CARDS.resolve(): return False
    ps = subprocess.run(['ps', '-Axo', 'command='], capture_output=True, text=True).stdout.splitlines()
    return any('.app/Contents/MacOS/PCSX2' in l.split(' -')[0] and '/NFL-Street-3/' not in l.split('.app/')[0] for l in ps)

def unlock(blob):
    d = tdb.DB(bytearray(blob)); done = {}
    for t, f, v in OPEN:
        for r in range(d.t[t].cur):
            if d.raw(d.t[t], r, f) != v: d.set(t, r, f, v); done[t] = done.get(t, 0) + 1
    if d.raw(d.t['UINF'], 0, 'UICA') < RICH: d.set('UINF', 0, 'UICA', RICH); done['UICA'] = RICH   # store credits
    return d.seal(), done

def main(path):
    path = pathlib.Path(path)
    if in_use(path): sys.exit('Quit the game first, then run this again.')
    c = ps2card.Card(str(path)); found = False; changed = False
    for s in c.saves():
        s = s if isinstance(s, str) else s['name']
        if not s.startswith('BASLUS-21482C'): continue
        found = True; blob, done = unlock(c.files(s)[s]); print(s[13:], done or 'already unlocked')
        if done: c.replace(s, s, blob); changed = True
    if not found: sys.exit('No NFL Street 3 profile on this card.')
    if changed:
        b = path.with_name(f"{path.stem}.backup-{time.strftime('%Y%m%d-%H%M%S')}.ps2"); shutil.copy2(path, b); c.save(str(path)); print('Backup:', b)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else game.CARDS / 'Mcd001.ps2')
