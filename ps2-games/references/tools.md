# PS2 tools: what to use for which job

Checked 25 December 2026 on an Apple silicon Mac. "Tried" means it was run on NFL Street 3; the rest was judged from the project's page.

| Job | Use |
|---|---|
| Read a routine as C | `scripts/ghidra.sh show NAME ADDRESS` (tried) |
| Who calls this, what it touches, which part of the game it is in, call chains | `scripts/codemap.py NAME fn ADDRESS` (tried; run it bare for the other commands) |
| Any other pattern in the C | `scripts/ghidra.sh grep NAME REGEX` (tried) |
| Play or decode music, speech, sound banks | vgmstream (tried) |
| A few instructions, exact words to patch | `ps2.py dis`, `refs`, `callers` |
| Is a fact true during play | Read the memory in a save state, no emulator needed (below; tried) |
| Graphics-unit (VU1) programs, class names | glampert/ps2-re-tools (tried) |
| Breakpoints and stepping | The debugger built into normal PCSX2 |
| Is this what the routine returns | `scripts/runcode.py` on a save state (tried) |
| Which address holds a value | `scripts/state.py split` on several save states (tried) |
| A changed copy of the disc | `scripts/iso_edit.py` (tried) |
| EA archive, picture or database | The readers in `../../nfl-street-3/tools` ([formats.md](formats.md)) |

