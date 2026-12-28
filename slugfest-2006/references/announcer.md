# Announcer speech

Format of the speech file and how to **add** lines beside the originals.

## Format
All speech is in `MSLASSET.MS2` (top folder, not in SLUGFEST.CDC).
- Header: `1`, row count 16588, byte length of rows + names, then 12-byte rows from 0xC: id, offset, size. Row 0 is (0, file size, 0). Id top byte 0x20 = sound (13,540), 0 = event bank (1..3047). Then bank names in id order. Data at multiples of 512.
- Sound: 20-byte header (rate at 12, bytes at 16) + PS2 ADPCM; last two frames carry flags 1 and 7. Mostly 22050 Hz.
- Bank: counts at 8, five section offsets at 0x10; entries of 36 bytes from 0x60 (sound id at +8), then 16, 16 and 80 bytes per entry (length in ms at +0x40 of the last), then a cue map: cue number -> 1-based entry. A reader and writer rebuilt 2,988 of 3,047 banks byte for byte (*File*); the other 59 differ and were left alone.
- The driver walks the table with no fixed limits. The game program, not the driver, picks the cue: table 0x3d34c0, pairs of (bank, cue). So a new cue alone never plays.
- `pp_` = Tim Kitzrow, `cc_` = Jimmy Shorts, `x*_` = both talking, `hrd_` = home run derby, `plyr_ln_` = last names, `sa_` = stadium announcer, `shellvo_` = menus. Names ending `MDn`/`XDn` often follow a team or player name; `MUp`/`MSta` are often half sentences.


## Adding lines (*Live*)
- Let `MSLASSET.MS2` grow by starting it earlier on the disc, over the tail of `MSLASSET.MS4`, a file neither the program nor its sound driver names. Nothing else moves.
- Put the new sounds in a bank as extra cues, then send the call at 0x1dca6c (it starts a commentary line, 319d60) through your own routine. It looks the bank up by its handle (list at 0x3cd584) and now and then swaps the cue number for an added one.
- 198 lines in 112 banks were added this way, about 10 MB. 81 KB of sound memory was still free at the lowest point. All 13,540 original sounds stayed byte for byte the same.
- `../tools/msl.py` reads the file: banks, names, sounds as samples.
