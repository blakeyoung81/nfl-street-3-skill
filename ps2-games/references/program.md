# The program: reading it, finding things, changing it

## Contents
Addresses · Decompiling · Finding a routine · Finding a value · Running a routine by itself · Changing code · Room for code · Room for data · Longer lists · The checksum · Building the disc · Working with others

## Addresses
The program is an ELF file. Usually one part of it is loaded, so address = place in the file + a constant. `ps2.py info` prints it. The console has 32 MB of memory, 0 to 0x2000000. The same byte also answers at other addresses (0x20000000 and up, uncached; 0x80000000 and up, for the system), so mask with 0x1ffffff when comparing.

16 KB at 0x70000000 are the scratchpad, fast memory games use for matrices. A routine that seems to write nowhere may write there.

## Decompiling
```bash
python3 scripts/ps2.py get GAME.iso SLUS_123.45 PROGRAM
scripts/ghidra.sh import mygame PROGRAM GP
python3 scripts/codemap.py mygame fn 0x123456
```
**GP** is the value the start routine puts in register `gp`: `ps2.py dis GAME.iso START` shows a `lui` and `addiu` into `gp` near the start. Without it, thousands of small globals have no address.

Reading the result:
- A call that shows fewer arguments than the routine takes passes its own along.
- Decimal arguments can appear as hex (0x3f800000 is 1.0) and out of order.
- Code that only a table points to is not found by itself. Give it a name in your names file and export again.
- Vector unit instructions come out as odd calls. For matrix code, read the disassembly.

Name routines as you understand them (`ghidra.sh export NAME names.tsv`). After a hundred names the rest reads much faster.

## Finding a routine
- **From text:** file names, error messages, menu words. `ps2.py text`, then `refs`.
- **From data:** a table's address or a signature, then who loads it.
- **From memory:** find the value in saved states (below), then `codemap.py NAME global ADDRESS` for who writes it.
- **From the hardware:** the few routines that touch 0x10000000 to 0x12001000 are transfers, timers and screen refresh. Pads, disc and sound go through library calls.
- Addresses are built from two instructions (`lui`, then `addiu` or a load), small globals are an offset from `gp`. A search for the plain number misses both; `ps2.py refs` handles the first, `codemap.py` both.
- Count callers before patching. With forty callers, patch the one call you care about.

## Finding a value
Save several moments with the thing (YES) and several without (NO):
```bash
python3 scripts/state.py split yes1.p2s yes2.p2s yes3.p2s -- no1.p2s no2.p2s no3.p2s
```
It prints words that agree within each group and differ between them. Vary everything else between the states (place, time, player), or it also finds those. For something that moves, take states while it moves and compare decimal numbers (`state.py words`).

From one value to the whole record: look for the same layout repeated at a fixed distance (one per player), and for pointers to its start (`state.py ptr STATE ADDRESS 0x2000`).

Things on the heap move from match to match. Write down the global that points to them, not their address.

## Running a routine by itself
`runcode.py STATE GP ADDRESS ARGUMENTS` runs one routine of the game on a saved moment on your computer. Use it to:
- confirm what a routine returns, for many inputs, in seconds
- compare your replacement with the original over thousands of cases before the game ever sees it
- see what it writes (`watch`), and count its work

Replace calls that wait for disc, sound or drawing with stubs. **It is a model:** first run something whose result you already know from the saved memory. Label findings *Model*, not *Live*.

