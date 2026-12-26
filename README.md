# NFL Street 3, taken apart

Notes and tools for how NFL Street 3 (PlayStation 2, US version, SLUS-21482) works. The folder is also a Claude skill.

**Start with [how it works](references/how-it-works.md).** Details are in `references/`, scripts in `tools/` and `scripts/`; [SKILL.md](SKILL.md) lists what is where.

## Use it as a skill
```bash
git clone https://github.com/blakeyoung81/nfl-street-3-skill ~/.claude/skills/nfl-street-3
```

## Use the tools
You need your own copy of the game. The tools only read it.
```bash
pip install numpy pillow capstone
export NFLS3_ISO="/path/to/your/NFL Street 3.iso"
python3 tools/plays.py 9 "Go Long"
```

## Not in here
No disc, BIOS, game art, sound, databases or program code. Notes are in our own words, with addresses. Lines marked *guess* are not proven.

`tools/xxh3.c` is a short version of the XXH3 hash from [xxHash](https://github.com/Cyan4973/xxHash) by Yann Collet (BSD 2-Clause). Other people's tools are named and linked in [references/ps2-tools.md](references/ps2-tools.md).

This is an unofficial fan project, not connected with EA, the NFL or Sony.
