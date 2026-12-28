"""Add files to the game's archive. New files go behind the end of the disc image; the index gets new rows and moves there too.
The game reads the index whole at start and searches it row by row, so new rows can simply follow the old ones."""
import struct
S=2048
def add(K,new):
    """K: iso_edit.Iso open for writing. new: {full path with backslashes: bytes}. Only the last 19 letters of a path count."""
    idx=bytearray(K.read('SLUGFEST.CDD')); n,=struct.unpack_from('<I',idx,0x38); base=K.files['SLUGFEST.CDC'][0]
    row={bytes(idx[0x40+28*i:0x40+28*i+20]).split(b'\0')[0]:i for i in range(n)}; idx=idx[:0x40+28*n]; seen=set()
    for p,d in new.items():
        k=p.upper().replace('/','\\')[-19:].encode(); assert k not in seen,k; seen.add(k); at=K.end; K.f.seek(at*S); K.f.write(d+bytes(-len(d)%S)); need=-(-len(d)//S); K.taken.append((at,at+need)); K.end=at+need
        r=k.ljust(20,b'\0')+struct.pack('<II',(at-base)*S,len(d))
        if k in row: idx[0x40+28*row[k]:0x40+28*row[k]+28]=r
        else: idx+=r; n+=1
    size=(K.end-base)*S; struct.pack_into('<II',idx,0x38,n,size); rec=K.files['SLUGFEST.CDC'][2]; K.f.seek(rec+10); K.f.write(struct.pack('<I',size)+struct.pack('>I',size)); K.files['SLUGFEST.CDC'][1]=size
    K.write('SLUGFEST.CDD',bytes(idx)); return n
