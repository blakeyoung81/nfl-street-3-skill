"""cc.py: C for the PS2. clang (from the Android kit) compiles to RISC-V, this turns each line into MIPS R5900.
build(cfile, base, syms) -> (bytes, {name: address}).  Register map: a0-a7 -> a0-a3,t0-t3 and fa0-fa7 -> f12-f19 (the game's own calling rule),
results v0 / f0. at, v0, v1 are scratch. Every branch gets an empty delay slot. No doubles, no 64-bit divides, no variadic calls."""
import re, subprocess, struct, os, glob
CLANG=sorted(glob.glob(os.path.expanduser('~/Library/Android/sdk/ndk/*/toolchains/llvm/prebuilt/darwin-x86_64/bin/clang')))[-1]
RN='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split(); N={n:i for i,n in enumerate(RN)}
M=dict(zero='zero',ra='ra',sp='sp',t0='t4',t1='t5',t2='t6',t3='t7',t4='t8',t5='t9',a0='a0',a1='a1',a2='a2',a3='a3',a4='t0',a5='t1',a6='t2',a7='t3',s8='fp',**{'s%d'%i:'s%d'%i for i in range(8)})
F={**{'fa%d'%i:12+i for i in range(8)},**{'ft%d'%i:i for i in range(12)},**{'fs%d'%i:20+i for i in range(12)}}
FT=31
def r(x): return N[M[x]]
def compile_s(c):
    fixed=['-ffixed-x%d'%i for i in (25,26,27,31,3,4)]
    return subprocess.run([CLANG,'--target=riscv32-unknown-elf','-march=rv32imf','-mabi=ilp32f','-Os','-S','-o','-','-ffreestanding','-fno-builtin','-fno-pic','-mno-relax','-fno-jump-tables','-fno-optimize-sibling-calls','-fno-stack-protector','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-fsigned-char','-ffp-contract=off','-fno-vectorize','-fno-slp-vectorize','-Wall','-Werror=implicit-function-declaration','-mllvm','-riscv-no-aliases',*fixed,c],check=True,capture_output=True,text=True).stdout
