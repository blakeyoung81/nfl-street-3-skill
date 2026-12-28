# Menus: names, logos, lists

## Menu variables
2c8ff0 reads and 2c8fd0 writes one; the object is at *0x51a0c0. 0x1b58 home team, 0x1b59 away team, 0x1b62 stadium. 0x2523 and 0x2524 are the ring places of home and away on the wheel.

## Where names come from
Lookups by team id: 10b2b0 capitals, 10b1c0 nickname, 10b0e0 city, 10b230 short code. The menus do not ask them each time. 2bd8b0 fills **lists** once, each made by 2bd800 with a fixed count, and a screen shows entry N. An id past the end shows an old or another team's name, with no error.

| List | Shown | Count, loop end |
|---|---|---|
| 7000 | Capitals: pause menu | 0x20 at 2bdc38, 0x1e at 2bdc80 |
| 0x1b5a | Nickname | 0x1e at 2bdcdc, 2bdd64 |
| 0x1b59 | City | 0x1e at 2bdd78, 2bddc0 |
| 0x1b5b | Short code: line score | 0x20 at 2bddd4, 0x1e at 2bde1c |
| 0x1b67 | Wheel names | 0x32 |

Set both numbers to 0x21 and team place 0x20 gets its own name everywhere (*Live*: pause menu, line score, end of the match). Before that the pause menu named the away team twice.

## Team logos in the corner
Stadium Select, both Edit Lineup screens and the wheel take a picture from list 0x1c89: 42 textures in ring order (30 = Lions). The part that draws it has its class table at 0x512d70, draw routine 340eb0 at +0x14; in the object +0x44 = list, +0x4c = 0x2523 or 0x2524, +0x58 = the list record while showing (+8 → textures).
- A team whose number is not on the ring shows another team's badge.
- **What worked:** hook the draw entry, put your own raster in the texture's first word, call the original, put the old raster back. Size, place and fades stay the game's.
- What did not: drawing the badge yourself. The numbers a part gets are relative to the group it sits in, so it lands in the wrong place and size.

## Checking an added team
Look at all of these, once as home and once as away: wheel, stadium map, both lineups, scoreboard, hitter's card, pause menu, line score between innings, scoreboard at the end, and the wheel after the match.
