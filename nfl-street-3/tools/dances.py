"""New dances for NFL Street 3: puts them in ANIMDATA 74 and adds the D-pad control for them.
  files(read) -> {'DATA/ANIMDATA.DAT': bytes}      patch(program) changes the game program (a bytearray) in place, same length
D-pad after a play: up, down, left, right. The whole team joins in. The left stick stops a dance. Player state 0x50 (empty in the game) is "dancing"; see moves/README.md."""
import os, struct, sys
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[p for p in (H,H+'/../../world/tools') if p not in sys.path]
OFF=0xFF000; CODE=0x49b218; ROOM=1568; DATA=CODE+ROOM-32; STATE=0x50; ROW=0x4da358+24*STATE; HELD=0x20; HROW=0x4da358+24*HELD; CALL=0x1e7e78; GROUP=0x0b; TABLE=0x54e1e8
PHASES=1<<4      # phases of play in which it works, one bit each (4: the play is over)
HI=(DATA+0x8000)>>16; LO=(DATA&0xffff^0x8000)-0x8000; MASK=LO+16      # DATA: last button of each of 16 pads, a byte each; then PHASES
SOURCE=f"""
trig:
addiu sp,sp,-64
sd ra,0(sp)
sd s0,8(sp)
sd s1,16(sp)
sd s2,40(sp)
move s0,a0
lbu a0,8(s0)
sltiu t1,a0,16
beq t1,zero,out            # no pad: a computer player
lui s1,{HI}
addu s1,s1,a0
jal 0x285150               # the pad's list of button values
nop
li t0,1
look:
lw t1,0(v0)
bne t1,zero,got
addiu v0,v0,4
addiu t0,t0,1
slti t1,t0,5
bne t1,zero,look
nop
li t0,0
got:
lbu t1,{LO}(s1)
sb t0,{LO}(s1)
bne t1,zero,out            # still held
nop
beq t0,zero,out
sw t0,24(sp)
jal inphase
nop
beq v0,zero,out
lw t0,24(sp)
addiu t0,t0,{GROUP-1}
sll t0,t0,8
lui t1,0x8001
ori t1,t1,{STATE}
or t0,t0,t1                # state, group, restart, no flag
sw t0,32(sp)
lui t2,{TABLE+0x8000>>16}
lw t2,{(TABLE&0xffff^0x8000)-0x8000}(t2)
lw s1,0(t2)                # first player
li s2,14
mate:
lbu t1,1(s1)
lbu t2,1(s0)
bne t1,t2,next             # other team
lw a1,0x34c(s1)
li t2,{HELD}
move t0,a1
held:                      # a two-player tackle anywhere in the list of states: it can't be picked up again after a dance
lbu t1,0(t0)
beq t1,t2,next
addiu t0,t0,4
bne t1,zero,held
nop
lbu t1,0(a1)
li t2,0x47
beq t1,t2,next             # in a scene
li t2,0x0b
lw t0,32(sp)
li a0,0
beq t1,t2,swap             # getting up after a tackle (about 6 s, and it takes no other state): spring up and dance
move a2,s1
li t2,{STATE}
bne t1,t2,push
nop
swap:
lw t1,0xc(s1)
li t2,-5
and t1,t1,t2
sw t1,0xc(s1)              # the old move's "nearly finished" would end the dance at once
sw t0,0(a1)                # already dancing: change the dance
jal 0x2c1dd8
nop
beq zero,zero,next
nop
push:
addiu a2,sp,32
jal 0x2c2410
move a3,s1
next:
addiu s2,s2,-1
bne s2,zero,mate
addiu s1,s1,0x1520
out:
move a0,s0
ld ra,0(sp)
ld s0,8(sp)
ld s1,16(sp)
ld s2,40(sp)
j 0x1e7540                 # what the call did before
addiu sp,sp,64
inphase:
addiu sp,sp,-16
sd ra,0(sp)
jal 0x279498
nop
lui t1,{HI}
lw t1,{MASK}(t1)
bit:
beq v0,zero,ready
nop
srl t1,t1,1
beq zero,zero,bit
addiu v0,v0,-1
ready:
andi v0,t1,1
ld ra,0(sp)
jr ra
addiu sp,sp,16
busy:                      # may something replace the dance? yes, unless "wait around" (0x3e) is under it: the game sends that to the ball carrier every frame
lw v0,0x34c(a0)
lbu v0,4(v0)
addiu v0,v0,-0x3e
jr ra
sltu v0,zero,v0
update:                    # every frame while dancing; 1 = finished
addiu sp,sp,-32
sd ra,0(sp)
sd s0,8(sp)
move s0,a0
lw t1,0xc(s0)
andi t1,t1,4               # set by event 0xc004 near the end of the clip
bne t1,zero,stop
nop
jal inphase
nop
beq v0,zero,stop
lbu a0,8(s0)
sltiu t1,a0,16
beq t1,zero,go
nop
jal 0x285150
nop
lw t1,0x20(v0)
lw t2,0x24(v0)
or t1,t1,t2
beq t1,zero,go             # left stick at rest
nop
stop:
li v0,1
beq zero,zero,leave
nop
go:
li v0,0
leave:
ld ra,0(sp)
ld s0,8(sp)
jr ra
addiu sp,sp,32
again:                     # start of state HELD: its clip's number is written only when the tackle begins. With no number, return 1: the game drops the state and starts the next one
lw t0,0x42c(a0)
li t1,-1
beq t0,t1,drop
nop
j 0x318810
nop
drop:
jr ra
li v0,1
"""
# A finger cue (script word 0xc013) leaves its hand clip's number in the player's bytes 0x42c-0x42e. The game also keeps there the number of the
# move a player must do next, so a cue could swap it for a move that isn't there: the game then searches it forever (a freeze). See also `held` and `again`.
KEEP=0x27b0c0; CUE=0x25bad0      # room: 0x27b0c0-0x27b0f3; the one place that runs finger cues
KEEPER="""
addiu sp,sp,-32
sd ra,0(sp)
sd s0,8(sp)
sd s1,16(sp)
move s0,a0
jal 0x26a778
lw s1,0x42c(a0)            # before the cue
sw s1,0x42c(s0)            # and back
ld ra,0(sp)
ld s0,8(sp)
ld s1,16(sp)
jr ra
addiu sp,sp,32
"""
def code():
    from asm import asm
    w=asm(SOURCE,CODE); n=[l.split('#')[0].strip() for l in SOURCE.splitlines()]; n=[l for l in n if l]; at=CODE; lab={}
    for l in n:
        if l.endswith(':'): lab[l[:-1]]=at
        else: at+=4
    assert at<=DATA; return w,lab