## Changing code
- Prefer changing a value: a count, a limit, a table's address.
- **Every branch, jump and call also runs the instruction after it** (the delay slot). Never place a hook so that it lands there.
- A hook replaces one call or one jump. Work out which registers must survive: the caller may rely on more than the rules promise. Save `ra` if you call anything.
- If something already hooks that call, go on to it and not to the original.
- To change a picture the game draws, swap the picture in its record around the original draw call and put it back after. Size, place and fades stay right.
- To reach a menu part or object, replace the entry in its class's table of routines instead of patching code.
- **Write code through a patch or on the disc.** Writing code into a running emulator through its control socket killed it.
- After writing code from code, both caches must be flushed (system call 0x64, with a0 = 0 and then 2).
- Loops of six instructions or fewer can end too early on a real console unless the slot after the branch is empty. Emulators do not show this.
- `asm.py`: `asm(text, address)` returns the code. It knows the common instructions only; it stops at one it doesn't know.

## Room for code
From easiest to most capable:
1. **A routine nobody calls** and nothing points to. Check that its memory stays loaded: parts of a program can be menu-only and are wiped during play. Code put there hung the loading of a match.
2. **Low memory** below the program (it often starts at 0x100000), written by an emulator patch. Check with saved states from menus, loading and play that the area stays empty. The system uses the lowest part, to about 0x80000.
3. **Low memory, filled by the disc itself,** so it works without a patch (*Live* in NFL Street 3, 73 KB):
   - Lengthen the program's one load entry so that your code lands in the area for empty globals, right behind the game's data. The start routine clears it, but not before you ran.
   - Point the program's start address at a small routine there. It copies your code to low memory and jumps to the old start.
   - **The game may wipe low memory once** when it starts the second processor. Then wrap that call: copy your code away, call, copy it back, flush the caches.
   - A second load entry in the program's header did not work.

4. **Whole programs in C:** `scripts/cc.py` compiles C with a stock clang (as RISC-V) and rewrites it for the PS2's processor, so no PS2 compiler is needed. 270 KB of code and tables made this way run in SlugFest 2006. Test the output with `runcode.py` first; a fill value it once ignored (`.zero 3,12`) made two features do nothing, without an error.

Give each change its own block, keep its variables inside it, and let the build stop when two changes write the same word.

## Room for data
The game's heap is what is left after the program. Find its record (free total, lowest free ever) and read it in saved states before and after your change. What a level can use depends on everything else in memory, so **test the largest level first, and test past the first menu that opens during play.** See [trouble.md](trouble.md).

## Longer lists
To add a level, a team or a song, expect to change all of these:
- the table itself, or its address if it has to move. An address is built in two halves, sometimes in a dozen places
- every check of the count
- the memory set aside for the list
- the value that means "none chosen"
- unlock flags, names, pictures and loading screens looked up by the same number
- the width of the number where it is stored
- lists the menus filled once at the start, with a count of their own. An entry past the end shows another entry's name or picture, with no error (*Live* in SlugFest 2006). So look at every screen that shows the new thing, not only the one you changed

**Let the new entry borrow an old one's behavior:** answer with the old number wherever rules, sound or light are looked up, and swap only the files.

## The checksum
PCSX2 finds settings and patches by a checksum: all 32-bit words of the program file combined by XOR. After changing the program, set one unused word so that the result is the same as before. `iso_edit.py --spare ADDRESS` does it.

## Building the disc
```bash
python3 scripts/iso_edit.py ORIGINAL.iso NEW.iso SLUS_123.45=program.bin DATA/MENU.DAT=menu.dat --spare 0x475b94
python3 scripts/ps2.py diff ORIGINAL.iso NEW.iso
```
- A file that no longer fits goes into blank padding inside the image, or behind its end. Only its entry in the file list changes. This assumes the game finds files by name. **Some games read by sector number from a table in the program;** then that table must change too, so test with one moved, unchanged file first.
- Explain every line `diff` prints. A changed word you can't explain is a bug.
- The outside of the disc reads faster than the inside, and PCSX2 copies that. Moving often-read files there may help on a console.
- Build under a temporary name and rename at the end, so a half-built disc never gets used.

## Working with others
When several people or programs change one game: one build script that starts from the original and applies everything, one table of who uses which addresses, and a build that fails on a clash. Build from finished commits, not from files someone is editing.
