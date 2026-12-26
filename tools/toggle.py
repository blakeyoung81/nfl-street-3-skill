"""Press SELECT at the main menu to switch every team list between the original year and 2026.  patch(elf) puts it in the game.

Runs right after the game reads controller 1. On a fresh press at the main menu (not on the screens after it, where a team list may be open) it finds the live
tables and gives every PLAY, DCHT and TEAM row of the 32 teams and 8 division teams the right hidden bits for the other year (see build.py).

Where teams are picked (the Quick Game settings, and the team screen of the other games) both years of every team are in the list, one after the other: Right goes from Steelers '26 to
Steelers '06 and then to the next team, for each side alone. The two ids differ by 128, and a match runs with either. The screens' own calls for the team before, the team after and a name
(which gets '06 behind it for an original team) go through here. The team screen's list left out type 17, which is The Trio and the year that is off; it now leaves out The Trio by its id."""
import os, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H) + '/world/tools']
OFF = 0xFF000; HOOK = 0x3DC14C; PREV = 0x11F950, 0x24E12C; NEXT = 0x11F978, 0x24E0C4; NAME = 0x11F86C, 0x24E064; OPENS = 0x11F3F0, 0x11F43C; AT, ROOM = 0x464290, 1396; MENU = 0x1425A0; BUTTON = 0x01            # SELECT; 2 is L3, 4 is R3 (first button byte, 0 = pressed)
CODE = """
addiu sp, sp, -48
sd ra, 0(sp)
sd s0, 8(sp)
sd s1, 16(sp)
sd s2, 24(sp)
or s0, a0, a1
move s1, a2
jal PREVIOUS
nop
sd v0, 32(sp)
bne s0, zero, done
lui s2, HELDHI
lbu t0, 2(s1)
andi t0, t0, BUTTON
lw t1, HELDLO(s2)
sw t0, HELDLO(s2)
bne t0, zero, done         # not pressed now
nop
beq t1, zero, done         # was already down, or the first look
lui t0, MENUHI
lw t0, MENULO(t0)
lui t1, WORDHI
ori t1, t1, WORDLO
bne t0, t1, done
lui t0, 0x55
lbu t1, 0x2ba9(t0)         # 1 while the main menu is up and no game is being set up
beq t1, zero, done
lw t0, 0x3ae8(t0)
lui t1, 0x5441
ori t1, t1, 0x5453         # STAT
db:
beq t0, zero, done
nop
lw t2, 8(t0)
beq t2, t1, found
nop
lw t0, 0(t0)
beq zero, zero, db
nop
found:
lw s0, 4(t0)
lui t9, 0x4d41
ori t9, t9, 0x4554         # TEAM
move t0, s0
team:
beq t0, zero, done
nop
lw t2, 0x1c(t0)
beq t2, t9, mode
nop
lw t0, 4(t0)
beq zero, zero, team
nop
mode:
lw t2, 0x14(t0)
beq t2, zero, done
lw t2, 56(t2)
srl t2, t2, 11
andi t8, t2, 1             # first team, the 1st-year Bears, hidden now: 1 = show the original year, 0 = show 2026
table:
beq s0, zero, done
nop
lw t0, 0x1c(s0)
lw t1, 0x14(s0)
lhu t2, 0x44(s0)           # 16 bits: rows. The next 16 count removed rows (a created team that was unloaded); reading both ran through all of memory
lw t3, 0x20(s0)
beq t0, t9, teams
lui t4, 0x5941
ori t4, t4, 0x4c50         # PLAY
beq t0, t4, plays
lui t4, 0x5448
ori t4, t4, 0x4344         # DCHT
beq t0, t4, chart
nop
next:
lw s0, 4(s0)
beq zero, zero, table
nop
plays:
beq t2, zero, next
lhu a0, 62(t1)
srl a0, a0, 1              # player id
lhu a1, 64(t1)             # team id, bits 0-9
jal hide
move a2, zero
sh a1, 64(t1)
addiu t2, t2, -1
beq zero, zero, plays
addu t1, t1, t3
chart:
beq t2, zero, next
lw v1, 0(t1)
andi a0, v1, 0x7fff
srl a1, v1, 15
jal hide
sll a2, a1, 15
subu v1, v1, a2
sll a1, a1, 15
addu v1, v1, a1
sw v1, 0(t1)
addiu t2, t2, -1
beq zero, zero, chart
addu t1, t1, t3
teams:
beq t2, zero, next
lbu a0, 59(t1)             # order number, 100 and up for 2026
sltiu a0, a0, 100
li t4, 1000
bne a0, zero, old
move a0, zero
move a0, t4
old:
lw v1, 56(t1)
srl a1, v1, 4
jal hide
sll a2, a1, 4
subu v1, v1, a2
sll a1, a1, 4
addu v1, v1, a1
sw v1, 56(t1)
beq t7, zero, skip         # not one of the 40 teams
lw v1, 64(t1)
andi t4, v1, 0x3e0
subu v1, v1, t4
srl a1, a1, 4
andi t4, a1, 128
bne t4, zero, off          # the year that is off gets type 17, which no list offers
li t5, 544
andi t5, a1, 127
sltiu t5, t5, 36           # 32 teams type 0, division teams type 3
bne t5, zero, off
li t5, 0
li t5, 96
off:
or v1, v1, t5
sw v1, 64(t1)
skip:
addiu t2, t2, -1
beq zero, zero, teams
addu t1, t1, t3
hide:                      # a0 player id or 0/1000, a1 word whose low 10 bits are the team id -> a1, t7 = one of the 40
andi t4, a1, 127
addiu t5, t4, -1
sltiu t7, t5, 32
addiu t5, t4, -36
sltiu t5, t5, 8
or t7, t7, t5
sltiu t5, a0, 2000
and t7, t7, t5
andi t5, a1, 0x300         # ids of 256 and up are something else
sltiu t5, t5, 1
and t7, t7, t5
beq t7, zero, back
sltiu t5, a0, 1000         # 1 = original
subu t6, a1, t4
andi t6, t6, 128
subu a1, a1, t6
beq t5, t8, back           # its year is the one to show
nop
addiu a1, a1, 128
back:
jr ra
nop
done:
ld v0, 32(sp)
ld ra, 0(sp)
ld s0, 8(sp)
ld s1, 16(sp)
ld s2, 24(sp)
jr ra
addiu sp, sp, 48
after:                     # a1 team id -> v0 the one after it: the other year of the same team first
addiu sp, sp, -32
sd ra, 0(sp)
sd s0, 8(sp)
sd s1, 16(sp)
sd a0, 24(sp)              # which side's list
lui s1, 0x13
ori s1, s1, 0xe268
jal kind
move a0, a1
move s0, a1
beq t7, zero, walk
andi t2, s0, 128
beq t2, zero, out          # the year that is on comes first (ids under 128), then the other
addiu s0, s0, 128
addiu s0, s0, -256
walk:                      # the game's own next or previous, past the teams of the other year
move a1, s0
.word 0x0220f809           # jalr s1
ld a0, 24(sp)
li t0, 54
beq v0, t0, walk           # The Trio is not for playing against
move s0, v0
li t0, COPY
bne v0, t0, real
nop
jal saved                  # the disc's copy of the custom team: only when the saved one is not loaded
ld a0, 24(sp)
bne v0, zero, walk
li a1, COPY                # that looked through the whole list: stand on the copy again
jal find
ld a0, 24(sp)
real:
move v0, s0
jal kind
move a0, v0
move s0, v0
beq t7, zero, out
andi t2, s0, 128
bne t2, zero, walk
lui t0, 0x13
ori t0, t0, 0xe2c0
bne s1, t0, out
nop
addiu s0, s0, 128          # backwards, a team shows its other year first
out:
move v0, s0
ld ra, 0(sp)
ld s0, 8(sp)
ld s1, 16(sp)
jr ra
addiu sp, sp, 32
before:
addiu sp, sp, -32
sd ra, 0(sp)
sd s0, 8(sp)
sd s1, 16(sp)
sd a0, 24(sp)              # which side's list
lui s1, 0x13
ori s1, s1, 0xe2c0
jal kind
move a0, a1
move s0, a1
beq t7, zero, walk
andi t2, s0, 128
beq t2, zero, walk
nop
beq zero, zero, out
addiu s0, s0, -128
kind:                      # a0 team id -> t7: has two years (1-32, 36-43, with or without 128)
andi t4, a0, 127
addiu t5, t4, -1
sltiu t7, t5, 32
addiu t5, t4, -36
sltiu t5, t5, 8
or t7, t7, t5
sltiu t5, a0, 256
jr ra
and t7, t7, t5
saved:                     # a0 side -> v0: the custom team from the memory card is in that side's list
move a1, zero
find:                      # a0 side, a1 team id: the list moves to that team
sll t0, a0, 5
sll t1, a0, 3
addu t0, t0, t1
sll t1, a0, 2
addu t0, t0, t1            # 0x2c a side
lui a0, 0x5d
ori a0, a0, 0x4e10
addu a0, a0, t0
j 0x234250
move a2, zero
opens:                     # the Quick Game settings open: s0 is free there. Team 1 is the custom team the first time, and it is remembered after that
addiu sp, sp, -16
sd ra, 0(sp)
jal saved
move a0, zero
li t2, COPY
beq v0, zero, copied
lui t0, 0x55
move t2, zero
copied:
lui t1, HELDHI
lw t3, FIRSTLO(t1)
li t4, 1
sw t4, FIRSTLO(t1)
bne t3, zero, sides
addiu t0, t0, 0x2478
sw t2, 0(t0)
sides:
li t5, 2
side:
lw t3, 0(t0)
beq t3, zero, custom
li t4, COPY
beq t3, t4, custom
li t4, 33                  # a second player's own team, which may be gone
bne t3, t4, kept
nop
custom:
sw t2, 0(t0)
kept:
addiu t5, t5, -1
bne t5, zero, side
addiu t0, t0, 4
ld ra, 0(sp)
jr ra
addiu sp, sp, 16
name:                      # a0 team id, a1 where the name goes
addiu sp, sp, -32
sd ra, 0(sp)
sd s0, 8(sp)
sd s1, 16(sp)
move s0, a0
jal 0x13e1d8
move s1, a1
jal kind
move a0, s0
beq t7, zero, named
li t1, 0x27
look:
lbu t0, 0(s1)
beq t0, t1, named          # it says '26 already
nop
bne t0, zero, look
addiu s1, s1, 1
li t0, 0x20
sb t0, -1(s1)
sb t1, 0(s1)
li t0, 0x30
sb t0, 1(s1)
li t0, 0x36
sb t0, 2(s1)
sb zero, 3(s1)
named:
ld ra, 0(sp)
ld s0, 8(sp)
ld s1, 16(sp)
jr ra
addiu sp, sp, 32
held:
.word 0
.word 0
"""
def lines(s): return [x for x in (l.split('#')[0].strip() for l in s.strip().splitlines()) if x]
def where(label):
    n = 0
    for l in lines(CODE):
        if l == label + ':': return AT + 4 * n
        n += not l.endswith(':')
