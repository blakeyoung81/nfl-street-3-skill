# Taking PS2 games apart: NFL Street 3 and MLB SlugFest 2006 in detail

Notes and tools from taking PlayStation 2 games apart. Three parts, usable on their own. Each is also a Claude skill.

| Part | For |
|---|---|
| **[ps2-games](ps2-games/SKILL.md)** | **Any PS2 disc.** What to do first with an unknown disc, working out file formats, decompiling, finding values in memory, changing the program, building a disc, and finding out why it crashes. [Start here](ps2-games/references/new-disc.md) |
| **[nfl-street-3](nfl-street-3/SKILL.md)** | **NFL Street 3** (US, SLUS-21482). File formats, fields, players, animation, plays, rules, code and memory addresses, with readers and writers for nearly every file. [How it works](nfl-street-3/references/how-it-works.md), [what is proven and what is open](nfl-street-3/references/status.md) |
| **[slugfest-2006](slugfest-2006/SKILL.md)** | **MLB SlugFest 2006** (US, SLUS-21342). Archive, RenderWare pictures and models, stadiums, teams, ratings, pitches, fire, menus, announcer speech, code and memory addresses. [What a picture costs and what made it stop](slugfest-2006/references/speed.md), [what is proven and what is open](slugfest-2006/references/status.md) |

Every finding says how it is known: tried in the running game, seen in memory, read in the code, or a guess. Dead ends are written down too.

## Use the tools
You need your own copy of the game. The original image is only ever read.
```bash
git clone https://github.com/blakeyoung81/nfl-street-3-skill
cd nfl-street-3-skill
pip install numpy pillow capstone
python3 ps2-games/scripts/ps2.py info "/path/to/any game.iso"

export NFLS3_ISO="/path/to/your/NFL Street 3.iso"
python3 nfl-street-3/tools/plays.py 9 "Go Long"

export SLUG_ISO="/path/to/your/MLB SlugFest 2006.iso"
python3 slugfest-2006/tools/cdc.py ls STADIUM
```
Python 3.14 or newer is needed to read emulator save states. Some scripts build a small C part on first use and need a C compiler. Worked out on a Mac; `test_emulator.sh` runs only there.

## Use them as Claude skills
From inside the cloned folder. Links keep the parts side by side, as they refer to each other:
```bash
mkdir -p ~/.claude/skills
ln -s "$PWD/ps2-games" "$PWD/nfl-street-3" "$PWD/slugfest-2006" ~/.claude/skills/
```

## Not in here
No disc, BIOS, game art, sound, databases or program code. Notes are in our own words, with addresses.

`xxh3.c` is a short version of the XXH3 hash from [xxHash](https://github.com/Cyan4973/xxHash) by Yann Collet (BSD 2-Clause). Other people's tools are named and linked in [ps2-games/references/tools.md](ps2-games/references/tools.md).

This is an unofficial fan project, not connected with EA, Midway, the NFL, MLB or Sony.
