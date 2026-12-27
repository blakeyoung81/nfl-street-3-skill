# NFL Street 3: how the game is laid out

US version, SLUS-21482, checksum **E31B62CC**, 640x448. Checked on the disc or in the running game unless marked *guess*. First written 2026-12-25.

## Contents
1 Where the tools are · 2 Disc files · 3 Archives · 4 Fields · 5 Solids and loose objects · 6 Players and gear · 7 Textures · 8 Menus, letters, loading screens · 9 Program map · 10 Memory in use · 11 Saves · 12 Playing and testing · 13 Recipes · 14 Unsolved, rosters · 15 Particle effects

## 1 Where the tools are
The readers named here (`terf.py`, `smf.py`, `coll.py`, `tdb.py` and so on) are in [../tools](../tools); see [tools-here.md](tools-here.md). They read your own disc, found through `NFLS3_ISO`, and never write to it.

Paths such as `world/tools/build.py`, `backyard/tools/`, `combine/`, `graphics/`, `art/`, `pcsx2/` and `team/` belong to the separate mod project (private). They are kept as pointers to worked examples: the mod adds fields 10 to 12, a mascot head, a walking figure, new menus and sharper pictures, and builds all of it into one disc from the untouched original.

## 2 Disc files
All in `DATA/`. The program is `SLUS_214.82`.

| File | Holds |
|---|---|
| `ENVRNMT` | Fields: scenery, sky, solids. 117 entries, 9 per field |
| `GAME0-9.QKL`, `FE.QKL` | Preload packs: copies of what each field and the menus need |
| `PLAMODEL`, `PLAFACE`, `PLAHAIR`, `PLARHAIR`, `PLAHAT`, `PLAGLASS`, `PLAJEWEL` | Player models |
| `PLATEX` | 16,259 player textures: skin, faces, jerseys, gear |
| `PLADYNCL` | Rules for team colors, as text |
| `OBJDEFS`, `OBJMODEL` | Barrels, crates, cones: physics as text, and models |
| `LOADDATA` | 68 loading screens |
| `UIS_*` | Menu pictures. `UIS_FSEL` 24 field photos, `UIS_TMLO` team logos, `UIS_PORT` portraits, `UIS_INGM` in game |
| `MAINFLOW`, `PREGAME`, `GAMEOPTI`, `TEAMEDIT` … | Menu screens: EA "APT" movies (Flash-like) with their pictures and wording |
| `TEMPLATE` | Databases: entry 1 match, 2 game facts (fields, gear, plays, teams), 4 scores and options, 5 a new save |
| `DB_TEAMS` | Entries 1-32 are the NFL teams and players |
| `FONTS`, `UIS_FONT` | Letters |
| `ANIMDATA` | Animation. Not decoded |
| `MOVIEDAT` | 16 films, MPEG-2, 640x448. Can be replaced: see 13, New film |
| `CHATDATA`, `MUSIC`, `AMB*`, `UISOUND`, `FIELDSFX` | Speech, music, sound |

## 3 Archives
**TERF** (`.DAT`), tools `terf.py`, `pack.py`, `huff.py`, `nest.py`:
- Header `TERF`, size, alignment (u16 at 12), entry count (u16 at 14). Then chunks: `HSH1` optional hashes, `DIR1` offset and size pairs counted from the start of `DATA`, `COMP` optional type and unpacked size, `DATA`.
- Entries are opened by plain number, so new ones can go at the end.
- Type 0 is stored, type 5 compressed. Type 5: bits read from the high end, blocks with 285 + 30 code lengths of 4 bits, deflate-like. Length code 284 means 227. Ends with an Adler-32 of the plain data.
- Archives nest inside type 5 entries. `nest.walk(bytes)` visits every leaf; `dec.py NAME` unpacks one to `work/dec/`.

**QL01** (`.QKL`): file names, then records of kind, file, entry, offset. Kind 0 is an archive's header, 1 one entry, 2 a whole file. They are copies: **change an archive and rebuild every pack that carries it** (`make_disc.py` `with_files()` does).

**TDB**: EA database (`team/tdb.py`). Names in the program are byte-reversed.

## 4 Fields

| ID | Menu name | File prefix | First entry in ENVRNMT | First loading screen |
|---|---|---|---|---|
| 0 | Florida | DTP | 0 | 28 |
| 1 | Washington, D.C. | IRT | 9 | 34 |
| 2 | Michigan | All | 27 | 26 |
| 3 | Colorado | CEN | 54 | 24 |
| 4 | California | CAG | 63 | 20 |
| 5 | Georgia | REC | 18 | 16 |
| 6 | Illinois | CON | 45 | 22 |
| 7 | New York | AQA | 36 | 18 |
| 8 | Ohio | EARS | 72 | 30 |
| 9 | Texas | LEG | 81 | 32 |
| 10 | Salt Lake City | ours, on Georgia | 117 | 68 |
| 11 | High school field | ours, on Georgia | 126 | 70 |
| 12 | Backyard | ours, on Colorado | 135 | 72 |

The nine parts: +0 scenery, +1 solids, +2 sky, +3 ground, +4 to +6 painted layers, +7 shadows, +8 a text file.

**Space.** Units are about yards. x across, y along, z up, ground at 0.

**Each field has its own size, set in the program**, not in its files: ten routines found through a jump table at 0x51f0f0 (read at 0x271e58). They fill 0x56b408 half width, 0x56b40c goal line, 0x56b410 end line. 0x366b90 returns the goal line to the rules.

| Field | Half width | Goal line | End line |
|---|---|---|---|
| 0 Florida | 17.5 | 35 | 45 |
| 1 Washington | 14.25 | 30 | 40 |
| 2 Michigan | 17.5 | 38 | 48 |
| 3 Colorado | 17.5 | 40 | 50 |
| 4 California | 20.5 | 37.5 | 47.5 |
| 5 Georgia | 17.6 | 42.5 | 52.5 |
| 6 Illinois | 14 | 35 | 45.5 |
| 7 New York | 15.15 | 30 | 37 |
| 8 Ohio | 19.07 | 32.5 | 42.5 |
| 9 Texas | 17.75 | 30 | 40.2 |

An added field takes the size of the field it is built on, so paint its goal line there. The original painted goal stripes sit on these numbers (seen on Florida, Michigan, Colorado, California and Ohio). Player one's team attacks toward −y.

**Direction trap.** World fields are modelled facing +y and turned half round when written (`TURN` in `smfw.py`). Solids are not turned. A field written in game directions must set `TURN` to 1 while writing and restore it. Always check scenery against solids.

**SMF models** (`smf.py` read, `smfw.Scene` write): textures up to 256x256 or so, 4 or 8 bits, sides powers of two from 8 to 512.
- **Scenery colors are doubled:** 64 is neutral, over 127 wraps to black. `Scene` halves for you. The sky is not doubled: set `scene.gain = 1`.
- Ground sits at about z −0.09, paint 0 to +0.014, shadows +0.02.
- Budgets that worked: scenery up to 1.9 MB and 34,000 points, whole preload pack up to 6.5 MB.
- **What limits a field during a match is its shapes, not its pictures.** Scenery and FieldPass shapes stay in the main heap for the whole match; their textures are not kept there. A field that loads fine can still leave too little: with 843 KB of field shapes the play menu never came after the first play, and the heap had 137 KB free (largest piece 57 KB). With 714 KB of shapes and 327 KB free (largest 265 KB) a match went on. Stay near 710 KB, and play past the first play before trusting a field. (*RAM*; the lack of memory as the cause is a strong ***guess***)
- **Reading the heap:** each block has 16 bytes in front: previous block, flags (0x1000c used, 0xc free), heap record (0x672f90), next block. The record's word at +0x2c is the total free. (*RAM*, agrees with a walk of all blocks)
- **Replacement names for field textures stored with a half-size copy:** PCSX2 hashes the full picture and the half-size copy together (both in memory block order, full one first) and names the result by the full size. A file named from the full picture alone is never loaded, with no error. Every such texture in the test field matched when named this way, and the sharp ones then showed. Quick check: paint the replacement pink and look. (*Live*)
- **Ground as layers:** a repeating lawn picture in FieldPass1, with lines and shade as see-through quads in FieldPass2, stays much sharper than one stretched picture. Use material mode 6 for see-through ground: 0x206 did not show there. Slow colour changes go in the point colours. (*Live*)
- Keep tall things back: goalposts at y ±64, because at ±50 the crossbar blocks the camera.

