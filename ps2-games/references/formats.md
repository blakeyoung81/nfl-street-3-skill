# File formats: working them out, and what PS2 data looks like

## Contents
An unknown format · Archives · Compression · Pictures · Models · Collision · Animation · Text and databases · Sound · Films · Memory cards · EA Tiburon games

## An unknown format
1. Look at the first 64 bytes of several files of one kind side by side. Look for a signature, counts, sizes, and offsets that land inside the file.
2. **Sizes give a lot away.** 640 x 448 at one byte a pixel is 286,720, plus 1,024 for a palette of 256 colors.
3. Two entries that differ in one known way (same model, another color) show which bytes hold it.
4. **When guessing stalls, read the game's own loader.** Find the file's name or signature in the program, see who uses it, read the routine. It gives exact record sizes at once.
5. Write the reader. Then the writer. **Rebuild an original file and compare every byte.** Only then make new content.
6. Draw what you decoded. A wrong row length or swapped fields are obvious to the eye.
7. Run the reader over **every** file of that kind on the disc. The odd ones show the fields you misread.

Everything is little endian. Names in code may still be stored reversed when four letters are compared as one number.

## Archives
Usually: signature, number of entries, alignment, then a table of offset and size. Offsets may count from the start of the file, the start of the data, or in sectors.
- Are entries opened by number or by name? By number: add at the end and nothing moves. By name: look for a list of hashes.
- **Names stored as hashes** can be tested: hash names you find in the program and see whether they hit. Common forms multiply by a constant and add the next letter, often after changing it to capitals. The multiplier may be stored in the file.
- **Preload packs hold copies.** For quick loading, a game may store the same data again in one file per level. Change only the archive and the game keeps loading the old copy. Search the disc for 32 bytes from the middle of an entry (`ps2.py find GAME.iso 0x…`) to see all places that hold it.
- Alignment matters for reading from disc and for transfers to the graphics chip. Keep the original's.
- Archives nest. Write a walker that visits every leaf.

## Compression
Look at byte frequencies and at the starts of blocks first. Fixed numbers of code lengths at a block's start mean a deflate-like scheme with its own tables. A checksum at the end (Adler-32, CRC) proves each entry once you find the kind. You can often store a new entry uncompressed: check whether the archive marks that per entry.

## Pictures
- 4 or 8 bits a pixel with a palette, sometimes 16 or 32 bits. 4-bit is low half first.
- **Alpha runs from 0 to 128,** and 128 is solid.
- Palettes of 256 usually swap entries 8-15 with 16-23 in every 32. Palettes of 16 do not.
- Right colors but scrambled: the picture is **swizzled**, stored in the order the graphics chip takes it. `texname.py` has `unswizzle()` for the common case (an 8-bit picture sent as a 32-bit one half as wide and high).
- A half-size copy may follow the picture. Change both, or the old picture comes back at a distance.
- Picture memory is 4 MB for everything, and places have fixed sizes. A larger picture needs a larger place, or it is cut off, or **it writes over other memory and crashes** (seen: a 128x128 hat in a place for 64x64).
- Thin lines break into dashes far away. Use wide strips with soft edges and half-size copies.

## Models
- Triangle strips inside packets for the vector unit (VIF codes). Batches are small, often up to 48 points or so, because they must fit in its memory.
- A flag on a point means "no triangle ends here"; that starts a new strip.
- Facing flips along a strip: count from the strip's start.
- Point color 128 leaves the picture as it is. Some engines double it, so 64 is neutral and values over 127 wrap to black.
- Player models carry a list of bones per batch. Test new weights with the most extreme pose.
- Models with whole-number positions have a scale somewhere, one per axis or one per file.
- **Tighter strips save points for free:** repacking original level models to the same triangles in longer strips needed fewer points, proven by comparing the sets of triangles.

## Collision
**What you see and what stops you are often separate files,** and nothing checks that they agree. In NFL Street 3 one jumpable wall needs a picture, a solid and a panel. A solid whose name is not found is skipped without an error. So test by running into every object from both sides.

If a level looks right and collides wrong, compare coordinate systems first: the game may turn or mirror one of them.

## Animation
- Skeleton: parent number and offset per joint. Clips: angles per joint, packed in few bits around a base value, often with separate tables of base, scale and bit width.
- 16-bit angles where 65,536 is a full turn are common. Averages and mixes must go the short way round.
- A clip often carries a script: which frame when, plus events (footstep, sound, let go of the ball). A clip with the wrong events looks fine and breaks play.
- Contact and held objects may follow the bones, so changing a pose changes play.

## Text and databases
- Sports games keep teams, players and rules in real tables. Look for four-letter names that repeat. Rows can be packed to the bit, so a number may start in the middle of a byte.
- Every table and header may have its own checksum. Get "read, write, identical bytes" before changing a value.
- Limits hide in field widths: a 4-bit number stops at 15, whatever the table's size.
- Buttons and layout characters in a font are pictures too.

## Sound
vgmstream plays most PS2 sound and names the format. Making files is harder. For new songs or speech:
- Match channels, rate and block length of an original, encode, decode again, compare with the source.
- Check sound without hearing it: record the test emulator with a null sound output and match the recording against your file.
- Games with EA formats: `../../nfl-street-3/tools/songs.py` and `eaxa.c` decode and encode EA-XA; `film.py` writes the R2 kind for films.

## Films
Often MPEG-2 pictures in a simple container with sound chunks between. ffmpeg opens many directly, which also checks your own files. Keep a new film no longer than the old one and nothing else has to move.

## Memory cards
A PCSX2 card image is 8,650,752 bytes: pages of 512 bytes with 16 bytes of error correction. `ps2card.py` reads, writes and formats them. The save inside has its own format and its own checksums. Never write a card an emulator has open.

## RenderWare games
Many PS2 games use RenderWare: chunks of type, size and version (0x1803ffff is 3.6), pictures in `.TXD`, models as CLUMP 0x10, levels as WORLD 0x0B. Seen in SlugFest 2006 (*Live*):
- The game also loads **plain geometry**, not only the packed PS2 kind. Writing plain files saves the hardest part.
- Every smaller copy of a picture is swizzled too, and very small ones sit in the corner of a 16 x 8 block.
- Easiest new picture: copy a shipped one of the same size and replace name, pixels and palette.
- Reader and writers: `../../slugfest-2006/tools/rw.py`, `texedit.py`, `park.py`.

## EA Tiburon games
Madden, NCAA Football and the NFL Street games of that time may share formats. **Not tested on another game here.** Try the readers in `../../nfl-street-3/tools` first:

| Starts with | What | Reader |
|---|---|---|
| `TERF` | Archive with `DIR1`, `COMP`, `HSH1` | `terf.py`, `pack.py`, `named.py`, `huff.py` (type 5) |
| `QL01` | Preload pack | `terf.py` |
| `DB` | TDB database | `tdb.py`, `dbdump.py` |
| `SMF`, `DMF` | Still and moving models | `smf.py`, `dmf.py` |
| `MMAP` | Pictures | `mmaptex.py`, `mmaps.py` |
| `Apt Data` | Flash-like menus | `apt.py`, `aptw.py` |
| `SCHl`, `BNKl`, `ABKC` | Sound | vgmstream, `songs.py` |
