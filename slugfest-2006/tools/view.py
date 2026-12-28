#!/usr/bin/env python3
"""Draw models to a picture. render(meshes, textures, eye, target, up, fov, size) -> array"""
import numpy as np
def render(ms, tex, eye, tgt, up=(0,1,0), fov=60, size=(960,600), bg=(120,170,220), near=1.0):
    W, H = size; eye = np.array(eye, float); f = np.array(tgt, float)-eye; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    s = (W/2)/np.tan(np.radians(fov/2)); Z = np.full((H,W), 1e9); I = np.zeros((H,W,3)); I[:] = bg
    todo = []
    for m in ms:
        nm, tn, mc, p, uv, col, tri = m[:7]
        if len(tri) == 0: continue
        T = tex.get((tn or '').lower()); todo.append((T is not None and (T[...,3] < 250).mean() > .02, T, mc, p, uv, col, tri))
    for a, T, mc, p, uv, col, tri in sorted(todo, key=lambda x: x[0]):
        q = p - eye; X = np.stack([q@r, q@u, q@f], 1); V = X[tri]; ok = (V[:,:,2] > near).all(1); V = V[ok]; t = tri[ok]
        if not len(V): continue
        sx = W/2 + V[:,:,0]/V[:,:,2]*s; sy = H/2 - V[:,:,1]/V[:,:,2]*s; iz = 1/V[:,:,2]
        x0 = np.clip(np.floor(sx.min(1)),0,W).astype(int); x1 = np.clip(np.ceil(sx.max(1))+1,0,W).astype(int); y0 = np.clip(np.floor(sy.min(1)),0,H).astype(int); y1 = np.clip(np.ceil(sy.max(1))+1,0,H).astype(int)
        D = (sx[:,1]-sx[:,0])*(sy[:,2]-sy[:,0])-(sx[:,2]-sx[:,0])*(sy[:,1]-sy[:,0])
        for i in np.nonzero((x1 > x0) & (y1 > y0) & (abs(D) > 1e-6))[0]:
            yy, xx = np.mgrid[y0[i]:y1[i], x0[i]:x1[i]]; xx = xx+.5; yy = yy+.5
            b1 = ((xx-sx[i,0])*(sy[i,2]-sy[i,0])-(sx[i,2]-sx[i,0])*(yy-sy[i,0]))/D[i]; b2 = ((sx[i,1]-sx[i,0])*(yy-sy[i,0])-(xx-sx[i,0])*(sy[i,1]-sy[i,0]))/D[i]; b0 = 1-b1-b2
            w = b0*iz[i,0]+b1*iz[i,1]+b2*iz[i,2]; z = 1/np.maximum(w,1e-9); zs = Z[y0[i]:y1[i], x0[i]:x1[i]]; k = (b0 >= 0)&(b1 >= 0)&(b2 >= 0)&(z < zs)
            if not k.any(): continue
            B = np.stack([b0*iz[i,0], b1*iz[i,1], b2*iz[i,2]], -1)[k]*z[k][:,None]; al = np.ones(len(B)); c = np.full((len(B),3), 255.)*np.array(mc[:3])/255
            if T is not None and uv is not None:
                U = B@uv[t[i]]; h, wd = T.shape[:2]; px = T[(np.floor(U[:,1]*h).astype(int))%h, (np.floor(U[:,0]*wd).astype(int))%wd]; c = px[:,:3]*np.array(mc[:3])/255; al = px[:,3]/255
            if col is not None: g = B@col[t[i]]; c = c*g[:,:3]/(128 if col.max() <= 130 else 255)
            im = I[y0[i]:y1[i], x0[i]:x1[i]]; im[k] = im[k]*(1-al[:,None])+np.minimum(c,255)*al[:,None]; zz = zs[k]; zz[al > .5] = z[k][al > .5]; zs[k] = zz
    return I.astype('u1')
