# Animation: skeletons, moves, and adding new ones

Tools: `tools/anim.py` reads skeletons and banks, `tools/animw.py` adds moves to a bank, `tools/dances.py` is a worked example (new moves plus a button). How known: *RAM*, *Code*, *Live*, ***guess***, as in the other pages; *File* means a reader built from it gave sensible results on every bank tried.

## Where it is
`ANIMDATA.DAT`, 253 entries.

| Entry | What | How known |
|---|---|---|
| 58, 59, 60 | Skeletons (`1LKS`). 58 is the players' | File, RAM |
| 65-84 | Player move banks | RAM |

Banks loaded for a match are listed at 0x4d6220 in 12-byte rows (entry, flag, pointer; -1 ends): 82 65 73 74 79 80 81 66 67 68 69 70 71 75 83 76. *Code, RAM.* 0x25c028 loads them. 0x25bf78 sizes the memory from the files themselves (each + 0x200), so a bank may grow. *Code.*

Bank number by entry: 65→0, 66→1, 67→9, 68→2, 69→3, 70→10, 71→4, 72→5, 73→7, 74→6, 75→8, 76→11, 83 and 84→12. *File.*

## Skeleton
Joint count at +6 (u16), 16-byte records from +16: x, y, z from the parent (floats), parent (u8), 3 tags. The player has 29:

| Joints | What |
|---|---|
| 0 | Hips |
| 1-4, 5-8 | Right leg, left leg: hip, knee, ankle, toe |
| 9-11, 12, 13 | Spine, neck, head |
| 14-19, 20-25 | Right arm, left arm: collar, shoulder, elbow, forearm twist, wrist, palm |
| 26-28 | Extra points, no angles of their own |

