# Stadiums

## Lists
- 0x3c1220: 40 pointers to records, 37 used (0-36), 37-39 empty. 0x3c12c0: order list, same size. 0x3c9b40: light kind per park (write 1). 0x3ccb80: list of moving things per park (copy entry 37, the empty list). **For more than three new parks** copy the four lists somewhere longer and change every `lui`/`addiu` pair that builds their address (10 places for the first, 17 for the second, 1 each for the others). *Live* with four added parks.
- `< 0x25` tests to raise: 1083c4, 1084d0, 108514, 108594, 108614, 108694, 108714, 1087b8, 1088c4 and the name list 2bdf50, 2bdf98.
- Current park 0x51acd0, time 0x51acd4. Menu variable 0x1b62 = chosen park (read 2c8ff0, write 2c8fd0, object at *0x51a0c0).

## Record (0x50 bytes used)
+0 name, +4 caps name, +8 folder ("rp/"), +0xc day block, +0x10 night block, +0x14 mowing pattern, +0x18 small model for the map, +0x1c flag, +0x20 video board, +0x24 fireworks, +0x40 fog colour, +0x44 1 = sky picked by weather, +0x48 0 day only / 1 night only / 2 both.

## Block: 21 names (0 = left out)
0 world, 1 F grass, 2 SA sand, 3 MD mound, 4-6 W1-W3 wear, 7 WH, 8 WR, 9 CS, 10 VAR grass variation, 11/12 lens, 13 sky, 14/15 dugouts, 16 CF, 17 crowd cards, 18 LI chalk, 19 extra block, 20 ALP cut-outs. Textures come from `<name 0>.TXD`.

## Loading and drawing
1e1520 loads all parts by name; 1eb020/1eb3c0 draw: world with normal depth, then cut-outs, then the field layers with depth writing off. So solid scenery goes in the world, anything with see-through edges in ALP (far things first). KCmow and `crop` (infield logo) are **added** to the grass: black = nothing.

## Making a park
`../tools/park.py` has the writers (`Shapes`, `world`, `clump`, `txd`, `Solid`). Keep a donor's F/SA/MD/W/LI layers and its fence ring: then the diamond, base paths and running are right from the start. Repaint its grass and sand under the same texture names. Stay near 1 MB of textures. `stadium.py` draws the game's own parks without the game.

## Map screen (q_stadium_select)
Byte 0x518cac = 1 while it shows. UI object = *(*0x51a0c0 + 0xc): +0x300 frames since the last move, +0x304 the small model (free with 12d510, set both to 0: 2c4c00 loads the new one after 15 frames). Dots are objects inside QUICKPLAY.SSS; adding dots there was not tried. What worked: draw your own dots after the menu, and step through the added parks with an unused button.

**Locks:** the map refuses parks past 0x24 that are not in its unlock list. Changed at 2b3de8 (never locked) and 2be960 (no "create a team" message).
**Small models** in MINISTADIUM lie on their back (y toward the viewer, z up); the screen turns them.
- The random weather choice (107960) skips park 0x25. Change that number at 10796c (to 0x7f) or added park 37 never gets weather.

## Hidden parks
Records 30-36 are finished fantasy parks: Coliseum, Rocket Park, Monument Stadium, Midway Park, Atlantis, Empire Park, Forbidden City. All seven start a match (*Live*).

## Speed
In the test emulator a match showed 49 frames a second in park 0, 39 in park 28, and 36 in the heaviest added park. So compare a new park with the game's slower ones, not with its fastest.
