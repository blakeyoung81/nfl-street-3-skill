"""Work out the names PCSX2 gives the game's 8-bit textures, straight from the disc."""
import ctypes, struct, os, numpy as np
from mmaptex import info, SW
_h=os.path.dirname(os.path.abspath(__file__)); _o=_h+'/../work/xxh3.dylib'
if not os.path.exists(_o): import subprocess; os.makedirs(_h+'/../work',exist_ok=True); subprocess.run(['cc','-O2','-shared','-fPIC','-o',_o,_h+'/xxh3.c'],check=True)
L=ctypes.CDLL(_o); L.xxh3.restype=ctypes.c_uint64; L.xxh3.argtypes=[ctypes.c_char_p,ctypes.c_size_t]
h=lambda b: L.xxh3(b,len(b))
C32=np.array([[0,1,4,5,8,9,12,13],[2,3,6,7,10,11,14,15]]); C32=np.vstack([C32+16*k for k in range(4)])
def tex(raw,w,hh):
    """raw: swizzled 8-bit data as uploaded (a w/2 x h/2 32-bit picture); hashed block by block in the console's memory order"""
    a=np.frombuffer(raw,'<u4').reshape(hh//2,w//2).reshape(hh//16,8,w//16,8).transpose(0,2,1,3); o=np.zeros((hh//16,w//16,64),'<u4'); o[:,:,C32]=a; return h(o.tobytes())
def name(b,lv=0):
    w,hh,f,z,o=info(b)[lv]; assert f==6; e=struct.unpack_from('<I',b,0x1c)[0]; p=np.frombuffer(b,'<u4',256,e+16)[SW]
    return f'{tex(b[o:o+z],w,hh):x}-{h(p.tobytes()):x}',(w,hh)
