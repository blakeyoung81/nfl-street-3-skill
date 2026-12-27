# A disc you know nothing about

In this order. Each step answers a question the next one needs. Stop as soon as you have what you came for.

## 1 What is it? (minutes)
```bash
python3 scripts/ps2.py info GAME.iso
python3 scripts/ps2.py ls GAME.iso
```
Note the **serial** (SLUS-…), the **checksum** PCSX2 files settings under, the program's name, where it loads and its start address. Another region or a later print of the same game is another program: addresses do not carry over.

Look at the file list with these questions:
- A few huge files and hardly any names? The game has its own archive format, and step 4 is the real work.
- Names with a meaning (`MODELS`, `STAGE01`)? You already have a map.
- Is there a second program or `.IRX`? Those are drivers for the second processor (sound, disc, pads). You rarely need them.
- Do dates, build strings or a developer's name show? `ps2.py text GAME.iso "lib"`. Knowing the engine tells you which other games share its formats.

`ps2.py` reads plain ISO images with 2,048 bytes a sector. It does not read CD images with 2,352 bytes a sector or compressed ones; convert those first.

## 2 What do others know? (an hour at most)
Search the web for the game and for other games from the same studio and engine: widescreen patches, code lists, format notes, extraction scripts. Check every claim against your disc before building on it.

## 3 Are there debug symbols?
Some games shipped with the names of their routines. That would save weeks, so check before decompiling: chaoticgd/ccc reads them (see [tools.md](tools.md)). NFL Street 3 had none.

## 4 What are the archives?
`ps2.py peek GAME.iso NAME` on each big file. See [formats.md](formats.md), "An unknown format". Write a reader that lists entries, then sort the entries by their first four bytes. That one table shows which kinds of data exist and how many.

## 5 See the game's art without decoding anything
Make a private emulator copy (`test_emulator.sh`), switch texture dumping on, and visit each screen once. You learn which pictures exist, their sizes, and whether replacement pictures alone would do the job.

Save a state in each interesting place while you are there: menu, loading, start of play, the thing you care about happening, and the same place without it happening. **These states are your laboratory.** `state.py` and `runcode.py` work on them with no emulator running.

## 6 One tiny change, end to end
One replaced picture and one changed word in a patch, seen in the running game. This proves the whole chain before you build bigger tools.

## 7 Decompile
`ghidra.sh import` once, about two minutes for a 4.6 MB program, then search the result with `codemap.py`. See [program.md](program.md).

## 8 A map of the program
Routines from one source file sit together. Go through the program in blocks, look at the text and calls of each, and write down "0x178000 to 0x1b0000: menu scripts". Ranges are enough. `codemap.py NAME near` and `parts` help. For NFL Street 3 this list has 97 lines ([parts.tsv](../../nfl-street-3/ghidra/parts.tsv)) and is the most used file of the project.

## 9 The first change on the disc
Only for what patches and pictures can't do. First rebuild the disc with a file replaced by itself and play it. Then change one thing at a time.

## What to write down as you go
- Address or offset, meaning, and how you know it.
- **What did not work, and what happened instead.** This is what the next person can't find anywhere.
- Limits you hit: how many entries a list holds, how large a file may be.
- Corrections go in place of the wrong line, not beside it.

## How long things took on NFL Street 3
All archives, pictures, field and player models, collision, databases, plays, saves, films, songs, animation and scenes were read, and nearly all of them can be written. Hardest were things with no single place: match memory shared by everything, the order in which pictures reach the graphics chip, and three unlinked copies of "the same" wall (picture, solid, panel). Expect the same kind of trouble elsewhere.
