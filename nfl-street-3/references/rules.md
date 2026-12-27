# NFL Street 3: rules, moves, plays and data

Worked out on 25 December 2026 from the program and saved memory. Same terms as [code.md](code.md): **RAM** agrees with memory from real matches, **Code** was read only, ***guess*** is not proven. **Live** was also tried by writing memory in a running match (a private test copy, 25 December). Nearly everything else was not. Unmarked lines are Code.

Look things up with `../ps2-games/scripts/codemap.py nfl3 fn ADDRESS` (what a routine touches, and which part of the game it is in) and `ghidra.sh show nfl3 ADDRESS`.

## Quick answers for modding
| To change | Look at |
|---|---|
| Points for any trick | Trick table in memory, or table TKPT/TPCC in TEMPLATE.DAT |
| Gamebreaker cost and cap | One costs 3,000 meter points (0x2a34c0). The most a team can hold is at 0x54f7b8: 9,000 |
| Yards for a first down | 0x2727b0; normal value at 0x56b418 (20 in every saved match, RAM), 10 with the cheat |
| Where the first-down line goes | 0x365db8. It is not ball + yards: the field is cut into fixed zones of that length from the offense's own goal line, and the line is the end of the ball's zone, so a new first down can have 0 to 20 yards to go. Past the goal it is goal + 1. The markers (0x1f6928), field line (0x39f228), down text (0x36b678) and rule (0x270058) all read record +8 |
| Rubber-banding | Option 8 off, or make 0x268410 give 0 |
| Computer strength | 0x2778e0 gives each team's level; numbers at 0x54f478 |
| Turbo cost and refill | 0x566c18 cost by kind, +0x20 of a player's turbo record |
| Fumbles | 0x3614a8 |
| Plays, routes, blocking | IGDATA.DAT entries 8, 9, 12 (`tools/plays.py`) |
| Cheats | One byte each at 0x55fba8 + number |

## Player states
The table is at 0x4da358. Names come from what each state does and from the trick it scores. States 0x00-0x6b; ones not listed are empty or not worked out.

| State | What | How known |
|---|---|---|
| 0x01 | Run with the ball | RAM: the carrier after a handoff |
| 0x02 | Chase the ball | RAM, Code |
| 0x03 | Run to a point | Code |
| 0x05 | Tackle try, from the button (0x2c5f88) | Code |
| 0x07, 0x57 | Line up before the snap | RAM |
| 0x09 | Play one clip | Code |
| 0x0a, 0x3a | Wall move, failed and good | RAM |
| 0x0b | Knocked back or getting up | *Guess* from RAM |
| 0x0c | Dive (0x2b99e8) | *Guess*, strong: carrier near the goal line, or at a loose ball |
| 0x0d, 0x0e, 0x32, 0x3e, 0x5d | After the play: standing about, celebrating | RAM |
| 0x0f | Throwing a pass | Code |
| 0x10, 0x65 | Being tackled | Code: holds the tackler, read by the fumble code |
| 0x11 | Tackling | Code |
| 0x12 | Quarterback looking to pass | Code and plays |
| 0x13, 0x14, 0x15 | Run a route leg, cut, get open | Plays |
| 0x16 | Cover a man | Plays |
| 0x17, 0x18 | Going to the ball, set by catch and coverage code | *Guess* |
| 0x19 | Pitch (0x2dc110) | Code: the pitch button |
| 0x1a, 0x1b | Give a handoff, take one | RAM, plays |
| 0x1c | Catching (0x267870) | Code |
| 0x1e | Rush the passer | Plays |
| 0x1f, 0x21 | Pass block, run block | Plays |
| 0x20 | Locked with a blocker | RAM |
| 0x22, 0x63 | Juke, Gamebreaker juke | Code: scores those tricks |
| 0x23, 0x67 | Spin, Gamebreaker spin | Code |
| 0x24 | **Hurdle.** Older notes call it "jump" | Code |
| 0x28, 0x5c | Cover a zone | Plays |
| 0x2a, 0x45, 0x46, 0x2d | Before the snap: defense, offense, center or quarterback | RAM |
| 0x2b, 0x68 | Stiff arm, Gamebreaker stiff arm | Code |
| 0x2f | Lead block along a path | Plays |
| 0x30 | Wait, then go on | Plays |
| 0x33 | Wait or fake before a play step | Plays |
| 0x34 | Wait (frames, direction) before taking a handoff or a pitch | Plays, Live |
| 0x44 | Run (length, direction, speed) and catch a pitch; ends on the catch or at the length | Plays, Live |
| 0x47 | Celebration scene | RAM |
| 0x55 | Read the play | Plays, *guess* |
| 0x58 | Go up for the ball (0x2eb0b0) | Code |
| 0x5a, 0x5b | Option run: take and give | Plays |
| 0x5e | Rush move or block shed (0x2b2520) | *Guess* |
| 0x60 | 0x2ff778, a button when the ball is loose or in mini-games | Not worked out |
| 0x61, 0x62 | Leap off a solid | Code |
| 0x64 | Gamebreaker tackle (0x303820) | Code |
| 0x69 | Gamebreaker interception try (0x304448) | Code |

