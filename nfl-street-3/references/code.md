# NFL Street 3: what the code does

Read with Ghidra in December 2026 (see [tools.md](../../ps2-games/references/tools.md)). Rules, moves, plays, tricks and tables are in [rules.md](rules.md). Program `SLUS_214.82` from the original disc; address = file offset + 0xFF000. Our own words and names only.

How each part was checked:
- **RAM**: also agrees with memory in save states from real matches.
- **Code**: read in the decompiled code only.
- **Live**: tried in the running game. **Model**: the game's own program run on saved memory outside the game.
- ***Guess***: fits, not proven.

The parts on movement, camera, match memory and frame timing were tried in the running game where they say *Live*. The rest was not: try a patch on a test disc first.

## Units
- **Angles** are whole numbers, 2^24 for a full turn: 0x400000 = 90°, 46603.38 per degree. 0 is +x, 90° is +y. RAM.
- Distances are yards. Many limits are compared as squares: 2.0 means 1.41 yards.

## Two kinds of wall
The game has two separate wall systems. This matters for every new field.

| | Leap | Wall move |
|---|---|---|
| Starts | The jump button, live play | By itself near an edge, or as part of a jump, catch or dive |
| Needs | **A solid.** Never looks at table 15 | **A wall panel** (table 15) |
| Code | State 0x62 | `0x2915f8` picks the move |
| Clips | Group 0xfa | Groups 0xc3-0xc5, 0xd2, 0xe0, 0xe4-0xe6, 0xeb, 0xed |

The codes in layout.md section 5 (`c8`, `be`, `b0`, `aa`) fit the **leap**, clip by clip. So they show that the *solid* works and say little about the panel. That match is by clip number and tags; the state byte was not watched live. **Settled on a custom field's end wall:** holding X there gave state 0x62 with clips `c9`, `ad`, `ab`, group 0xfa, and threw the runner about 3 yards back onto the field; 0x24 and 0x3a never appeared. So the jump button uses the solid, not the panel (one test).

### Leap off a solid (state 0x62)
| Address | What |
|---|---|
| 0x302858 | Asks for a leap. 0x300238 allows it: play is live, +0x33c is 0, and not already in one of 22 states |
| 0x301300, 0x301558, 0x301b60 | Enter, every frame, controller input |
| 0x1fdf18 | A player touched a solid. Pushes them out, then reacts by state; for 0x62 and 0x1c it calls 0x302338. 0x1fe590 does the same for movable objects |
| 0x302338 | Grabs the wall |

To grab the wall, all of these must hold (Code):
- The player is on offense and +0x33c is 0.
- Height above 0.3 yards (0x54fc54), in phase 0, 1 or 8 below, and no wall used yet in this leap.
- The surface is not a floor or ceiling: up-down part of its direction 0.8 or less.

The direction is then snapped to straight x or straight y, whichever is closer. **A slanted wall acts like a square one.** Coming in within 30° of head-on (0x54fc6c) counts as head-on and gives the climb.

Phase is at player +0x158; height at +0x308; upward speed at +0x30c. Gravity is -32.2 (0x54fc3c).

| Phase | What | Clip kind |
|---|---|---|
| 0 | Take-off | 1 |
| 1, 6 | In the air | 2 |
| 2 | Landing | 3 |
| 3 | On the wall. The jump button springs off at once. So does waiting 0.25 s (0x54fc58), unless the stick is held: then the player lets go | 4 |
| 4 | Along the wall, up to 0.75 s (0x54fc64) | 9 |
| 5 | Springs off, or climbs if head-on | 5 |
| 7 | Came down on a movable object (0x3026a8). A **fresh** press of the jump button within 0.25 s (0x54fc68) gives a second jump. After that, with the stick held he steps off (phase 9, 0x300b18); without it he jumps again. See "Second jumps" below | 6 |
| 8 | Second jump | 1 |
| 9 | Not worked out | 8 |
| 10 | Trick in the air | 10 |

The codes from our notes (numbers and tags RAM, meaning from the phases above):

| Code | Clip | Tag says |
|---|---|---|
| `aa` | 170 | Kind 2: in the air |
| `ac` | 172 | Kind 3: landing. Our notes say "leaping up" |
| `b0` | 176 | Kind 1: take-off or second jump |
| `be` | 190 | Kind 5, head-on: the climb |
| `c8` | 200 | Kind 4, head-on: on the wall, just before the spring-off |

`walltest.py` keeps only the low byte of the clip number and drops the high one, so one code can stand for several clips.

#### Second jumps
Seen in a match unless marked Code.
- 0x3026a8(player, place, direction) starts phase 7. It wants phase 1, falling, and +0x33c at 0. Only 0x1fe590, the touch routine for **movable** objects, calls it, so tops of fixed solids do nothing in the original game.
- **To allow it on fixed solids:** hook the call at 0x1fe478 (a leaping player touches a solid). The up part of the touched face is at 0x18(sp) there. If its size is over 0.8 and the player's height (+0x308) is over 0.35, jump to 0x3026a8 with a1 = player + 0x1a8; otherwise go on to 0x302338. The height test keeps the ground out.
- It also works for things that are not solids: calling 0x3026a8 yourself when the player is low over a moving figure makes him jump off its back.
- After the second jump (phase 8, then 1) a wall can still be grabbed, so object, then wall, works. The second jump carries a runner 4 to 5 yards; put the object about 3 yards from the wall. The game pays it as the trick "Launchpad", 3,000.
- Seen on fixed things with that change, each about 0.8 to 1.1 yards high: fire pit, cooler, planter and a sports bag, and from the bag on to a wall. In the original game only loose objects give it, so on fixed ones it is an **added change** to the program. A field check in the hook keeps the original fields as they were. The same routine for a second field was compared in a processor model over 177,480 cases; not Live there.
- A running leap from 2.7 to 3.4 yards out lands on tops 0.8 to 1.25 yards high. On a 2-yard chair the runner always grabbed the side instead.

