# Speed: what a picture costs, what made the game stop, and what did not help

Measured on 29 December 2026 in PCSX2 on an Apple silicon Mac, and with a model of the PS2's processor. A real console and a PC were not tried.

## The short version
1. **Added stadiums ran at half speed** because a 256 KB store was too small. One changed number fixed it ([stadiums.md](stadiums.md), Speed). This was the largest gain.
2. **The game stopped for 8 pictures at every new batter and after every top half,** because it waited for the disc. Reading ahead fixed both ([code.md](code.md), Freezes).
3. **Making routines faster gained little.** Six rewritten ones saved 11 to 14% in the model and nothing measurable in the emulator.

So: look for waiting first, for a store that is too small second, and for slow code last.

## Results
| Match, computer against computer | Pictures | Late | Longest gap |
|---|---|---|---|
| Added park, custom teams, through a half-inning change | 19,226 | 16 | 3.1 pictures |
| Original park, ordinary teams, through a half-inning change | 17,836 | 11 | 1.7 |
| Three other added parks, 12 seconds each | 2,130 | 0 | |
| Demo match on the finished disc | 3,555 | 0 | |

Before the change, 226 seconds of play had 8 stops of about 8 pictures each.

## Where the work goes
Average of 8 saved moments in one added park, before the rewrites. Of 7,792 routines, 1,086 ran, 984 of them the game's own. The whole picture takes about 12 ms in the model and may take 16.7.

| Part of the program | ms | Share | Instructions |
|---|---|---|---|
| RenderWare: models, matrices, textures, packets | 3.86 | 32% | 607,000 |
| Score display and menus: drawing | 3.38 | 28% | 669,000 |
| Animation | 1.17 | 10% | 173,000 |
| Rules, players, ball, stats, sound calls | 0.81 | 7% | 91,000 |
| Smoke, dust, fire, sparks | 0.67 | 6% | 144,000 |
| Picture order, players, stadium, scenes | 0.53 | 4% | 54,000 |
| Everything else | 1.74 | 14% | 225,000 |

The score display costs nearly as much as the whole 3D library. That was the surprise.

**[The routine catalog](../ghidra/routines.tsv)** lists every game routine that ran, with its calls, instructions and time per picture. Column `how_known`: *checked* (seen in the running game, by switching it off, or by reading all its code), *read* (purpose read from the code), *area* (only its part of the program is known). Most lines are *area*, so it is a map and not a full explanation. Areas are address ranges, so a routine at an edge can be in the wrong one.

## What an emulator spends
A second of play cost 0.66 to 0.72 of one processor core. With all drawing switched off, still 0.39. So more than half is the cost of emulating at all, and no change to the game can remove it. The game also never shows more than 60 pictures a second. "Ten times faster" can't be reached from inside the game. Steady is the useful goal.

## Tried, with the result
| Change | Result |
|---|---|
| Larger store for plain geometry | 1.24-1.99 ticks a picture became 1.00-1.01 |
| Batter's scene and stance read ahead | The stop at a new batter is gone |
| Big screen's picture read in steps | The stop after a top half is gone |
| Reading a second walk-up scene ahead, to cure the stop after a top half | Did not help: the cause was the big screen |
| Wait for the graphics side written so that an emulator sees it is idle (`wait.py`) | Main thread 0.37 to 0.34 of a core, 27 alternating runs |
| Six routines rewritten: 3499a0, 347d10, 1488e0, 346b60, 14b450, 3387f0 | 11-14% less in the model, 0.34 against 0.33 in the emulator: no difference |

After the rewrites no single routine takes more than about 5%, so there is no next big one.

## Do it yourself
Save a state in a match, decompile once (`ghidra.sh import slugfest PROGRAM 51b7f0`, see [../../ps2-games/references/tools.md](../../ps2-games/references/tools.md)), then:
```bash
python3 tools/frame.py MOMENT.p2s 4 --top 20     # what a picture costs, routine by routine, no emulator needed
python3 tools/where.py FROZEN.p2s                # which routines were waiting when the state was saved
```
Python 3.14 and a C compiler are needed. Instruction counts and calls are exact for the pictures run. Milliseconds come from simple timing rules: use them to compare, not as a console's true time. The picture chip, the second vector unit, sound and disc are not in the model.

The method, for any game: [../../ps2-games/references/trouble.md](../../ps2-games/references/trouble.md), Speed.