## 5 Solids and loose objects
**Collision file** (part +1, `coll.py`): magic 0x6c, 18 counts from 0x10 (each followed by an empty pointer), tables from 0xa4, then a search tree.
- Table 1: ground triangles with surface type (2 grass, 3 dirt) and four brightness values that light the players. Not heights.
- Table 3: object names, 24 letters. Table 9: placements: position, turn in degrees, name number.
- Table 11: four spots for banners. Table 15: wall panels: normal plus four corners.

**Wall panels** are what players run along and jump off. They must face the player and be over 1 yard high. Tested in the backyard:
- Press X within about 2 yards of the panel. From 2.6 yards it is only a plain jump, which looks like a broken wall.
- Animation codes (bytes 2-3 of an animation track, player +0x34c counted from 0x6414b0): `c800` wall spring-off, `aa00` plain jump, `6b00` running.
- Corner order: use the original game's own rule, read from all 36 panels of the drive-in field: standing on the field and facing the wall, first corner on the **right** for x walls: `-x` normal goes high y to low y, `+x` low y to high y, and by the same turn `-y` goes low x to high x, `+y` high x to low x. As a formula, second minus first = the normal turned a quarter left. `makeworld.collision()` orders them for you. The reversed order also worked on both high school sidelines and the backyard's east and picket fences, but stopped the building wall's spring-off, so don't rely on it.
- More animation codes: `b000` kick straight back off the wall, `be00` climbing it (both seen head on), `ac00` landing. These codes are the low bytes of clip numbers and, from the code, belong to the leap (state 0x62), which reacts to touching a **solid** and never reads the panel. So `c8`, `b0`, `be` show that the solid works; one live test at the high school field's end wall gave the leap (code.md). Details in code.md. The score shows style names such as "Loop da Loop".
- **A panel does not stop anyone.** Without a solid behind it the runner goes straight through. It took a ball-carrier test to find this on two fields that looked right.
- Put the panel just outside the sideline and about 0.9 yards in front of the solid (sideline 17.5, panel 17.47, solid 18.4). For a hard wall right at the line, 0.3 in front also works (panel 17.45, solid 17.75: he stops at about 17.2). A panel further out than where the solid stops him (about 0.6 before its face) never fires. A runner is out of bounds at about x 19.6, so walls further out are never reached.