### What makes movement feel stiff
Code unless marked; frames are sixtieths of a second.
- **Order in a frame:** controller and each player's state (0x1e7cb8, state call at 0x1e7e68), animation, movement (0x1e8020, 0x35cee0), then touching solids (0x1feae8). A player is pushed out of a wall after he has moved, and the stick overwrites his direction on the next frame.
- **A press counts for one frame only.** Buttons are rebuilt every frame (0x2c3c58, one 0x74-byte record per controller at the pointer in 0x54f940, +4; jump is bit 0x20 of byte 0x68). Pressed a frame too early, in a move or a landing, it is lost.
- **Clip lengths of a leap** (from the animation file): feet leave the ground 12 frames after the press, 9 with turbo; a landing holds him 20, or 15 with turbo. The turbo speed is 1.4: 0x54fc7c for take-off (set in 0x300340), 0x54fc80 for landing (0x300560).
- **Slanted walls stop him dead.** 0x1fe17c to 0x1fe22b puts x and y back one by one, which is a slide only on walls square to the field. In a calculation over every angle, about half the ways in stopped a player who was moving along the wall.
- **Any touch at speed is a stumble** (state 0x3a), whatever the angle: the test before it is the call at 0x1fe488.
- **Seen in a running game** (same saved moment, with and without a patch): the stick held at 35, 50 or 65 degrees from straight on against the side of a big square solid leaves the runner standing still for good. Without turbo the feet leave the ground 10 frames after the press and a landing holds 18; a 90 degree cut takes 15.
- **Outer corners stick too.** At the corner of a box the contact alternates between its two sides, and the second pushes him back along the first. A turned object built from two overlapping boxes also has a real notch between them, where he stops.
- **The stick snaps to straight** within 17 degrees of an axis: 0x3bd158 gives each axis its own dead zone of 0.3 (binding +8, 1/(1 - 0.3) at +0x10; the left stick is numbers 21 and 22) before 0x283980 turns the pair into a direction. Other directions are bent toward the axis, by up to 21 degrees at four fifths of a full push, and a full slanted push counts as 0.82. *Code and processor model.*
- **Cuts:** 0x35b770 multiplies speed-up by 1.35 less a loss that grows with the turn, up to 0.6 for agile and 0.5 for clumsy players (constants at 0x35bd14, 0x35bd20, 0x35bd28, worked out once at start into 0x556280, 0x556284 and 0x556288, so a saved state keeps the old ones). The body turns at most 8 degrees a frame (0x550530).
- **After switching player** the new one ignores the controller for 10 frames (byte 0x54f588). The same byte is also a look-ahead in frames in 0x281ac0, which picks a player.
- A wall run may start 0.15 s after the grab (0x54fc60).

### From the stick to the running speed
*Code*, constants read from *RAM* and tried in the processor model; not timed in a running game.
1. **Bindings:** 0x4f6360, 20 bytes each: +0 action, +4 kind (2 = analog), +6 number of the button or axis (21, 22 left stick; 23, 24 right), +8 dead zone, +0xc factor, +0x10 scale. 0x3bd158 applies them. Results go to 0xc4-byte records at the pointer in 0x556060, then through 0x2c3418 into the 0x74-byte records the match reads.
2. **0x283980** turns the stick (record +4, +8) and the camera's angle into a direction and a speed request (player +0x200, 0 to 1). It returns at once while the wait at player +0xa runs. Without a stick it uses the four direction buttons.
3. **0x35cb18** caps the request by the kind of run at +0x20f: plain run 0.72; turbo 1.0, or 0.98 with the ball. The result is +0x210.
4. **0x35c578** sets top speed (+0x1cc) = 0.1626 yards a frame (0x556290) x request x (0.62 + 0.00149 x speed skill at +0xc08), and speed-up (+0x1dc) from 0.0125, 0.009 or 0.0036 (0x5562a0, a4, a8), the first two again by skill. 0x556294 and 0x556298 are the same top speed for running sideways and backward; all equal on this disc. Easing off gives the speed-up a minus sign.
5. **0x35b770** changes the speed-up on a cut, and 0x35b6d8 limits how fast the body turns.
6. **0x27e588** adds it up. Speed-up is a push in the wanted direction, and drag is speed-up x (speed / top speed) squared. So a cut is a real curve, not a turn on the spot, and top speed is reached gently.

**Late frames:** the main loop 0x1d6318 asks 0x436fe8 whether a step is due and runs 0x279360 until none is. The drawing work after it (0x329eb8, 0x328a00, 0x2725c8) runs once however many steps ran.

**Easing helpers of the camera:** 0x3baf40 does place and angles; 0x3baa38 the place, 0x3ba918 the angles, and 0x3baf98 is where the angles part starts. Flag 4 at +0x94 of the camera record makes it jump to its place (0x31f798). *Code.*