def code(previous, word):
    from asm import asm, hi, lo
    held = where('held'); s = CODE
    for k, v in (('PREVIOUS', previous), ('BUTTON', BUTTON), ('HELDHI', hi(held)), ('HELDLO', lo16(held)), ('FIRSTLO', lo16(held + 4)), ('COPY', 59), ('MENUHI', hi(MENU)), ('MENULO', lo16(MENU)), ('WORDHI', word >> 16), ('WORDLO', word & 0xffff)): s = s.replace(k, str(v))
    c = asm(s, AT); assert 4 * len(c) <= ROOM, 4 * len(c); return c
lo16 = lambda a: (a & 0xffff) - (0x10000 if a & 0x8000 else 0)
def patch(elf, original):
    """elf: the game program so far, a bytearray, other changes included. original: the untouched one, to prove the space is still free."""
    g = lambda b, a: struct.unpack_from('<I', b, a - OFF)[0]
    assert elf[AT - OFF:AT - OFF + ROOM] == original[AT - OFF:AT - OFF + ROOM], 'something else now uses the space for the year switch'
    w = g(elf, HOOK); assert w >> 26 == 3; c = code((w & 0x3ffffff) << 2, g(elf, MENU)); struct.pack_into(f'<{len(c)}I', elf, AT - OFF, *c); struct.pack_into('<I', elf, HOOK - OFF, 3 << 26 | AT >> 2)
    for at, new in ((0x233DBC, 0x35088892), (0x233DC4, 0x35084754), (0x233DD4, 0x240C0036)):      # TTYP is not 17 -> TGID is not 54
        assert g(elf, at) == g(original, at) and g(elf, at) >> 16 == new >> 16; struct.pack_into('<I', elf, at - OFF, new)
    for at in (0x233DF0, 0x233DF4): assert g(elf, at) == g(original, at); struct.pack_into('<I', elf, at - OFF, 0x240C0063)      # either side may take the custom team
    a, z = OPENS; assert elf[a - OFF:z - OFF] == original[a - OFF:z - OFF], 'something else changed how the Quick Game settings open'      # it turned the custom team and the legends into the Bears
    w = [0xAF82C8A0, 3 << 26 | where('opens') >> 2, 0]; w += [0] * ((z - a) // 4 - len(w)); struct.pack_into(f'<{len(w)}I', elf, a - OFF, *w)
    # Street Event's NFL Legends pool: every legends team, not just the first with its fixed list of eight players
    import legends; ids = [t[0] for t in legends.TEAMS]; assert ids == list(range(ids[0], ids[-1] + 1)); n = 8 + sum(len(t[3]) for t in legends.TEAMS)
    for at, new in ((0x232804, 0x24090000), (0x232688, 0x24020000 | n), (0x141324, 0x24050000 | n)): assert g(elf, at) == g(original, at) and g(elf, at) >> 16 == new >> 16; struct.pack_into('<I', elf, at - OFF, new)
    old = b"('DIGT' = \x82) order by 'DIGP' asc\n"; new = b"('DIGT'=\x82||'DIGT'>%d&&'DIGT'<%d)\n" % (ids[0] - 1, ids[-1] + 1); assert len(new) <= len(old)
    for at in (0x516CF8, 0x516DC0):
        i = original.index(old, at - OFF); assert i < original.index(b'\0', at - OFF) and elf[i:i + len(old)] == old; elf[i:i + len(old)] = new.ljust(len(old), b'\0')
    for at, was, to in [(a, w, t) for A, w, t in ((PREV, 0x13E2C0, 'before'), (NEXT, 0x13E268, 'after'), (NAME, 0x13E1D8, 'name')) for a in A]:
        assert g(elf, at) == 3 << 26 | was >> 2, f'something else changed a team screen at {at:#x}'; struct.pack_into('<I', elf, at - OFF, 3 << 26 | where(to) >> 2)
    return 4 * len(c)
if __name__ == '__main__':
    import capstone
    b = open(os.path.expanduser('~/ps2-tools/work/SLUS_214.82'), 'rb').read(); e = bytearray(b); print(patch(e, b), 'of', ROOM, 'bytes; menu word', hex(struct.unpack_from('<I', b, MENU - OFF)[0]), 'hook was', hex(struct.unpack_from('<I', b, HOOK - OFF)[0]))
