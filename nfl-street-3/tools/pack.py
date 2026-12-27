"""Write TERF archives and QL01 preload packs."""
import struct, zlib
from terf import Terf, Qkl
def up(n,a): return (n+a-1)//a*a
def terf_append(t, blobs):
    """Archive t plus extra stored entries; existing data stays byte-identical."""
    assert 'COMP' not in t.ch; A=t.align; n=t.n+len(blobs); names=list(t.ch)
    h=t.ch['HSH1'][0]; hs=t.b[h:h+0x18+4*t.n]; hsh=[struct.unpack_from('<I',hs,0x18+4*i)[0] for i in range(t.n)]
    new=[zlib.crc32(b'S3WORLD%d'%i) for i in range(len(blobs))]; assert not set(new)&set(hsh)
    data=bytearray(t.b[t.data:]); data+=bytes(-len(data)%A); ent=list(t.ent)
    for b in blobs: ent.append((len(data),len(b))); data+=b+bytes(-len(b)%A)
    def chunk(tag,body): z=up(8+len(body),A); return tag+struct.pack('<I',z)+body+bytes(z-8-len(body))
    H=chunk(b'HSH1',hs[8:]+struct.pack('<%dI'%len(new),*new)); D=chunk(b'DIR1',b''.join(struct.pack('<II',*e) for e in ent))
    head=bytearray(t.b[:t.hdr]); struct.pack_into('<H',head,14,n); struct.pack_into('<I',data,4,len(data))
    out=bytes(head)+H+D+bytes(data); r=Terf(out); assert r.n==n and all(r.raw(i)==t.raw(i) for i in range(t.n)) and all(r.raw(t.n+i)==b for i,b in enumerate(blobs)); return out
def qkl_items(q):
    """[(kind,file,sub,blob)] for a pack."""
    base,=struct.unpack_from('<I',q.b,8); end=len(q.b); of=sorted(set(e[3] for e in q.ent))+[end-base]; nx=dict(zip(of,of[1:]))
    return [(k,q.files[f],s,q.b[base+o:base+nx[o]],o) for k,f,s,o in q.ent]
def qkl_build(q, items, align):
    """items: (kind,filename,sub,blob,key) in directory order; equal keys share data. Laid out in the original offset order."""
    base,=struct.unpack_from('<I',q.b,8); f0,_=q.ch[b'FILS']; d0,_=q.ch[b'DTLS']
    dt=struct.pack('<4sII',b'DTLS',12+12*len(items),len(items)); pre=q.b[:d0]
    nb=len(pre)+12+12*len(items); nb=up(nb,8); body=bytearray(b'DATA\0\0\0\0'); pos={}
    for it in sorted(items,key=lambda x:x[4]):
        if it[4] in pos: continue
        a=align[it[1]]
        while (nb+len(body))%a: body+=bytes(8-len(body)%8 if len(body)%8 else 8)
        pos[it[4]]=len(body); body+=it[3]
    d=b''.join(struct.pack('<HHII',k,q.files.index(f),s&0xffffffff,pos[key]) for k,f,s,b,key in items)
    out=bytearray(pre+dt+d); out+=bytes(nb-len(out)); struct.pack_into('<I',out,8,nb); return bytes(out+body)
def terf_replace(t, new):
    """Rebuild archive t (Terf) with entries {index: decompressed bytes}; replaced entries are recompressed when that helps."""
    from huff import pack
    A=t.align; out=[]
    for i in range(t.n):
        if i in new:
            b=new[i]; c=pack(b) if t.comp[i][0]==5 else b
            out.append(((5,len(b)),c) if t.comp[i][0]==5 and len(c)<len(b) else ((0,len(b)),b))
        else: out.append((t.comp[i],t.raw(i)))
    return t.rebuild(out)

def comp_append(t, blobs, start=None):
    """Archive t (with a COMP table) plus entries. start: first index to fill (existing empty entries from there on are reused)."""
    from huff import pack as squeeze
    A=t.align; st=t.n if start is None else start; assert all(t.ent[i][1]==0 for i in range(st,t.n)); n=st+len(blobs)
    named='HSH1' in t.ch
    if named: h=t.ch['HSH1'][0]; hs=t.b[h+8:h+0x18]; hsh=[struct.unpack_from('<I',t.b,h+0x18+4*i)[0] for i in range(t.n)]; hsh+=[zlib.crc32(b'S3GEAR%d'%i) for i in range(t.n,n)]; assert len(set(hsh))>=len(hsh)-t.n
    data=bytearray(t.b[t.data:]); data+=bytes(-len(data)%A); ent=list(t.ent[:st]); cmp=list(t.comp[:st]); at={}
    for b in blobs:
        if b not in at:
            c=squeeze(b); k=(5,len(b)) if len(c)<len(b) else (0,len(b)); c=c if k[0] else b; at[b]=((len(data),len(c)),k); data+=c+bytes(-len(c)%A)
        ent.append(at[b][0]); cmp.append(at[b][1])
    chunk=lambda tag,body:tag+struct.pack('<I',up(8+len(body),A))+body+bytes(up(8+len(body),A)-8-len(body))
    head=bytearray(t.b[:t.hdr]); struct.pack_into('<H',head,14,n); struct.pack_into('<I',data,4,len(data)); two=lambda L:b''.join(struct.pack('<II',*x) for x in L)
    out=bytes(head)+(chunk(b'HSH1',hs+struct.pack('<%dI'%n,*hsh)) if named else b'')+chunk(b'DIR1',two(ent))+chunk(b'COMP',two(cmp))+bytes(data); r=Terf(out)
    from huff import unpack
    assert r.n==n and all(r.raw(i)==t.raw(i) for i in range(st)); assert all((unpack(r.raw(st+i),r.comp[st+i][1])[0] if r.comp[st+i][0]==5 else r.raw(st+i))==b for i,b in enumerate(blobs)); return out