**Dead ends in movement, collisions and camera**
- Sorting players to skip pairs: all pairs together are 3 to 5% of a step. *Model.*
- Storing each wall panel's base line instead of working it out (0x204018): about 1%, and a panel with one low corner leaves old values in place, so it is easy to break. *Model, not built.*
- Making the controller read earlier: a press already counts in the step that reads it. *Code.*
- The cut constants in 0x556280 to 0x556288 are worked out at start. A change to the code shows only after a fresh start, not in an old saved state. *Code.*
- Checking a change by comparing all of memory works only if the model has the contact test above, and if the used part of the stack is left out. Near the end of a play the model can need far more instructions for one step; the original does too.

### One step of the match, and what it costs
From running the code of saved live moments in a processor model (`fluid/bench/` in the game folder, checked against saved joint matrices, which came out equal). About 0.5 to 0.64 million instructions and 10,000 cache misses a step.
- **Order** (0x279360, once per sixtieth): controllers read (0x3bd4e8 stores, 0x3bd598 hands out), then 0x278ee8: 0x278f88 decisions and states, 0x2790b8 animation, 0x278ff0 movement and ground, 0x279030 touching, loose bodies and cloth, 0x2790f8, last the camera 0x322d28. A press is used in the step that reads it; what delay there is comes after, in drawing. The match loop 0x1d6318 has a loop that would repeat whole steps when more than one is due (0x436fe8), but its timer is moved on by one per pass (0x436f60), so a slow frame gives slow motion, not a second step (*Code*; see "Frame loop").
- **Shares:** animation 19 to 31%, decisions 19 to 30%, movement 19 to 29%, touching 19 to 24%. Pairs of players (0x1ee6d8) are only 3 to 5%: sorting them would not pay.
- **Ground under a player:** 0x203dd8 walks a tree, then asks 0x203ca8 for each triangle of the leaf; the first hit wins. This was 11% of a step, because of 11 small calls per triangle.
- **Buttons:** 0x2c3c58 works out 19 records of 0x74 bytes through 0x2c3418, 8% of a step, nearly all for controllers nobody holds.
- **Bodies touching:** 0x249b40 starts a list, 0x249908 tests one pair (two stretches with a thickness), 0x249b70 ends it. The test is a small vector unit program at 0x50cb20, sent by 0x249c00; a model that skips that transfer lets everybody pass through each other. *Code and processor model.*
- **Play camera:** 0x31f2f8 for each of 4 views (record from 0x322d08; +0xa8 what it follows, +0x2c wanted place, +4 place, +0x44 speed, +0x5c share of the distance per frame, usually 0.1). 0x3baa38 lets the speed grow slowly, so on a cut it drifts on the old way for about 20 frames.
- `fluid/round4.py` changes the last four: same result for ground and buttons (all of memory equal over up to 240 steps from each of six moments, with bodies touching; 5 to 10% less time by estimate), a round dead zone, and a critically damped spring for the camera. *Not Live.*

### Wall moves on a panel (table 15)
`0x2915f8` takes a player and a move group, starts at a random clip of the group and tries each in turn. Code, with the limits read from RAM. A panel is accepted when:
- **Height** over 1.0. Height is the z of the **last** corner stored with z of 0.1 or more (0x204130).
- **Two corners have z under 0.1.** The first two such corners, in stored order, form the base line (0x204018). A panel that starts above the ground can't work.
- The player is on the side the normal points to.
- The clip's direction is within 35° (0x54f67c) of square to the panel.
- The clip's contact point is within 1.41 yards of the base line (0x54f680, squared); 3 yards for groups 0xe0 and 0xeb (0x54f684).
- The player is within 1.41 yards of the base line, or 4 yards in states 0xc, 0xf, 0x17, 0x18, 0x1c, 0x22, 0x24 and 0x58.
- An end of the panel is inside the sideline plus a yard, and no other panel blocks the way (0x291010).

**So a wide side is easier to push off from.** The distance is measured to the base line between its two ends, not beyond them (0x405b40, Code). *Live* with panels round furniture: a car, a table and a 1.5-yard bench side worked; a chair about 1.35 yards wide did not. That the width was the reason is a *guess*.

**Loose objects that end up in odd places:** more than a yard outside the field they are put back (0x1faa38), and those within 6 yards of the ball are cleared away. (*Code*)

Result: +0x4dc angle, +0x4e0 and +0x4e4 contact point, +0x4e8 distance to the nearer end, +0x4ec panel number. It returns the clip, or 0xffff for none.

Who asks:

| Address | Move | Groups |
|---|---|---|
| 0x2bc3d0 | **Automatic**, every player every frame, no button. Within 1.95 yards of the sideline or end line (0x54f8d4), moving faster than a quarter of 0x556290 (0.163 yards a frame), within 65° of straight out | Ball carrier 0xc4, or 0xc5 on a failed skill roll; others 0xd2 or 0xc3 |
| 0x2c1428 | Hurdle (state 0x24). No panel found: plain jump, 0x2c1740 | 0xe4, or 0xe6 on a failed roll |
| 0x267070, 0x2675a8 | *Guess*: catches off the wall | 0xe0 |
| 0x2b9488, 0x2d6668, 0x2c4228 | From states 0xc, 0xf and 0x22 | 0xed, 0xeb, 0xe5 |

