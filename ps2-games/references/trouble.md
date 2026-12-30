# When a changed game crashes, hangs, goes black or gets slow

## First
1. Does the **untouched** disc do it too, in the same emulator copy? Old save states keep old code, old cameras and the old memory card. Start from the disc.
2. Halve it: build with half of your changes. Repeat. This is faster than thinking about it.
3. Read the emulator's log. A burst of bad reads from one address names the routine.
4. Slow is not hung. Check that the game's frame counter still moves.

## What it looked like and what it was
All from NFL Street 3 unless noted; the causes are general.

| What you see | Likely cause |
|---|---|
| Crash while a level loads | A picture or model larger than the place reserved for it |
| Level loads, then hangs when a menu opens during play | Memory full. The request returned 0 and nobody checked |
| Black screen, "Unknown VifCmd" in the log | Drawing data longer than its place, for example a detailed model where a simple one was expected |
| One player in the wrong colors, flickering | Pictures arrive at the graphics chip in another order than the drawing expects |
| A new wall lets players through | Its solid was never found by name, or it is turned or mirrored against the picture |
| Old art still shows after changing the archive | A preload pack still holds a copy |
| Settings and patches stopped working | The program's checksum changed |
| Stands still for a moment at the same event each time | Waiting for a file from the disc (SlugFest 2006) |
| One added level is slow, the originals are not | A store of fixed size is too small for it (SlugFest 2006) |
| Hangs loading a match, menus were fine | Code placed in memory that is wiped after the menus |
| Limbs fly about for a moment | An animation was read through a pointer that was never adjusted to where it was loaded |
| Emulator closes without a message | Two programs on its control socket, or code written while running |
| New list entry missing, no error | More rows than the table's size allows; extra rows are dropped silently |

## Memory
Most large changes end here, because everything shares one heap.
- **Read the lowest point, not what is free now.** Many heaps store it. In one match 217 KB were free, but the lowest had been 52 KB.
- Find out what the largest later request is. Here a menu needed 148 KB in one piece.
- What saves memory: fewer points in models (pictures may not stay in main memory at all, check first), one copy of pictures that several players share, the used part of a buffer instead of all of it.
- A safety net: when the main heap has no room, ask a second one. Giving back must then find the right heap by the address.

## Speed
One picture may take 16.7 ms (60 a second).
- **Measure twice, with nothing else running,** from the game's own frame counter.
- Find what a frame waits for before making anything faster. Often the processor is idle, waiting for the screen, for drawing or for the disc.
- **Delay is not speed.** A game can show 60 pictures a second and still present each one a refresh late. Handing over a finished picture at once, instead of after the next refresh, saved 16.7 ms here.
- An emulator hides two costs of a real console: waiting for memory (cache misses) and filling pixels. A change that only saves those shows nothing there. Large see-through shapes near the camera cost most on a console.
- An emulator has its own costs, such as reading the screen back from the graphics chip.
- Loops that wait for the screen may defeat the emulator's shortcut for idle loops, so it runs hot.
- **Write down each picture's own time.** An average hides stops: SlugFest 2006 showed 60 a second on average and still stood still for 8 pictures at every new batter.
- **Is it work or waiting?** A long picture with little work is waiting, mostly for the disc. Read the file earlier with the game's own no-wait read, or run one step of the file queue each picture. Finish a read before its memory is given back.
- **To find the cause of a stop, save a state in the middle of it.** The place of the processor and the return addresses on the stack name the routine that waits and everyone who called it. In SlugFest reading code first gave a wrong cause; a state gave the right one in a minute.
- **Suspect stores with a fixed size.** A store slightly too small throws things out and makes them again for every picture. The same scene then costs twice as much, with no error (SlugFest, added stadiums).
- **Switch a part off to learn what it costs,** before trying to speed it up. If over half the load stays with all drawing off, it is the emulator's own.
- Rewriting a dear routine comes last. Six of them saved 11-14% in a model of the processor and nothing measurable in the emulator.
- Compare a rewritten routine with the old one on the same saved moment and look at every word of memory that differs. The decompiler changes the order of additions, so take that order from the machine code or last digits come out different.
- To time old against new on a busy computer, alternate them many times on the same saved moment.
- Loading a save state puts old code, patches and cheats back. Set them again after each load, or the test says "no effect".
- Long single frames, such as opening a menu, are noticed more than the average. Look for joins over whole tables and for walks through a tree for every item.

## Did it get worse somewhere else?
- **Test a rule off as well as on.** Fifty conditions were each tried in a moment where they must sleep and one where they must work. That found two that never woke and a wrong address for the inning.
- When a test says everything is broken, suspect the test: changing a player's number made the game lose the player.
- Let the build stop the chain when it fails. Otherwise the test runs on the old disc and looks convincing.
- Changes near the random number generator alter every later throw of the dice, so two runs can't be compared step by step. Compare many runs.
- Check play as well as looks: poses and models can move contact points.
- After the last change: start from the disc, with an older memory card, play several minutes, then read the lowest free memory.

## Not checked on a real console
Everything above was seen in PCSX2 or worked out from the code. If you test on a console, that is new knowledge: write it down.
