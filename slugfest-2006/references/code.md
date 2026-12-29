# Code and memory

Addresses are for `SLUS_213.42`: file offset = address - 0xfff00, GP 0x51b7f0. No symbols on the disc.

## Match state
0x51aa88: 5 menus, 7 loading, 0 and 1 match, 15 demo. 0x51aac4 pause. Side 0 = home, 1 = away. Controller owner of each side 0x51abf8 / 0x51ac2c (write -1 to both: computer plays computer). Option bytes: 0x51ac84 punching, 0x51ac86 turbo, 0x51ac87 fire. Team ids per side 0x51ace0/0x51ace4.

Count and score: strikes 0x51aae4, balls 0x51aaf0, outs 0x51aaf4 (their limits 0x51ac60, 0x51ac64, 0x51ac68). Inning, from 0, 0x51aaf8; innings in a match 0x51ac6c. **0x51aadc is not the inning**: it counts something else and stays 0 through most of a match. Batting side 0x51aa94, fielding side 0x51aa98. Runs 0x51ac08 + side*0x34. Runners: four words at 0x5b72f0. To see the end of a match quickly: set 0x51aaf8 to the last inning, two outs, home team ahead, and let the computer play.

## Stat events and at bats
- 2107a0(float n, record, event) is called for every stat: 1 hit, 2/3/4/5 single/double/triple/homer, 0x12 strikeout. Hooking it gives a clean feed.
- Player record: list of this game's results at +0x1e8 (1 walk, 2-5 hits, 6 strikeout, 7 out, 8 out on bases, 9 sacrifice); pitcher strikeouts +0x2f4.
- 245dc0() = batter record, 245e90() = pitcher sprite. 0x51aae8 + side*4 = strikeouts in a row; three light the pitcher.

## Ratings during play
Each use of a rating has its own routine, all taking the player's record: contact 1e4a90, 1e4b50, 1e4c10, 1e4d90; power 1e4cd0, 1e4f10, 1e4fd0; speed 1e49a0, 1e4e50. Wrap these nine and a player can have a talent that works only at certain moments (*Live*: 50 different ones, each tried off and on). The game finds the hitter by the player's id, so changing the id at record +0x208 in a test makes the hitter vanish; swap the talent instead.

## Pitches
- Table 0x3cada0. The chosen pitch is at 0x518a98, its speed range at 0x518a80-0x518a8c. A pitch is a line of 101 points: sideways, height, how far to the plate (0-100).
- 220720 picks it, called from 1fd074, 258c68 and 34b724. Put your own line there and the ball follows it, the catcher and the hitter's timing too (*Live*, nine new ones). Start and end the line at 0,0 so it crosses the plate where it was aimed. The name on screen comes from the call at 2bf4cc.

## Charging the mound
Stages at 0x518ee8: 1 angry, 2 on fire, 3 running, 4 the brawl, 6 seconds, 5 over. The winner is drawn once, 18% for the batter, into 0x518ef0 (not 0 = batter). Write that word through stages 1-4 to decide it yourself (*Live*). 249ca4 calls the routine for a hitter who stays calm; 249560 is the one who charges.

## Fire and boosts
- Player sprite +0x4c & 0x40000 = on fire. +0xc record, +0x10 side, +0x300/+0x304 foot flames.
- Record +0x170 = boost: every stat getter adds boost*5; +0x174/178/17c = injury*-5; result is clamped at 130 (0x82), tests at 1e4900-1e5200 and 23f0d0-23f190. Raising it to 160 makes a higher boost worth something for a 100-rated hitter too (*Live*).
- 1c5300(sprite, on) lights or puts out. Lit by 25dbe0 (batter: first two at bats both hits), 2107a0 (pitcher), showdowns. Put out by 25a580, 25e120, 262af0, 265a20, which then call 23f770 (boost to 0).
- Particles: 23ec00(def) makes an emitter; callbacks after each update +0x54/+0x58 (setter 23ebc0), for new ones +0x4c/+0x50 (23ebe0). Particle +0x20..23 = RGBA. That is how flames change colour.