The skill roll compares player +0xc00 with a random number. So **the automatic wall move needs the panel close to the field's edge**, wherever the art is.

Other users of table 15:
- 0x3125f8 turns a runner along a panel within 4 yards (*guess*: computer players).
- 0x29db68 checks panels for another set of contact moves.
- 0x364a70 notes the panels that stand within 0.33 yards of the field's edge.

## Collision file in memory
Pointer at 0x54e540 (0x203fa0 returns it). Table `i` has its count at +0x10+8i and its pointer at +0x14+8i. RAM.

| Address | What |
|---|---|
| 0x203ed0, 0x203f50 | Load, unload |
| 0x203a38 | Turns offsets into pointers. Its record sizes agree with `coll.py` |
| 0x203dd8 | Ground triangle under a point |
| 0x2042c8 | Makes the panel table at 0x54e544: height, angle of the normal, the same angle turned round |

## How objects are found by name
1. 0x1f0628 opens `objdefs.dat` and walks the placement tables: 9 (names in table 3), 11 (table 5), 12 (table 6).
2. 0x1f01c8 places one. 0x1fcd30 looks the name up and loads it once.
3. 0x3eb5b0 finds a name in any TERF file and returns the entry number, or -1.
4. 0x3ee3b0 is the hash: capitals, `h = h * base + code`, 32 bits.

- **The base is stored in the file's own `HSH1` block**: tag, size, hash type (1), a 4 not worked out, bytes per hash (4), base (10 for OBJDEFS), then one hash per entry from +0x18. Check the type and base before hashing names for another file; type 2 is a different sum (0x3ec270).
- Checked two ways. The hashes of all 8 names on a loaded field are in the game's memory. On the disc, `ALL_BUILD04` comes out as entry 90, the number our notes already had.
- A name that isn't found is skipped silently (0x1f01c8 does nothing on -1). That is why a wrong name just gives no solid.
- *Guess*: so a new name needs only a new entry and its hash in `objdefs.dat`. Nothing in this path keeps a fixed list of names. Not tried.

**Table 8 is lights**, not solids. 0x32a550 matches its names (table 2) against 11 fixed ones in the program: glows, blooms and `DIRECTIONAL`. At most 40 per field. An unknown name gives no light. Code.

Table 10 is loose props with names in table 4 (0x272170). Code.

## The camera of a picture
0x3baaf0 takes a camera block as an argument: +4 x (across), +8 y (along the field), +0xc z (up), then angles as whole numbers with 2^24 for a full circle: +0x14 pitch (-90 degrees looks level), +0x18 roll, +0x1c yaw (0 looks toward +y). Passing a block of your own there puts the camera anywhere, for example in front of a player's face (*Live*). On every other drive the field is turned round, so a player's x and y from the record have to change sign first.

## Player record
**The record starts at 0x6414a0,** 0x10 before the address in our notes, 0x1520 bytes each. Offsets below count from 0x6414a0; take off 0x10 for 0x6414b0. RAM: team and slot are right for all 14 players in four states.

| Offset | What | Check |
|---|---|---|
| +0x1, +0x2 | Team 0 or 1, slot 0-6 | RAM |
| +0xc | Flags. 0x4000 is probably "a person controls this player" | *Guess* |
| +0x1a8 | Position x, y, z | RAM |
| +0x1b4 | Position on the frame before. A touch can put the player back to it, so write both when moving someone | RAM |
| +0x1c0 | Angle the player faces | RAM |
| +0x1c4 | Speed, yards per frame | RAM |
| +0x1c8 | Angle of movement | RAM |
| +0x1d0 | Velocity x, y | RAM |
| +0x33c | Time a Gamebreaker power started; not zero means it is on, and blocks leaps. 0 for everyone in three states | Code |
| +0x344 | Mirrors the clip (which arm has the ball: *guess*) | Code |
| +0x34c | Pointer to the **state stack** | RAM |
| +0x35c | Pointer to the **animation tracks**. This is the "+0x34c" of our notes | RAM |
| +0x42c to +0x42f | Kind, direction and two more tags that choose the clip | Code |
| +0xc00, +0xc02, +0xc08 | Skills used by wall moves, leap height and jump speed | Code |

### States
Four bytes each, first byte the state; the one below it is what the player goes back to. Table at 0x4da358, 24 bytes per state: enter, leave, every frame, controller input, two more. RAM.

**The list of states is in [rules.md](rules.md).** Leap is 0x62; 0x24, called a jump below, is the hurdle.

0x2c29c0 replaces the state, 0x2c2410 puts one on top, 0x2c1dd8 runs its enter routine.

Free: only 0x50 to 0x53 were looked at for new features, and all four hold the empty handlers. 0x54 does not. *Code.*

**How a style move runs** (*Code*): the button routine puts juke 0x22 or spin 0x23 on top. Its clip sends 0xC006 (bit 1 at +0xc: fake out defenders, 0x274660), 0xC028 (bit 0x40000000: pay the trick) and 0xC004 (bit 4: over). While it runs +0x20e is 0, so the clip moves the player. At the end +0x20e = 1, +0x200 = 0.72, +0x204 and +0x208 = the facing at +0x1c0. If +9 is no longer 1 he was hit, and 0x0b takes over.
Clips have the ball in the right hand. +0x344 = 1 means it is in the left: the routine then flips the track's mirror bit (0x3b0c80 reads it, 0x3b0c90 sets it; track +7, bit 0). Side 3 at +0x42d is his left, 6 his right.

