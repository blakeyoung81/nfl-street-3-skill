---
name: ps2-games
description: Take apart, understand and change any PlayStation 2 game from its disc image - list and unpack files, work out unknown formats, decompile the program, find a value or routine, read emulator save states, name and replace textures, add code, find out why a changed game crashes, hangs or runs slowly, and build a changed disc. Use for any PS2 .iso, SLUS/SCUS/SLES/SCES program, PCSX2, .p2s, .pnach or PS2 memory card. For NFL Street 3 or MLB SlugFest 2006 use the nfl-street-3 or slugfest-2006 skill beside it.
---
# Taking apart a PS2 game

Method, facts and scripts for any PS2 disc. They come from taking NFL Street 3 apart almost completely, and then MLB SlugFest 2006 with the same method in a day. Where a lesson was only seen in one of them, the text says so. Both have their own skill, as worked examples: [NFL Street 3](../nfl-street-3/SKILL.md) (EA's own formats) and [SlugFest 2006](../slugfest-2006/SKILL.md) (RenderWare).

| Need | Read |
|---|---|
| A disc you know nothing about: what to do first, second, third | [references/new-disc.md](references/new-disc.md) |
| Archives, compression, pictures, models, databases, sound, films, saves | [references/formats.md](references/formats.md) |
| Decompile, find a routine or a value, change code, find room, build the disc | [references/program.md](references/program.md) |
| It crashes, hangs, goes black or gets slow | [references/trouble.md](references/trouble.md) |
| PCSX2: settings, patches, test copies, texture names, driving the game from a script | [references/emulator.md](references/emulator.md) |
| Which tool for which job, setting up the decompiler, tools that did not work | [references/tools.md](references/tools.md) |

## Scripts
In `scripts/`. Python 3 and nothing else unless noted. Run one without arguments for its commands.

| Script | Job | Needs |
|---|---|---|
| `ps2.py` | Look at a disc: files, text, who refers to an address, disassembly, compare two discs | `capstone` for `dis` |
| `state.py` | Read an emulator save state: memory, picture, find a value by comparing states | Python 3.14 |
| `runcode.py`, `runcode.c` | Run one routine of the game on a saved moment, without an emulator | Python 3.14, C compiler |
| `ghidra.sh`, `ghidra/Ps2Export.java` | Decompile the whole program to C | Ghidra, see tools.md |
| `codemap.py` | Search the decompiled program: callers, call chains, text, globals | The above, once |
| `asm.py` | Small assembler for patches (module) | |
| `cc.py` | C to PS2 machine code (module) | `clang` with RISC-V, such as the Android kit's |
| `iso_edit.py` | Build a changed copy of a disc, checksum kept | |
| `texname.py`, `xxh3.c` | Name PCSX2 gives a texture, from the picture itself | `numpy`, C compiler |
| `pine.py` | Read and write memory of a running test emulator | PCSX2 with PINE on |
| `test_emulator.sh` | A private, muted copy of PCSX2 | Mac |
| `ps2card.py` | Read and write memory card images (module) | |

## Rules
1. **Only read the original disc.** Every build starts from a fresh copy of it. Never patch a patched disc.
2. **Use the lightest change that works:** emulator setting, replacement picture, memory patch, edited save, and only then a rebuilt disc.
3. **Test in a private copy of the emulator** with a copy of the memory card.
4. **Say how you know.** Mark each finding, because a wrong "fact" costs more than a gap:
   - *Live*: tried in the running game. *RAM*: agrees with memory from the running game. *Model*: the game's own code run outside the game. *Code*: read in the program. *File*: a reader built on it fits every file. ***guess***: not proven.
5. **A disc that builds, or a file that decodes, proves little.** Look at the running game, and say what was played and what was not.
6. **Keep game content out of git:** discs, BIOS, extracted art or sound, decompiled code, memory dumps, screenshots. Write addresses and what they do, in your own words. Use a disc you own.
