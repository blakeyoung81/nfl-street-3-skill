# Scenes with the players: before a match, after plays, Gamebreakers, the end

Short scenes the game plays with its own characters. *File* = read from the files and written back byte for byte; *Code* = read only. *Live* = changed in a running game: new movement, camera and speech in scenes before a match and after plays.

## Where they are
Table in the program at 0x4d6980, 0x20 bytes per type: +0xc list entry, +0x10 names entry, +0x14 first scene file, all in ANIMDATA.DAT. *Code, File.*

| Type | Scenes | List / names | Files |
|---|---|---|---|
| 0 | Gamebreaker set-up | 8 / 9 | 135-136 |
| 1 | Gamebreakers | 10 / 11 | 137-164 |
| 2 | End of a match, part 1 | 12 / 13 | 165 |
| 3 | After plays, 70 | 14 / 15 | 166-235 |
| 4 | Before a match, 14 | 16 / 17 | 236-249 |
| 5 | End of a match, part 2 | 18 / 19 | 250-252 |

Entry 2 gives each after-play scene a situation. Going by the scene names: 1 good play, 2 trash talk, 3 turnover, 4 lost yards, 5 sack (***guess***).

**List entry:** count at +4, then offsets, counted from +8. Scene: u16 id, u16 file number, u16 extra cast, u16 objects, flags; +0x18 lead player, +0x1c the others. Cast member, 0x30 bytes: who (four letters, reversed: BALC ball carrier, SACK, TNOR turnover, TMK1 teammate, PP01-PP14), length in 1/30 s at +8, u16 at +0xc which bank of the scene file this player uses (not always in order: in files 172, 183 and 236 it is swapped), u16 at +0xe the move group in the scene file, prop at +0x14 (NONE, BALL), four floats for the starting place at +0x18: heading in radians, x, height, z, seen from the lead (whose own are zero). The count at +4 of a scene in the file is one less than its players. *File.*

**The lead's second four floats, at +0x30,** say where the camera path has the lead: heading, x, height, z. The game takes them off the path and adds the lead's real place (0x25da40, 0x25e6d8; *Code*). A new camera path must fit them, or set them to zero and write the path as seen from the lead: with a new path and the old numbers the camera missed the players (*Live*).

## Scene file
| At | What |
|---|---|
| +0 | Offset of the last word before the `BFME` part |
| +0x10 | 15 camera tracks of 16 bytes: u16 0, u16 keys, u32 0, float seconds, u32 offset. Nine are used |
| `BFME` | u32 8, u32 2, u32 cast; then for each cast member two rows: kind, tag, size, offset in the file |

- **Camera tracks:** 0-2 the camera's x, height, z; 3-5 the point it looks at; 6-8 a point 4 above the camera, which gives the tilt. No zoom track was found. For a clean cut, leave out a key at the start of the new shot and let its first cubic start (d) at the new place; two keys 1/60 s apart showed one picture from in between (*Live*).
- **Key, 28 bytes:** 0, value, time, then a, b, c, d of the cubic that leads up to it, with time counted from the key before (d is the value before). Most files have a key every 1/30 s; 135 and 136 have them 0.4 to 0.9 s apart.
- **`MCFB`** (kind 1) is an ordinary animation bank as in [animation.md](animation.md): flags 9, one group, one script, **30** joints. Joints 0-25 are the player's. 26-29 barely move and are not worked out. A move made for a normal bank can go in as it is.
- **`MFFB`** (kind 3) is a second bank, type 8 or 9, probably the face. Kind 0 is an empty place (Gamebreakers).
- 135 and 136 have a second camera path after the first; not worked out.

## Script words in scenes
| Word | What |
|---|---|
| 0xA000 + n | Skipped by the stepper unless the event before it reads it: the way to give an event a number |
| 0xC010 a b c | The usual footstep-like event, in every scene |
| 0xC020 | Starts the scene's speech: 0x25b8a0 calls 0x261230, which posts event 0x85 after plays, or calls 0x218718 before and after a match |
| 0xC01F n | Posts event 0x30 (n = 1) or 0x28 |
| 0xC026 a b | Calls 0x1d6c20 with a/1000 and b/10; probably slow motion (***guess***) |
| 0xC004 | Nearly finished |

0x3b3998 reads the next number; the script being played is at 0x5565e4 (+0 script, +0x18 u16 next word). *Code.*