**Early presses, quick exits** (*Code*):
- A press is lost while he is busy. 0x2c5c10(player) says whether he may start a move: not in states 5, 0xa, 0xb, 0xf, 0x10, 0x11, 0x19, 0x1a, 0x1b, 0x20, 0x22, 0x23, 0x24, 0x2b, 0x33, 0x5b, 0x65, 0x66.
- In a controller's record: byte 0x64 bit 1 dive, bit 4 tackle or go up for the ball; 0x67 bit 0x20 juke or spin; 0x68 bit 0x20 leap; 0x69 bit 1 stiff arm.
- A juke goes out when its button is let go. *0x54f5a4 leads to 0x10 bytes per controller; +4 is when the button went down. Setting +4 with the button up replays a tap.
- Clip groups: juke 0x16 and 0xb3, spin 0x9a, tackle try 0x44. 0x3b41c8(share, track + 0x4c) sets how long a clip lasts against its normal time; the same call twice changes nothing.
- 0x277c88 is how many frames a computer player on Normal needs to notice what the ball does (12; Easy 20; hardest 6).
- 0x325990 (with 0x325d10, which eases its distance) is a chase camera nothing calls directly. We first took it for the play camera. In the saved live moments the camera was kind 0 (+0x98 of its record), which 0x31f2f8 runs, so changing 0x325990 should do nothing in a play. *Code and processor model.*
- A spin comes from holding the juke button 8 frames (byte at 0x54f59c); state 0x23 then waits up to 8 more while the button stays down (0x2e75f4). A juke comes from letting go and starts on the next frame.
- **Fades between animations:** 0x3b4b00 starts every new group with a fade over 10 frames. The list of special changes in the clips (46 of them, *RAM*) only sets other lengths or an in-between clip; none is a hard cut. 0x3b5c60 moves a fade one step, evenly: +0 now, +4 end, +0xc start, +0x10 frames.

**Out of bounds** (*Code*): 0x35f4e8 takes the feet, not the middle of the player, and adds 0.075 yards. 0x366030 then calls him out past the side line (*g_match* +0xd0) or end line (+0xd8), **unless a wall panel (table 15) is within 1 yard and beside him** (0x364838). So a side panel must reach past the end wall, or a runner pressed into the corner is out.
**Solids are all boxes, posts or balls**, one each (*RAM*). Players are posts 0.45 yards thick, so a runner's middle stops 0.45 before a wall.

**Controls** (*Code*): 0x283f38 is the ball carrier's, 0x284098 the controlled defender's. Both first call 0x283800, which fills a 0x68-byte record: +4, +8 the left stick (right and up positive), then a bit an action from +0x5c. Actions 11, 15 and 16, the fourth shoulder button (held, pressed), are read by neither of the two, so that button is free there.

**Paying points** (*Code*): 0x2a0c28(team, trick, meter, taken, points, 0, 1, short name; on the stack long name, and at +8 stage 3). The long name is read from 0x521400 + 0x50 x number, and the number may be negative, so a name of your own can stand anywhere in memory that fits that step. Trick 0x70 is a plain one to use.

### Animation
- Tracks are 0x7c bytes, ten per player. Byte 1 is 2 while playing. Then 16-bit numbers: +2 **clip**, +4 **bank**, +8 **move group**. RAM.
- **A clip number means nothing without its bank.** Clip 200 is in five banks. Log the group too: it says what the player is doing.
- Read all ten tracks. The one playing is not always the first.
- 0x3b4b00 starts a group; the clip is chosen by the tags at +0x42c. 0x3b2448 lists a group's clips.
- Banks: table pointer 0x5565e0, count 0x5565c8, 0x20 each. RAM.

| Group | What |
|---|---|
| 0x4a | Running (bank 7) |
| 0x55, 0x56, 0x5b | Standing at the line |
| 0x18, 0xb4 | Plain jump |
| 0xcb | Celebrating |
| 0xfa, 0xfc | Leap; 0xfc is a special ending (*guess*) |

## Match
| Address | What | Check |
|---|---|---|
| 0x279498 | Phase of play: 2 at the line, 3 live, 4 dead | RAM |
| 0x31a430 | Player with the ball, or 0 | RAM, *guess* in part: nobody before the snap, one player after |
| gp = 0x555bf0 | Ball carrier without a call: ball list at gp-0x5dd8, ball = list + 8 + byte1 x 0x108, id at +0xb4 (byte 0 = 1 for a player, byte 1 team, byte 2 slot). Player table at gp-0x7a08, seven a team; phase of play = first word at the pointer in gp-0x674c | RAM |
| 0x365e48 | Team on offense | Code |
| 0x365ff8 | Field turned round (byte 0x39 of the struct at pointer 0x5505ac): 1 on drives toward the other end. **Player positions are then half turned: scenery place = (-x, -y).** Anything that puts scenery beside a player must read it | RAM: byte 0 at a kickoff; 1 on a drive where a runner stored at y +28 stood at y -28 of the scenery |
| 0x366b60, 0x366bb0 | Half the field's width and length | Code |
| 0x2187c0 | Posts a game event (style names, sounds) | *Guess* |
| 0x433be0, 0x433b60 | Random whole number, random 0 to 1 | Code |

## Known addresses, looked at again
All the routines in section 9 of layout.md do what it says. Four addresses are inside a bigger routine, so ask for either:

