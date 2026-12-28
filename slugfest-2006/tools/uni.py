#!/usr/bin/env python3
"""Look inside uniform archives.  uni.py sheet WADNAME OUT.png   wad(bytes)->{name:bytes}   pack({name:bytes})->bytes"""
import sys,struct,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent)); import rw,cdc
import numpy as np
from PIL import Image,ImageDraw
def wad(W):
    n,=struct.unpack_from('<I',W); p=4; out={}
    while p<n and p+5<len(W):
        h,l=struct.unpack_from('<IB',W,p); nm=W[p+5:p+5+l].decode('latin1'); z,=struct.unpack_from('<I',W,p+5+l); out[nm]=(h,W[p+9+l:p+9+l+z]); p+=9+l+z
    return out
def texs(d):
    return [(rw.texture(c),c) for t in rw.parse(d) for c in t.kids if c.t==0x15]
def sheet(d,out,w=1300,scale=1):
    X=Y=h=0; S=Image.new('RGB',(w,1400),(200,0,200)); D=ImageDraw.Draw(S)
    for T,c in texs(d):
        a=rw.tex_rgba(T); im=Image.fromarray(a.astype('u1')); im=im.resize((im.width*scale,im.height*scale))
        if X+im.width>w: X=0;Y+=h;h=0
        S.paste(im.convert('RGB'),(X,Y+12)); D.text((X,Y),f"{T['name']} {a.shape[1]}x{a.shape[0]}",fill=(255,255,255)); X+=im.width+6; h=max(h,im.height+16)
    S.crop((0,0,w,Y+h)).save(out)
if __name__=='__main__':
    c=cdc.Cdc(); W=wad(c.read(sys.argv[2])); d=[v for k,(h,v) in W.items() if k.lower().endswith('.txd')][0]
    for T,_ in texs(d): print({k:(v if not hasattr(v,'__len__') or isinstance(v,str) else len(v)) for k,v in T.items()} if isinstance(T,dict) else T)
    sheet(d,sys.argv[3])
