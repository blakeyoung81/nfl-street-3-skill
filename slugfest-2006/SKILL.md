---
name: slugfest-2006
description: How MLB SlugFest 2006 (PlayStation 2, US, SLUS-21342) works inside, and the tools to read and change it - disc archive, RenderWare textures and models, stadiums, walls and ground, teams, uniforms, heads, bats, ratings, pitches, fire, mound fights, cheats, hidden 2004 teams, menus, team names and logos, announcer speech, speed and freezes, code and memory addresses. Use for any question about how MLB SlugFest works, or before changing its stadiums, teams, rules, art, sound or program. For other PS2 games use the ps2-games skill beside it.
---
# MLB SlugFest 2006

Everything here is about the US disc, SLUS-21342, checksum `F6D977AE`. Look here before working anything out again.

| Need | Read |
|---|---|
| **What is proven, guessed, open** | [references/status.md](references/status.md) |
| Archive, pictures, models, worlds, walls: every format | [references/formats.md](references/formats.md) |
| Stadium records, how a park loads and draws, adding one, hidden parks | [references/stadiums.md](references/stadiums.md) |
| Teams, rosters, uniforms, body parts, bats, hidden 2004 teams, the wheel | [references/teams.md](references/teams.md) |
| Match memory, ratings, pitches, fire, mound fight, cheats, ball flight, room for code | [references/code.md](references/code.md) |
| What a picture costs, the freezes, what made it faster and what did not | [references/speed.md](references/speed.md), [routine catalog](ghidra/routines.tsv) |
| Menu variables, name lists, logos | [references/menus.md](references/menus.md) |
| The announcers' file, and adding lines | [references/announcer.md](references/announcer.md) |
| Which script does what | [references/tools-here.md](references/tools-here.md) |
| Decompiler, emulator, save states, building a disc, finding a crash (any PS2 game) | [../ps2-games/SKILL.md](../ps2-games/SKILL.md) |

Addresses are for the program `SLUS_213.42`: place in the file = address - 0xfff00, GP 0x51b7f0. There are no debug symbols.

## Rules
1. **Only read the original disc.** Every build starts from it.
2. **No game content in this repo, and nothing personal.** Addresses and explanations in our own words. Say "a custom team", "a custom stadium".
3. **Look at the running game before saying something works,** and say what was not played.
4. Keep the program's checksum the same, so emulator settings still match.

## How to approach a change
1. If it is a table with spare places (stadiums 37-39, team 0x20, bat 7), use those: adding is easier than replacing.
2. New files go into the archive by name. The game finds files by the last 19 letters of the path.
3. New behavior: code at 0xa0000 and up, reached from one replaced call.
4. **After adding a team or stadium, look at every screen that names it.** Menus copy names into lists of fixed length ([menus.md](references/menus.md)).

## Adding what you learn
Put it in the matching file with the address and how you know it, correct wrong lines in place, and change status.md. Most of `tools/` are copies from the mod project, so change the source. Then `../publish.sh "what is new"`.
