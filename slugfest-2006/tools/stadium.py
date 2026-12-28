#!/usr/bin/env python3
"""stadium.py PREFIX OUT.png [ex ey ez tx ty tz fov]   draw a stadium from the disc (PREFIX like CSM_D)"""
import sys; from cdc import *; import rw, numpy as np
from view import render
from PIL import Image
def load(pre, c=None, skip=('LENS','LEN2','FWRK','WTR','BEAM')):
    c = c or Cdc(); tex = {}; ms = []; info = []; code = pre.split('_')[0]
    for k in rw.parse(c.read(pre+'.TXD')):
        for t in k.all(0x15):
            T = rw.texture(t); im = rw.tex_rgba(T)
            if im is not None: tex[T['name'].lower()] = im
    for nm, o, z in c.e:
        b = nm.split('\\')[-1]
        if nm.endswith('.RP2') and '\\'+code+'\\' in nm and not any(x in b for x in skip) and (b.startswith(pre) or '_VAR' in b or '_MOW' in b):
            m = rw.meshes(rw.parse(c.read(nm))); info.append((b, len(m), sum(len(x[6]) for x in m))); ms += m
    return ms, tex, info
if __name__ == '__main__':
    a = sys.argv[1:]; v = list(map(float, a[2:])) or [0,60,140,0,20,-150,70]
    ms, tex, info = load(a[0]); print(info); Image.fromarray(render(ms, tex, v[:3], v[3:6], fov=v[6], size=(960,540))).save(a[1])
