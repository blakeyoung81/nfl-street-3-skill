"""Is the game using this memory card?"""
import pathlib, subprocess
CARDS = pathlib.Path.home() / 'Library/Application Support/PCSX2/memcards'
def in_use(card):
    card = pathlib.Path(card)
    if card.exists() and subprocess.run(['lsof', '-t', str(card)], capture_output=True, text=True).stdout.strip(): return True
    if card.resolve().parent != CARDS.resolve(): return False
    # PCSX2 may be open with no game running. Test copies of the emulator inside this project use their own cards.
    out = subprocess.run(['ps', '-Axo', 'command='], capture_output=True, text=True).stdout
    return any('.app/Contents/MacOS/PCSX2' in l and '/NFL-Street-3/world/' not in l for l in out.splitlines())
