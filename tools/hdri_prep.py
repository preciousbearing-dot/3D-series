"""Turn a Poly Haven .hdr into engine-ready float16 maps: sharp (2048x1024), blurred (256x128, rough reflections),
irradiance (64x32, ambient light). Run with Blender's python: /opt/bpyenv/bin/python tools/hdri_prep.py <in.hdr> <out.npz>"""
import sys, numpy as np, bpy
src, dst = sys.argv[-2], sys.argv[-1]
im = bpy.data.images.load(src); w, h = im.size
px = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1, :, :3]   # top row first
def down(a, f):
    H, W = a.shape[0] // f, a.shape[1] // f
    return a[:H * f, :W * f].reshape(H, f, W, f, 3).mean((1, 3))
def blur(a, r, n=3):
    for _ in range(n):
        k = 2 * r + 1
        p = np.concatenate([a[:, -r:], a, a[:, :r]], 1); c = np.cumsum(p, 1); c = np.concatenate([np.zeros_like(c[:, :1]), c], 1)
        a = (c[:, k:] - c[:, :-k]) / k
        p = np.concatenate([a[:1].repeat(r, 0), a, a[-1:].repeat(r, 0)], 0); c = np.cumsum(p, 0); c = np.concatenate([np.zeros_like(c[:1]), c], 0)
        a = (c[k:] - c[:-k]) / k
    return a
sharp = down(px, w // 2048)
b = blur(down(px, w // 256), 3)
irr = blur(down(px, w // 64), 5, 4)
np.savez_compressed(dst, sharp=sharp.astype('f2'), blur=b.astype('f2'), irr=irr.astype('f2'))
print('saved', dst, sharp.shape, b.shape, irr.shape, float(sharp.mean()))
