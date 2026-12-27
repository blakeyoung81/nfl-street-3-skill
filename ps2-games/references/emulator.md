# Running, testing and patching in PCSX2 and ARMSX2

## Contents
Where things live · Settings · HD textures · Patches · Private test copy · Driving the game · Movies · Tests · Mistakes to avoid · Checking an art pack

Worked out with PCSX2 2.8 on a Mac, mostly on NFL Street 3. The app folders and the Rosetta notes are for the Mac; the rest should hold elsewhere.

## Where things live
Data folder on a Mac: `~/Library/Application Support/PCSX2` (ARMSX2: `.../ARMSX2`, whose main settings file is also called `inis/PCSX2.ini`). On other systems the emulator's settings show it.

| Folder | Holds |
|---|---|
| `gamesettings/SERIAL_CHECKSUM.ini` | Per-game settings and which patches are on |
| `patches/SERIAL_CHECKSUM.pnach` | Memory patches |
| `textures/SERIAL/replacements` | HD art. By serial only, so every version of a disc shares it |
| `textures/SERIAL/dumps` | Textures saved from the running game |
| `memcards/Mcd001.ps2` | Memory card 1 |
| `sstates/` | Save states (`.p2s` is a zip; it contains `Screenshot.png` and memory) |

The checksum is the XOR of the program file's 32-bit words. Changing the program on the disc changes it, and then settings and patches silently stop applying. Fix: change one unused word so the XOR comes out the same (`ps2.py info` prints it). That is better than copying settings to a new name.

On an Apple silicon Mac PCSX2 runs through Rosetta; ARMSX2 is a native build. Each has its own memory card, settings and patches. A link can make them share one textures folder.

## Settings
- **PCSX2 rewrites the per-game file when it quits** and drops lines it did not load. Edit it only while the emulator is closed.
- Every patch section needs its own `Enable = Section name` line under `[Patches]`.
- HD art needs `LoadTextureReplacements = true` under `[EmuCore/GS]`.
- For sharpness and speed, a good start is 5x upscale, 16x anisotropic, FXAA, light sharpening.
- Measure speed from the game's own frame counter in memory, twice, with nothing else running. A one-off number under load is worthless.

## HD textures
Name: `<texture hash>-<palette hash>[-r<W>x<H>]-<bits>.png`. Same name in `replacements`, any larger size.

- **Alpha 128 is solid,** not 255. Keep holes where the original had them (loading bars show through).
- The list is read when the emulator starts. Restart after adding files.
- Get names by dumping (`DumpReplaceableTextures = true`), then match pictures by content.
- **Or compute names from the disc,** which covers screens nobody has visited. `scripts/texname.py` does it:
  - Hash is XXH3-64. Power-of-two textures are hashed in the console's memory block order, 256 bytes a block.
  - Partial ones (the `-r640x448` screens) are hashed as plain rows.
  - The palette hash is taken after swapping entries 8-15 and 16-23 in each 32.
  - 4-bit pictures use their own block order (`T4`), and their 16-colour palette is hashed unswapped, over 64 bytes. XXH3 takes a different path for inputs of 240 bytes or less, so the short `xxh3.c` is wrong there; `_x64` in `texname.py` is right for exactly 64. Checked: 58 four-bit and 17 eight-bit names equal real dumps. Pictures under 32 wide or 16 high are not confirmed.
  - Check against dumped names before trusting it. Constants typed from memory were wrong; they were read from the emulator binary.
- **One picture, many names:** a font sheet had leftover video memory below its letters, so its name changed constantly. Replacements can't win that. Either collect each name it gets, or write the new pixels into the game's own copy in memory with a patch.
- 640x448 screens are stretched to 16:9 in widescreen. Design at 2560x1440, squeeze to 2560x1792.
- Image models: ask for what you want, never "no logos". Naming the unwanted thing brought it in. Say "American gridiron" or you get soccer. Look at every picture.

## Patches (`.pnach`)
```
[Widescreen 16:9]
gsaspectratio=16:9
description=Plain words for the user.
patch=1,EE,00123456,word,03e00008
```
- **Look for the game's own widescreen first.** Games that read the console's TV setting often have a real 16:9 mode: make that function return 1 (`jr ra; li v0,1`). It corrects cameras and menus, which stretching does not.
- A long patch can carry code and data in unused low memory, with one hooked call jumping to it. Check that the memory stays empty in menus, loading and matches.
- Data on the heap moves. Follow the game's pointer every time, check it, then write. Fixed addresses failed as soon as the location changed.
- Keep one table of who uses which addresses, and let the build fail on a clash.

## Private test copy
`scripts/test_emulator.sh NAME FOLDER PORT` clones the app, renames it, signs it again with the original's permissions, and gives it its own home folder, muted, with its control socket on.

