---
name: nfl-street-3
description: How NFL Street 3 (PlayStation 2, US, SLUS-21482) works inside, and the tools to read and change it - disc files, archives, fields, walls and solids, players and gear, textures, animation, scenes, moves, tricks, plays, computer players, rosters, menus, sound, saves, code and memory addresses. Use for any question about how NFL Street 3 works, or before changing its fields, models, art, rules, plays, teams, saves or program. For other PS2 games use the ps2-games skill beside it.
---
# NFL Street 3

Everything here is about the US disc, SLUS-21482, checksum `E31B62CC`. Almost every format is solved and has a tool. Look here before working anything out again.

| Need | Read |
|---|---|
| The whole picture in a few minutes | [references/how-it-works.md](references/how-it-works.md) |
| **What is proven, guessed, open, or tried and dropped** | [references/status.md](references/status.md) |
| Disc files, archives, fields, solids, players, textures, light, menus, memory, saves, teams, recipes | [references/layout.md](references/layout.md) |
| Moves, tricks, plays, Gamebreakers, difficulty, cheats, databases, sound | [references/rules.md](references/rules.md) |
| What the code does: walls, movement, player record, states, match memory, frame timing, table engine | [references/code.md](references/code.md) |
| Skeletons, the animation format, how a move is picked, adding new moves | [references/animation.md](references/animation.md) |
| Scenes with the players before, during and after a match: camera, moves, speech cue | [references/scenes.md](references/scenes.md) |
| Menu screens: the movie format, its script, asking the game for data, adding parts | [references/menus.md](references/menus.md) |
| Which script does what, and how to run it | [references/tools-here.md](references/tools-here.md) |
| Names for about 150 routines, and which part of the program does what | [ghidra/names.tsv](ghidra/names.tsv), [ghidra/parts.tsv](ghidra/parts.tsv) |
| Decompiler, emulator, save states, building a disc, finding a crash (any PS2 game) | [../ps2-games/SKILL.md](../ps2-games/SKILL.md) |

## Rules
1. **Only read the original disc.** Work on a copy. Back up a memory card before changing it.
2. **No game content in this repo:** no disc, BIOS, extracted art, sound, databases, decompiled code, memory dumps or game screenshots. Write down addresses and what they do, in our own words.
3. **This repo is public. Nothing personal:** no real people, home places, photos or account details, also not in file names or commit messages. Say "a custom team", "a custom field".
4. **Use the lightest change that works:** emulator setting, then replacement art, then memory patch, then save edit, then a rebuilt disc.
5. **Look at the running game before saying something works.** Test in a private copy of the emulator.

## Adding what you learn
1. Put it in the matching file with the address or offset, and **how you know**, with the labels in [status.md](references/status.md). Correct a line that turns out wrong; don't add a second one beside it. Something true of any PS2 game goes in `../ps2-games/references`.
2. If it settles or opens a question, change status.md too.
3. Most of `tools/`, and `asm.py`, `ps2card.py` and `xxh3.c` in `../ps2-games/scripts`, are copies from the mod project: change the source, or `../publish.sh` overwrites your edit. The list is in `.git/info/copies.tsv` on the owner's computer. Everything else is written here.
4. Run `../publish.sh "what is new"`. It refreshes the copies, checks for game files and personal details, commits and pushes. (It needs the owner's private word list, so in a copy of the repo open a pull request instead.)