This answers two old questions: 0x22 is the juke, 0xf the throw, 0xc probably the dive; **0x24 starts from the hurdle in the carrier's controls**, not from the leap button.

**Controls.** 0x283f38 is the ball carrier, 0x284098 and 0x2844e0 defenders, 0x283800 reads the pad, 0x2847a0 is the shared entry. 0x282330 turns stick taps into juke and spin: tap for a normal move, hold longer than 0x54f59c frames for a style one, and juke or spin becomes the Gamebreaker kind when the team has one.

**Skills.** Player +0xc00 on are the match copies of the ratings. +0xc10 is reaction: computer players rethink every (255 - it) / 32 frames at most, plus a delay by difficulty.

## Plays
Three databases in IGDATA.DAT: entry **8 defense, 9 offense, 12 one small set**. `tools/plays.py` prints any play as steps per player:

```bash
python3 tools/plays.py 9 "Go Long"
```

- PLYL one play, PLYS one row per player in it, **PSAL the steps that player follows**, SETL the formation, SETP and SETG where people stand, PBPL which plays a book lists, PBAI how often the computer calls each, PLPD pass targets, ARTL the drawing on the play screen.
- **A step's code is a player state**, and its three values go into the state's bytes 1-3. The steps are put on the player's state stack at the snap. RAM: in one saved match all seven offensive stacks equal the plays "41_Counter" and "26_Crash", which share those steps.
- Route legs: value 1 is distance in eighths of a yard, value 2 the direction in 128ths of a turn (32 = straight ahead), value 3 the speed out of 255. *Guess* for distance: 240 gives a sensible 30-yard bomb.
- Handoff: value 1 the teammate, value 2 the kind. Odd is a fake: every play-action play uses one, and "WR Reverse" fakes to one man then gives to another.
- **A handoff only happens if the two men meet the way the clips expect** (*Code* 0x2bf548, 0x2bf758, 0x2bff50; *Live*): the taker, already in 0x1b, within about 0.85 yards and 30 degrees of the right place beside the quarterback. If he runs past, the quarterback keeps the ball. So copy the game's own angles. Tried: right `(0x1a,1,2,1)` with `(0x34,0,0,0),(0x1b,56,26,191)`; a draw, quarterback `(0x33,8,0,0),(0x1a,1,2,1)`, back `(0x34,12,0,0),(0x1b,48,24,191)`; left, quarterback `(0x33,6,0,0),(0x1a,1,4,2)`, back `(0x34,13,0,0),(0x1b,48,42,150)`. A longer wait on the left missed.
- **A man who gets a pitch must run with 0x44.** With 3 or 0x1b the ball goes past him (*Live*).
- Handoff values (read from the code and the game's plays, not each one tried): value 2 is 2 when the taker passes on the right, 4 on the left, 0 straight, plus 1 for a fake; value 3 is 1 right, 2 left, 3 coming across for a reverse.
- Working patterns for tricks (*Live*, wait and catch steps as the game's own plays have them). Reverse: quarterback `(3,16,58,254),(0x1a,2,2,3)`, receiver `(0x34,10,0,0),(0x1b,32,112,153)`. Pitch back after it: receiver `(0x1b,24,0,254),(0x19,0,2,0),(0x1f,0,0,0)`, quarterback `(0x44,32,96,70)`. Toss left: back `(0x34,6,54,0),(0x44,40,54,254)`. Double pass: quarterback `(0x34,7,64,0),(0x19,1,4,2)`, passer `(0x44,28,84,254),(0x44,40,64,127)`, then 0x12.
- **Dead ends** (*Live*): waiting with 0x33 instead of 0x34 before some handoffs and pitches; letting the quarterback drop back before a draw or a handoff to the left (the back gets past him); a quarterback who runs away from the man pitching back to him; writing new steps straight onto a player's state stack during a play, which skips the step's start and gives misleading results. Change the tables instead.
- Throwing (*Live*): the button for each receiver depends on the formation, and the button of a man who is still blocking does nothing. A quick throw must be pressed before the rush arrives; after a rollout an early press can be lost.
- Trying a play without building a disc: entry 9's tables lie unchanged in RAM once a match is loaded (search for the PSAL rows), and a play called after a change there uses the new steps (*Live*).
- **New plays need no code, and none has to be replaced** (*Live*: 24 offense and 9 defense plays run from a rebuilt disc; every old row is still there). The tables are full, so make them longer (row count and capacity in the table header, table offsets, size, checksums), then add rows. `plays/disc_plays.py` in the mod project does it.
- What one offensive play needs in entry 9: PLYL (type, flags, name `NN_Name`), seven PLYS rows, PSAL steps (at most 8, the step number has 3 bits; the last has code 255), ARTL drawings, two PBPL rows, PBAI, PLPD for a pass (whom the computer throws to, percent) or PLRD for a run. Numbers still free: PLYL 278-511, PBPL from 695.
- **Reading the play menu and the play in RAM** (*RAM, Live*): `*(0x54f4a4)` points to the phase of the play: 5 menu, 2 at the line, 3 live, 4 over. Menu record at `*(0x54e5d4)`: names +0x38 + 4 per team, pick +0x40, tab +0x46, page row +0x4a, cards in a row +0x4e. Plays in each tab: `*(0x54e5dc)` +0x40. 0x54fe18 leads to the ball. At the line the quarterback's stack holds 0x38 and the others' 0x33, a short reaction wait; the play's steps come at the snap.
- PBPL `PBST` is the menu: 10 all, 33 run, 34 pass, 35 trick. Audibles are saved as places in list 10, so add new plays at its end (`ord_`).
- Player slots: 0 quarterback, 1 back, 2 and 3 receivers, 4-6 line. Route directions are 128ths of a turn: 32 straight ahead, 0 right, 64 left. Lengths are eighths of a yard.
- **The drawing on a play card is lines, not a picture.** ARTL has up to 12 segments from the player's circle (`SETP.artx, arty`), y down. A straight one ends at `ax, ay`; with `at` = 1 it is a curve that ends at `au, av` and bends toward `ax, ay`. `ct` on the last one: 2 arrow, 1 block. The game draws the circles itself (checked by redrawing old cards).
- PLYL flag 0x20000 is a direct snap to the back. PLYT: 2 pass by someone else, 3 pass, 4 play action, 5 screen, 12 run, 15 pitch, 16 reverse, 17 option, 18 trick handoff.
- **Which plays a person is offered** (0x208338): table USOP, `USPD` the number in front of the name, `USPX` its place in the list, 255 closed. It is in TEMPLATE 2 and 5 and in every card profile, so an old profile must be changed too. Numbers up to 106 have a row; 101-106 were unused. Computer teams see every play.
- **Defenses are entry 8, written the same way** (*Live*: nine added ones run). Menus 36 all, 37 run stop, 38 short pass, 39 long pass; open list USDP, in the same databases as USOP and in card profiles; numbers 0, 3, 4, 12, 19, 20, 21, 25, 36, 39 were unused. PLYT 31 blitz, 33 man, 34 man with deep help, 36 zone. Formations: 2 = 3-1-3, 10 = 2-2-3, 14 = 2-1-4, 42 = 3-4. Players: 4 left corner, 6 right corner, 5 a safety.
- Defense steps: 0x1e rush (length, direction), then 0x02; 0x16 cover a man, value 1 the receiver 1-3; 0x55 spy; 0x33 wait first. **Zones:** 0x28 deep, value 1: 0 middle, 1-2 halves, 3-5 thirds, 6-9 quarters; 0x5c short: 0 middle, 1-2 hooks, 3 left flat, 4 middle, 5 right flat; always left to right (read from how the plays pair them with positions and drawings). On cards `ct` 3, 4, 5 are zone marks.
- 0x48 is a lineman running behind the line to block elsewhere (length, direction), as in "Dish Out".
- Limits: Playbook Elimination (game mode 8) keeps its own lists (0x33d718) with room for 96 plays in one menu, counted by PBPL rows. A play past that can be listed under 33, 34 or 35 only and left out of 10: the computer's chooser (0x217ed8) reads the PBAI rows of every menu, so it still calls it (*Code*). The chooser has room for 225 candidates in one situation.
- An online match copies the open lists into a buffer of 272 bytes (0x208770). With all our plays open they need about 300, so online play may break; local matches skip it (*Code*, never tried). All offense numbers up to 106 are now used by our plays; more need a longer USOP (*guess*: not tried).
- Not tested: whether computer teams really call added plays in a match. The code says they can.
- The computer picks with PBAI: `AIGR` the situation (0-17), `prct` the weight, one set for each PBPL row. It picks its defense by formation, so a new offensive play needs nothing there (0x217ed8).

The books are opened as PBT1 (offense) and PBD1 (defense) by 0x3563f0; 0x356d00 reloads.

## The computer learns your plays
0x359df8-0x35ac18. It keeps the last 24 plays of each team (0x1e0 bytes per team at `*(0x550524)` + 0x1c, 0x14 each) and the count at +0x3dc.
- 0x35a728: each time the play being run now is in that list adds 0.106 if it was in the last 8 plays, 0.019 in the 8 before, 0.009 in the oldest 8 (RAM: 0x4f1a58).
- That number makes computer defenders react and leave their zone sooner (0x2ef650, 0x2e25c0). Off in practice.
- So repeating one play really does get punished.

## Rubber-banding
0x268410. Needs option 8 on and not practice. **It only helps a team with a person on it that is losing to a computer team.** Option 14 picks style points (gap / 100,000) or score (gap / 8); the result is 0, 1/3, 2/3 or 1, kept at `*(0x54f354)`.
- 0x268750: raises the helped team's ability up to 25% and lowers the other's (0x4d6b18, 0x4d6b40).
- 0x268850: changes the fumble chance (0x54f360-0x54f384, RAM).
- 0x2688e8, 0x268980, 0x268a28, 0x268ac0: reaction and other delays.

## Difficulty
0x2778e0: 0 easy, 1 normal, 2 hard, kept apart for computer and human teams at `*(0x54f488)`.
- 0x277950: four abilities -25% / +5% / +15%. 0x277a60: x0.35 / 1.15 / 1.25.
- 0x277c88 to 0x277f90: delays by level. 0x278010: +15% or -15% on one number.
- 0x278918: a computer carrier on hard has **half the fumble chance**.
- 0x2786a0: computer teams start with 50% / 100% / 125% turbo.

## Turbo
`*(0x54f700)`, 0x78 bytes per team, 0x18 per player from +0x14: player, +0x18 amount (full = 1,000,000,000), +0x20 regained per frame, +0x24 used now, +0x26 delay, +0x28 maximum. RAM.
0x298a10 checks and spends, 0x2977e0 cost by kind, 0x298048 fraction left, 0x2988b8 refills, 0x298628 clips that refill.

## Fumbles
0x3614a8(carrier, hitter) adds up a chance from the carrier's state and clip: more in style moves, in the air and when hit from behind; then rubber-banding, then difficulty, at most 95 in 100. 0x3613b8 makes the fumble. 0x366320 blocks it.

## Tricks and style points
Module 0x29f000-0x2a7600. **The table** is at `*(0x54f7bc)` + 0x18, 0x34 bytes per trick, filled by 0x380b08. RAM.

| Offset | What |
|---|---|
| +0, +1, +2 | On, TKUP, TKZV |
| +4, +8 | Style points, Gamebreaker points |
| +0xc, +0x10 | Taken from the other team; scaled by another table if -1 |
| +0x14, +0x18, +0x1c | TKST; how near a defender must be, yards; within what angle, degrees |
| +0x20, +0x24, +0x28 | TKCO, TKBL, kind: 0 at once, 1 try, 2 failed, 3 worked |
| +0x2c, +0x30 | Short name (0x526220, 0x14 each), long name (0x521400, 0x50 each) |

- Moves score as a try, then pay out or fail. The failed copy is the number after the try (juke try 0x20, failed 0x21, done 0x22, beat a defender 0x23).
- Style versions pay far more: juke 1,500, style juke 3,500, "He Got Shook" 2,000. Touchdown 10,000, wall catch 10,000, hotspot 20,000.
- 0x2a1588 awards (trick, team, multiplier). 0x2a45a0 juke, 0x2a4ae0 spin, 0x2a5818 hurdle, 0x2a4450 stiff arm, 0x2a48f8 and 0x2a4dd0 their results.
- Style points at `*(0x54f7bc)` +0 and +4, meter points at +8 and +0xc. Live: writing 1,500 to +8 filled half of the bar. The style number on screen only redraws when points are scored. 0x2a3700 / 0x2a3718, 0x2a34c8 / 0x2a3548 read and set.

**Gamebreakers** 0x274e00-0x275800: per-team pointers at 0x556070; +0x54 earned, +0x58 used, +0x60 available. 0x275468 has one, 0x275090 uses it. Player **+0x33c is set to the time a Gamebreaker power started** (0x304448), so not zero means the power is on. That is why it blocks leaps. Code.

## Cheats
A byte each at 0x55fba8 + number (0x204b68 reads). They count only when the match type (0x36d790, kept at 0x550690) is 0.

**Live:** in a match waiting at the line, writing 1 to 0x2b gave fog and to 0x1e gave big heads at once, and 0 took them away. 0x1f and 0x24 showed nothing there: the center hides the ball, and textures are loaded earlier. The others were not tried.

0x14 endless turbo, 0x15 fumbles, 0x16 no fumbles, 0x18 no chains, 0x19 ten-yard downs, 0x1a and 0x1b lower the Gamebreaker meter's cap to 4,500 and 900 (the 2x and 10x cheats; as read, 900 is less than one costs, so check it in play), 0x1c tiny, 0x1d giant, 0x1e big heads, 0x1f big ball, 0x20 ants, 0x24 no textures, 0x26 speed, 0x27 catching, 0x28 tackling, 0x29 weak hurdles and leaps, 0x2a random sizes, 0x2b fog, 0x2d all chains. **Never checked by the match code:** 0x17, 0x22, 0x23, 0x25, 0x2c.

**Odd:** from EA Field on, the cheat tables (CHCD, CHTS) use numbers 2 higher than the program does. *Guess*: some typed codes switch on something else than their name says. The live test above settles the byte numbers, not what a typed code does. Writing the byte avoids the question.

## Match record
`*(0x5505ac)`, usually 0x631390, 0x428 bytes.

| Offset | What |
|---|---|
| +0 | Down, from 0 (*guess*) |
| +4, +8, +0xc | Old and new first-down line, ball spot (x; its yards up the field are at +0x10) |
| +0x2c, +0x30 | Last and current kind of play |
| +0x34 | Flag bits (0x365ef0 tests, 0x365f10 sets) |
| +0x38, +0x39 | Team on offense, field turned round |
| +0x3c, +0x40 | Scores. Live: a score written here went back to 0 within a second, so it is copied from somewhere else (stat `Ptst`, 0x36a440: *guess*) |
| +0xd0, +0xd4, +0xd8 | Half width, goal line, half length |
| +0xe0, +0xf4 | Yards for a first down, possession |

## Match statistics
Kept live in the GAME database (list at 0x553ae8, layouts in `TEMPLATE.DAT` entry 1; how to walk a live table is in layout.md, section 14). *RAM*: they agreed with each other and with the score in every saved match read, up to 105 snaps.

| Table | One row for | Fields |
|---|---|---|
| GINF | the match | GATG, GHTG away and home team (0 or 1); GASC, GHSC their scores |
| TEAM, PLGA | the two teams, everyone playing | team numbers are 0 and 1 here, not the ones on the disc, so match teams by name |
| PGOF | a player with the ball | gaat, gaya, gatd, gain passes tried, yards, touchdowns, intercepted; guat, guya, gutd, gufu runs, yards, touchdowns, fumbles; gcca, gcya, gctd, gcdr catches, yards, touchdowns, drops; galN, gulN, gcrL longest pass, run, catch |
| PGDE | a defender | gdta tackles, gdtl for a loss, glsk sacks, gsin interceptions, gsit returned for a touchdown, gdpd broken up, glff forced, glfr recovered, glsa safeties |
| TSGA | a team | tsTy, tsop, tsor total, passing, running yards; tssn snaps; tspa, tsra passes and runs called; ts1d first downs; ts3d, ts3c third downs tried and made; tstP some of the style points (the stats screen shows `*(0x54f7bc)` +0 and +4 instead; 15,082 against 34,191 in one match. RAM) |

- gacm and tspc look like completions but also count the opening kick and later ones. Add up the catches instead.
- Rows appear only once someone has done something. Yards are signed (field type 2). SCOS, the scoring summary, was empty in every match read.
- **When a match ends** (*Code*, 0x364e40; *RAM*: agrees with four saved endings of standard matches at a lowered winning score): a team is ahead and its score has reached option 1, at 0x5619c0 (options are 16 bytes each from 0x5619b0; usually 36). Option 14 at 0x561a90 is 1 when playing by style points. The tables keep the finished match through the final score, stats, records and rematch screens (*RAM*).
- Match type 0x550690 is 99 in the menus. Bytes `*(0x54f5a4)`+6 and +7 are the controllers of team 0 and 1, 0xff for the computer; both are 0xff in the demo. Field number: 0x56b3e0 (EVID). Game mode: 0x54ffe8 (5 is Standard).

## Useful routines
0x32e920 game mode; 0x366e40 players per team; 0x1e84d8 player by team and slot; 0x282df8 pad of a team (0xff = computer); 0x22f688 option by number; 0x26a8c0 / 0x26a910 player from and to a short reference; 0x319d58 the ball; 0x31a658 its position; 0x31a528 is it held by this player; 0x2fe678 nearest player of a team within an angle; 0x31e960 what the ball is doing (4 = in the air, 5 = loose: *guess*).

## Databases
The game has its own **SQL engine: 0x40f0f8 runs a query**, and 525 queries are plain text in the program with every name spelled backwards. `codemap.py nfl3 text TEAM` misses them, search `MAET`. `codemap.py nfl3 tag TEAM` finds both.

`tools/dbdump.py` lists every table: no argument for all, `TEMPLATE:2 TKPT` for one.

| File | Holds |
|---|---|
| TEMPLATE 1, 2, 4, 5 | Match, game facts, options and records, new save |
| DB_TEAMS 1-32 | Teams |
| STREAMED.DB | Names, story events, skills, drills, levels |
| IGDATA 8, 9, 12 | Plays |

Tables: TKPT, TPCC trick points; PORC, PBOR what makes the overall rating; POSG, DRPS positions; TSTR team styles; GTYP, GEAR, HAIR, TATO, FBSK, LOGO looks; CHAL, CHMD challenges; CHCD cheats; LKEN locked fields and events; UPST unlock points; RTSL and other RT.. tables the campaign; EXPL, SKLC levels and skills; CRPY, CRPP created players; HS.. records; NFTL, NFTP the NFL ladder; MGDT mini-games; MOIN, GINF the match.

## Sound
All EA formats. Each kind below except the films was opened with vgmstream (ps2-games, tools.md).
| File | Holds |
|---|---|
| MUSIC.DAT | 15 songs, stereo, 22,050 Hz, EA-XA version 1. Plain TERF, nothing packed, in no QKL |
| CHATDATA.DAT | 899 entries: speech (EA MicroTalk), plus the scripts that choose lines (entries 1-3) |
| UISOUND, FIELDSFX, AMBBANK | Menu, field and crowd sounds |
| MOVIEDAT.DAT | 16 films (MPCh); sound is EA ADPCM R2, and `tools/film.py` writes it (layout.md 13) |

**New songs.** `tools/songs.py` reads and writes them; `tools/eaxa.c` is the decoder and encoder. The decoder gives the same samples as vgmstream on all 15 songs. *Live*: 15 new songs played in the jukebox, the menus and a match.
- A song is chunks: `SCHl` header, `SCCl` number of blocks, `SCDl` blocks, `SCEl` end. Keep the headers and block lengths of the song you replace, and give the new one exactly the same number of samples: then every size on the disc stays.
- `SCDl` body: u32 samples, u32 offset per channel. At 8 + that offset + the chunk's own 8 bytes: **the last two samples (s16, newest first), then** 15 bytes for every 28 samples: filter << 4 | shift, then 28 four-bit values, high half first. The two samples are only roughly what the decoder had; write the exact ones so that every way of reading agrees.
- Filters: A = 0, 240, 460, 392; B = 0, 0, -208, -220. sample = (value * 2^(20 - shift) + A * last + B * the one before + 128) >> 8.
- Names are in `TEMPLATE.DAT` entry 2, table **EATX**: SNID number, SNTI title, SNAL album, SNAR artist, 49 characters each. SNID n is MUSIC.DAT entry n-1 (*Live*, all 15). The jukebox and the pop-up both show these names. FE.QKL copies only that archive's header and entry 5, so the names have no second copy.
- A table's checksum sits at the start of the next table. The disc's own value after GOPT is wrong, so correct only the one for the table you changed.
- The credits (STREAMED.DB) name the songs too.
- **Speech clips.** The clips in CHATDATA use the same four chunks, one channel, 22,050 Hz, 1,728 samples a block. The game also plays a clip coded as EA-XA, like the songs, so no MicroTalk encoder is needed (*Live*). Header bytes 80 01 02 mean each block starts with its two earlier samples, 80 01 03 (the game's speech) that it doesn't.
- **Room for new speech** (*File*): CHATDATA entry 158 holds names in 90 slots of 0x1df900 bytes, and 0 and 20 are blank from start to end. The others end in blank space, 3 to 1,458,895 bytes. New clips go there, each starting at a multiple of 0x100, and no file changes size. Check that a slot is blank before writing. Clips in slot 20 have played (*Live*). How to start one: scenes.md.
- **How loud the game plays things.** Options 3 speech, 4 effects, 5 music go 0 to 10 and start at 10, 10, 5 (table at 0x4d3390, 16 bytes each: tag, start value, flags; live values at 0x5619b0). 0x21f3a0(group, 0-100) sets a group: 1 effects, 2 music, 3 speech. The bytes 0x54e869, 0x54e86a, 0x54e86b (effects, music, speech; all 50) are the level at half slider, so raising 0x54e86a makes the music louder also for saves that hold the old setting. *Live*: 50 to 80 gave 4 dB.
- While the third speech channel is on and the flag at 0x54e8de is set, 0x223c78 sets the music every frame to slider x the word at 0x5502d4 (40) / 100. *Live*. A pause turns music to 20 (0x21fde0, *Code*).
- **More than 15 songs** (*Live* with 19: the jukebox lists and plays them all, a match picks them, and the choice survives a restart. Online not tried): 17 plain numbers hold it at 15, in the jukebox (0x1486c8 fills its list, 0x148890 saves it, 0x148ad0 looks up, 0x148e10 ticks) and the player (0x222028, 0x222078, 0x2220d0, 0x222708), and 0x148fdc gives the list 4 + 12 x songs bytes. The shuffled order (0x221ea8) has room for 40. SNIX has five bits, so 31 songs at most.
- **Which songs are on** is table **PLST** in `BASLUS-21482BOptions` (first copy in TEMPLATE.DAT entry 4): one row for each song that is on, 40 rows at most. SNID song, PLPK free number 0 to 39, ISTX 1, STID 0 (-1 when ticked in the jukebox). Switching off deletes the row (0x2338a8), switching on adds one (0x233970), and both the jukebox and the shuffle open it with 0x233580. A save from before added songs doesn't list them, so they would start switched off (*Code*). Our disc has a small routine that adds them once and marks the rows with STID 1. With it, an older save showed them switched on, and songs switched off later stayed off after a restart (*Live*).
- **Checking sound without hearing it:** in the test copy set the sound backend to Null and a key for video capture. The recording still has the game's sound; match it against your song (cross-correlation in 2-second pieces). Jukebox: Circle previews the marked song. The game plays music at about a third of its level in the file.

## Not worked out
- States marked *guess*, and 0x60.
- The menu script player (0x178000-0x1b0000) beyond what layout.md says.
- Online code: skipped on purpose, the servers are gone.