## Decompiler
Ghidra 12.2 with [ghidra-emotionengine-reloaded](https://github.com/chaoticgd/ghidra-emotionengine-reloaded) 2.1.39. `ghidra.sh` looks for both in `~/ps2-tools`, or where `GHIDRA_INSTALL_DIR` and `JAVA_HOME` point. About 1.2 GB.

```bash
scripts/ghidra.sh show nfl3 0x302338
scripts/ghidra.sh grep nfl3 'wall_pick_move\('
```

- `nfl3` is the name given to NFL Street 3 here: 17,841 functions in one text file, on your own computer. `show` and `grep` take a moment and use no Java.
- **Start with** `ps2.py get GAME.iso SLUS_123.45 OUT`, then `ghidra.sh import NAME OUT GP`. About 2 minutes, 4 cores, low priority; run it in the background. GP is the value put in `gp` at the program's entry point. Without it, small globals come out unnamed.
- **Names:** `ghidra.sh export NAME names.tsv` renames routines and globals (address, tab, name; a global's name must start with `g_`) and writes the C again (about 75 s). Ours for NFL Street 3 are in `../../nfl-street-3/ghidra/names.tsv`, a usable example. After that, search for the name, not `FUN_…`; `show` still takes addresses. Globals may print with an extra `_` in front.
- The results in `~/ps2-tools/work` are game code. **Never copy them into git or this skill.** Write down addresses and what they do, in our words.

Reading the C:
- A call that shows fewer arguments than the routine takes is passing its own along. Look at the callee.
- Floats can appear as hex (`0x3f800000` is 1.0) and may be listed before the other arguments, out of order.
- "Not inside a known function" means only a table points there. Add the address to the names file to make one.
- Warnings about `DVP overlay` blocks during import are harmless.

### Installing it on a Mac without touching anything else
Homebrew's own packages, unpacked by hand. `brew install ghidra` works too, but may upgrade shared libraries other programs use. On other systems install Ghidra and a matching Java the usual way and set the two variables.

```bash
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_CACHE=/tmp/ps2brew
brew fetch ghidra openjdk@25
mkdir -p ~/ps2-tools && cd ~/ps2-tools
for f in /tmp/ps2brew/downloads/*ghidra--12.2*.tar.gz /tmp/ps2brew/downloads/*openjdk@25*bottle*.tar.gz; do tar xzf "$f"; done
```

Then download `ghidra_12.2_PUBLIC_20261029_ghidra-emotionengine-reloaded.zip` from the extension's v2.1.39 release, compare its SHA-256 with the one on the release page, and unzip it into `~/ps2-tools/ghidra/12.2/libexec/Ghidra/Extensions/`. **The extension must be built for exactly the installed Ghidra version.**

## Facts from a save state
A `.p2s` is a zip whose `eeMemory.bin` is the console's 32 MB of memory; the offset in it is the address. It also holds a screenshot. It is compressed with zstd, so macOS `unzip` and `tar` fail; Python 3.14 reads it:

```bash
python3 scripts/state.py words STATE.p2s 0x555c98 4
python3 scripts/state.py mem STATE.p2s OUT.bin
```

Copy the state first and delete the dump afterwards. Most code findings on NFL Street 3 were checked this way, without starting the game.

## glampert/ps2-re-tools
Python only, nothing to install, MIT licence, active, but one author and few users. Its code was searched for network and shell use: it only starts Ghidra and `c++filt`. Clone it into a scratch folder (tried at commit 15ae2b2).

- `bin/ps2re rtti PROGRAM`: class names. In NFL Street 3 it found 69 classes, nearly all of them the menu engine's (`Apt…`).
- `bin/ps2re vudis elf PROGRAM --all OUTDIR`: the graphics-unit programs, 29 files. The way in if we ever change how models are lit or drawn.
- `bin/ps2re vif`: decodes model and texture packets. Looks useful, not tried.

## vgmstream
Release r2168 (tried on music, speech, menu and field sounds). `-m FILE` describes, `-o OUT.wav FILE` decodes, `-s N` picks a sound in a bank. Take the entry out of its TERF file first and name it `.asf` (starts SCHl), `.bnk` (BNKl) or `.abk` (ABKC). Read only: it can't make game files.

The ready-made Mac download needs Homebrew libraries. It also builds without them: `git clone --depth 1 -b r2168 https://github.com/vgmstream/vgmstream`, then `make vgmstream-cli` (34 s).

## REA (morluto/rea): can't open PS2 programs
Tried version 7.2.0 on 25 December 2026, in a scratch folder. It stopped with "Machine-specific MIPS variants ... need a separately supported processor profile" three ways: with its own Ghidra settings, with our PS2 language, and on our finished project. What it offers (a dossier per function, who uses what, decompiled code) we have in `ghidra.sh` and `codemap.py`. Look again if a release adds the PS2's processor.

## Emulator forks: not tried
| Tool | Offers | View |
|---|---|---|
| JeanxPereira/Watson | A changed PCSX2 with 45 tools for Claude: watch any routine, trace drawing, exact-frame pictures | Best idea of the three, but Windows only, version 0.1.0, very new, almost no users. Look again if a Mac build appears |
| snowyegret23/PCSX2_MCP | Breakpoints and memory for Claude through a changed PCSX2 | Windows only. Skip |
| Saupernova13/pcsx2-bt3-60fps | Notes and scripts for another game | Read `docs/tools.md` for ideas: switching calls off one half at a time to find the one that matters works with normal PCSX2. The rest needs its own fork |

None of the three was examined closely enough to call it safe. A changed emulator is someone else's program, so read its source before any install.

## Skipped
| Tool | Why |
|---|---|
| chaoticgd/ccc | Good and active, but reads debug symbols; this game has none (tried). **Try it first on another game** |
| zipzip11/ps2-dwarf1, emoose/ghidra-dwarf1 | Read an old debug format this game doesn't have |
| ismaelcaraballo-afk/ps2-decompiler | A wrapper around ccc and Ghidra; no licence, one upload |
| ps2homebrew/ps2-unpacker | For packed programs; ours isn't |
| splat, asm-differ | Active, but for rebuilding a whole game's source exactly |
| decomp.dev | Progress charts for such projects; shutting down |
| AshMetalRaf/ELF2Heap-Toolbox | Small web page that works out where free memory starts |
| ps2dev, ps2sdk, gsKit, ps2link | For writing new PS2 programs. Our patches fit in `asm.py` |
| Open-PS2-Loader, FreeMcBoot, wLaunchELF | Only for playing on a real console. FreeMcBoot's site refused an automated read, so it was not checked |
| OpenKh, Amicitia, wrench | Other games' formats (Kingdom Hearts, Persona, Ratchet) |
| QuickBMS | General unpacker; our archives are solved. Home page only |
| slymods.info | Sly Cooper only |
| jacobleeharris.dev, ps2dev.github.io | Two beginner articles, and homebrew documentation |
