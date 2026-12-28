# Teams, players, bats

- Team records: list at 0x3c32b0 (4 bytes each); id 0x20 = record 0x3c2d10, empty in the game and free for an added team; its stats slot is 0x572fa0. Record: +0 name, +4/+8 home folder and face folder, +0x14/+0x18 road ones, +0x1c letter style of the road jersey (wrong style = scrambled names on the back), +0x28 helmet, +0x2c nickname, +0x30 city, +0x34 code, +0x38 nickname.
- Players: 200-byte rows at *0x51f460. Record +0x47/48 fielding place, +0x54 pitch ratings, +0x58 five ratings, +0x66 low nibble body size (0 slim, 1 normal, 2 heavy), +0x6a skin colour. Rows from 775 up are free. The game reloads its tables, so write added rows again whenever they are missing.
- Roster places: 0-8 = C 1B 2B 3B SS LF CF RF DH, 9-13 bench, 14-18 starters, 19-24 relievers.
- Files for a team XXX: `XXX_H.WAD/.TXD`, `XXX_R.WAD/.TXD`, `XXX_Fn\PLAYER.TXD + .RP2` (heads), `TDS\*.RTD`, `LOGO_SMALL\XXX.RTD` (32x16, 32-bit), `JUMBOTRON\XXX_LOGO.RTD`.
- Rating bars: 16-byte rows at 0x4c19d0; ids past 0x1d fall back to row 0 (tests at 2be4c4, 2be618, 2be76c, 2be8c0, 2c6cfc).

- More than one added team: only places 0x20 and 0x1f are usable as teams in a match, so give each team its own number on the wheel and swap its record, roster and files into place 0x20 (home) or 0x1f (away) when it is picked. Roster places: 0x5501a0, 0x1170 bytes each, 33 of them. *Live* with four added teams.
- The player table's count, 825, stands at 0x51515c. Rows past it get no head and no body. Raise it with the rows (*Live*: 875 with 100 added players).
- Player record in a match: +0x208 a copy of the player's row (id first), +0x20c last name, +0x220 first name, +0x22d head.
- Five ratings, row +0x58: contact, power, speed, fielding, arm.
- Team record +0x24 points into the list at 0x3c1fb0.

## Body parts
Part table: 10ae10(2, n). A player has numbered places for parts, found through 239db0 and 239ba0: 0-2 body, 3 and 0x16 bat, 4 arm, 5 head, 6 cap, 7/8 batting helmets, 9/0xa wrist bands, 0xb-0x10 pads, 0x11 mask, 0x12 catcher's gear, 0x17-0x20 hands, 0x21-0x2a batting gloves, 0x2b/0x2d gloves, 0x2f/0x31 mitts. 23a0f0 shows a part, 23a3b0 hides it: a hook on the first gives a team its own headgear (*Live*). Heads: 2354b0, then 235600.

## Team wheel
2c5790 decides which ids are stepped over: 0x1f, 0x20, 0x21, 0x26, 0x2a, 0x2c, 0x2d. The ring has 42 places. Highlighted away team while on the screen: 0x134c7e4.

## The 2004 teams are still on the 2006 disc
0x22 Lions, 23 Horse, 24 Pinto, 25 Eagles, 26 Little League, 27 Gladiator, 28 Rodeo Clown, 29 Bobble Head, 2b Dolphins, 2c Scorpion, 2d Sub-Zero, 2e Evil Clowns, 2f Minotaur, 30 Martians, 31 Casey. 0x2a Mummy, 0x32 and 0x33 have no files. They borrow real rosters. Little League, Scorpion and Sub-Zero have finished models but were hidden on the wheel; Scorpion carries a sword.

## Bats
Index per side at 0x51ad24 (home), 0x51ad28 (away), -1 = normal. Names at 0x3cd320: 0 batclub, 1 batwhif, 2 batlog, 3 subbat, 4 scorbat, 5 gladbat, 6 batbone, 7 free. Lookup 23b780 tests `< 7`, jump table 0x4d5220. Model `<name>.rws` inside PLAYER.WAD, picture `PLAYER\<TEXTURE>.TGX` (128x64, 8-bit TGA).

Each of the hidden teams starts a match (*Live*, 15 tried). By the game's own design a few play under the name, small logo and players of a real team: Lions show ASTROS on the scoreboard.