## Cheats
Table 0x4fa930 (9 x 28 bytes); active bits per side 0x5d1e24, 0x5d1e4c; test 316cc0(id, side). Ids still honoured but missing from the table: 4, 6, 10, 0x15 (special bats). 0x17/18/19 max batting/power/speed, 1 unlimited turbo, 5 big head, 0x16 tiny head, 0x13 extended play time. Team unlock bytes 0x5d1a80 (25).

## Ball
- 218f20(type) sets the ball: 0 baseball, 1 softball, 2 rubber, 3 an unused one with negative drag. Tables: drag 0x4d1e00, radius 0x4d1df0, bounce 0x4d1d30 and 0x4d1d90 (6 surfaces each). Coors Field gets 80% drag, Turner Field 96%.
- Fall per frame 0x513ae4 = -0.01002 feet. All four users read it, the path solver included, so fielders' predictions follow a change.

## Memory
All heaps are made in 230ff0 at fixed sizes; the overflow heap takes the rest and has about 3 MB free in a match. 0x95070-0x100000 is empty: code put at 0xa0000 survives startup, menus, loading and a match (*Live*, 0xa0000-0xe3100). `../tools/heaps.py STATE_MEMORY` prints the heaps.

## Drawing and pads
- Draw after the game's 2D: call at 114adc -> 340590. 2D vertices must be 16-byte aligned or nothing appears.
- 229210 polls a pad, 228a00 finishes it: hook right after. Buttons at pad +0xc8, presses +0xd0/+0xd4/+0xd8. The game takes last frame's buttons from +0xc8, so keep your own copy if you clear it.
- Batter and pitcher card on screen: 0x1d9c/1d9d/1d9e are the button prompt panels, not the card. A clock started at the change of batter works.

## Freezes and where the time goes
- **The game stops for about 8 pictures at each of these.** (1) Every new batter: it reads a walk-up scene (picked at 24bb54 by 2844c0(25)) and a batting stance (24b7d0) with 28edf0, which waits for the disc. (2) After every top half: 27c790 picks a picture for the big screen (`ART/PS2/JUMBOTRON`) and 107910 waits until the file queue is empty.
- Fix for 1: pick early, read with the no-wait read 2f1460(file, offset, memory, size, 1, 0, 0), poll request +0x1c for 1, collect with 2f1270, free with 2f1240, and hand the finished file to the call at 28f130.
- Fix for 2: replace the wait at 27c99c by a flag, and run 282010 (one step of the file queue) before the call at 10e5cc, the last step of the main loop. Finish the queue first in 282980 (a new list of files) and 27d200 (stadium cleared away).
- *Live* after both: 37,000 pictures in two matches through half-inning changes, longest gap 3 pictures, no freeze of 8.
- To find a freeze: save a state while no new picture comes, then read the callers from the stack in that state. This is quicker and surer than reading code.
- Cost of a picture, from a model of the processor: 3D library 32%, drawing the score display 28%, animation 10%, rules and players 7%, smoke 6%. 1,086 of 7,792 routines run in a match. Rewriting the six dearest (3499a0, 347d10, 1488e0, 346b60, 14b450, 3387f0) saved 11 to 14% in the model and nothing measurable in an emulator on a fast computer.
- A wait loop that an emulator can recognise as idle lowered its main thread by about 10%.

## Hit batter and the fight
- Pitching side: X picks a pitch, then a second list opens: X strike, Square ball, Circle bean, Triangle back (257fc0; bits 0xe0 at +0x280). Bean flag 518ea0.
- 2498c0 decides at the hit. No charge when the batter dodged, or when the game's fighting setting 51ac84 is 0. Fight stage at 518ee8: 1 angry, 2 run, 3 fight.