- The control socket takes one client at a time. Don't connect a second script while a long run is going.
- Give every menu press at least 0.6 s. When the Mac is busy, presses get dropped and the match starts in the wrong place, so take a picture of the settings page before starting.
- Rename the app **and** its program file. Two sessions killed each other's emulators because both were called PCSX2.
- Launch: `HOME=folder/home CFFIXED_USER_HOME=folder/home APP/Contents/MacOS/NAME -batch -fastboot -- GAME.iso`
- Edit its settings only while it is stopped.
- Use a copy of the memory card. Blind button presses formatted one.
- `vuThread = false` if loading save states freezes it. `NominalScalar = 3` runs menus at 3x; go back to 1 for physics.

## Driving the game
- **PINE** is the emulator's control socket: `$TMPDIR/pcsx2.sock` for slot 28011, `pcsx2.sock.PORT` for others. `scripts/pine.py` reads and writes memory, waits for text to appear in memory, and takes pictures through a save state.
- **One client only.** A second connection waits its turn. If it asks something and gives up before its turn comes, PCSX2 2.8.2 on a Mac closes without a message: macOS refuses the no-SIGPIPE option on a socket whose other end is gone, so the late answer kills the program. (Read in its source, `PINE.cpp`; the same steps with plain sockets died the same way. Not yet repeated on the emulator itself.)
  - So: one lock per socket, no time limit on the first question, and don't kill a script that is still waiting for its first answer. After one answer, hanging up is safe. `scripts/pine.py` does the first two.
- PINE can't press buttons. The dependable way is a test-only hook on the disc: a call the game makes every frame reads a "mailbox" word in low memory and merges it into the pad state (for NFL Street 3: [layout.md](../../nfl-street-3/references/layout.md), section 12). Never ship it.
- PCSX2 refuses a save state while the game writes to the memory card ("The memory card is busy" in emulog.txt), for instance right after quitting a match. Ask again a few seconds later; it is not a hang.
- To test a finished disc that has no button hook, add the hook as a patch in the private copy only (memory only, so the checksum stays). **Keep the hook's code off the mailbox's 4 KB page:** with both on one page PCSX2 died on the first button press.
- **Write data through PINE, never code.** Writing to code pages killed the emulator. Code changes go in a patch or on the disc.
- **The emulator hangs at launch with almost no processor time?** macOS is translating its Intel libraries again (Rosetta) and is starved. Point the copy's `Contents/Frameworks` and `Contents/PlugIns` at another copy's folders that already ran, with symlinks: up in seconds.
- Hold a button 0.05-0.15 s; longer when the Mac is busy. Too short is dropped, too long repeats.
- Sent key presses to the everyday emulator register about half the time. Press one, take a picture, continue.
- To find a value: change it in the game, dump memory before and after, and compare several "yes" moments with several "no" moments. For motion, sample while it moves.
- Saved states keep the old memory card and old cameras. After changing a save, a patch or a disc, start the game normally.

## Movies
Movie frames are streamed straight to the screen, so they are not replaceable textures. `FMVAspectRatioSwitch` sets their shape. A patch can crop them to fill 16:9 instead; keep lettering out of the lines it cuts off.

## Small things that cost time in tests
All *Live*, in PCSX2.
- A button held 0.12 seconds counts twice in the menus. Hold it 0.05.
- On a first start with a fresh card the game may ask to save the options, and a script that expects the menu gets stuck there. Save once by hand in the test copy.
- Before a finished disc is given out: start it from the disc and not from a save state, with an older memory card, and read the lowest free memory after some minutes of play ([trouble.md](trouble.md), Memory).

## Mistakes to avoid
- Reporting success from an old session: the game was started before the install. Restart, then look.
- Two benchmark scripts running at once and changing each other's settings.
- Leaving helper processes running after the test.
- A picture helper deleting the emulator's half-written `.part` or `.tmp` state file. Wait for it instead.

**Judge HD art at full size.** The picture inside a save state is only 640x480: small letters look scrambled there even when they are fine. Set `ScreenshotSize = 1` in the test copy's PCSX2.ini, send F8 to its process (`CGEvent.postToPid`, key 100), and wait until the PNG in `snaps/` ends with `IEND` before closing the emulator. Change the ini only while that copy is closed, because it writes its own values back on exit. On a busy Mac a PNG takes up to 45 seconds; `ScreenshotFormat = 1` (JPEG) takes 2. Resend the key if nothing appears in 10 seconds. Compare the same save state with the replacements folder renamed away; reload the state just before the capture, or the play moves on.

## Checking an art pack quickly

- **What is still old?** Turn on both texture dumping and replacements. Only textures without a replacement are dumped, so after a screen loads, `dumps/` lists what is still old there. A name you made that turns up in `dumps/` is a wrong name. In names the hashes are not padded: 15-digit ones are normal.
- **Full-size pictures:** set `ScreenshotFormat = 1` (JPEG). On a busy Mac a PNG took 30 to 73 seconds to write, a JPEG a few.
- **Fonts and other sheets with other memory in the unused part** hash differently on each screen, so a replacement never sticks. Change the disc or patch the code instead.
- **Enlargers put hard edges on soft glows and round the corners of plain squares.** Use plain bicubic for glows and leave solid squares alone. Compare old and new side by side on a coloured background, with transparency.
