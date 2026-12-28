# File formats

Checked by a reader built on them, or by reading the game's own loader. Archive, pictures, plain worlds and clumps, and COL are *Live*: files made this way load and play.

## Archive
`SLUGFEST.CDC` holds the files, `SLUGFEST.CDD` the index: count at 0x38, archive size at 0x3c, rows of 28 bytes from 0x40 = 20-byte name (the **last 19 letters** of the upper-case path), offset, size. The game reads the whole index at start and searches row by row, so rows can be appended and data can go behind the end of the disc image (raise the CDC size in the disc directory). `../tools/cdc.py` reads, `../tools/archive.py` adds (*Live*).

## RenderWare 3.6 chunks
Header: type, size, library id 0x1803ffff. Models are `GROUP 0x29, CLUMP 0x10 or WORLD 0x0B, GROUPEND 0x2A` in `.RP2`; textures `.TXD`. Most shipped geometry is PS2-native (VIF packets), but **plain (portable) geometry loads as well**; 53 shipped files are plain. So write plain files.

### Texture (TEXNATIVE 0x15)
8-bit with mips is raster 0x2a504. All mips are swizzled. A mip under 16 wide or 8 high sits in the top left corner of a 16 x 8 block (8x16 in 16x16) and takes that much room (checked on 330 of the game's own small mips). Writing them in plain order gives scrambled pictures at a distance. Palette in CSM1 order. Easiest way to make one: copy a shipped texture of the same size, rename it, replace pixels and mips (`../tools/texedit.py put`). Sizes that exist as 0x2a504: 8x8, 32x32, 64x32, 64x64, 64x128, 128x32, 128x64, 128x128, 256x64, 256x128, 256x256. There is no 128x256.
TXD struct = u16 count, u16 device (6).

### Distance setting: `<park>_N.MIP`
`STADIUM\0`, count, then 40-byte rows: name (32), K (float), 0. K decides how soon the smaller mips are used. Rule that fits five of the game's parks: K = log2(picture points per foot) - 10.6 (middle half within about 1), kept between -10 and -4. A new park without this file looks blurred from far away. `park.mip()` writes it.

### World (plain)
STRUCT 64: rootIsSector, origin 3f, triangles, vertices, planes, sectors, 0, flags 0x4001000c, bbox max 3f, min 3f. MATLIST, then a tree: PLANE 0x0A {struct: axis*4, value, leftIsSector, rightIsSector, left max, right min; left; right} or SECTOR 0x09 {struct: matBase, triangles, vertices, bbox min, max, 0, 0; positions 12; colours 4; uv 8; triangles u16 x4 = v0 v1 v2 material; EXT with BINMESH 0x50e, triangle list}. Vertex colours: 255 = picture as it is.

### Clump (plain)
STRUCT 1,0,0; FRAMES; GEOMLIST{GEOM{struct flags 0x1000e, counts, colours, uv, triangles u16 x4 = v1 v0 material v2, sphere, 1, 0, positions}, MATLIST, BINMESH}; ATOMIC 1,0,5,0. `../tools/park.py` writes both.

## Walls and ground: `DATA\COLLISN\<code>.COL`
- +0 centre 3f; +0x10 eight (x split, z split) pairs, one for each eighth of space; +0x50 triangles, vertices, count A, count B, 0; +0x64 offsets of triangles, vertices, normals, table A, table B, spare; +0x7c 32 offsets of cell lists.
- Eighth = (x<cx) + 2(y<cy) + 4(z<cz); quarter inside it = (x<split) + 2(z<split). List of cell `eighth*4+quarter` = triangle numbers, -1 ends. A triangle is in every cell it touches.
- Vertices 16 bytes (x y z 0), normals 16 (unit, right-hand rule), triangles 16 (three corners, flags).
- Fence tables: 12 bytes (slope start, slope end, triangle), slope = x/(z+128) as seen from the mound (0,-128). A = behind the mound, left to right by way of home; B = from right over centre field to left. The ring must be closed and star-shaped from the mound.
- Flags: 0x100 ground, 0x400 low step, 0x4000 set on fence triangles by the loader, 0x8000 ordinary solid. Usual: 0x8004 building, 4 sloped roof, 0x8002 fence, 0x103 mound, 0x403 plate and warning steps.
- Beside it: `.CHR` 96 bytes, `.POS` 128 bytes (copy a donor's), `.SHN/.SHD` = "BHSS", 1, 17408 brightness bytes for players standing there (245 = full light).

## Units
Feet. Home plate 0,0,0; y up; centre field toward -z; first base side +x; mound about z -60.

## Uniform archives (`.WAD`)
First word = length of the table part, then for each entry: hash, length of the name, name, size, data. `../tools/uni.py` reads and writes them.

## Large team pictures
`GO\BTM_LOGO_S00..S04.RTD` hold the 256x256 round badges of the team wheel and the corner of menu screens, several teams to a file. `LOGO_LARGE_S*.RTD` hold 128 and 256 ones. The badge fills x 9-249, y 3-243, with a soft shadow in the alpha.