Units are yards. Faces +z, left is +x. **With all angles at zero the arms point straight up and the toes point up.** Knees, elbows and toes turn only about x and forearm twist only about y (measured in the game's own moves). *File.*

Turn order: a joint is Rz·Ry·Rx, the hips are Ry(facing)·Rz·Rx, and child = parent · offset · turn. *File.*

## Bank
| At | What |
|---|---|
| +0 | u16 type (1 = player), number, frame count, flags |
| +8 | Groups |
| +0xc | Scripts: count, then a pointer each |
| +0x10 | Frames, when not split into sets |
| +0x14 | Packing table, when not split into sets |
| +0x18, +0x1c | Set count, and sets of 12 bytes: frame count, frame list, packing table |

Flags: 1 packed angles, 4 one frame set per group, 8 has the two set fields, 0x200 frames are cached, 0x1000 already relocated. Pointers count from the start of the file; 0x3b0eb0 fixes them after loading. *Code, File.*

**One pose list must not be named twice.** The loader (0x3b0eb0, 0x389540) adds the bank's address once for every frame set in the list. If several sets point to the same data, the address is added several times and every clip of those groups reads its poses from a wrong place. We made this mistake by copying a bank's only set 24 times. The bank still decoded correctly from the file, and the match ran without a crash: only PCSX2's log showed it, as a burst of bad reads from 0x39c330 and 0x39c4e0. Give each set its own data. To check a disc, load every bank the way the game does and test that all pointers stay inside it. No original bank has the fault. (*Live*: found with a trap in a running match; after the repair the addresses in memory were right)

**Group** = one kind of action, with several clips to pick from. Row of 16 bytes: u16 group, u16 flags, clip list, extra list, set row. A clip list is u16 count, u16 0, then per clip u16 clip number, u16 0, tag pointer. Tag bytes +4 to +7 are compared with player +0x42c to +0x42f. A match adds 100, 90, 80, 70, plus a random 0-10, and the best clip wins (0x26b208). *Code.*

**Script:** u8 ticks per frame times 16 (a tick is 1/60 s), u8 word count, u8 flags, u8 0, then words. Flags are copied to the track's +7 (0x3b0d50): bit 0 mirrored, bit 2 the clip's travel moves the player (0x3b36a0 skips a track without it, and he snaps back at the end). Body clips of the game hold 6, 7, 0x16, 0x17, 0x26 or 0x27, hands 0. *Seen in play.* Below 0x8000 is a frame number.

| Word | What |
|---|---|
| 0x8000, 0x8001 | End, loop |
| 0x8002, 0x8003 | Loop n times |
| 0x8004 | Change speed |
| 0xC0xx | Event for the player code (0x25b030). 0xC004 sets bit 4 at player +0xc: nearly finished |

**Frame:** u8 joints, u8 flags, facing, x, y, z (yards times 4096), then the angles. **Packing table:** count (78 = 26 joints of 3), five pointers: base, scale, mirrored base, mirrored scale, and 78 pairs of (matching angle on the other side, bits). Angle = base + stored value, widened to 16 bits, times scale / 32768; 65536 is a full turn. An angle with 0 bits stays at its base. The mirrored lists swap left and right and flip y and z. Every five widths in a row must add up to 57 bits or fewer. *Code, File.*

Clip numbers of 0x8000 and up are not in the bank. The high bits seem to name another bank (0xa00b played as clip 0x0b of bank id 2); the exact split is a ***guess***.

**A group's place in the group list is also its place in the frame-set list** (0x3b11b0 finds the place, 0x3b0628 stores it at track +0xa, 0x3b1358 looks up the set with it). *Code.* So a bank with fewer sets than groups, such as 75 and 76, needs its set list filled up before a new group goes on the end: `pad_sets()` in `style/tools/stylemoves.py`. *File:* after that the new frames read back within 0.6 degrees.

## Playing a move
| Address | What | How known |
|---|---|---|
| 0x3b4b00 | Start a group: speed, player +0x354, +0x358, +0x35c, group, player | Code |
| 0x3b43a0 | Lists the clips of a group and calls its chooser | Code |
| 0x56beb8 | Chooser per group, 0x10c of them, filled by 0x280c08. Usual one 0x26b1d0 | RAM |
| 0x3b07c0 | Play one clip | Code |
| 0x3b3a00 | Steps through a script | Code |
| 0x39c858 | Unpacks a frame | Code |
| 0x4da358 | Player states, 24 bytes each: enter, may be interrupted, every frame, controls, leave | Code |
| 0x2c2410 | Put a state on top: set, stack (player +0x34c), new entry, player | Live |
| 0x285150 | A pad's button values, 0xc4 bytes a pad; +0x20 and +0x24 are the left stick | Live |

State 9 only starts a clip: its every-frame routine says "finished" at once. A move that should last needs a state of its own. States 0x49-0x53 are empty; 0x50 is used by our dances.

**Free groups** (no clips, usual chooser) include 0x0-0x9, 0xb-0x15, 0x17, 0x1a, 0x1b, 0x1d, 0x40, 0x41, 0x57-0x5a, 0x65-0x69, 0x6c-0x73, 0x88-0x8e. *RAM.* Check that no code starts one before using it.

### The pose, frame by frame, and adding to it
Read in the program unless marked; yards, and 2^24 to a turn in the player record, 65536 to a turn in the pose.
- 0x1e8218 does every player: moves his tracks on, lists tracks with their shares (0x3b30e0, two entries per track: this stored pose and the next), mixes them (0x1f2180 -> 0x39dfe8), takes the clip's own travel (0x3b3440, 0x3b36a0) and writes the hips' angles (0x39e2d8). Head, eyes and hands come afterwards (0x26bc88), then the matrices (0x42d688).
- **The last call for each player, at 0x1e8434, goes to 0x1e7788, which is empty.** a0 = player, a1 = figure, fp = player number + 1. The pose is complete there and is written anew every frame, so a layer of your own goes in here and never piles up.
- Figure (record +4): +0x38 hips x, y (up), z; +0x50 the hips' own turn on top of the player's facing; +0x60 pointer to 3 x s16 per joint; +0x64 matrices; +0x68 skeleton. The hips' place is not turned by +0x50. *RAM for the angle order and place, Code for the turn.*
- Axes of a figure: z ahead, x to his left, y up. Joint turn = Rz * Ry * Rx (*RAM*). Hips: x plus leans ahead, z minus leans left. Joints 0 hips, 1-4 right leg, 5-8 left leg, 9-11 spine, 12 neck, 13 head.
- Moving the hips by lean x their height keeps the feet in place. Bending both legs: the knee takes twice what the hip and the ankle give.
- Running is group 0x4a (0x2a9dd8), sideways and backward 0xa0 (0x2ad258): two clips of neighbouring speeds, mixed by speed, with cycle length from the same table (0x2aad00; rows of 12 bytes: cycle length at +0x18, speed at +0x1c). **A new running clip needs the stride of its row, or the feet slide.**
- `fluid/round3.py` in the game folder uses all this: lean, hips toward the run, follow-through, soft landings, reaction to hits. *Checked by calculation, not Live.*

### Between the poses, and running speed
- Most moves are stored at 15 poses a second and mixed in straight lines, so hands and feet are typically 4-8 cm off a smooth path. *File.*
- 0x3b30e0 lists what to mix at 0x5ee000: up to 24 entries of 44 bytes from +4, two for each track (this pose and the next). 0x39dfe8 mixes them; the call for each player is at 0x1e83ac. *Code.*
- Script reader, at track +0x4c: +0 script, +4 ticks, +0xc ticks left, +0x10 earlier pose, +0x12 later pose, +0x14 share, +0x18 next word, +0x1f loop depth, +0x20 loop places. The second loop place (+0x28 to +0x2f) is never used by the disc's scripts. gp is 0x555bf0. *Code, File.*
- A smooth curve through four poses needs only the pose before and the pose after, kept in that spare place. With half the poses of 152 real 30-a-second moves left out, the worst hand or foot error fell from 7.3 to 4.9 cm. *Model.*
- **Speed tables are inside bank 73,** in the group's "extra" list: u16 2, i32 number of rows at +4, least and greatest speed at +0xc, then 12-byte rows from +0x18: cycle in seconds, speed in yards per 1/60 second (negative = backward), clip. *File.*
- In the original many rows do not fit their clip: a planted foot slides about 1 yard a second on average at the row's speed. New cycle lengths and small leg corrections bring that to about 0.2. *File, not Live.*

### Changing or adding clips in a bank with one shared frame set (flags 0x9: 65-70, 73, 84)
- Poses can be rewritten in place with the bank's own packing table, at no cost in memory. The finest step is about 0.05 degrees; very few angles fall outside the range.
- To add clips: the script table stands right behind the frame table. Put the script table at the end of the file and let the frame table grow into its old place. New clip lists go at the end; new clips may use an old clip's tag pointer, and equal tags let the game's own random 0-10 choose. All old clips read back the same. *File; the new clips also played in a simulation of the game's code, not Live.*
- Copy a script's command words as they are; only the pose numbers change.

### How a version is picked, by group
- Each group number has its own picker (table of callbacks, through 0x3b43a0). Not all of them roll dice, so a new clip with an old clip's tags may never be seen. *Code.*
- **Line stances** (0x55, and 0x56 for linemen close to the line): 0x2ad9d0, score from 0x2ad498. Tag byte 7 is a chance: 1 = 100%, 2 = 70, 3 = 50, 4 = 25, 5 = 5. A coin is flipped at every stance that passes with the best score so far, so later ones in the list win more often. If none fits, the first in the list is used. A waiting player rolls again each time the stance ends. *Code; seen in a simulation of the game's code, not Live.*
- **Cuts and first steps** (0x99, 0x2f: 0x2aea60; 0x9a: 0x2e7a30; 0x9b: 0x273248): angle limits in the tags, then the same coin. *Code.*
- **Throws** (0x45, 0xb2: 0x2d7b30, picked by 0x2d6338): best fit, the first of equals, no dice. *Code.*
- The table of loaded banks is at u32(0x5565e0), 32 bytes each: +0xc the bank, +0x12 1 when in use; their number is at 0x5565c8. *RAM.*

### Script commands in throws
- 0xc003 sets flag 0x1000 at player +0xc; the throwing state (0xf, 0x2d6da0) then lets go of the ball through 0x2d8fa0 and 0x2d7e78. 0xc018 sets flag 0x2000, the end of aiming. 0xc004 stands near the end of most moves. The commands are read at 0x25b030. *Code; 89 simulated throws.*
- Poses after the release can change without moving the ball: place and speed were the same bit for bit in those throws. *Model.*

### Poses, tracks and the order of a step: details that cost time
*Model* below means the game's own program run on saved matches in a processor model, not watched on a screen.
- **A pose in memory is 29 joints x 6 bytes = 174 bytes,** though banks store 26: the game clears the last three itself. Leave room for all 29. Poses lie at multiples of 16, **figures only at multiples of 8.** `lq` and `sq` round an address down without a word, so copying a figure 16 bytes at a time damages it. *RAM, Sim.*
- **Tracks** are at u32(player +0x35c), ten of 0x7c bytes. +1 is 2 while playing, +2 clip, +4 bank, +6 bank slot, +7 flags, +8 group, +0xa frame set, +0xc facing, +0x2c speed of the clip, +0x30 weight, +0x4c the script reader. *Code, Model.*
- **The mixing list at 0x5ee000 is read again later in the step.** If you add entries for a mix of your own, put the list back as it was. *Code.*
- **Order for each player in 0x1e8218:** mix (call at 0x1e83ac), hips' lean (call at 0x1e8428, to 0x1f21a0 in the original), the empty call at 0x1e8434. Then 0x26bc88 adds look, lean and hands to the pose itself, and the bones are built (0x1e8020, called at 0x279004). Players are placed for drawing in 0x1e8480 (called at 0x279104; for each player the call at 0x1e84b4), and 0x31a130 (called at 0x27910c) comes after. A pose copied right after mixing therefore lacks what is added later: ours was 18-45 cm off in some joints until that difference was carried along. *Code, Model.*
- **Contact, tackles and the held ball use the bones, not separate shapes.** Any change to a pose before the bones are built changes play. In 48 simulated plays a smooth curve alone left 6 the same, blending by quaternions alone 13; one player moved by 1 cm left 17. The way out is to let the game play with its own pose and swap the smooth one in only between the calls at 0x279104 and 0x27910c: then all 48 were the same to the last digit. A held ball has to be placed again for the picture (0x31d2a8). *Model.*
- **A change of move** plays old and new side by side for about 10 frames and averages each angle on its own. When a move ends and nothing follows, the game stops mixing that player and his last pose stays. *Code, Model.*
- **The match rolls dice in the picker,** often once per clip in the list. A longer list shifts every later roll, so a match with added clips can't be compared step by step with the original once a group with dice comes up. *Code, Model.*
- **All forward runs share one rhythm** (434 clips): right toe ahead = A cos(way + 84 degrees), right toe higher = B cos(way + 197 degrees), with `way` going round once per cycle. Two legs of any pose give the place in the stride where a run should begin. *File.*
- **Script head:** byte 1 counts the words without the values that follow a command (0xA000 + value). Commands 0xc010 and 0xc011 stand in throws with two to three such values; what they do is not worked out. *File.*
- **The wrist keeps one turn (y) in bank 65,** x and z have 0 bits, and the elbow's y and z have a tiny range. To hold a hand on the ground, solve shoulder, elbow and wrist together. *File.*
- The original line stances move only 1-5 cm. *File.* In simulated line-ups, players up to two apart stood in the same one 9-22% of the time. *Model.*
- **Catches** have versions enough: 145 in group 0x43, 98 in 0xe3. The ball jumps 18 cm (median) off its path into the hand when caught; the nearer hand was 20 cm away (160 simulated catches). In a kickoff the ball is handed over at the body instead (0x31cf28). *File, Model.*
- Bank 65 has frames for about 121 bytes each. 0x3b0eb0(bank) fixes a bank once and sets flag 0x1000. A loaded bank can be swapped in a model by fixing a new one and writing its address at +0xc of its row in the table of banks. *Model.*

### What was tried for smoother moves
The parts belong to the private mod project. They ran in the finished game for more than 100 plays without a crash (*Live*), but **how much better it looks was measured only in simulation.**

| Tried | Result |
|---|---|
| Smooth curve through four poses | Works, but alone it changes play: keep the game's own pose for play, as above |
| Changes of move by quaternions: new move at once, the difference dies away | Worst jump of a joint 13 -> 9 cm a frame squared (median) |
| Planted toe held to its spot, hip and knee follow | Low toes that stand still in runs: 6% -> 80% |
| Run begins on the foot the player is on | Changes play a little: 99.5% of the changes of state are still there |
| New versions of stances, cuts and throw endings | 318 KB of match memory. Keep every pose up to two past command 0xc003 and the throw is the same |

**Dead ends**
- Clips added to the throws' list with the same tags are never picked. It takes a small patch at 0x2d7bfc.
- New stances with the original's tag row took over: the last in the list wins half the time. Give them a lower chance in tag byte 7, and put rare ones first.
- Repeating a stance's words to make it twice as long put its commands in the wrong places. Stretch it: more poses between the first and last command.
- Small changes to a stance (3-5 cm) can't be seen from the play camera. Hands have to travel half a yard.
- Hands reaching for the ball in a catch: little to gain, see the 18 cm above. Not built.
- Shoulders again: of 241 new versions, 36 had an upper arm twisted up to 61 degrees past the game's own poses, though the hands were right. Make the check part of the generator, and let it weaken the move.
- A processor model that leaves out the vector unit lets players pass through each other, so tests there show no effect on play. Add the contact test first (0x249908). The match clock (0x437028) stands still there too, and no pass can be caught.

## Skin
A DMF model (`dmf.py`) has 75 named bones. Its palette is a list of u32: weight (u16, 0x1000 = all), other bone, bone. So each point follows two neighbouring bones, in steps of 0.05 to 0.1. *File.* *Live:* seen up close with arms overhead, deep knee bends and high knees, both the original bodies and our detailed ones bend cleanly at elbows, shoulders and knees, so the weights need no repair. The exception is an upper arm twisted far past what the game's moves do (see "Making a new move"). The routine that mixes the matrices is not worked out.

- **Where the points are:** in the frame of the second bone, 32,768 units to a yard. The bone in the low byte is the second one and has the weight; the next byte is the first one. *File:* with this reading all four original bodies meet their heads with no gap at the collar.
- **Palette slot 0 is not in the list:** it is the high byte of the packet's count word. `dmf.py` leaves it out, so put it in front before looking bones up. *File.*
- **Reference pose:** the table of 75 x 3 s16 angles at header +0x50, used with the bone offsets of ANIMDATA entry 58. *File.*

## Head shapes
*Code and file; not yet tried in a running game.*
- The create-a-player head is `PLAMODEL` 11 (near) and 12 (far). Group 0 is the base, 754 triangles and 710 points. Groups 1-52 are shapes (row flag 0x100): a short list of (dx, dy, dz, point number) and the same for normals. Tools that count points must skip them.
- The game adds value x weight for each shape, by point number (0x42c9f8, loop 0x42cb00). The weights are a float table, slot n at 4n, filled by 0x1f5c70 from nine picks. Pick 2 is the head shape, pick 8 the build.
- Which shapes a menu choice uses: table 0x4ca0b0, 0x48 bytes a row. 1-6 are expressions, 7-12 and 19 head shapes, 40-43 the neck for each build. 4, 6 and 40 are empty. **13 and 14 are used by no choice**, so they are free for a new face.
- Bodies in `PLAMODEL`, near then far: 1-2 heavy, 3-4 muscular, 5-6 thin, 7-8 athletic. 0x34b9a0(kind, body, distance) picks the model.
- **Drawing space per player** (*Code*): 0x3a4068 gives each player a near (0) or far (1) place, kept at draw record +0xc (`*(player+0x430)`). A place holds 175 matrices near and 115 far (0x551dc0), and 1293 or 734 drawing units (0x551db8). When near places run out the player gets a far one. Near bodies have 150-156 bone mixes, far ones 102-111. So a near body in a far place writes past its space. That is the likely reason a disc that did so went black at the first play with "Unknown VifCmd" (the crash is *Live*, the reason *Code*). All eight bodies are always loaded: about 520 KB near, 393 KB far.
- **Reshape a body without a new model** (*Code*, run outside the game, not played): 0x42cd88(frame, skin object, model, pose) writes one matrix per bone mix, 0x30 bytes: three rows, then the shift. The count is at model +0x20, the place at skin object +8 + 4 x frame. The player's body is done at 0x3a2438 or 0x3a241c, both ending at 0x3a2440, with the player in s1, the frame at 16(sp), the skin object at player +0x1160 and the model at player +0x444. Put a change A in front of a matrix M: rows = A x M, shift = a x M + shift. One best-fit A per bone mix came within 0.1-0.2 inch on average of a freely reshaped body. Wait for the scratchpad transfer first (0x1000d000, bit 0x100).
- **Write to an empty address in the original** (*Code*, repeated by running the routine outside the game): 0x34cb30 clears two slots in the list of named heads after each player's head is built (called at 0x3a2ca0, 0x3a4fec and 0x255f58). The list's address, 0x579800, stays empty until the first player with a `PLAFACE` head has loaded, so created players coming first make it write to 0x10 and 0x28. The address is only ever set to the word at 0x550368. Reading that word instead (0x34cb60 = 0x8f82a778) stops it.
- **Own data inside a model** (*Code*): 0x34a6f0 reserves exactly the unpacked length of each body and the drawing code gets that same address, so a table added at the end of the entry is in memory during a match, at a known offset.

## Hands
- Each hand has 17 joints of its own: wrist, little finger 4, ring 3, middle 3, index 3, thumb 3. Skeletons are entries 59 (right) and 60 (left). *File.*
- Hand banks: 79 (right, group 2) and 80 (left, group 3), 393 frames and 12 clips each. Loaded in a match. A frame is 2 bytes, then 17 x 3 plain s16 angles (104 bytes): no position or turn, unlike body frames. *File.*
- The third angle curls a finger: more is tighter on the right hand, less on the left. *File, drawn as a stick figure.*
- A player has two finger tracks a hand: controls at +0xff0 (12 bytes a hand), tracks at +0x1008 (0xf8 a hand), +0x11f8 (0x194 a hand); the hand clip and variant are bytes +0x42c, +0x42d. *Code.*
- Script command **0xc013** takes two values, the hand and the clip, and starts that hand's group (0x26a778, then 0x26a6c8). First value 1 = right, 0 = left (a byte table at 0x54f3b8 holds 0, 1, so it stays as it is). Write each as 0xA000 + value. *Live:* fists, open hands and pointing fingers show in dances, on gloved and bare hands.
- **End a hand clip with 0x8000, as the 12 originals do.** The hand then goes back to normal by itself within about a second, also when the dance is cut short. With 0x8001 (loop) the hand stayed clenched into the next plays. *Live.*
- With no finger track the hand is loose and open. *Live.*
- No readable script in banks 65-76, 83 and 84 uses it. *File.* In one match, looked at between plays, all 14 players had empty finger tracks, so the fingers kept one shape. *RAM.* Other code that starts group 2 (0x269990, 0x269cb0) may still move them at other times.

## Making a new move
1. Get motion from anywhere with a skeleton. NVIDIA's Kimodo writes one from a sentence; its bodies face the same way as the game's.
2. Fit it to joints 0-25, keeping knees and elbows to one axis, and solve the legs so the feet stay where they were.
   Without any motion file: write key poses as hand positions, body lean and foot positions, and solve arms and legs from those. Smooth the direction each elbow points over time. Taken frame by frame it flips when the hand passes close to the shoulder: the worst in-between error of one move fell from 18 cm to 6 cm. *Live:* seven dances were made this way.
   **Check the shoulders.** An arm can reach the right place with its upper arm twisted about its own length, and then the sleeve tears at the shoulder. `twist.py` compares twist and direction with about 2,700 of the game's own poses. One dance was up to 113 degrees past them and tore; after solving its elbows again it no longer tore in the close-ups taken. A raised hand can keep its place while the elbow moves round. *Live.*
   Start from level collar bones (about 95 degrees right, -95 left, the usual angle in entry 73): a standing pose taken from a motion file had one shoulder hunched, and every move built on it was lopsided. *File.*
3. `animw.add_groups()` puts it in entry 74, the smallest bank. All 347 old frames read back the same. *File.*
4. The game blends each angle on its own between frames. The same pose can be written two ways (x+180, 180-y, z+180), so keep each frame in the way nearest the one before, or an arm swings round between frames. Store moves with quick wrists at 30 frames a second, not 15: the worst in-between error of one dance was 25 cm at 15.
5. Give it a state and something that starts it.

*Live:* 17 dances were added this way as groups 0x0b-0x0e in entry 74, with player state 0x50. After a play the D-pad starts them for every player of that team, they blend in and out, and the next play runs as usual.

**What the test showed** (*Live*):
- With two to five clips in a group and tag bytes 0xff on all, each player gets a random one.
- To look at players up close, write x and y (floats) at player +0x1a8, +0x1b4 and +0x2b0. All three are needed. Between plays the players stay where they are put, so they can be lined up in front of the camera.
- Pad values 0-3 at 0x285150 are the D-pad: up, down, left, right.
- A state that may not be interrupted (0x10, being tackled; 0x0b, on the ground, about 6 s) keeps the new one waiting under it. When the tackle ends the game puts 0x3e ("wait around") there instead, so a waiting state is lost.
- The game sends 0x3e to the ball carrier again and again until he takes it, then he tosses the ball. A state of your own must refuse to be interrupted (row word 1 returns 0) while 0x3e is under it, or it lasts one frame. The break waits for him.
- To cut 0x0b short, write the new entry over it and call 0x2c1dd8 (enter).
- The phase of play goes 4 (over), 5 (between plays), 2 (at the line), 3 (live). Phase 4 lasts about 5 to 8 seconds.
- Bank 74 grew from 29,892 to 139,544 bytes and still loaded and played, on the newest build with every other change.
- Track bytes: +0x5c and +0x5e are the frame now and the next one, +0x60 how far between them.
- Don't write program code into a running PCSX2 through PINE: it closed the emulator. Build it into the disc.

**Moves that keep running** (*Code* and *File*, `style/tools/clips.py`, not played yet): feet that swing on a cycle, with the standing foot sliding back at the speed of the clip, look like running in pictures. Solve the knees so they always bend the way he faces. With the usual solver a heel kicked up behind turned the knee over and gave in-between errors of 80 cm; it fell to 1 to 5 cm.
