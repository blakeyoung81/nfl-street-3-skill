# How NFL Street 3 works, in short

The big picture. Exact offsets, addresses and how each fact was checked are in the linked files.

## From power-on to kickoff
1. The console runs `SLUS_214.82`, the whole game program (about 17,800 routines). Everything else is in the `DATA/` folder.
2. **Menus** are small Flash-like movies ("APT") with their own script player. Their code is wiped from memory during a match, so a patch put there disappears. ([layout](layout.md) 8 and 9)
3. **Choosing a field** picks a number. That number selects nine entries in `ENVRNMT` (scenery, solids, sky, ground, paint, shadows, a text file), a preload pack (`GAME0-9.QKL`) and a loading screen.
4. **Preload packs are copies** of the archive entries a field needs, laid out for fast reading. Change an archive without rebuilding the pack and the game keeps loading the old data.
5. Players are put together from parts (body, face, hair, hat, jewelry) and textures, with colors set by text rules.

## The disc
Most files are **TERF** archives: a list of numbered entries, some compressed with a scheme much like deflate. Archives can hold archives. Rules, rosters and plays are in small **EA databases (TDB)**, and the game has a real SQL engine inside that queries them. ([layout](layout.md) 2 and 3, [rules](rules.md) Databases)

## A field is several layers that don't check each other
| Layer | What it does |
|---|---|
| Scenery | What you see |
| Solids | What stops a player |
| Wall panels | Where automatic wall moves happen, close to the field's edge |
| Loose objects | Barrels, cones and crates that get knocked about |

A wall can look right and let players run through it. A solid whose name can't be found is skipped without an error. ([layout](layout.md) 4 and 5)

**Two wall systems.** The jump button leaps off any **solid**. Wall runs that start by themselves need a **panel** near the sideline. A field needs both to feel like the originals. ([code](code.md), Two kinds of wall)

## How a player thinks
Every player has a **stack of states**, four bytes each: a state number and three values. The top one runs now; when it ends the player goes back to the one below. Running, juking, blocking, covering a zone and celebrating are all states. ([rules](rules.md), Player states)

**A play is a list of states.** At the snap each player's steps from the play database go on that stack: run 10 yards, cut, look for the ball. So new plays need new database rows, not new code. (*Live*: added plays run)

Buttons do the same thing: they ask for a state, and the game allows it or not.

## How a move is animated
A state starts a **move group**. The game picks one clip from the group by the player's direction and situation, and plays it on one of ten animation tracks. A clip number only means something together with its bank. ([code](code.md), Animation)

## Tricks, style and Gamebreakers
- Every trick is a row in a table: style points, meter points, how close a defender must be. A move scores as a try first, then pays out or fails.
- Style versions of a move pay much more than plain ones.
- A Gamebreaker costs 3,000 meter points, and a team can hold 9,000.

## What the game does behind your back
- **It learns your plays.** It remembers each team's last 24. Repeat one and computer defenders react sooner.
- **It helps the loser,** but only a team with a person on it that is behind a computer team. It can raise abilities by up to 25% and change fumble odds. An option turns it off.
- **Difficulty** changes abilities, reaction delays, starting turbo and fumbles. On hard, computer ball carriers fumble half as often.
- **Fumbles** are a chance added up from the move, the hit and the angle, at most 95 in 100.

All in [rules](rules.md).

## The field turns round
Positions are stored so the offense always heads the same way. On drives toward the other end they are half turned compared with the scenery. Anything that places scenery next to a player must check for it. ([code](code.md), Match)

## Saves
A profile is one database on the memory card, sealed with checksums. Custom teams, portraits, unlocks and credits are plain tables in it, so they can be changed without touching the disc. ([layout](layout.md) 11)

## Not understood yet
See [what is proven and what is open](status.md). In short: parts of the menu script player, some player states, a few animation commands. The online code was skipped: the servers are gone.
