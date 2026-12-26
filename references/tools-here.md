# The scripts in this repo

Set `NFLS3_ISO` to your disc image. Needs Python 3 with numpy, Pillow and capstone. The readers never write to the disc. **What they print or unpack is game data: keep it out of git** (`work/` is ignored).

## tools/: made for NFL Street 3
Run the ones with a command from anywhere; import the others from inside `tools/`.

| Script | What it does |
|---|---|
| `plays.py 9 "Go Long"` | Prints a play, step by step for each player. 8 is defense, 9 offense, 12 the small set |
| `dbdump.py`, `dbdump.py TEMPLATE:2 TKPT` | Lists every database table, or every row of one |
| `dec.py ENVRNMT OBJDEFS` | Unpacks whole archives into `work/dec/` |
| `unlock.py CARD.ps2` | Opens all teams, fields and gear on a memory card, after a backup. Needs the game closed |
| `emu.py "boot quick shot" out.png` | Drives a private test copy of PCSX2. Needs a disc with the button hook (layout.md, section 12) |
| `walltest.py out.png name:x,y,dx,dy` | Runs a ball carrier at each wall and reports what he does. Same needs |
| `iso.py` | Reads and edits disc images; `original(name)` and `disc(archive)` |
| `terf.py`, `huff.py`, `pack.py`, `nest.py` | Archives: read, unpack, write, walk nested ones |
| `coll.py` | Solids, ground and wall panels |
| `smf.py`, `smfw.py` | Field models: read, write |
| `dmf.py`, `dmfw.py` | Player models: read; write rigid head gear |
| `anim.py`, `animw.py` | Animation banks and skeletons: read; add moves |
| `dances.py` | Example: new dances and a D-pad control for them. Needs a `dances.npz` you make |
| `film.py FRAMES SOUND.wav OUT.mpc` | Makes a new film from any multiple of 5 pictures and a sound file; `moviedat()` puts films in the archive. Needs ffmpeg |
| `songs.py`, `eaxa.c` | Songs: decode, encode, put 15 in the archive (`musicdat()`), rename them (`names()`). Rules in rules.md, Sound. Builds its C part with clang on first use |
| `mmaptex.py` | Player textures: decode and encode |
| `texname.py`, `names.py` | The name PCSX2 gives a texture, worked out from the disc |
| `tdb.py`, `ps2card.py`, `game.py` | EA databases, memory cards, and whether the game has a card open |
| `toggle.py` | Example: a season switch on SELECT at the main menu. Needs both seasons in the tables (layout.md, section 14) |
| `asm.py`, `elf.py` | Small assembler; find and list code in the program |

`texname.py` needs a small library, built once from the repo's top folder:
```bash
mkdir -p work && clang -O2 -shared -o work/xxh3.dylib tools/xxh3.c
```

## scripts/: any PS2 game
| Script | What it does |
|---|---|
| `ps2.py info GAME.iso` | Serial, checksum, files, text, code references; run it bare for the rest |
| `pine.py` | Reads and writes memory in a running test emulator |
| `test_emulator.sh` | Makes a private, muted copy of PCSX2 (Mac) |
| `ghidra.sh`, `codemap.py` | Decompile the program and search the result. Setup: [ps2-tools.md](ps2-tools.md) |
| `ghidra/nfl-street-3-names.tsv`, `-parts.tsv` | Our names for about 150 routines, and which part of the program does what |

## Checked
On 25 December 2026, from this folder on an Apple silicon Mac: `plays.py`, `dbdump.py`, `ps2.py info`, and reading a field, its solids, a hat model and a player texture from the disc. `emu.py`, `walltest.py` and `unlock.py` are copies of scripts used in the mod project and were not run again here.
