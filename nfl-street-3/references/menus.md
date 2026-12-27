# Menu screens (EA APT movies)

Checked by adding a team card with ratings and player pictures to the Quick Game Settings page and running it. *Live* unless marked.

## Where they are
`PREGAME.DAT` entry 2 = Quick Game Settings, entry 3 = the team and player picking screen. Each entry is itself an archive: file 0 the movie, file 1 its constants, then a list of pictures, the pictures and shapes. *Code*: the shared parts (`Common`) and the message classes sit in `LCOMMON`, `LGENERAL` and `QGENERAL`. `FE.QKL` holds a copy of the first block of `PREGAME.DAT`, so rebuild it when the archive changes.

## The movie file
Read one with `tools/apt.py MOVIE CONST all`; add to one with `tools/aptw.py`. The header is at the offset the constants file gives at 0x14:

| Offset | What |
|---|---|
| 0 | 9, then the mark 0x09876543 |
| 8, 12 | frames, pointer to the frame table (count, pointer to the item list) |
| 0x14, 0x18 | number of characters, pointer to their table |
| 0x1c-0x24 | 649, 480, 33 (width, height, milliseconds a frame) |
| 0x28, 0x2c | imports: count, pointer (path, name, character, 0) |

Characters start with a type: 1 shape, 2 text, 5 sprite, 7 picture, 9 movie. An import is a 0 in the character table. New data can go behind the old file; only the header's pointers and counts change. The stage is 649 x 480 and widescreen squeezes it, so check proportions in 16:9.

Ready parts to import from `Common`: `Image` and `PaletteImage` (1 x 1, sized by their matrix; start values `_type`, `_nLib`, `_nItem`, `_nPalette`; `SetItem`, `SetPalette`), `StatMeter` (`SetStat`, 0-100). Libraries: 1 team logos, 2 player portraits, 3 field pictures, 4 other logos. Pictures arrive from the disc a moment after `SetItem`, but only while the part is visible. To load one early, keep it visible and move it off the screen (`_x` 2000).

## Script
Flash 6 style byte code plus EA's short forms. Text in the code can be written straight in the movie file (0xa1, 0xa4, 0xa5), so the constants file can stay as it is.
- Arguments go on the stack last one first, then their number.
- A page's script runs before the texts and pictures of its parts exist. What it writes in the first frame is lost; wait a few frames.
- An unset value counts as 0, so team 0 looks like "nothing yet". Compare id + 1.
- **Don't name a returned field `key`.** The script read nothing back from it, while `sum` beside it worked. `rank` works. Probably the built-in `Key` object (*guess*).

## Asking the game something
`Msg.Start(group, number)`, `Msg.Send(...)`, then `Msg.End(names...)` gives an object with those fields, 20 at most. The program side is a function `(this, group, number, args, answer)`, the last one in `t0`; true means answered. Numbers it doesn't know go to a general handler, so `Msg.Common.*` works on every page.

| Address | What |
|---|---|
| 0x10261C | Pointer to the Quick Game page's handler, 0x11F7E8, group 0x1B. Numbers 0, 2, 3 and 4 are used |
| 0x1B75E8 | `(args, i)` a number that was sent |
| 0x1B73E8, 0x1B72F8 | `(answer, number)`, `(answer, text)`: add to the answer |
| 0x24E5D8 | `(this, args, answer)` a team's offense, defense, overall |
| 0x2301B8 | `(cursor, choice, 'STAT')` open the players; choice {0, 1, team id, 0} = one team |
| 0x22A2A0, 0x22A378 | first, next; 0 when there are no more |
| 0x22A830 | `(cursor, field)` for example `POVR` |
| 0x230660, 0x230708 | player id; find by id |
| 0x230840, 0x230C48, 0x36D950 | short name; position number; its letters |
| 0x2302F8 | close |

`Msg.Common.GetTeamLogo.Send(team)` gives `nID` and `nColorStyle`; `Msg.Common.GetPlayerPortrait.Send(player)` gives the picture number.
- **Order of the field menu** (*Live*): it goes through the fields by number and round again, and starts on 9 (the numbers are in layout.md). Check 0x56b3e0 in memory after loading before trusting a test on a field; an added field shows the number of the field it borrows there.
