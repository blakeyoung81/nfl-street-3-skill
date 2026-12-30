# What is proven, what is inferred, what is open

State of 30 December 2026, US disc SLUS-21342. Labels as in [NFL Street 3](../../nfl-street-3/references/status.md): *Live* tried in the running game (PCSX2), *RAM* agrees with its memory, *Code* read in the program, *File* a reader built on it fits the files, ***guess*** not proven. An unmarked address in code.md, teams.md or stadiums.md is at least *Code*.

| Subject | Read | Write | Proven by |
|---|---|---|---|
| Archive SLUGFEST.CDC / .CDD | Yes | Yes, new files too | *Live* |
| Pictures (RenderWare, 8-bit with small copies) | Yes | Yes, in sizes the disc has | *Live* |
| Models and worlds, PS2 kind | Yes | No | *File* |
| Models and worlds, plain kind | Yes | Yes | *Live* |
| Walls and ground (COL) | Yes | Yes | *Live* |
| New stadiums, more than the three free places | | Yes | *Live*, four |
| New teams, uniforms, heads, bats | | Yes | *Live*, four |
| Ratings, talents, fire steps, pitches, mound fight | | Yes | *Live* |
| Team names and logos in menus | | Yes | *Live* |
| Announcer lines | Yes | Added ones | *Live* |
| Freezes at a new batter and a half-inning change removed | | Yes | *Live*, 37,000 pictures, longest gap 3 |
| Cost of a picture by routine | Yes | | Model of the processor; what each routine is for is known for 36 of 1,086 ([speed.md](speed.md)) |
| Hidden 2004 teams and parks | | Yes | *Live*: each started a match |

## Good guesses, worth testing
- Shipped PS2-kind geometry could be written with a packer like the one for NFL Street 3. Plain geometry only runs at full speed with the larger store (stadiums.md, Speed).

## Not checked
- The big head cheat switched on in the middle of a match showed no change; from the menu it was not compared.
- A full nine innings, home run derby, season play, two players by hand, a real console.
- MLB SlugFest 2004 and Loaded. Their formats may be close; no reader was tried on them.

## Open
- 59 of 3,047 speech banks do not come out the same when written again.
- What 0x51aadc counts.
- Most of the menu file format `.SSS`.
