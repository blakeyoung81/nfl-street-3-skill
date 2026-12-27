"""Tiny MIPS assembler for the game patches. prog: list of strings / ('label',)."""
import re, struct
R={n:i for i,n in enumerate('zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
I={'addiu':9,'ori':13,'andi':12,'sltiu':11,'slti':10,'lw':35,'sw':43,'lh':33,'lhu':37,'lbu':36,'sb':40,'sh':41,'ld':55,'sd':63,'beq':4,'bne':5,'lq':30,'sq':31}
F={'addu':33,'subu':35,'or':37,'sltu':43,'and':36}
FP={'add.s':0,'sub.s':1,'mul.s':2,'div.s':3}
f=lambda r:int(r.lstrip('$f'))
def asm(src, base):
    L=[l.split('#')[0].strip() for l in src.strip().splitlines()]; L=[l for l in L if l]; lab={}; code=[]
    for l in L:
        if l.endswith(':'): lab[l[:-1]]=base+4*len(code)
        else: code.append(l)
    def num(x): return lab[x] if x in lab else int(x,0)
    out=[]
    for i,l in enumerate(code):
        pc=base+4*i; op,_,a=l.partition(' '); a=[x.strip() for x in a.split(',')] if a else []
        if op=='nop': w=0
        elif op=='.word': w=num(a[0])
        elif op in('j','jal'): w=((2 if op=='j' else 3)<<26)|((num(a[0])>>2)&0x3ffffff)
        elif op=='jr': w=(R[a[0]]<<21)|8
        elif op=='lui': w=(15<<26)|(R[a[0]]<<16)|(num(a[1])&0xffff)
        elif op=='move': w=(R[a[1]]<<21)|(R[a[0]]<<11)|0x2d
        elif op=='li': w=(9<<26)|(R[a[0]]<<16)|(num(a[1])&0xffff)
        elif op in('sll','srl','sra'): w=(R[a[1]]<<16)|(R[a[0]]<<11)|(num(a[2])<<6)|{'sll':0,'srl':2,'sra':3}[op]
        elif op=='mult3': w=(R[a[1]]<<21)|(R[a[2]]<<16)|(R[a[0]]<<11)|0x18      # low word of the product straight into a register
        elif op in('lwc1','swc1'): m=re.match(r'(.*)\((\w+)\)$',a[1]); w=((49 if op[0]=='l' else 57)<<26)|(R[m[2]]<<21)|(f(a[0])<<16)|(num(m[1] or '0')&0xffff)      # decimals: registers $f0-$f31
        elif op in('mtc1','mfc1'): w=(17<<26)|((4 if op=='mtc1' else 0)<<21)|(R[a[0]]<<16)|(f(a[1])<<11)
        elif op in FP: w=(17<<26)|(16<<21)|(f(a[2])<<16)|(f(a[1])<<11)|(f(a[0])<<6)|FP[op]
        elif op in('mula.s','madda.s'): w=(17<<26)|(16<<21)|(f(a[1])<<16)|(f(a[0])<<11)|{'mula.s':0x1a,'madda.s':0x1e}[op]      # the result stays in the adder
        elif op=='madd.s': w=(17<<26)|(16<<21)|(f(a[2])<<16)|(f(a[1])<<11)|(f(a[0])<<6)|0x1c
        elif op=='sqrt.s': w=(17<<26)|(16<<21)|(f(a[1])<<16)|(f(a[0])<<6)|4                          # this chip takes the source in the second slot
        elif op in('mov.s','neg.s','cvt.w.s'): w=(17<<26)|(16<<21)|(f(a[1])<<11)|(f(a[0])<<6)|{'mov.s':6,'neg.s':7,'cvt.w.s':0x24}[op]
        elif op=='cvt.s.w': w=(17<<26)|(20<<21)|(f(a[1])<<11)|(f(a[0])<<6)|0x20
        elif op=='c.lt.s': w=(17<<26)|(16<<21)|(f(a[1])<<16)|(f(a[0])<<11)|0x34
        elif op in('bc1t','bc1f'): w=(17<<26)|(8<<21)|((op=='bc1t')<<16)|(((num(a[0])-pc-4)>>2)&0xffff)
        elif op in F: w=(R[a[1]]<<21)|(R[a[2]]<<16)|(R[a[0]]<<11)|F[op]
        elif op in('beq','bne'): w=(I[op]<<26)|(R[a[0]]<<21)|(R[a[1]]<<16)|(((num(a[2])-pc-4)>>2)&0xffff)
        elif op in I:
            m=re.match(r'(.*)\((\w+)\)$',a[1]) if len(a)==2 else None
            if m: w=(I[op]<<26)|(R[m[2]]<<21)|(R[a[0]]<<16)|(num(m[1] or '0')&0xffff)
            else: w=(I[op]<<26)|(R[a[1]]<<21)|(R[a[0]]<<16)|(num(a[2])&0xffff)
        else: raise ValueError(l)
        out.append(w)
    return out
def hi(a): return ((a+0x8000)>>16)&0xffff
def lo(a): return a&0xffff
