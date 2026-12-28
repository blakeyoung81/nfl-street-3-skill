# The scripts for SlugFest 2006

Set `SLUG_ISO` to your disc image. Needs numpy and Pillow. Nothing here writes to the disc. **What they unpack is game data: keep it out of git.** Building a disc: `../../ps2-games/scripts/iso_edit.py`.

| Script | What it does |
|---|---|
| `cdc.py ls [TEXT]`, `get NAME OUT`, `all FOLDER` | The archive |
| `archive.py` | `add(iso, {path: bytes})`: new or changed files behind the end of a copy, opened with `iso_edit.Iso` |
| `rw.py` | RenderWare chunks, pictures, models, worlds: reader |
| `texedit.py` | `get`, `put`: replace a picture inside a texture file, small copies included |
| `texname.py`, `xxh3.c` | Picture order of the graphics chip, and the name PCSX2 gives a picture |
| `park.py` | Writers for a new stadium: `picture`, `txd`, `world`, `clump`, `Shapes`, `Solid` (COL) |
| `stadium.py PREFIX OUT.png`, `view.py` | Draws a stadium without the game |
| `uni.py sheet WAD OUT.png` | Uniform archives and all their pictures on one sheet |
| `heaps.py EE.bin` | Every heap: size, used, highest. `EE.bin` is the 32 MB of memory from a save state |
| `msl.py` | The announcers' file: `Msl().bank`, `items`, `pcm` |

`cdc.py`, `stadium.py`, `uni.py` and `msl.py` were run from this folder against the original disc on 28 December 2026. The others are copies of what the mod uses.
