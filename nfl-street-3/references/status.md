# What is proven, what is inferred, what is open

State of 27 December 2026, US disc SLUS-21482. Every finding in the other files carries its own label; this page is the overview.

**Labels:** *Live* tried in the running game (PCSX2). *RAM* agrees with memory saved during real matches. *Model* the game's own program run on saved memory outside the game. *Code* read in the program. *File* a reader built on it fits the files. ***guess*** not proven. An unmarked line in layout.md was checked on the disc or in the game, in rules.md it is *Code*.

## Files on the disc
| Files | Read | Write | Proven by |
|---|---|---|---|
| TERF archives, compression, preload packs | Yes | Yes | *Live*: rebuilt discs run |
| Fields: scenery, sky, ground, paint | Yes | Yes | *Live*: added fields |
| Solids, wall panels, loose objects | Yes | Yes, under existing names | *Live* |
| Pictures (MMAP), palettes, PCSX2 names | Yes | Yes | *Live*; names equal real dumps |
| Player bodies, heads, hair | Yes | Only repacked or reshaped | *File*, partly *Live* |
| Hats and head gear | Yes | Yes | *Live* |
| Skeletons and move banks | Yes | Yes | *Live*: new moves play |
| Scenes: camera, moves, speech cue | Yes, except 135 and 136 | Yes | *Live*; 116 files come out byte for byte the same |
| Databases: teams, players, plays, rules | Yes | Yes | *Live*: added teams and plays run |
| Menus (APT) | Yes | Yes | *Live*, small changes |
| Particle effects | Yes | Yes | *Live* |
| Songs, speech, films | Yes | Yes | *Live* |
| Saves and memory cards | Yes | Yes | *Live* |

## How the game works
| Subject | State |
|---|---|
| Player states, tricks, style points, Gamebreakers, fumbles, difficulty | Mostly *Code*; the main numbers *RAM* or *Live* |
| Walls: leap off a solid, moves on a panel | *RAM* and *Live*; leap phase 9 open |
| Stick to running speed, turning, late frames | *Code*, changes *Live* |
| Picking and mixing animation | *Code* and *Model*, changes *Live* |
| The play menu, the table engine, its slow frame | *Code* and *Model* |
| Match memory and what it holds | *RAM*, savings *Live* |
| From a finished picture to the screen | *Code*, 16.7 ms saved *Live* |
| Light, shadow, haze, reflections | *Code*, changes *Live* on added fields |
| Processor time per part of a frame | *Model*. Compare the numbers, don't take them as exact |

## Good guesses, worth testing
- A new object name needs only a new entry and its hash in OBJDEFS. (code.md, "How objects are found by name")
- The two numbers of scene command 0xC026 set slow motion. (scenes.md)
- Jerseys turning aqua or black: one picture package missing, so all later ones come too early. (code.md, "Match memory")
- Some typed cheat codes switch on another cheat than their name says, because two tables are 2 apart. (rules.md, Cheats)
- 100 is the cap for skills. (layout.md, Saves)

## Open
- Player states 0x0b, 0x17, 0x18, 0x55, 0x5e (guessed) and 0x60 (unknown). Leap phase 9.
- Animation script commands 0xC010 and 0xC011 in throws. Joints 26-29 in scenes. The second camera path in entries 135 and 136.
- What sits in the scene's face bank (`MFFB`).
- The menu script player (0x178000-0x1b0000) beyond [menus.md](menus.md).
- Reading through an empty pointer at 0x29def0, once in many matches.
- 66 ticks without reading before the loading screen.
- The programs of the second vector unit (VU1), which light and draw everything: listed, not read.
- Online code: skipped, the servers are gone. The buffer that limits open plays online is known but not tried.

## Never tried by us
A real PlayStation 2. A European or other release: **addresses will differ**. NFL Street 1 or 2, Madden or NCAA Football with these readers. Whole matches on every field.

## Tried and dropped
So that nobody repeats it. Details are at the places named.

| Tried | Result | Where |
|---|---|---|
| Relighting original fields | Hardly visible, more points | layout.md 4 |
| Smaller pictures to free match memory | They are not kept there | layout.md 4 |
| A second load entry in the program | Not loaded | layout.md 10 |
| Skipping pictures already in picture memory | Saves almost nothing, risks wrong pictures | code.md |
| A smooth curve through poses, used for play too | Changes play | animation.md |
| Aiming scene cameras by the always-zero numbers | Misses the players in some scenes | scenes.md |
| Sharpening rain, beams and glows | Chips, rings and dashes | layout.md 7 |
| Enlarging a clothes picture past its place | Crash while loading | code.md |
| Sun shadows on sunny fields | The originals already have painted ones | layout.md 4 |
| Rounder player bodies | The space to draw a player in is fixed: 1,293 units near, 734 far | animation.md |
| Reflections on some glossy floors (entries 27, 72, 81) | Hardly visible | layout.md 19 |
