---
name: nfl-street-3
description: How NFL Street 3 (PlayStation 2, US, SLUS-21482) works inside, and the tools to read and change it - disc files, archives, fields, walls and solids, players and gear, textures, animation, moves, tricks, plays, computer players, saves, code and memory addresses. Use for any question about how NFL Street 3 works, or before changing its fields, models, art, rules, plays, saves or program.
---
# NFL Street 3

Everything here is about the US disc, SLUS-21482, checksum `E31B62CC`. Almost every format is solved and has a tool. Look here before working anything out again.

| Need | Read |
|---|---|
| The whole picture in a few minutes | [references/how-it-works.md](references/how-it-works.md) |
| Disc files, archives, fields, solids, players, textures, menus, memory, saves, recipes | [references/layout.md](references/layout.md) |
| Moves, tricks, plays, Gamebreakers, difficulty, cheats, databases, sound | [references/rules.md](references/rules.md) |
| What the code does: walls, leaps, player record, states, animation tracks | [references/code.md](references/code.md) |
| Skeletons, the animation format, how a move is picked, adding new moves | [references/animation.md](references/animation.md) |
| Scenes with the players before, during and after a match: camera, moves, speech cue | [references/scenes.md](references/scenes.md) |
| Menu screens: the movie format, its script, asking the game for data, adding parts | [references/menus.md](references/menus.md) |
| Which script does what, and how to run it | [references/tools-here.md](references/tools-here.md) |
| Running, testing and patching in PCSX2, sharper art, button hook | [references/emulator.md](references/emulator.md) |
| Working out an unknown format, changing the program, building a disc | [references/reverse-engineering.md](references/reverse-engineering.md) |
| Decompiler, save states, sound decoder, other people's tools | [references/ps2-tools.md](references/ps2-tools.md) |

## Rules
1. **Only read the original disc.** Work on a clone. Back up a memory card before changing it.
2. **No game content in this repo:** no disc, BIOS, extracted art, sound, databases, decompiled code, memory dumps or game screenshots. Write down addresses and what they do, in our own words.
3. **This repo is public. Nothing personal:** no real people, home places, sizes of a home, photos or account details, also not in file names or commit messages. Say "the custom team", "the backyard field".
4. **Use the lightest change that works:** emulator setting, then replacement art, then memory patch, then save edit, then a rebuilt disc.
5. **Look at the running game before saying something works.** Test in a private copy of the emulator.

## Adding what you learn
Do it as soon as something is worked out:
1. Put it in the matching reference file with the address or offset, and **how you know**: *RAM* (agrees with memory from a match), *Code* (read only), *Live* (tried in a running game), ***guess***. Correct a line that turns out wrong; don't add a second one beside it.
2. Edit only the files listed below. The others are copies and get overwritten.
3. Run `./publish.sh "what is new"`. It refreshes the copies, checks for game files and personal details, commits and pushes.

| Written here | Copied by `publish.sh` (edit the source) |
|---|---|
| `SKILL.md`, `README.md`, `references/how-it-works.md`, `layout.md`, `rules.md`, `code.md`, `tools-here.md`, and any new game topic | `tools/`, `scripts/`, `references/emulator.md`, `reverse-engineering.md`, `ps2-tools.md` |

A new script goes in by adding a line to `copies.tsv`.