def writes(phases=PHASES):
    """{address: word} for the whole patch"""
    w,lab=code(); d={CODE+4*i:x for i,x in enumerate(w)}; d.update({DATA+4*i:0 for i in range(4)}); d[DATA+16]=phases
    d.update({ROW:0x2e6850,ROW+4:lab['busy'],ROW+8:lab['update'],ROW+12:0x2c2d38,ROW+16:0x2c2d48}); d[CALL]=3<<26|lab['trig']>>2; d[HROW]=lab['again']
    from asm import asm
    k=asm(KEEPER,KEEP); assert len(k)<=13; d.update({KEEP+4*i:x for i,x in enumerate(k)}); d[CUE]=3<<26|KEEP>>2; return d
def patch(b):
    g=lambda a:struct.unpack_from('<I',b,a-OFF)[0]
    assert g(CALL)==3<<26|0x1e7540>>2 and g(ROW)==0x2c2d38 and g(ROW+8)==0x319188 and g(HROW)==0x318810 and g(CUE)==3<<26|0x26a778>>2,'the program is not the one this was written for'
    for a,w in writes().items(): struct.pack_into('<I',b,a-OFF,w)
def files(read):
    from terf import Terf; from pack import terf_replace; from huff import unpack
    import hands
    t=Terf(read('DATA/ANIMDATA.DAT')); get=lambda k:unpack(t.raw(k),t.comp[k][1])[0] if t.comp[k][0]==5 else t.raw(k)
    new=terf_replace(t,{74:bank(get(74)),79:hands.bank(get(79),'r'),80:hands.bank(get(80),'l')}); return {'DATA/ANIMDATA.DAT':getattr(new,'b',new)}
def bank(old):
    import numpy as np, hands; from animw import add_groups
    Z=np.load(H+'/../dances.npz'); G={}      # several dances on one button: tags 0xff on all of them, so the game picks at random for each player
    for n,g,r in zip(Z['names'],Z['button'],Z['ticks']): n=str(n); G.setdefault(GROUP+int(g),[]).append(((0xff,)*4,float(r),0x8000,Z[n+'_ang'],Z[n+'_yaw'],Z[n+'_pos'],hands.events(n,len(Z[n+'_ang']),float(r))))
    return add_groups(old,sorted(G.items()))[0]
if __name__=='__main__':
    w,lab=code(); print(len(w)*4,'bytes of',ROOM-32,{k:hex(v) for k,v in lab.items()})