## Watching scenes in a running game
The word at 0x55603c points to a record with four places for running scenes, at +0x80 + 0x390 x place: +0 scene number, +4 type (as in the table at the top), +0x38c step, where 5 is playing. A scene's file is the type's first file plus its number. Read this every half second and you have a list of all scenes that ran. (*Live*: in 31 plays, 1 scene before the match and 10 after plays)

Checking speech: film the match with its sound and look for each line in the **whole** recording. The film's clock drifted up to 25 seconds from the wall clock, so a search only around the noted time missed lines that were there. (*Live*)

## Routines (*Code*)
| Address | What |
|---|---|
| 0x260210, 0x25ee08, 0x261038 | Load the lists |
| 0x2888b0, 0x29eab8, 0x275ad0 | Start scenes before a match, after it, for a Gamebreaker |
| 0x261728, 0x261308, 0x25c440 | After a play: the situation, the chance, pick and start |
| 0x25f100 | A scene's steps, from loading to the end |
| 0x25d430 | Puts the players in place; state 0x32 is "in a scene" |

## Making a scene your own
- **Keep each file's length.** The list has the length too, so a new scene of the same length needs no other change. All 88 match scenes were rewritten this way; 16 were seen (*Live*).
- **Players per scene are fixed by the list.** Before a match: 2 to 4 (PP01-PP07 your team, PP08 up the opponents). After plays: mostly one, two in 25 of the 70. At the end: 6 to 8. The game picks who they are, and after a play it can be an opponent (*Live*).
- **Size:** the largest original files, unpacked, are 81,706 bytes before a match, 88,368 after plays, 97,516 at the end, 103,294 for Gamebreakers. New ones were kept below those; whether larger ones work was not tried.
- **Enough detail:** a body frame every 4 ticks (60 ticks a second), every 8 for people at the back, and a camera key every 0.1 s look smooth and come to about half the size (*Live*).
- **Body positions** in the bank are counted from that player's starting place and turned with its heading. Heading 0 looks towards +z, sideways is x: heading h looks along (sin h, cos h) (*Live*).
- **Standing room:** a camera 4.3 from the middle at height 1.45 shows two people 1.5 apart from head to foot; 2.6 away shows one from the knees up. Before a match a box covers the lower third, so aim lower to lift people up in the picture. Other players walk through the shot after a play, and a wide shot sometimes has one in front (*Live*).
- **Faces** (`MFFB`) were left as they were. Mouths do not follow a new line.
- **`0xC004`** was put about 12 ticks before the last frame.
- The scene lists and files have copies in the preload packs: rebuild those (layout.md).

## A new speech line in a scene
Replace the call at 0x25b8a0 (to 0x261230) with your own routine. If the script word after 0xC020 is 0xA000 + n, play line n; otherwise jump to 0x261230, and the scene does what it always did. *Live*, before a match, after plays and at the end.

What the routine does:
1. Switches on the third speech channel, once, in the program: the word at 0x222f70 becomes `li a0,1` (0x24040001).
2. Sets the level: 0x22f688(3) gives the speech option, 0 to 10; that x 10 goes to 0x21e670(6, level), then 0x21e7b0(6, 0).
3. 0x3f0390(stream, 0x7f), with the stream from the word at 0x560688. Without this the line came out at about an eighth of its level in the file; with it, at a third to a half (*Live*, measured in recordings).
4. 0x3efe40(stream, pointer to {word at 0x560984, 158}, 0, offset of the clip in CHATDATA entry 158). Do nothing when 0x560688 or 0x560984 is 0.

What each of these calls does inside was read from the code only. The clip format and free places are in rules.md, under Sound.

**Not tried:** what happens when the game's own chatter wants that channel during a scene.

## Dead ends and traps
- Aiming a new camera path from the lead's first four floats (+0x18, always zero) works in the many scenes where +0x30 is near zero and misses the players in the others. Test a scene with a large +0x30, such as 183 or 240.
- Banks are not always in the order of the cast (+0xc). With two swapped, both people face the wrong way, which looks like a camera fault.
- Reading entry 2 four bytes too early gives situations that look reasonable. Its 20-byte records start at **0x14**: u16 scene, situation at +8.
- The first four floats are heading, x, height, z, not x, y, z, heading.
- To see the end of a match soon, write 1 to the winning score (0x5619c0): the first score ends it (*Live*).
- To find a line in a recording, compare it in quarters. Recording and clip drift apart a little, so a whole 4-second line matched at 0.25 while its quarters matched at 0.8 to 0.9.
- Two bad reads (0x3B9ED0, 0x3B8E78, address 1) turn up now and then. They also came on discs without new scenes; no harm seen.
