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

## Routines (*Code*)
| Address | What |
|---|---|
| 0x260210, 0x25ee08, 0x261038 | Load the lists |
| 0x2888b0, 0x29eab8, 0x275ad0 | Start scenes before a match, after it, for a Gamebreaker |
| 0x261728, 0x261308, 0x25c440 | After a play: the situation, the chance, pick and start |
| 0x25f100 | A scene's steps, from loading to the end |
| 0x25d430 | Puts the players in place; state 0x32 is "in a scene" |