| In the notes | Routine starts at |
|---|---|
| 0x38d1d8 | 0x38d0c0: picks the loading screen and remembers the last one (0x551ad9) |
| 0x1f8bd4, 0x1f8de0 | 0x1f88c0: outfit setup |
| 0x3dc14c | 0x3dbe70: reads one controller |
| 0x3c77c4 | 0x3c7720: attaches a font |

## Frame loop, lamp glows and loading
- **Match loop** (*Live*): counter 0x555c98 goes up by one a loop, and each loop is one 60th of play, so a late loop is slow motion, not a skipped step. Picture counter 0x553958 (0x3f3078). Clock in 60ths: word at 0x553954, then +0x20.
- **Lamp glows** (*Code*, cost *Live*): 0x32ae88 draws them for each view. 0x3941e8 asks for the whole depth picture (640x224, 16 bit) to be copied from the graphics chip to memory every frame; interrupt 0x393e30 does it, buffer pointer at 0x551ba4. 0x392e18 reads one point of it for each lamp of type 1 and sets visible or not at +0x11; 0x3924d8 fades the glow. Byte 0x551b98 = 0 stops the copy. In PCSX2 the copy makes the main thread wait for the graphics chip: 156 of 290 samples at one line-up on a busy Mac. Live plays were not sampled.
- **Load log** (*Live*): the game can log each file opened, each piece read and named steps, with its own clock (0x3ed240; on/off bytes 0x553880 and 0x553881, buffer size 0x553868, write place 0x55386c, start 0x553870). `Q` = from the pack, `i` = player pieces (also when they come from the pack), `-` = from the archive.
- **Match load** (*Live*, one field, PCSX2): 8.7 s, half of it the players: about 120 separate reads from PLATEX, sorted by entry number (0x34c628). Asynchronous reads (0x3e7d80), such as the 12 from FIELDSFX, never use the pack (*Code*).
- **Finding a file by name** (*Code*): 0x3eb5b0(archive, name) hashes the name and compares it with the archive's whole list, one entry at a time, 17 instructions each. While players load it runs about 25 to 35 times a player, mostly over the 16,260 names of PLATEX (0x34eb30). All lists on the disc hold 4-byte hashes (files). In five loads there was always a gap of 30 ticks with no reading there (*Live*); that the search causes it is a ***guess***.
- **Waits for the screen** (*Code*): 0x3ca5f8 (next refresh, flag 0x5535dc), 0x3ca678 and 0x3ca780 (last picture shown, 0x5535ec back to -1), 0x3cc128 (drawing sent, 0x553634). Each is a loop with two exits and a countdown from 10 million. PCSX2's rule for skipping wait loops (iR5900.cpp) does not accept that form, so it runs them in full. A loop with one exit that reads the console's clock (`mfc0`) is accepted.
- **Loading screens** (*Code*, length *Live*): 0x38e0e8 loads the picture, then fades it in with 16 steps (step 0x38e6a0, limit 0x38e6d0) and one full draw, 2 ticks each, with nothing loading meanwhile.
- **Bare skin pictures** go by name `PLATEX_<part>_<build><skin>`, 9 parts, 3 builds, 12 tones, entries between 13521 and 13880. Nothing found uses their numbers directly (*Code*), so they may be renumbered if name, place and size move together (checked on files, not played).

## Match memory and pictures sent to the graphics chip
Addresses *Code*; sizes and counts *RAM*, from twelve saved moments, ten of them with 14 players.
- **Pools:** list at 0x553684, main one at 0x553688. A pool's record: number, +8 next, +0x14 start, +0x18 end, +0x48 bytes in use, **+0x60 the smallest its largest free piece has ever been**. Pool 1 is 0x672f80 to 0x1ecdff0 (match and menus), pool 2 is 0x1ed87f0 to 0x1fffff0. Ask: 0x3d1a30(pool, size, flags, 0), flag 2 takes from the low end. Give back: 0x3d1a50(address), which finds the pool by the address. **A request that can't be met returns 0**, nothing is called in the matches looked at, and most callers don't check.
- **Clothes pictures**, about 5 MB: one block at 0x579e98[0], 14 x 32 places, each place as big as player 0's first picture there (0x34e220). Record at 0x4eed70 + player x 0x300 + place x 24: +0 entry in PLATEX, +4 player, +8 place, +12 wanted, +16 colour set or -1. The 25 tints of a player are at 0x57a598 + player x 25. Teammates mostly hold the same bytes: 141 to 194 different pictures out of 448.
- **Regions of picture memory:** list at 0x5fa038, record +4 first and +6 last block (256 bytes each), +8 its copy in memory. Regions 6 (0x3540-0x3aa0) and 7 (0x3aa0-0x4000) hold the player being drawn, in turn. They lie over the end of region 1 (field) and over 3, 4 and 5, so the game keeps copies of those (region 2 is the copy of what region 1 has above 0x3540) and sends them back in every frame, 1.3 MB: 0x4083a0 takes the memory, 0x4084e8 reads it back from the chip, 0x3cc598 and 0x38e998 send it. It copies whole regions; the pictures in them need 0.15 to 0.38 MB.
- **A player's pictures:** 0x4306f8(list, region, player + 0x1124, detail, ...) sends about 60 pieces a player in every frame, 2.9 MB for 14 players, one after the other from the region's start. A quarter to a third of the pieces are already there from two players before.
- **Order of pictures and drawing:** two lists run side by side in a frame. The picture list is cut into packages, each closed by 0x408040 (an end mark of 2 quadwords). In the drawing list 0x3cc380 writes the gate: wait until sending is idle, open, 92 empty codes, shut. One gate per package, nothing checks which package gets through. SKY and FIELD also each start with an end mark. Shortest package of the original: 3,080 quadwords (*RAM*, ten matches). When a layer's copy is missing its gate stays, because 0x3cc620 looks at what the layer lists and not at whether there is a copy; its package is then only an end mark (*RAM*, two saved moments with 17 and 14 packages). An end mark passes at once, so the next package gets out through the same gate, and everything after it comes one package early: that player's pictures land on a player still being drawn (the order is *Code*; that this is what turned jerseys aqua or black in a test game is a ***guess*** until it is played with every copy present). Keep every package, and none shorter than the original's shortest.
- **Clothes change only in the menus:** 0x34e928 is reached while a match loads (0x1ec5c8) or from the preview's 0x34a038, which needs 0x550348; the loader that runs every frame (0x34ec58) needs 0x552f00. Both are set by the menu preview (0x14b298) only (*Code*; 0x550348 was 0 in ten matches, *RAM*). The one picture found drawn in play is place 31, name and number (0x3a0a08).
- **Drawing layers:** 0x553654 + number x 0x7c, name first (SKY 0, FIELD 1, BALL 10, PLAYERS 11, ...), +0x10 called when it starts, +0x18 the region to send back first. 0x3cbd20(layer) and 0x3cbd88(layer) give the place to write in its two command lists.
- **Replay:** 0x55635c, 298 moments of 2,472 bytes.

