"""NFL Street 3 skinned models (DMF 5.2): players, faces, hats. Reader."""
import struct, numpy as np
class Dmf:
    def __init__(s,b):
        s.b=b; s.name=b[0xc:0x1c].split(b'\0')[0].decode('latin1'); H=struct.unpack_from('<14I',b,0x1c); s.H=H
        s.nm,s.pal,s.ng,s.grp,s.n30,s.p34,s.nparts,s.parts,s.p40,s.p44,s.nb,s.bn,s.skel=H[1:14]
        s.bones=[b[s.bn+16*i:s.bn+16*i+16].split(b'\0')[0].decode() for i in range(s.nb)]
        s.g=[struct.unpack_from('<4IHHIIII',b,s.grp+36*i) for i in range(s.ng)]
    def packets(s,i):
        *_,nv,mat,nb,n,tab,off=s.g[i]; out=[]
        for k in range(n):
            q,c=struct.unpack_from('<HH',s.b,tab+20*k); out.append((off,q,c,list(s.b[tab+20*k+4:tab+20*k+20]))); off+=16*q
        return out
def vif(b,p,end):
    """yield (address, format, count, flags, array) for each unpack"""
    F={0x6c:('<f4',4),0x6d:('<i2',4),0x69:('<i2',3),0x65:('<i2',2),0x6e:('u1',4),0x6a:('i1',3),0x68:('<f4',3),0x64:('<f4',2),0x61:('<i2',1),0x62:('u1',1),0x60:('<u4',1),0x66:('u1',2)}
    while p+4<=end:
        w,=struct.unpack_from('<I',b,p); p+=4; c=w>>24&0x7f
        if c in F:
            t,k=F[c]; n=w>>16&255 or 256; a=np.frombuffer(b,t,n*k,p).reshape(n,k); yield w&0x3ff,c,n,w&0xc000,a; p+=(a.nbytes+3)&~3
        elif c==0x30: p+=16
        elif c in(0,1,2,3,4,5,6,7,0x10,0x11,0x13,0x14,0x15,0x17,0x20): yield w&0xffff,c,0,0,None; p+=4 if c==0x20 else 0
        else: yield w,'?',0,0,None; return
def tris(d,gi):
    """decode a textured group -> (positions, normals, matrix index, triangles[(vertex,uv)x3])"""
    P=[];Nn=[];M=[];T=[]; prev={}
    for a,q,c,pal in d.packets(gi):
        U=[(ad,cc,x) for ad,cc,n,fl,x in vif(d.b,a,a+16*q) if x is not None]
        ver=next((x for ad,cc,x in U if ad==3 and cc==0x6d),None)
        if ver is None: return None
        pos=next(x for ad,cc,x in U if ad==1 and cc==0x6d); nor=next(x for ad,cc,x in U if ad==2); w=struct.unpack_from('<I',d.b,a+24)[0]; base=len(P); out={}; adc=set()
        for i in range(w):
            P.append(pos[i,:3].tolist()); Nn.append(nor[i].tolist()); M.append((int(pos[i,3])&0xffff,pal))
            for s in ver[i,2:]: s=int(s)&0xffff; out[s&0x7fff]=(base+i,(int(ver[i,0]),int(ver[i,1]))); s&0x8000 and adc.add(s&0x7fff)
        A,B=int(ver[w,0]),int(ver[w,1]); ex=np.concatenate([x for ad,cc,x in U if ad>3 and cc==0x6d]) if A+B else []
        for k in range(A+B):
            u,v,src,dst=[int(z) for z in ex[k]]; dst&=0xffff; src&=0x7fff; out[dst&0x7fff]=((out if k<A else prev)[src][0],(u,v)); dst&0x8000 and adc.add(dst&0x7fff)
        ks=sorted(out); run=0
        for k in ks:                                   # facing alternates from the first drawn triangle of each strip
            run=0 if k in adc else run+1
            if k in adc or k-6 not in out: continue
            t=(out[k-6],out[k-3],out[k]) 
            if len({x[0] for x in t})==3: T.append(t if run%2 else (t[1],t[0],t[2]))
        prev=out
    return P,Nn,M,T
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]:
        d=Dmf(open(f,'rb').read()); print(f,d.name,[hex(x) for x in d.H]); print('pal',d.b[d.pal:d.pal+96].hex(' ',4))
        for i,g in enumerate(d.g[:14]): print(i,[hex(x) for x in g], struct.unpack_from('<8H',d.b,g[8]))
        print('...',len(d.g),'mats',sorted({g[5] for g in d.g}),'bones/vertex',sorted({g[6] for g in d.g}),'verts',sum(g[4] for g in d.g))
        print([ (d.b[d.parts+20*i:d.parts+20*i+16].split(b'\0')[0].decode(),struct.unpack_from('<HH',d.b,d.parts+20*i-4)) for i in range(d.nparts)][:31]); print('p34',d.b[d.p34:d.p34+20*d.n30+8].hex(' ',4)[:700])
