"""The game waits for the graphics side in a loop that calls a routine every time round (161460-1614a4). An emulator has to run all of it, in all the spare time of every picture.
Here the wait is one block that only reads: PCSX2 recognises that and jumps to the next event. The clock before and after gives the time waited (added to a word of ours)."""
G=0x51b7f0; R=dict(zero=0,v0=2,v1=3,a0=4,a1=5,a2=6,t7=15,t8=24,t9=25,gp=28)
i=lambda op,rs,rt,k: op<<26|R[rs]<<21|R[rt]<<16|k&0xffff
r=lambda f,rs,rt,rd: R[rs]<<21|R[rt]<<16|R[rd]<<11|f
def words(total):
    """total: address of the word that adds up the time waited"""
    hi=total+0x8000>>16
    L=[0x40004800|R['t8']<<16, i(35,'gp','v1',0x518200-G),i(35,'gp','v0',0x5181fc-G),i(36,'gp','a0',0x518210-G),r(0x26,'v1','v0','a1'),r(0x25,'a1','a0','a2'),i(5,'a2','zero',-6),0,
       0x40004800|R['t9']<<16, r(0x23,'t9','t8','t9'), i(15,'zero','t7',hi), i(35,'t7','t8',total), r(0x21,'t8','t9','t8'), i(43,'t7','t8',total)]
    assert len(L)<=19; L+=[0]*(19-len(L)); return {0x16145c+4*k:w for k,w in enumerate(L)}
