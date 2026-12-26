# Unknown formats, game code and rebuilt discs

Tools named here are in `tools/` when listed in tools-here.md; the rest belong to the separate mod project. Copy one and change the game-specific constants; the methods carry over.

## Decoding a file format
1. `ps2.py peek` the start of several entries. Look for signatures, counts, and offsets that land inside the file.
2. Sizes tell you a lot: 640x448 at 8 bits is 286,720 bytes plus a 1,024-byte palette.
3. **Read the game's own loader** when guessing stalls. It gave the exact record sizes of the collision file at once.
4. Write the reader, then a writer. Rebuild an original file and compare bytes. Only then make new content.
5. Render what you decoded to a picture. Wrong strides and swapped fields are obvious to the eye.

Compression: check byte frequencies and block starts first. TERF type 5 turned out to be a deflate-like scheme with its own code tables, ending in an Adler-32 checksum that proves each entry.

## PS2 graphics facts
- Textures: 4 or 8 bits with a palette. 4-bit is low nibble first. Palette alpha 0-128. 8-bit palettes usually swap entries 8-15 with 16-23 in each 32.
- Pixels may be plain rows or swizzled for upload. If the picture is scrambled but has the right colours, it is swizzled.
- Vertex colour 128 means unchanged. Some engines double it, so 64 is neutral and over 127 wraps to black.
- Models are triangle strips in VIF packets. A flag on a vertex means "don't draw yet". Facing flips along the strip; count from the start of each strip.
- Texture memory slots have fixed sizes. A bigger texture is cut off until the slot's reserved size is raised.
- Thin lines far away break into dashes. Use wide strips with soft edges and mipmaps.

## Finding code
`ps2.py refs|callers|dis|text GAME.iso …` works on any game; `elf.py` is the same for NFL Street 3.

- Start from a string, a file name or a table, find who refers to it, then read outward.
- Addresses are built from two instructions (`lui` + `addiu` or a load), and small globals sit at an offset from `gp`. Search for both.
- Four-letter names in EA code are stored byte-reversed.
- Count callers before patching a function. Forty callers means patch the one call you care about.

## Changing the program
- **Space for new code:** a function nobody calls and nothing points to, in memory that stays loaded. Parts of the program can be menu-only and are wiped during play; code placed there hung match loading.
- Move values, not behaviour, where possible: a count, a limit, a table pointer.
- A list that grows needs all of: the table, the count checks, the memory allocation, the "none chosen" value, any lock flags beside it.
- To add a level, let the new one borrow an original level's rules, sound and lighting, and swap only the files. Then find every other place that shows a name or picture by level number.
- `asm.py` is a small assembler. Remember the delay slot after every branch and call.
- Work out which registers your hook must keep; the caller may rely on ones you changed.
- Preload packs hold copies of archive entries. Change the archive and the pack must be rebuilt, or the game keeps loading the old data.

## Building a disc
`iso.py` (ISO 9660): replace a file in place when it fits, otherwise put it in the disc's blank padding and update the directory entry.

- Start from a clone of the original every time. Never patch a patched disc by hand.
- Check that the padding you use is really blank. A second build stage must begin after the first one's files.
- Build to a temporary name and rename at the end, so an interrupted build is never installed.
- Take a lock, and use per-process temporary names: other sessions build too.
- If another session is halfway through an edit, build from finished commits: `git archive COMMIT | tar x -C scratch`, link in the ignored folders, build there. Auto-sync commits half-done work too, so read what the latest commit holds.
- Test a `--test` build, then build the real one and compare every `DATA` file. Only the program should differ.
- After building, compare with the original: list the changed files and changed program words, and explain each one. `ps2.py diff A.iso B.iso` does this.
- Fix the checksum last (see emulator.md).

## Saves and memory cards
- `team/ps2card.py` reads and writes `.ps2` card images, error-correction codes included, and can format a blank one.
- `team/tdb.py` reads and writes EA's TDB database and reseals its checksums. `seal()` on an untouched save must give identical bytes.
- `team/game.py` checks whether a running emulator has the card open. Never write a card that is open.
- Change one table at a time and confirm in the game what each flag does.

## New 3D content
- Model from real references, and get the real sizes. Compress distances and scale big landmarks so they read from the game's camera.
- Bake light into textures; the console will not do it. Put small versions on the disc and full-size ones in the HD pack.
- Look at it with a quick render (`view1.sh`, about 8 s) before a 75-second trip through the emulator.
- **Solids are separate from scenery.** Test by running into every object from both directions, with the attack going both ways.
- AI-made meshes come out double-walled and torn. Remesh to a solid first, then reduce.
- Credit any photo used in a texture. Don't copy map screenshots into textures.