## What a frame costs, and how a picture reaches the screen
**How it was measured.** *Live*: a small meter inside a modded test copy, read from a private PCSX2; processor and drawing time are that emulator's. *Model*: calculated by running saved matches through a model of the main processor and its caches, without graphics chip, VU1, sound or disc. It assumes 40 ticks for a cache miss, so trust comparisons more than single numbers. After 140 frames, 13 of 14 players stood exactly where a later save had them. **Nothing here was measured on a console.** One frame may take 16.7 ms (294,912 ticks of the processor's clock are 1 ms).

- **Total:** *Live*, 3 minutes of a match with added figures: 7.5 ms of processor on average, 10.4 at the 99th percentile, drawing 1.5 ms, 60 pictures a second in live play. *Model*: 6.4 to 10 ms, 12.1 at most.
- **Sent to the graphics side each frame** (*Model*): 0.8 to 2.7 MB of drawing lists and 0.9 to 3.1 MB of pictures.
- **Loading** (*Live*, modded copy): start to menus 29.5 s, a match 4.2 to 7.0 s by field. Not compared with the untouched disc.
- **The game isn't short of processor time in play.** What a player can notice is the delay before drawing and single long frames, such as the play menu's (see below).

**Main parts of a frame** (*Code*; times *Model*)
| Address | What | ms |
|---|---|---|
| 0x1d6318 | One pass of the match loop: step, camera and effects, build, hand over | |
| 0x279360 | One simulation step (its order is under "One step of the match") | 2.3 to 3.7 |
| 0x1e8218 | Poses of the players | 0.5 to 0.7 |
| 0x2725c8 | A call made once a frame, a good place to hang something new on | |
| 0x406430 | Builds all drawing lists | 2.5 to 4.4 |
| 0x3d6ce8 | Players and objects, in there | 1.5 to 2.7 |
| 0x3a4068 | Drawing data per player, 14 calls (***guess*** from the count) | 0.5 to 1.0 |
| 0x42cd88 | Joints to matrices, with VU0 and the scratchpad. Already well written | 0.3 to 0.4 |
| 0x379090 | Scenery, about 115 pieces; 0x3f5c00 is one piece (***guess***) | 0.3 to 1.1 |
| 0x4306f8 | List that sends a player's pictures, mostly cache misses | 0.3 to 0.8 |

**From finished to drawn** (*Code*, seen in the model and *Live*)
- 0x3ca780 puts the finished picture in line, 0x3ca678 does so for menus. Word 0x5535ec holds the picture in line, -1 when it is taken. The screen interrupt 0x3c97a0 takes it every 60th, and 0x3cc058 starts the drawing. 0x3cc128 waits until drawing is done (0x553634). 0x3be450 switches between the two sets of list memory (index 0x556620).
- **The game waits for the next refresh before it puts the picture in line**, so a finished picture lies idle for a whole refresh. From the start of a step to its drawing took 30 ms (middle value, *Live*).
- Put it in line at once and wait afterwards, and that is 16.7 ms (*Live*, same match, two rounds each way). The processor time per frame also fell by 0.6 to 0.8 ms, because it no longer waits for the drawing. Hooks: the calls at 0x3cc010 and 0x3ca834. The lists exist twice, so nothing in use is overwritten.
- The old order hides one slow frame, the new one shows it. So go back to the old order when frames run long. A long pause after every lost picture is a trap: choosing a play always loses a few, and the new order was then on for a tenth of live play only (*Live*). Resting half a second outside live play fixed it.
- Phase of the play: *(*0x54f4a4), 2 line-up, 3 live, 4 just after, 5 play menu (*Live*).