**Object names** are looked up in OBJDEFS by hash: for each capital letter `h = h*10 + code`, 32 bits (the 10 is stored in the file's `HSH1` block). We only use names that already resolve; adding a new entry and hash may also work (*guess*, not tried). A name that does not resolve gives no error: the solid is just missing (`DTP_*` failed this way). Free for new uses: `ALL_*`, `CAG_*`, `con_*`. Taken: `ALL_Build04-06` (entries 90-92) by the high school and Salt Lake City walls. Taken by the backyard: `IRT_BUILD01-04` (entries 170-173), and `OBJ_BARRE07`, `OBJ_CONE`, `OBJ_TRASH08` as barrel, cone and bin.

**Physics text** (OBJDEFS): boxes and cylinders. X is the same, Y is up, Z is −(field y).

**Making real things jumpable.** A thing needs up to four separate parts, and the game does not check that they agree:
1. Its picture, in the scenery (`scenery()` in `yard.py`).
2. Its solid shape, in physics text (`odf()`, `solids()`). Mass 0 means it never moves. One text can hold many boxes and posts, so four spare names cover a whole yard. Its placement is at 0,0,0 and the shapes carry the real positions.
3. Wall panels on the sides a player can reach (`around()` inside `collision()`), a little over 1 yard high for furniture.
4. For things that get knocked about (barrel, cone, bin): one of the game's own loose objects, recoloured (`models()`), placed in table 9 at its own half height.

The new field must also carry these in its preload pack. That is the field dict's `swap`; `solids` replaces the text and `models` the 3D shapes.

Results in the backyard with X:

| Thing | Result |
|---|---|
| Fences, building wall | Wall spring-off |
| Chair, fire pit, barrel | Hurdle; also jumped off a barrel's top |
| Picnic table | Special move over the top |
| Wheelbarrow, planter | Solid, but no clean jump seen |
| Bin, cone behind the goal line | Not tested: the touchdown ends the play first. Put props on the playing side |

**The drive-in base field's own invisible walls** are objects `REC_WALL07` and `REC_WALL08` (OBJDEFS 478, 479), placed at 0,0,0. Clearing its table 9 removes them along with the trash cans.

**A wall behind an end zone** blocks part of the view when a play is pinned at the goal line. Keep it low (1.6 yards, still rideable), with a plain dark back at least 1 yard behind the front: 0.3 yards flickers through from the far end, and a single face shows its letters mirrored.

**A figure that walks around** (`world/tools/walker.py`, used from `build.py`):
- Field scenery is drawn straight from its place in memory, so rewriting a mesh's points (int16) each frame animates it. The routine is hooked at 0x2725e4 (originally a call to 0x271f48, once a frame, also while paused).
- Eight whole poses and a path of 512 places are stored in the scenery file. They must sit right after the meshes: the game reuses everything after the textures once those are uploaded.
- The routine finds its tables by scanning 0xA00000-0x1C00000 for the word `COAC`, 64 KB a frame, and scans again if the word is gone. Survives quitting to the menu and playing a second match.
- Making one: a picture with arms straight out, `spark.py mesh`, `bl_mascot.py` (1,200 triangles), then a small script that bends arms and legs by share of height and width. No skeleton needed. Look at its preview strip before building.

## 6 Players and gear
**DMF models** (`dmf.py` read, `dmfw.py` writes rigid head gear): 75 bones, parts in named groups. Triangle facing alternates from the start of each strip.
- **Create-a-player lists** (*Code*): the head shape list starts at 0x105800, with its count (7) at 0x105804. Names come from the pointer table 0x4fe5a0, and 0x106870 says which are allowed for each build. The editor's build is at 0x5564bc and comes from the weight (0x12eff8); its nine picks are at 0x5d3b10.
- **Skin pictures are found by name** (*Code*): 0x34eb30(name) gives the entry number or -1. 0x34ed98 looks up `PLATEX_FACE_CAP%02d` for skins 1-12, and 0x1f76a8 looks up `PLATEX_<part>_<build><skin>` for each part no clothing covers. Brows and stubble are one 64x64 layer on top (0x34ee10).
- `PYBT` is 3 bits in every player table (rosters, created players, saves), and the game uses only 0-3. *File.* Read by 0x230bc0, set by 0x230d28.
- Bodies 2,700 triangles near and 1,500 far; faces 770 and 400; gear 600 and 300.
- **Always use the near version:** 63 records at 0x4df100-0x4e0440 hold the switch size (0.3 near, 0.0725 far). The disc sets them to 0.001. No speed loss was measurable.

**Hats:** PLAHAT entry = `((style−1)*14 + shape*2) | 1` near, +1 far; 7 head shapes. Original styles 1-18. **Style 19 is our mascot head**, entries 253-266, worn by player slot 3 on field 11 (`gear.py`). A full head also needs its texture slot enlarged, hair and face parts hidden, and a neck.

**Outfits:** 0x55d5a0, 0xbc bytes a player: +0x6c head shape, +0x70 hat style.

**The gear list** is `GEAR` in `TEMPLATE` entry 2, 542 rows (*Code*, and read from the tables; adding rows is not yet seen in a running game):
- `GRTI` type (0 hat, 1 eyes, 5 wrist, 6 glove, 7 sock, 8 shoe, 9 shirt, 10 pants, 11 chain, 12 medallion), `GEID` number within the type (what the player's `PHAT`, `PEWR`, `PWRT`, `PSHO`, `PJCT`, `PMED` hold), `GPKY` key over the whole table, `GRSI` model kind, `GBST` texture name, `GRNM` shown name.
- Edit menus list every row of a type (0x133ef0). A row without an `LGER` row counts as open (0x22da60).
- Most textures are found by name: `PLATEX_<GBST>_<slot>`, slots HAT, EYE, WRIST, SHOE, LOWERSHIN and so on (built at 0x1f7348). The name number is `h = h*base + letter`, upper case, 32 bits, base in the archive's `HSH1` part at +20.
- **A player's own head and face go by name** (0x230a98, *Code*). For `PRTY` 0 or 2 with `PRFC` 255 the name is `PLNA` + `PFNA`, capitals, letters A to Z only, at most 27; any other `PRFC` gives `GEN%03d`. Then `HEAD_MODEL_<name>_2700` in PLAFACE, `PLATEX_FACE_<name>` in PLATEX, `HAIR_MODEL_<name>_2700` and `_1500` (with `HAT` before the number under a hat). No own hair: the generic hair for `PHAR` and the head shape. No face: `PLATEX_TEMPLATE_FACE`. So a new face needs one picture and **two** head models: `HEAD_MODEL_<name>_1500`, the lighter one for far away, must be the entry right after `_2700`, because the game loads the found number + 1 (0x34cfc0, 0x34bda0, *Live*; all 559 original players have the pair). Without it the next big model lands in the far head's place (at most 108,372 bytes), and the match crashes while loading; with the pair it loads and plays (*Live*). Both models have the same groups, so one reshaping works on both.
- **Hair on the general heads** (0x34cdc0, *Code*; the entries were checked on files): PLAHAIR entry = `HRMD` * 28 + head shape (`PLHT`) * 4 + 1 near, + 2 far, + 3 and + 4 the same under a hat. `HRMD` comes from the HAIR table by `PHAR`. A named player uses their own four `HAIR_MODEL` entries in PLARHAIR instead (0x34ce80); copies of the general ones work there (*Live*). Empty ones make a bald player with nothing under the hat.
- **The plain head that every named player shares is head shape 0**: hair and hats of shape 0 fit it, so give a new named player `PLHT` 0 (files, *Live*).
- **What differs between two named heads** (files, *Live*): only groups 1 and 160 (how far each point of the shared head moves, near and far) and 54 and 107 (where the two eyeballs, groups 53 and 106, sit). Everything else is the same for everybody. So reshape 1 and 160, and take 54 and 107 from the player whose eye openings you copy, or the eyes end up on the cheeks. Not every head file holds a movement for every point of the neck.
- **The neck depends on the build** (`PYBT`, 0 heavy to 3 slim): points of the head with y 5200 and more move the same way in most players of a build. A slim neck on a heavy body leaves a gap at the collar (*Live*).
- **The shared head is open on top and the hair closes it.** The picture of a general hairstyle is PLATEX 13911 + `PHAR` (*RAM* for 10, 41 and 47). Style 10, Balding, is see-through everywhere (alpha at most 200), so on a named player you look into the head (*Live*). Check that most of the picture is solid before using a style.
- **Hair color is a tint** from the CPHR row whose `CPLI` equals `PHA1`. The game reads the rows into 0x560f98 + (`CPLI` + 0x80) * 16 at the start (0x229b40, *Code*), so a new color is one more row; the table is full at 12, so make it larger first. Gray (7) is only 153 and looks nearly black in a match (*Live*).
- **A named face must be as bright as the game's own skin** of the same `PSKI`: hands and arms keep the general skin picture. The cheek of PLATEX_FACE_CAP01 is about (129, 85, 56). Brighter faces look powdered beside dark hands (*Live*).
- **What makes heads differ** (*Code* and files: decoded and drawn for 4 players). Group 0 of a head file is the same plain face in all of them, 710 points. Group 1 holds the difference: per packet, at address 1, x y z steps and the point's number inside the packet; at address 2 the same for normals. Groups 159 and 160 are the same pair for the far model. Rewriting the steps in place gives a new head. Points that belong to the neck, throat and back of the head are in other bones' space: leave them alone.
- **Face picture:** 256x128, 8 bit. Face in the middle, ears beside it, eyeball top left, teeth bottom left. The front view of the head gives a head point for each picture point, so a front portrait can be laid on it. Eye centers in head units: x 1170, y 1940. The eyes are real holes with eyeballs behind them.
- **Chains and medallions go by number instead** (0x1f8308): chain picture `0x3b7e + chain`; medallion `0x3b87 + 2*(medallion-1)`, +1 with a platinum chain (2, 4, 6, 8); `0x3656` without one. Model (0x1f9188): PLAJEWEL, 336 entries for each chain shape, 24 for each medallion shape. Medallions from 13 up share one plate: symbol on the upper two thirds, stones for the rim below.
- `GRSI` to hat style: 0x1f8120. 0x1f7a10 switches body parts and skips kinds above 43. Only styles 15 and 16 hide the hair (0x1f88c0).
- The seven head shapes of a hat are nearly one straight-line change of the first (typical error under 100 units of a 6,500 wide head, 190 for shape 2), so a new hat can be made once and moved to the others.

## 7 Textures
**MMAP** (`mmaptex.py` for player textures, `cards.linear` / `cards.put` or `backyard/tools/mmap8.py` for menu pictures).
- Player textures are swizzled 8-bit with a half-size copy. Menu pictures and loading screens are plain rows.
- Sizes: heads 256x128, torsos 256x256, field photos 512x256, loading screens 640x448.
- HD skins: `hdplayers.py sheets`, `send`, `cut`. `cut` also adds back cloth grain that the upscaler smooths away (`detail()`): what the original has and the shrunken big picture lacks. 1,814 different player textures; four times larger, on a ComfyUI server (`COMFY_URL`).
- The older jersey pictures in `art/upscaled` have invented colours: of 194 checked, 119 were more than 5 of 255 off at their worst spot, two more than 20 (Seahawks jersey `1b88ca25d584cae0`: purple trim). `art/install.py` copies them over `hd/players`. All 184 were remade with `hdplayers.py`: median error 1.9 instead of 5.4, worst 13.4 instead of 62.5 (measured on the files, not yet seen in the game). `hdplayers.py` keeps the original colours; check new pictures by shrinking them and comparing with the original.
- Several folders can hold the same picture name, and the last one copied wins. On 2026-12-25 sharpened originals hid 92 redrawn menu and loading pictures. After adding a picture set, compare its names with what `art/ui/build.py OUT_FOLDER` writes, then look at a loading screen in the game.

**Sharper originals** (`graphics/`, steps in its README): every field, menu, effect and football picture that `art/` has not redrawn, enlarged on the Mac with Real-ESRGAN.
- `graphics/mmaps.py` lists every MMAP outside the character archives and which are still old. Formats in the header: 6 = swizzled 8-bit, 1 = 8-bit rows, 0 and 5 = 4-bit rows. The 32x32 chain and medallion pictures in `PLATEX` are also format 5 but are swizzled: a 16x8 32-bit upload read back as 4-bit. All 96 decode and pack again to the same bytes. Their half-size copy holds only its top rows, a quirk of the original tool. Archives nest; `nest.walk` opens them.
- STATMOD 131 and up are the team footballs, UIS_PORT the portraits, UIS_FSEL the field-select paintings, MINIGAMP the minigame paintings, STATMOD 113-123 splashes and glows.
- The enlarger wipes grain off grass, dirt, concrete and snow. Add a grain map sized in yards, or the ground looks like plastic. Leave cracks and stains out of it: anything that stands out repeats like wallpaper.
- 16-colour pictures enlarge into hard blotches. Blur them by about 1.3 original pixels first (`PRE`).
- Glows and soft shadows: only smooth them. The game stacks many lamp glows (`b54c04`, `7259e7`), so any step in one shows as rings; `round_glow` rebuilds them without steps.
- The enlarger misreads words 16 pixels high ("Team 1" became "Team !"). Letter them again. It also smears speckled see-through dirt: only resize that.
- **Rain and snow** are one sheet, `afd3dd29363b4759` (256x128, 40 faint blobs in frames). The game stretches a blob into each streak. Sharpened, the blobs became hard chips and the rain turned into dashes. `graphics/keep.py DUMP` puts the original back. Found by comparing the pictures Florida uses with replacements off and on; checked in the game.
- Lamp beams `ac0471`, `beb44c`, `c09ea0` have 16 brightness steps: `GLOW` in `graphics/fields.py` blurs them by about 2.6 original pixels before enlarging. Pictures in `SAME` stay at their first size.
- To find who draws something: turn `LoadTextureReplacements` off, clear the dump folder, load that field, and compare the dump with the replacements. Do not filter by size: the rain sheet is 256 wide.
- `graphics/check.py` finds pictures that drifted from their original. Look at its worst ones, then at the game.

## 8 Menus, letters, loading screens
- `loading.py`: tips worded in `screens.json`, scenes in `ui/scenes/`. The progress block shows through a hole at x 30-262, y 410-424 of 640x448; keep it transparent.
- `panels.py`, `icons.py`, `cards.py`: badges, meters, posters, location pictures. `buttons.py` with `buttons.txt`: the 85 controller buttons, tick boxes, locks and online signs, which came in five clashing sets (LGENERAL 2-3, LCOMMON 1, ARTINGAM 0, UIS_BUTT, PGENERAL 2). `pictures.py` with `pictures.txt`: field-select paintings, minigame posters, city icons. `fonts.py`: 64 letter sheets.
- `shapes.py` with `shapes.json`: 23 brush strokes, splats and torn frames (MAINFLOW 16, 23, 29, 31; LCOMMON 0; PGENERAL 1; UIS_INGM 10, 11, 14, 20, 21, 23). The game tints most of them and puts text on top, so keep the box and the plain color. The name plate `8609e4` is 128x64 and its text sits around y 28: a plate drawn only in the top half leaves the name hanging below it.
- The Respect the Street map is four 256x256 pictures that join into one (left to right, top to bottom: `40c067`, `d8ed5b`, `6faef2`, `4b1b27`). The game puts city signs on top at fixed places, so `map.py` keeps coast, routes and names where they were. Seen in the game with California and Colorado in the right spots.
- The game turns the team color chip `f8feb4` to three angles, so it must be round. Titles use `2b0f7d`.
- **Loading screens on the disc:** `LOADDATA` entry N is screen N, a 640x448 256-color picture. `loading.files()` redraws them at that size, so they show in any emulator without an art pack. A changed picture gets a new replacement name; `on_disc.py` works out the new names from the finished disc and saves the sharp versions under them, so install the art after building a disc. (Seen in the game)
- **Loading bar color** is four words of the program: 0x38DDA0 `240400FF` and 0x38DDB4 `24046A00` load red and green, 0x38DDC4 `3C050013` holds the blue and the see-through part, 0x38DDAC `3C0AFF00` clears the old blue. Leave out the last one and an orange bar comes out pink. (Seen in the game)
- **Menu pictures on the disc:** `on_disc.py` redraws them inside their archives. `where.json` gives archive, entry, [entry inside that], level. Length and format must stay the same, so a 16-color picture stays 16-color.
- **The wall behind the menus** is `BACKGRND` entry 0, inner entries 6, 5, 4, 3: top left, top right, bottom left, bottom right, 256x256 with 16 colors each. A photo needs dithering, and two colors kept for whatever stands out, or it bands and changes color at the joins. (Read back from the built file, not yet seen in the game)
- **Portraits:** `UIS_PORT` has 693 (0-692). A player's PSXP picks one. New ones go at the end as 64x64, 8-bit, plain rows (`portraits_disc.py`). (Live)
- One picture can sit on the disc at two sizes with the same palette hash. After redrawing a logo, search for that hash: a half-size league shield on the Texas wall was missed that way.
- Test discs carry a button mailbox in the program (0xF8010). The finished disc doesn't, so scripts that press buttons through it do nothing there.
- PCSX2 reads the list of replacement pictures only at start. Restart it after adding files or it shows the old ones.
- The picture model for `scenes.py` runs at cfg 1, so it ignores negative prompts. "No helmets, never a stadium" draws helmets and a stadium. Describe only what should be there. "Jersey" and "football player" also bring brand marks.
- Pictures chosen by the `ENVR` table (`EPIC`, `EPC2`) show in the location list. **Quick Game's photo is separate:** baked into PREGAME entry 2 (`menuphoto.py`).
- Letters in a match get a new texture name each time, so the `HD menu letters` patch writes them into memory. `ramfont.py` rewrites only its own section. It leaves the game's own drawing of ® © ★ in place (word 0x12481248 means "keep"); those areas must not reach into letters, or a, c, e and z of the headings show specks of the old ones (fixed 2026-12-25, seen clean in a match).
- **Where the game shows its own name.** `art/ui/brand.py` covers all of these with the new logo; full names in `art/ui/brand/names.json`. NFL Street 3: BOOT 0, MAINFLOW 1, UIS_COMN 16, UIS_FRON 35 (main menu), UIS_ONRE 0, UIS_BNRT 0. Street 2: LGENERAL 1. EA Sports and BIG: LGENERAL 4 and 5, QGENERAL 0, UIS_COMN 5 to 7, CHNL_IMG. In matches: the hanging banner `334f95` (Texas and New York seen), the subway sign `7e0d2c`, the New York sign `64bdeb`, the green flag `cc5ba9`, the box prints `8957d5` and `fe7934`, and two footballs in STATMOD. The 93 created-team flags from UIS_BNRT 44 on, plus the two player flags at the end, have a small one printed sideways.
- The music pop-up is several pictures: round badge, orange bar and an end tab. The tab is `693316`, a picture the game composes, which is not in any archive; changing `ae499c` or `63f6c7` alone does nothing there. (Seen in the game)
- The main menu draws its logo half see-through. A replacement with alpha 255 instead of 128 comes out solid. (Seen in the game)
- Play-call icons in UIS_INGM 0 to 6 get their color from the game, so draw them grey. `bfedd8` is the bottom edge of the pause box.
- The logo, menu background and first loading screen use the custom team art listed in `art/pack.json`.

## 9 Program map
Address = file offset + 0xFF000. `gp` = 0x555bf0. **Below about 0x1D0000 is menu code and is wiped during matches.**

| Address | What |
|---|---|
| 0x3cb3f8 | Reads the TV setting; returning 1 turns on real 16:9 |
| 0x2725e4 | Per-frame field update call; a walking figure hooks it |
| 0x3dc14c | Called every frame; test discs hook the controller here |
| 0x555c98, 0x54e2bc | Frame counters. Use them for speed and to time tests |
| 0x54f248 | Frame counter that runs in the menus, about 30 a second (the two above stay at 0 there) |
| 0x2723c0 / 0x272980 | Set / get current field |
| 0x271c30 | First archive entry of the field |
| 0x22b5c8 | Opens a field's database row |
| 0x4fea30 | Location order; twelve count checks at 0x13f838-0x13fcd0 and 0x11f4fc |
| 0x38d1d8 | Picks the loading screen; table at 0x53bf40 |
| 0x203a38 | Loads the solids |
| 0x1f81e0, 0x1f8bd4, 0x1f8de0 | Hat style, gear texture, end of outfit setup |
| 0x3c77c4 | Attaches a font; the letters patch hooks it |
| 0x404e50 | Copies movie frames to the screen |

**Live match memory:** players at 0x6414b0, 0x1520 bytes each, 14 of them (0-6 yours); position x, y, z at +0x198; animation tracks at +0x34c (the state stack is at +0x33c; code.md counts from 0x6414a0, so add 0x10). Positions are turned so the offense always goes +y; world position is the negative when byte 0x39 of the struct at 0x631390 is 1. `t9` objects are placed exactly as written in every match.

## 10 Memory in use
| Range | Used by |
|---|---|
| 0x8C000-0xAAFFF | Letters and movie patches |
| 0xF8000-0xF8020 | Chosen extra field; walking figure's table address, scan place and step count at 0xF8004, 0xF8008, 0xF800C; test button mailbox at 0xF8010 |
| 0x475600-0x475B97 | Our code on the disc: 1,432 bytes, 1,176 used on a test disc (256 free). The last word (0x475B94) keeps the checksum |

Other unused functions that stay loaded: 0x49b218 (1,568 bytes), 0x49ae88 (892), 0x4ba120 (616). 0x464290 (1,396) holds the season switch and the team list rules, 1,204 bytes. Check again before using one.

At most **four** extra fields: the order table has 14 places. Three are used.

## 11 Saves
Card saves: `BASLUS-21482C<name>` is a profile with one TDB database; `BASLUS-21482BOptions` is options. The game loads the last custom team on the card.

| Table | Holds |
|---|---|
| `CRTM`, `CRPY`, `CRPP` | Custom team, its players, their 128x128 portraits |
| `LTEM.TVIS` = 1 | Hidden teams open |
| `LGER.GLCK`, `HLCK.HLCK`, `TLCK.TLCK`, `LFBS.LFBL`, `LDCL.DCLL`, `LKLG.LGLK`, `LKEN.ENLK` = 0 | Gear, hair, tattoos, balls, decals, logos, bonus fields open |
| `CHTS.CHUL` = 1 | Cheats listed (`CHEN` turns one on) |
| `CHIN.CICP` | Credits |

Skills are ten fields up to 100: `PPSS PSPD PAGI PCTH PJUM PBTK PBLK PCOV PTAK PDFT`. That 100 is the cap is a *guess*. Team colors are numbers 0-127 in a 16-wide picker.

Tools: `team/editor.py` in the mod project, `tools/unlock.py [card]` here. All refuse to run while the game has the card open.

**Team size.** `CRPY` has room for 15 players; ten were played. A match fields seven a team.

**Who plays** (Code, and three matches). 0x234a90 copies the team at the start, picks a random style and calls 0x1ee040 and 0x1eda00, which keep taking the best (player, spot) pair. The score (0x1ed8f0) is the skills that matter for the spot, times 1.1 if `PBPO` names that spot. 0x1edd80 puts the seven into spots (list at 0x55d220, 14 a team) and 0x1ea7f0 writes `DCHT`. To force seven players, give them 100 for every skill and the rest 50. A gap of 5 was too small.

**Looks in `CRPY`** (lists from `TEMPLATE:2` tables HAIR, CPHR, GEAR and FCHR; seen in a match unless marked).

| Field | Holds |
|---|---|
| `PHAR`, `PHA1` | Hair style and color: 0 black, 1 blond, 2 dirty blond, 3 blue, 4 brown, 5 light brown, 6 red brown, 7 gray, 8 green, 9 pink, 10 purple, 11 red |
| `PFFH`, `PFHC` | Beard: 0 none, 1 beard, 3 goatee, 5-8 mustaches, 9-11 sideburns; its color (*guess*) |
| `PSKI` | Skin, 0-11 |
| `PEWR`, `PHAT`, `PSRT`, `PPNT` | Glasses, hat, shirt, pants. Shirt 117 is a hoodie in team colors, which hides the number |
| `PYBT`, `PWGT`, `PHGT` | Build (0 biggest, 1 strong, 3 average, 2 slim), pounds over 160, inches |
| `PSXP`, `PPOS`, `PBPO` | Portrait number, position, natural spot |

**Names over players** show only `PLNA`, up to 13 letters. For a full name, put all of it there and leave `PFNA` empty. In memory the first name is at player +0xbb7.

**Portraits.** `CRPP` holds nine. A tenth can go on the disc: UIS_PORT.DAT entries 675-692 are blank 128x128 pictures, and `PSXP` = the entry number points at one. When a save loads, its pictures get free numbers from 675 up, and for 675-692 the game looks in the save (0x2562f8); numbers from 693 are plain disc pictures (0x1556d8). (Code; 693 and up Live) Every made-up player (`PRTY` 1) gets such a number, whatever `PSXP` the save holds (loader 0x37e3b0, 0x256108), so the tenth is 684 and writing a disc number in the save does nothing. If the save has no picture for the number, the disc's own entry stays on screen: put the tenth picture in entry 684. (Number read in memory; the picture in 684 not yet seen in the game)

**A rideable animal** (in the mod project's backyard field). A 3D model that walks and can be ridden. Its routine sits on an unused function at 0x27abb0 (2,372 bytes free; 0x27a608 has 1,444 more), called from 0x2725e4 before whatever was there. It finds its tables in the loaded field by the word 0x44524843. State at 0xF8004-0xF800C. A small simulator of the routine, run for both field directions after every change, catches most mistakes without the game. 0x27a608 now holds the second-jump hook (code.md).

## 12 Playing and testing
Keyboard in PCSX2: Return Start, K X, L Circle, J Square, I Triangle, arrows D-pad.
Runner: X jumps, Circle jukes, R2 turbo. Triangle after a play opens the photo camera (Start leaves it).

Test disc: `make_disc.py OUT.iso --test`. Drive it from `world/tools`:

    python emu.py "boot quick w:2 down:.9 x:3 shot" out.png

`button:wait`, `shot`, `w:seconds`, `saveN`, `loadN`; `quick` waits for the Quick Game page by watching memory. Location opens on Texas; Right goes to Salt Lake City, the high school field, backyard, Florida. `backyard/tools/setup.sh` starts a custom-team match on a disc whose first extra field is the yard; on the combined disc the yard is three to the right of Texas.

- The original disc and the finished disc have no button hook. Use the `[TESTPAD]` idea (a test-only patch) or a `--test` disc.
- Idling at the title or main menu starts Demo Mode.
- **Testing one object quickly.** Get a runner loose on a running play and save a state. Then for each object: load the state, wait until the runner moves (up to about 2 s), write a position 5 yards away to +0x198 and again to +0x1a4, hold the stick toward it, press X at a set distance, and log the position and animation code. Move the other players to one end first or they end the play. Moving players during a kick return ends it too.
- `world/tools/walltest.py out.png right:9,0,1,0,15 left:-9,0,-1,0,15` does all this: hands off to player 1, parks the others, steers, jumps, and prints the path and codes. Start from a state saved at the line before a running play.
- **Time tests by the frame counter, not the clock.** With other work on the Mac the game ran at 1 to 20 frames a second, and short button taps were never seen. A half-written save state (`.part`) then means slow, not hung: check that the frame counter still moves.
- The coin toss varies, so a fixed list of button presses can end on a kick-off. Look at a picture before saving a state.
- If every test ends at the same odd spot, the runner was already tackled when the state was saved. Make a new state; the results mean nothing.
- Save states belong to one disc build. After a rebuild, boot fresh: an old state still holds the old solids and scenery.
- During instant replay the match clock (0x54e2bc) stands still, so a script that waits on it looks hung. The game is fine.
- The emulator refuses to save a state while the game writes to the memory card (just after quitting a match). Wait and try again.
- Quick Game remembers the last field, so count Left/Right from there, not from Texas, and check the field number at 0x272980's variable or a picture.
- To try a different wall panel, patch it in memory (search for its corner values as floats). It takes seconds instead of a rebuild.
- `backyard/tools/play.py SECONDS out.png` plays downs by itself and makes a picture sheet. It must not press Circle after a play, which opens the replay.
- Test for every field: name and photo in the list, loading screen, kick-off, plays both ways, run into each solid, score, pause menu.

## 13 Recipes
**New field.** Model it with `smfw.Scene` (copy `field_slc.py` or `yard.py`). Return a dict with `base`, nine `blobs`, `row` (names), `pics` (two photo and loading pairs), and optional `solids` and `swap`. Add it to `fields()` in `combine/make_disc.py`, last. Preview with `view1.sh`, build with `--test`, play, then run `combine/install.py`.

**A field from a real place** (how the backyard was made; tools in `backyard/tools/`):
1. Sort photos and phone scans (Scaniverse `.usdz`, opened in Blender) by which side they show. A scan gives true sizes and positions; photos give the pictures.
2. Fix the scale. The game needs 35 x 100 yards. A small lawn has to be spread out lengthwise, while the things on it keep their real size.
3. Flatten walls and fences from photos by marking four corners (`newcut.py`, `walls.py`). Cut trees out against clear sky (`trees.py`, `cut.py`). Paint one long ground picture with shadows and chalk (`ground.py`).
4. Before building, list what each photo shows at both ends and every side: where a fence stops, what is open. The first version ran a fence 24 yards too far because nobody checked where it ended.
5. Leave open sides open. Players run out of bounds; never add an invisible wall.
6. Look from both ends in play. A fence right behind an end zone can block the camera for a moment.
7. Keep photos, scans and the pictures made from them out of git.

**New art for something on screen.** Dump its texture, draw it larger, save under the same name, put it in a folder `combine/install.py` copies.

**New behaviour.** Prefer a section in `pcsx2/patches/`, plus its `Enable =` line in `pcsx2/gamesettings/`. Use the disc only for code that must go with new files.

**New gear.** Follow `gear.py`: a new style number, models for seven head shapes near and far, one texture, and the three hooks.

**New film.** `MOVIEDAT.DAT` is a plain TERF with 16 unpacked films. No QKL holds a copy, so only this file changes. Tool: `tools/film.py` (`moviedat({number: file})` returns the whole archive). *Live*: a new film 5 played at startup on a private copy, and the game went on normally. Its sound was recorded from the finished disc and matches, in step with the picture. To record sound without playing it: `Backend = Null`, `OutputMuted = false` (muting silences recordings too) and a `ToggleVideoCapture` key in the test copy.
- A new film may be shorter than the old one and any multiple of 5 pictures. *Live*: an 8 s, 48 kHz film played in slot 6 with the right sound, though the old one was 44.1 kHz, and the title screen followed. *Live*: slots 12-15 also play with their sound when the startup calls are pointed at them (patch the numbers at 0x15D0B0 and 0x15D0D0, private copy only), which is the quick way to watch any film. Not watched yet: a reward film after really earning one.
- Which is which: 5 the EA Sports BIG logo at startup (4.0 s, 120 pictures), 7 THX, 6 the game's opening, 12-15 the Respect rewards, 11 the projector film, 8-10 rating cards without sound, 0-4 trailers.
- When each plays (*Code*): one function plays a film, 0x15D748 (a0 = number). Startup 0x15D0A0 plays 5 then 6. 0x1246A0 plays 11 on the way into Respect the Street. 0x247DA8 plays one of 12-15 at random when the counter at gp-0x6F2C (0x54ECC4) is not zero, coming back to Respect the Street after a reward was earned, then clears it. 0x115118 plays 0-4 from a table at 0x4FD800, asked for by name from a menu; 0x36EC60 plays the number a menu gives it. No other film pictures are on the disc outside `MOVIEDAT`.
- A film is chunks: 4-letter name, u32 size including these 8 bytes, body. `MPCh` one picture, `SCHl` sound header, `SCCl` number of sound blocks, `SCDl` a sound block, `SCEl` end. Order: picture, `SCHl`, picture, `SCCl`, then picture and sound in turn, two pictures ahead.
- Pictures: MPEG-2 main profile, progressive, 29.97 a second, no B pictures, a full picture every 10, sequence header only before the first, bodies padded to 4 bytes. Biggest on the disc is about 110 KB.
- Sound: EA ADPCM R2, stereo, 48 kHz in films 1, 5 and 7, else 44.1. Block = u32 samples, u32 offset per channel, then 15 bytes for every 28 samples: filter and shift, 14 bytes of data. `0xEE` starts a plain group: last sample, the one before it, then 28 big-endian samples. Blocks run 1624, 1596 x4 at 48 kHz. *Checked*: our reading equals ffmpeg's sample for sample.
- Keep the new film no longer than the old one and only its size in `DIR1` changes; nothing else moves. ffmpeg opens an extracted film directly, which is the quick check.
- The wide-screen films patch shows only lines 56-391 of 448. Keep lettering inside them.

**New team or stats.** Edit the save, not the disc.

## 14 Unsolved
- Play-test of 25 December: the high school field, Salt Lake City and the backyard played both ways with walls, replay and pause fine; Texas unchanged. A wall behind an end zone hides a runner right against it if it is too tall: the high school field's end wall was cut from 1.6 to 1.15 yards (`hP` in the field's own script) and head, shoulders and ball now stay in view; the yard's fence was changed by its own session. Also checked: Texas, Florida and the high school field one after another without a restart, Restart Game on the high school field, a tutorial, Crush the Carrier on Salt Lake City, and a Respect the Street match all start. No match has been played to the final score.
- Finished disc of 25 December, played on a private copy with the test hook added as a patch (emulator.md): Florida, the backyard and Salt Lake City one after another without a restart; the high school field with a runner at the lower end wall; Pickup Game from draft to match; a tutorial to its first prompt; Respect the Street to the play-picking screen. All fine. Not tested: a match to its final score, Street Online, two players, a real PlayStation 2.
- Glow, beam and rain pictures need care when enlarged. On Florida, the same saved moment with replacement art off and on showed smooth lamp beams turning into stepped rings and long rain streaks into short dashes. The cause in the pictures was not traced; compare off and on before keeping such art.
- Speech scripts are not decoded. Animation is being worked on. Plays are decoded: see rules.md.
- Body and face models can be read, but only rigid head gear can be written.
- A few sky specks at Salt Lake City. The mascot head's neck was not checked up close.

**HD names the installer cannot work out.** `combine/hd.py` names textures from the disc at full size. The game also loads one piece of the backyard lawn at an odd size (`eaa6999287de78ce-6f0dab5f3d69e6e7-00001e13.png`, 2048x972). It was found by dumping textures during a match. `combine/install.py` copies it from `backyard/work/hdnew/`, which is local only; if the lawn's art changes, dump it again.

## 14 Rosters, teams and a second season
All in `TEMPLATE.DAT`. Entry 2 is what the game runs on; its tables are live in memory under the name STAT (list of open databases at 0x553ae8: next, ?, name; tables hang off +4). Entry 1 is the match (GAME), entry 5 a new profile.

**A live table** (all counts are 16 bits; *Code*, 0x40c3a8 and 0x40bfa8): +4 next table, +0x14 rows, +0x1c name, +0x20 row size, +0x24 bit that marks a row as removed, +0x42 room, +0x44 slots used **including removed ones**, +0x46 removed rows, +0x48 first removed row. Rows in use = +0x44 minus +0x46. A removed row's first two bytes hold the number of the next removed row, so leave them alone. Reading +0x44 as 32 bits works until a created team has been unloaded, then runs through all of memory.

| Table | Holds |
|---|---|
| `PLAY` | One row per player: `PGID` id, `TGID` team, `PPOS`, `PJEN` number, ten skills, `POVR`, looks as in section 11, `PSXP` portrait (498 is a blank face) |
| `DCHT` | Depth chart: `PGID`, `TGID`, `PPOS`, `ddep` |
| `TEAM` | `TDNA` name on screen, `TLNA` city, `TLGL` logo (the entry number in both `UIS_TMLO`, 128x128, and `UIS_BNRT`, 128x64 lying on its side, turned a quarter to the right; 8 bits, 173 entries, 170 and 171 are 1P and 2P), `TORD` place in lists, `TTYP` type, `TVIS` open, `TROF`, `TRDE`, `TROV` ratings |

Teams 1-32 are the league, 34 the legends, 36-43 the divisions. The team card shows only the name and logo. (Live)

- **Adding rows.** A table can be made larger if the tables keep their order and row size, and each checksum is redone. 1,429 player rows and 110 team rows run. (Live)
- **The match table holds 60 teams.** The team screens copy every team into `TEAM` of entry 1, and rows past its size are dropped with no error; the custom team, last in, vanishes first. Raise the size in the table's header (u16 at +20, checksum at +36). Entry 1 stores only the rows in use, so do not insert space for the empty ones: that crashes. (Live)
- **Hiding a team.** `TTYP` 17 is left out of the lists; 24 is not. The query is built at 0x234088. Its mode 0, used by the quick game settings, has no such test; the call at 0x234124 is where to add one. (Code, Live)
- **Two seasons on one disc.** Both sit in the same tables. The one that is off has 128 added to `TGID` in `PLAY`, `DCHT` and `TEAM`, and type 17. A routine at 0x464290, hooked on the controller read at 0x3dc14c, swaps them on SELECT at the main menu. Byte 0x552ba9 is 1 only there; swap nowhere else, since an open list holds copies. (Live)
- **Stepping through teams.** 0x13e268 gives the next team and 0x13e2c0 the previous one: `a0` side, `a1` team id, id back. 0x13e1d8 writes the name. The calls from the quick game settings are at 0x11f978, 0x11f950, 0x11f86c, and from the team select screen at 0x24e0c4, 0x24e12c, 0x24e064. Pointing those six at your own routine can show two seasons of a team one after the other. A side's list is at 0x5d4e10 + 0x2c x side; the settings page uses side 0's for both rows. A search (0x234250) moves the list, so search for the team you return last, or its row is wrong. (Live)
- **The team select filter** (mode 1) is built at 0x233d48. It leaves out type 17 and the other side's custom team; the words at 0x233dbc, 0x233dc4 and 0x233dd4 name the field and value of the first test, 0x233df0 and 0x233df4 hold the second. (Live)
- **The quick game settings forget some teams.** On opening, 0x11f3f0-0x11f43c turns a remembered team 0, 33 or 34 into team 1 or 2. The two teams are at 0x552478 and 0x55247c. (Live)
- **The custom team is only in memory once its user is chosen** on the controller screen; with "None" it is in no list. (Live)
- **Street Event players.** Fourteen are drawn at random from the pools that are on (0x552d28 league, 0x552d29 legends, 0x552d2a created). The legends query is the text at 0x516cf8 and 0x516dc0 and asks for team 34 only; 0x2327f0 then drops anyone not in the list of eight ids at 0x4d37e8, and the number 8 is also at 0x232688 and 0x141324. (Code)
- **Shirts** (`PSRT`): 25-56 are the 32 teams in alphabetical order with the 49ers after the Falcons, 57-88 their throwbacks. (Read from `GEAR.GEID`; an Eagles throwback was seen on the field)
- **Everything open** in a new profile: the fields of section 11 set in entry 5, plus `UINF.UICA` for credits, and `DCAL.DCLL`, `LOGO.LGLK`, `TATO.TLCK` = 0 in entry 2. (Live: a new profile in memory has all of them open)

Scripts: `rosters/build.py` and `rosters/toggle.py` in the mod project.

## 15 Particle effects: dust, sparks, smoke, confetti

`STATMOD.DAT` entries 24 to 100 and 110 are effect descriptions (`1.0b`, 663 to 759 bytes, numbers not aligned), 101 to 109 their picture sheets. Reader 0x3d9ac8, birth of a bit 0x3d7b78, rate 0x3d8150. `graphics/psf.py` in the mod project reads every field and prints them. (Code; all 78 read to the last byte)

- **Fields that matter:** burst length (60ths of a second), ending mode (1 = one burst, 0 = goes on), colour and strength, rate per second, size and variation, speed, life from and to, spread, the most bits alive, name of the picture sheet.
- **Names** resolve by hash as in OBJDEFS: PSF_DUST_FOOTSTEP 24, PSF_TRASH 57, PSF_FIREWORK4 87, PSF_BirdEscape 110.
- **Which effect goes with which ground:** 0x328af8 (steps) and 0x328b58 (hits) turn the ground kind into a slot: 2 grass 35/36, 3 and 9 dust 24/25, 4 dirt 28/29, 6 snow 31/32, 7 water 33/34; the rest have none. Slot to entry: table at 0x4dc1ec, 12 bytes each.
- **Drawing an effect:** 0x390c88 draws one (called from 0x3289b0 in a loop over the list that 0x54fedc points to). It takes the picture from +0x2ac and doesn't check for an empty one; seen once for a few frames as reads at 0x48, 0x4a and 0x88.
- **How many at once:** counts at 0x56b44c, one word per slot, set for the kinds of ground a field has: 14 step bursts and 3 hit bursts per kind (28 and 6 with dust only), 14 breaths, 8 fireworks. (Live: 39 saved states)
- **Memory:** 88 bytes for each possible bit of each prepared burst, for the whole match. If the "own limit" byte is 0 the game uses 70 instead of the effect's number, so the fireworks never show more than 70 of about 130 sparks. Entries 84 and 85 reserve 400 and 1000 but never make more than about 40 and 200.
- **Steps:** a foot starts no new puff while its last one is still there. Longer life means fewer puffs.

## 16 Players' bodies, clothes and pictures

- **From clothes to shapes** (*Code*, 0x1f7a10, 0x1f7970, 0x34d848): a gear row's GRSI picks a row in the table at 0x4cc420, that row (0x24 bytes each from 0x4cbee8) lists (part, state) pairs up to -1. In a body model, `parts` (31 records of 20 bytes: name, first state, count) points into the states (237 records of 20 bytes: name, first, count), those into a list of 210 shape numbers. A shape's 7th number is its picture slot (HAT, TORSO, SHOE ...). Left and right limbs share a picture.
- **Picture names:** `PLATEX_<gear>[_AWAY][_BUILD][_NN]_<PART>`, bare skin `PLATEX_<PART>_<BUILD>NN`.
- **Team colours:** `PLADYNCL.DAT` holds text rules (`PLADYNCLUT_<gear>`) that write a ramp of a team colour over a range of the palette. New pictures for those clothes must keep the ranges; the place in the range is the brightness. Some ranges hold two colours in the file itself, some have only a few shades, and unused palette entries can hold anything, so check new pictures for stray pixels and hard stripes. One rule file has a missing quote (`range=223-191"`). (Files)
- **A team colour's `highlight` can be a paler hue than its `primary`** (an orange 179,67,22 goes to 203,87,55; read from the palettes in memory). Under bright light red is already full, so the paler end looks pink. When you repaint clothes, keep new light spots at or below `primary`.
- **Created teams' logos and banners use team colours too.** For logo numbers 44-136 of a team that did not come with the game (`TEAM.CTDL` 0), the match copies a palette made for the team over the whole palette of the `UIS_BNRT` banner (0x1f5608). 0x378820 makes it: the palette of the same entry in `UIS_TMLO`, with rule 157 of `PLADYNCL` over it. Entries: 15-31 black to white, 31-47-63 white, colour 1, black, 63-79-95 black, colour 2, white, 95-111-127 white, colour 3, black (the cloth), 128-175 blends. Entries 0-14 are see-through. A banner redrawn with a new palette shows as noise, so move pixels between entries and leave the palette alone. (*Code*; the noise seen in a match can be worked out exactly this way.) `art/ui/cloth.py`
- **The 4th value of a player palette is not see-through** but a property of the surface: skin 4 to 60, cloth 26. (Files)
- **All eight bodies are in memory in every match** (3.67 MB). On loading, the game moves 8 addresses in the header (0x24 0x2c 0x34 0x3c 0x40 0x44 0x4c 0x50) and 2 per shape, and never writes to the shapes. (*Live*, saved games compared with the files) The original keeps some shapes twice, 166 KB in all; pointing both records at one copy works on files, not yet played.
- **Shadow under players:** picture 0 of `PLATEX.DAT`, 128x128, drawn by 0x3a0c18. The palette's 4th value is the darkness; the original uses 32 steps.
- **Field shapes are stored loosely:** about 1.85 points a triangle. Longer strips and full batches of 48 points save 8 to 22 percent of the original fields' shapes with the same triangles. Keep the order of see-through batches. (Files, not yet played)
- **Ground kind** is byte 8 of a table 1 record. Kind 9 (Texas) prepares no dust at all. (*Live* for Texas)


- **More triangles on players gain little** (Files): flat faces are off the smooth shape by 0.12 in for half of a body's edges and 0.51 in for 98%, on a 74 in player. One dot of the PS2 picture is about 0.7 in at 8 yards (62 degree view assumed). Heads, hats and most hair are closer still.
- **Drawing places** (Files and saved matches, not play): 10 near ones (two a player) of 1,293 units and 18 far ones of 734, 16 bytes a unit, at most 175 matrices. To grow the near ones change halfword 0x551DB8, the lower half of 0x4F8838 (that number + 24) and the menu's list at 0x4F8848 together.

## 17 Light on players
*Code and File unless marked. Changed sets were seen in running matches on six fields, players mostly from behind. The changed ground triangles were only checked in drawings.*
- **Every field has its own lights in the program**, 0x4f9ce0 (0), 0x4fa5f0, 0x4faf00, 0x4fa168, 0x4faa78, 0x4fbcc0, 0x4fc148, 0x4fb838, 0x4fc5d0, 0x4fca58 (9), in the order of the field's number (0x56b3e0). 0x399c68 picks one at the start of a match, 0x399d78 the menu's (0x4f9788). The pointer in use is at 0x5fb740. New fields use the set of the field they borrow, and a field that keeps the borrowed solids also keeps **the borrowed ground light**: players then darken in a shadow that isn't drawn there. Give each its own numbers (`graphics/playerlight.py`: `OWN`, `own_solids`, `block`), with the sun on the side the drawn shadows fall away from.
- A set: +0 number of lights (8), +4 pointer to the lights, +8 number of groups (6), +0xc pointer to the groups, +0x94 three factors for all colors, +0xa4 least and most brightness for the shine.
- A light, 0x30 bytes: kind, direction **to** the light (+4), color factor (+0x10), a routine called every frame (+0x20). Kinds: 1 even light, 2 fixed on the field, **3 fixed to the camera** (x right, y up, z toward the viewer; a good edge light at no cost), 4 halfway to the viewer, for the shine. Routine 0x399b80 copies the field's sun, 0x399be8 the opposite of it, level.
- A group, 100 bytes: five entries of 0x14, light number and r, g, b (128 = the picture as it is), +0x10 a fourth value. **Group 1 is the players:** three lights with a direction, the even light, the shine. The other groups share the same eight lights.
- The sun's direction is 0x4d6c18 + 12 x field; the place used for the lamps' glow is 0x4d6c90 + 12 x field.
- Every frame 0x433388 turns this into 0x70 bytes a group at 0x5fb860 (three rows of directions, then four colors), and 0x3a12e8 copies group 1 for each player and **multiplies all but the even light by the r, g, b of the ground triangle under him** (`Coll` table 1, floats at +0xc, +0x10, +0x14), eased over 15 frames. The original fields store grey there, so colored light by place is free. A triangle can also name a light of its own (table 17, 0x1c bytes: rgb, direction), which replaces the third one (0x3a11b0).
- The sums, per corner: even light + each color x how far the corner faces that light, stopped at 255, times the picture / 128.
- `graphics/lamps.py` reads the sets; `graphics/lit.py` draws posed players on a field with them, without the game.
- The call at 0x399c48 (it asks for the field's number just before the set is chosen) is a good place to rewrite a set once per match. The set stays changed in memory, so write the original numbers back for the original field too.
- A lamp can light players for free: raise the ground triangle's three numbers under it and tint them. The scenery's own glow shapes (materials with flag bit 29) show where the lamps are.

## 18 Player shadow, screen color and haze
*Code, numbers read from the program; not yet changed and seen in a game unless marked.*
- **The player's shadow already points away from the sun.** It is one flat picture on four corners, shaped every frame by 0x1ea970 from the body and the direction of one light. In a light set: +0x10 number of shadows (1), +0x14 kind (1 = follows a light), +0x18 red, green, blue and strength (0.4 on Georgia to 0.7 on Ohio), +0x28 which light (3, the sun, on all ten). Up to four more pieces go up walls (0x1eafb8). Drawn by 0x3a4488 and 0x3a4818.
- **A color over the whole picture, per field:** 0x4d6d08 + 4 x field: r, g, b, strength of 255. 0x4d6d30 + 4 x field: 0 = blend toward the color, 1 = push away from its opposite, which adds contrast. Set at match start by 0x272308, drawn by 0x391630 (0) and 0x3917e8 (1) as one see-through layer; strength 0 turns it off (Michigan, California, Illinois, Texas). New York and Ohio have 20%. Drawings made outside the game leave this out unless you add it.
- **Haze is already drawn on every field: on the ground, the scenery and the players** (*Live*: one bright pink record in a running match turned all three pink). 0x3a5c30 gives a field's record: near, far, kind (2), share, color. 0x56bcbc points to the record in use, and 0x3a5cd8 works it out again every frame into 0x5fb278 (color, kind, clear part near, distance number), so changing the record or the pointer shows at once, and writing to 0x5fb278 does nothing. Clear part = (65535 - near x share)/65536 + far x (1 - 0.75 x share)/65536 / distance. The setup made in 0x3a59f8 (flags 0x40008 and 0x4020a at scenery *(0x550438) +0x50 and +0xd0) leaves haze off for **what lies behind the scenery**; bit 1 adds it there, as the fog cheat (0x2b) does. It is read again after setting 0x18 in the setup's words +0x30 and +0x34. In the emulator haze costs nothing that shows (*Live*, three fields).
- **Haze records**, field 0 to 9: 0x4fd260, 0x4fd2a8, 0x4fd278, 0x4fd290, 0x4fd308, 0x4fd2c0, 0x4fd2d8, 0x4fd2f0, 0x4fd320, 0x4fd338. Worked out from their numbers: Florida and New York have 27% at 15 yards, 60% at 30 and 77% at 60; Washington, Michigan and Illinois 4 to 14%, only near 150 yards; the other five none that shows. With h the most haze and z the yards it starts at: near = h x 65536 / share, far = h x z x 65536 / (1 - 0.75 x share).
- The share is also handed to the lamp glows as 1 - share (0x32acb0).
- **Added fields get all of this from the field they borrow** (number at 0x56b3e0), so one built on Georgia gets its 10% yellow-green (174, 187, 125).
- **To give an added field its own**, take over the call at 0x272528 (it runs 0x272308 with the original field's number in a0, once per match). From there you can write the shadow's numbers, point 0x56bcbc at a haze record of your own, and hand on a changed a0, so the game reads its color from your list. Write a borrowed field's numbers back when it is played itself. `graphics/fieldlook.py` (*code run on a small model of the processor*).
- No original field has a lamp glow in table 8 of its solids. Their lamp light is see-through shapes in the scenery.

**Tried and left out** (*drawings outside the game*): a color layer that adds contrast on Michigan, California, Illinois and Texas hardly shows and costs one more full-screen layer; a thinner one on Washington made its floor darker. Clearing nearly all of Florida's haze took away its rainy grey (*Live*).

## 19 Floors that reflect
- **Shapes placed under the ground still show on it**, because the ground layers are drawn over one another without a depth check. The original does this for a few lamps on Florida and Washington. A ring of upside-down cards below the edge of play, with a small soft picture of the surroundings, therefore looks like a wet floor and moves with the camera as a mirror would. (*Live*, Florida and Illinois; the reason is read from the files) They go last in FieldPass5, entry first + 7. Players are not in it. About 500 triangles and 100 KB of pictures a field: `graphics/shine.py`.
- **Glowing shapes (material word 0x20000006) ignore the see-through value in their corners** when they are drawn in that ground layer. Cards that faded from 80% to 0 that way ended in a hard straight line (*Live*, Florida). A drawing with that value left out shows the same line. Not checked for the scenery's own glow shapes in entry first + 0, where some of the original ones do vary it.
- So paint the fade into the picture: darken it to black at the lower edge and both ends, since these shapes add light and black adds nothing. (*Drawings*; not yet seen in the game)
- Hardly visible on bright or bare floors: tried in drawings and left out on Michigan, Ohio and Texas.
- Spots of lamp light on the ground work the same way. Keep them off raised ground: a sidewalk or snow that lies higher cuts them off with a hard edge. (*Drawings*)
