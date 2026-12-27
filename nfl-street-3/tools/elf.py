"""Game executable helpers: VA<->file offset, xref search, disassembly."""
import struct
from capstone import *
from iso import original
B=original('SLUS_214.82'); OFF=0xFF000; END=len(B)
W=struct.unpack('<%dI'%(len(B)//4),B[:len(B)//4*4])
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS64+CS_MODE_LITTLE_ENDIAN); md.skipdata=True
def va(o): return o+OFF
def s(v):
    o=v-OFF; return B[o:B.index(b'\0',o)].decode('latin1') if 0<=o<END else None
def ptrs(v): return [va(4*i) for i,w in enumerate(W) if w==v]
def code_refs(v):
    """lui/addiu(or load) pairs building v"""
    hi=(v+0x8000)>>16; lo=v&0xffff; r=[]
    for i,w in enumerate(W):
        if w>>26==0xf and w&0xffff==hi:
            rt=w>>16&31
            for j in range(i+1,min(i+24,len(W))):
                x=W[j]
                if x&0xffff==lo and (x>>21&31)==rt and (x>>26) in (9,0x19,0x23,0x24,0x25,0x20,0x21,0x2b,0x28,0x29,0x31,0x37,0x3f): r.append(va(4*j)); break
    return r
def callers(v): t=0x0c000000|(v>>2); return [va(4*i) for i,w in enumerate(W) if w==t]
def dis(a,n=40):
    for i in md.disasm(B[a-OFF:a-OFF+4*n],a):
        c=''
        if i.mnemonic in('jal','j'): c=''
        print(f'{i.address:06x} {i.mnemonic:8}{i.op_str}')
def func(a):
    o=(a-OFF)//4
    while not (W[o]>>16==0x27bd and W[o]&0x8000): o-=1
    return va(4*o)