**Tried, with little or no gain**
- Not sending a player's pictures that are already in picture memory: 5 to 11% less sent, processor 0.04 ms slower (*Model*, two moments). Not worth the risk to the gates.
- Haze and color over the picture: no cost that could be measured on three fields (*Live*, emulator).
- Rewriting the poses, the scenery or the data per player: a quarter to a third at best (***guess***), of parts that take under 1 ms.
- An emulator doesn't count cache misses, so a change that only saves those shows nothing there.

### When match memory runs out
- **Read the low point, not the free total.** +0x60 of the main pool's record is at 0x672FF0. In two saved matches it said 51,984 while 217,000 to 271,000 bytes were free. Read it at the end of every test match. (*RAM*)
- **What it looks like:** the match goes on until the play menu should open, and the menu never comes. That menu needs about 148 KB. 235 KB free played a whole match, 137 KB did not. (*Live*)
- **A big picture also breaks it.** Clothes pictures are copied into places made for the original size. A 128x128 hat (21,628 bytes) where every original is 64x64 (6,268) wrote over the pool and crashed at 0x3D02F0 while the match loaded. Most bytes per place: torso 83,068, face 42,108, forearm and thigh 21,628, bicep 11,388, elbow, knee, shin and hat 6,268, shoe 3,708. (*Live*, sizes from files)
- **Two savings that work** (*Live*): let teammates share equal clothes pictures (2 to 3.3 MB, nothing if every player looks different), and keep only the used part of each picture memory copy (0.9 to 1.1 MB, but never under 49,152 bytes, see the gates above). With both, the lowest point on eleven fields was between 2.5 and 4.5 MB, instead of 5 KB on the worst field before.
- **Safety net:** wrap 0x3D1710, and when pool 1 has no piece large enough, ask pool 2 (0x1ED8800), leaving 64 KB for its own users. Giving back needs no change, because the pool is found by the address. Pool 2 had at least 167,000 bytes free in every saved match. (Run on saved memory; on the disc in every later test match, but not known to have been needed there)

### Bad reads that do no harm in the emulator
Seen in PCSX2's log. Whether the original game does them too was not checked, except where noted.
- 0x3B9ED0 and 0x3B8E78, sound, now and then in a match.
- 0x390C88 draws an effect and takes its picture from +0x2AC without checking it. It is sometimes empty for a few frames.
- 0x29DEF0, through an empty pointer, once in many matches. Cause unknown.
- A burst from 0x39C330 and 0x39C4E0 is **not** harmless: an animation is read through a wrong pointer. See "Bank" in [animation.md](animation.md).

## Still open
- Leap phase 9.
- The rest is listed at the end of rules.md.

## The game's table engine and the play menu
Plays, teams and menus sit in tables that the game asks through its own small database language. *Code*, with timings from the model on saved matches.

| Address | What it does |
|---|---|
| 0x40F0F8 | Runs a request written as text; 0x40B2A0 runs one built in code |
| 0x41A678 | Carries it out: 0x419CD8 prepares the tables, 0x419678 finds the first matching row, 0x419A80 the next one. Each table further in calls 0x419678 again, so a join goes through every pair of rows |
| 0x416808 | Works out a condition for one row, about 110 ticks. Comparison routines are listed at 0x501458 (operator x 0x14 + type x 4) |
| 0x413E54 | Reads a number of any width from a row's bits |

- Condition, 0x24 bytes: two sides of 0x10 (kind: 1 text, 2 and 3 number, 4 fraction, 6 column, 10 to 12 another condition; for a column +8 which, +0xC of which table), operator at +0x20 (3 = equal, 9 = and).
- Table: rows +0x14, bytes a row +0x20, bit that marks a deleted row +0x24, rows +0x44, then from +0x4C 0x10 a column: kind, bit, -, bits.
- Search: number of tables +0, condition +4, tables +8, condition per table +0x30, index per table +0x58, row now +0xF8 (two bytes each).
- **Opening the play menu** (0x27f638) is one frame of 62 to 87 ms of work (*Model*, four saved moments; about 100 ms with its waits, *Live*). Half of it is a join of three tables, some 60,000 rows. Passing over rows that can't match before 0x416808 sees them (calls at 0x419958 and 0x419c40) takes 20 to 37 ms off, with all of memory the same afterwards (*Model*, not played).
- **What is left of the menu's own work**, about 29 ms (*Model*): queries 10, building the menu film 7 (with the walks through its parts), unpacking it 4 (0x49ef50), putting players in place 2.5.
- 0x3f5738 finds a part in a menu film by walking the whole tree of parts, 15,800 steps in that frame. Keeping two numbers a level instead of saving nine registers a call takes 1.6 ms off (*Model*).
- **Two waits come on top:** 0x3ca850, until all drawing is done, and 0x3eba98(0), called at 0x27f490 until the camera scene behind the menu is read from the disc (one of 11, picked at random). In four saves only the scene's own file was on its way there, and in three it was still in memory.
- **The wait for the scene looks unnecessary** (*Code* and *Model*, not played): the menu calls 0x263af0 every frame through 0x27f500, and that answers "not there yet" until the clip is loaded (state at +0x10 of the scene's record: 0 loading, 1 ready, 2 running, 3 over). Until then the play camera stays the active one.
- **Loops of six steps or fewer** can end too early on a real PS2 unless the step after the branch is empty. An emulator doesn't show it. (*Known fault of this processor; compilers work around it.*)