def build(c, base, syms={}):
    items=[]; sec='text'; secs={'text':[],'data':[]}
    for l in compile_s(c).splitlines():
        l=re.sub(r'\s#.*$','',l.replace('\t',' ')).strip()
        if not l or l[0]=='#': continue
        if re.match(r'\.(text|section|data|bss|rodata|sdata|sbss)\b',l): sec='text' if re.match(r'\.text|\.section \.text',l) else 'data'; continue
        secs[sec].append(l)
    lab=dict(syms); size={}
    def val(e):
        e=e.strip(); m=re.match(r'^([.\w$]+)\s*([+-]\s*\d+)?$',e)
        if m and m[1] in lab: return lab[m[1]]+int((m[2] or '0').replace(' ',''))
        try: return int(e,0)
        except ValueError: raise SystemExit('cc: unknown name '+e)
    def lo(e,pas):
        m=re.match(r'%lo\((.*)\)$',e)
        if m: return (val(m[1]) if pas else 0)&0xffff
        v=int(e,0); assert -32768<=v<=32767; return v&0xffff
    def text(l,pc,pas):
        op,_,a=l.partition(' '); a=[x.strip() for x in a.split(',')] if a else []
        I=lambda o,rs,rt,im:(o<<26)|(rs<<21)|(rt<<16)|(im&0xffff)
        R=lambda fn,rs,rt,rd,sa=0:(rs<<21)|(rt<<16)|(rd<<11)|(sa<<6)|fn
        FP=lambda fn,ft,fs,fd:(17<<26)|(16<<21)|(ft<<16)|(fs<<11)|(fd<<6)|fn
        T=lambda e:(val(e) if pas else pc)
        off=lambda e,at:((T(e)-(at+4))>>2)&0xffff
        J=lambda o,e:(o<<26)|((T(e)>>2)&0x3ffffff)
        V0,V1,AT=2,3,1
        ALU={'add':0x21,'sub':0x23,'and':0x24,'or':0x25,'xor':0x26,'slt':0x2a,'sltu':0x2b}
        if op in ALU: return [R(ALU[op],r(a[1]),r(a[2]),r(a[0]))]
        if op in('sll','srl','sra'): return [R({'sll':4,'srl':6,'sra':7}[op],r(a[2]),r(a[1]),r(a[0]))]
        if op in('slli','srli','srai'): return [R({'slli':0,'srli':2,'srai':3}[op],0,r(a[1]),r(a[0]),int(a[2],0))]
        if op=='addi':
            return [I(9,r(a[1]),r(a[0]),lo(a[2],pas))]
        if op in('slti','sltiu'): return [I({'slti':10,'sltiu':11}[op],r(a[1]),r(a[0]),lo(a[2],pas))]
        if op in('andi','ori','xori'):
            v=int(a[2],0); o={'andi':12,'ori':13,'xori':14}[op]
            if v>=0: return [I(o,r(a[1]),r(a[0]),v)]
            return [I(9,0,AT,v),R({'andi':0x24,'ori':0x25,'xori':0x26}[op],r(a[1]),AT,r(a[0]))]
        if op=='lui':
            m=re.match(r'%hi\((.*)\)$',a[1])
            if m: v=val(m[1]) if pas else 0; return [I(15,0,r(a[0]),(v+0x8000)>>16)]
            v=(int(a[1],0)<<12)&0xffffffff; o=[I(15,0,r(a[0]),v>>16)]
            return o+([I(13,r(a[0]),r(a[0]),v&0xffff)] if v&0xffff else [])
        if op in('lw','lh','lhu','lb','lbu','sw','sh','sb','flw','fsw'):
            m=re.match(r'(.*)\((\w+)\)$',a[1]); o=dict(lw=35,lh=33,lhu=37,lb=32,lbu=36,sw=43,sh=41,sb=40,flw=49,fsw=57)[op]
            return [I(o,r(m[2]),F[a[0]] if op[0]=='f' else r(a[0]),lo(m[1] or '0',pas))]
        if op=='mul': return [R(0x18,r(a[1]),r(a[2]),r(a[0]))]
        if op in('mulh','mulhu'): return [R(0x18 if op=='mulh' else 0x19,r(a[1]),r(a[2]),0),R(0x10,0,0,r(a[0]))]
        if op in('div','divu','rem','remu'): return [R(0x1b if op[-1]=='u' else 0x1a,r(a[1]),r(a[2]),0),R(0x12 if op[0]=='d' else 0x10,0,0,r(a[0]))]
        B={'beq':(4,),'bne':(5,)}
        if op in B: return [I(B[op][0],r(a[0]),r(a[1]),off(a[2],pc)),0]
        if op in('blt','bge','bltu','bgeu'):
            return [R(0x2b if op[-1]=='u' else 0x2a,r(a[0]),r(a[1]),AT),I(5 if op[1]=='l' else 4,AT,0,off(a[2],pc+4)),0]
        RES=[R(0x2d,V0,0,4),FP(6,0,0,12)]                # result of a call back to where RISC-V code looks for it
        RET=[R(0x2d,4,0,V0),FP(6,0,12,0)]
        if op=='jal' or op=='call':
            t=a[-1]
            if op=='jal' and len(a)==2 and a[0]=='zero': return [J(2,t),0]
            return [J(3,t),0]+RES
        if op=='tail': return [J(3,t:=a[0]),0] and [I(9,29,29,-16),I(43,29,31,0),J(3,a[0]),0,I(35,29,31,0),I(9,29,29,16),R(8,31,0,0),0]
        if op=='jalr':
            if len(a)==3: rd,im,rs=a[0],a[1],a[2]
            if '(' in a[-1]: rd=a[0]; m=re.match(r'(.*)\((\w+)\)',a[1]); im,rs=m[1] or '0',m[2]
            assert int(im,0)==0,l
            if rd=='zero' and rs=='ra': return RET+[R(8,31,0,0),0]
            assert rd=='ra','computed jump: '+l
            return [R(9,r(rs),0,31),0]+RES
        X={'fadd.s':0,'fsub.s':1,'fmul.s':2,'fdiv.s':3}
        a=[x for x in a if x not in('dyn','rtz','rne')]
        if op in X: return [FP(X[op],F[a[2]],F[a[1]],F[a[0]])]
        if op=='fsqrt.s': return [FP(4,F[a[1]],0,F[a[0]])]
        if op in('fmin.s','fmax.s'): return [FP(0x29 if op=='fmin.s' else 0x28,F[a[2]],F[a[1]],F[a[0]])]
        if op=='fsgnj.s': assert a[1]==a[2]; return [FP(6,0,F[a[1]],F[a[0]])]
        if op=='fsgnjn.s': assert a[1]==a[2]; return [FP(7,0,F[a[1]],F[a[0]])]
        if op=='fsgnjx.s': assert a[1]==a[2]; return [FP(5,0,F[a[1]],F[a[0]])]
        if op=='fmv.w.x': return [(17<<26)|(4<<21)|(r(a[1])<<16)|(F[a[0]]<<11)]
        if op=='fmv.x.w': return [(17<<26)|(r(a[0])<<16)|(F[a[1]]<<11)]
        if op in('fcvt.s.w','fcvt.s.wu'):   # unsigned is treated as signed: keep such numbers under 2^31
            d=F[a[0]]; return [(17<<26)|(4<<21)|(r(a[1])<<16)|(d<<11),(17<<26)|(20<<21)|(d<<11)|(d<<6)|0x20]
        if op in('fcvt.w.s','fcvt.wu.s'): return [I(57,29,FT,-4),FP(0x24,0,F[a[1]],FT),(17<<26)|(r(a[0])<<16)|(FT<<11),I(49,29,FT,-4)]   # f31 borrowed, kept just below the stack
        if op in('feq.s','flt.s','fle.s'):
            return [FP({'feq.s':0x32,'flt.s':0x34,'fle.s':0x36}[op],F[a[2]],F[a[1]],0),0,I(9,0,AT,1),(17<<26)|(8<<21)|(1<<16)|2,0,I(9,0,AT,0),R(0x25,AT,0,r(a[0]))]
        raise SystemExit('cc: no rule for '+l)
    def data(l,pos,out,pas):
        op,_,a=l.partition(' ')
        def put(n,v): out.extend((v&((1<<8*n)-1)).to_bytes(n,'little'))
        if op=='.p2align':
            while (pos+len(out))%(1<<int(a.split(',')[0])): out.append(0)
        elif op in('.word','.half','.byte','.short'):
            for e in a.split(','): put({'.word':4,'.half':2,'.short':2,'.byte':1}[op],val(e) if pas or re.match(r'^\s*-?\d',e) else 0)
        elif op in('.asciz','.ascii','.string'):
            s=a.strip()[1:-1]; b=re.sub(r'\\([0-7]{1,3}|.)',lambda m:chr(int(m[1],8)) if m[1][0] in '01234567' else {'n':'\n','t':'\t','b':'\b','f':'\f','r':'\r','v':'\v','a':'\a'}.get(m[1],m[1]),s).encode('latin1'); out.extend(b+(b'' if op=='.ascii' else b'\0'))
        elif op in('.zero','.space'): n,_,f=a.partition(','); out.extend(bytes([int(f or '0',0)&255])*int(n))
        elif op=='.comm' or op=='.lcomm':
            n,s,*al=[x.strip() for x in a.split(',')]; al=int(al[0]) if al else 4
            while (pos+len(out))%al: out.append(0)
            lab[n]=pos+len(out); out.extend(bytes(int(s)))
    skip=re.compile(r'^\.(globl|local|type|size|file|ident|attribute|option|addrsig|weak|hidden|cfi)')
    for pas in(0,1):
        pc=base; words=[]
        for l in secs['text']:
            if skip.match(l): 
                continue
            if l.endswith(':'): lab[l[:-1]]=pc; continue
            if l.startswith('.p2align'): continue
            w=text(l,pc,pas); words+=w; pc+=4*len(w)
        dbase=(pc+15)&~15; out=bytearray()
        # .local + .comm pairs arrive in either section
        for l in secs['data']+[x for x in secs['text'] if x.startswith(('.comm','.lcomm'))]:
            if skip.match(l): continue
            if l.endswith(':'): lab[l[:-1]]=dbase+len(out); continue
            data(l,dbase,out,pas)
    code=struct.pack('<%dI'%len(words),*[w&0xffffffff for w in words]); code+=bytes(dbase-base-len(code))
    return code+bytes(out),{k:v for k,v in lab.items() if not k.startswith('.L')}
