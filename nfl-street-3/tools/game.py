"""Is the game using this memory card?"""
import pathlib, subprocess
CARDS = pathlib.Path.home() / 'Library/Application Support/PCSX2/memcards'
def emulator_open():
    """True if PCSX2 itself is running. Test copies kept inside this project have cards of their own, so they don't count."""
    out = subprocess.run(['ps', '-Axo', 'command='], capture_output=True, text=True, errors='replace').stdout
    programs = [l.split(' -')[0] for l in out.splitlines()]      # the program only: a disc inside this project may follow it
    return any('.app/Contents/MacOS/PCSX2' in p and '/NFL-Street-3/' not in p.split('.app/')[0] for p in programs)
def in_use(card):
    """True if anything has the card open, or if it is PCSX2's own card and PCSX2 is running, even with no game started."""
    card = pathlib.Path(card)
    if card.exists() and subprocess.run(['lsof', '-t', str(card)], capture_output=True, text=True).stdout.strip(): return True
    return card.resolve().parent == CARDS.resolve() and emulator_open()
