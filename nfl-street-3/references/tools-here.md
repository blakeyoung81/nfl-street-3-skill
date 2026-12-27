# The scripts for NFL Street 3

Set `NFLS3_ISO` to your disc image. Needs Python 3 with numpy, Pillow and capstone. The readers never write to the disc. **What they print or unpack is game data: keep it out of git** (`work/` is ignored). Scripts for any PS2 game (disc, decompiler, save states, emulator) are in [../../ps2-games/SKILL.md](../../ps2-games/SKILL.md).

Run the ones with a command from anywhere; import the others from inside `tools/`. **Checked** means: run on 27 December 2026 from a fresh copy of this repo with the original disc or a saved match. The others are copies of scripts the mod project uses; all of them load, but they were not run again here.

## Look things up
| Script | What it does | Checked |
|---|---|---|
| `plays.py 9 "Go Long"` | Prints a play, step by step for each player. 8 is defense, 9 offense, 12 the small set | Yes |
| `dbdump.py`, `dbdump.py TEMPLATE:2 TKPT` | Lists every database table, or every row of one | Yes |
| `dec.py ENVRNMT OBJDEFS` | Unpacks whole archives into `work/dec/` | |
| `mmaps.py` | Every menu, field and effect picture with its PCSX2 name | Yes |
| `fieldsize.py` | How much match memory each field's shapes take | Yes |
| `psf.py` | Prints every particle effect; can write changed ones | Yes, printing |
| `heapcheck.py STATE.p2s` | How much match memory is left in a saved match (Python 3.14) | Yes |
| `frame.py STATE.p2s [FRAMES]`, `eesim.c` | What a frame costs, routine by routine, without starting the game. A model: compare its numbers, don't quote them. The state must be saved in a match. Needs Python 3.14 and the decompiled program's list of routines (`ghidra.sh import nfl3 …`) | Yes |

## Check a changed disc
| Script | What it does | Checked |
|---|---|---|
| `limits.py DISC.iso` | Stops if a player's picture, head, hair or hat is larger than its place in memory, which would crash a match | Yes |
| `bankcheck.py DISC.iso` | Loads every animation bank as the game does and looks for pointers outside it | Yes |

## Archives and disc
| Script | What it does |
|---|---|
| `iso.py` | Reads and edits disc images; `original(name)` and `disc(archive)` |
| `terf.py`, `huff.py`, `pack.py`, `nest.py` | Archives: read, unpack, write, walk nested ones |
| `named.py` | Adds pictures and models under names, so the game finds them by itself. Checked, in memory |
| `tdb.py`, `ps2card.py`, `game.py` | EA databases, memory cards, and whether the game has a card open |
| `unlock.py CARD.ps2` | Opens all teams, fields and gear on a memory card, after a backup. Needs the game closed |

## Fields, models, pictures
| Script | What it does |
|---|---|
| `coll.py` | Solids, ground and wall panels |
| `smf.py`, `smfw.py` | Field models: read, write |
| `tight.py [FIRST ENTRY]` | The same field shapes in fewer points, proven equal triangle by triangle. Checked: Texas 20,742 to 17,068 points |
| `dmf.py`, `dmfw.py` | Player models: read; write rigid head gear |
| `mmaptex.py` | Player textures: decode and encode |
| `texname.py`, `names.py` | The name PCSX2 gives a texture, worked out from the disc |

## Animation and scenes
| Script | What it does |
|---|---|
| `anim.py`, `animw.py` | Animation banks and skeletons: read; add moves |
| `scenefile.py` | Scenes: read and write camera and moves. Checked: all 116 it handles come out byte for byte the same |
| `pose.py`, `hands.py` | Joints to positions, reaching a spot with a hand |
| `choreo.py` | New moves from key poses |
| `kimodo.py`, `twist.py` | Generated or recorded motion onto the players' skeleton, with the twist of the arms kept in range |
| `dances.py` | Example: new dances and a D-pad control for them. Needs a `dances.npz` you make |

## Menus, films, sound
| Script | What it does |
|---|---|
| `apt.py`, `aptw.py` | Menu movies: print pieces and script; write changes |
| `film.py FRAMES SOUND.wav OUT.mpc` | Makes a new film from any multiple of 5 pictures and a sound file; `moviedat()` puts films in the archive. Needs ffmpeg |
| `songs.py`, `eaxa.c` | Songs: decode, encode, put them in the archive (`musicdat()`), rename them (`names()`). Rules in rules.md, Sound |

## Code and testing
| Script | What it does |
|---|---|
| `asm.py`, `elf.py` | Small assembler; find and list code in the program |
| `toggle.py` | Example of code added to the disc: a season switch on SELECT at the main menu. Needs both seasons in the tables (layout.md, section 14) |
| `emu.py "boot quick shot" out.png` | Drives a private test copy of PCSX2. Needs the button hook (layout.md, section 12) |
| `walltest.py out.png name:x,y,dx,dy` | Runs a ball carrier at each wall and reports what he does. Same needs |
