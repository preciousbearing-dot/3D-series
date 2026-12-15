"""Sculpted head, hair cap and eyelid meshes built from a displaced sphere (no Blender).
Head local frame: centre of the skull at origin, +z = face forward, +y up. Units: metres."""
import numpy as np
from engine3d.geo import _pack, grid_faces

HX, HY, HZ = .084, .112, .098
def g(x, s): return np.exp(-(x / s) ** 2)

def unit_dir(u, v):
    return np.stack([np.sin(u) * np.sin(v), np.cos(v), np.cos(u) * np.sin(v)], -1)

def sculpt(d):
    x, y, z = d[..., 0].copy(), d[..., 1].copy(), d[..., 2].copy()
    front = np.clip(z, 0, 1)
    # jaw taper and chin
    low = np.clip(-y, 0, 1)
    x *= 1 - .40 * low ** 1.3 * (.4 + .6 * front)
    z *= np.where(z < 0, 1 - .25 * low, 1.0)
    z += .10 * g(y + .80, .22) * g(x, .35) * front
    x *= 1 + .02 * g(y - .0, .25) - .06 * g(y + .3, .2) * front  # cheek width
    z = np.where(z < 0, z * 1.08, z)  # fuller back of skull
    # eye sockets, brow ridge, cheekbones
    for sx in (1, -1):
        z -= .13 * g(x - sx * .36, .15) * g(y - .10, .11) * front
        z += .045 * g(np.abs(x) - .45, .16) * g(y + .12, .14) * front
    z += .05 * g(y - .29, .07) * g(x, .55) * front
    # nose: bridge -> tip -> base
    prof = np.interp(y, [-.42, -.36, -.26, -.05, .18, .25], [0, .2, .42, .24, .07, 0])
    z += prof * g(x, .10 + .06 * np.clip(-y - .15, 0, 1)) * front
    for sx in (1, -1):  # nostrils wings
        z += .05 * g(x - sx * .11, .06) * g(y + .32, .05) * front
    # lips
    z += .07 * g(x, .22) * g(y + .53, .055) * front + .055 * g(x, .2) * g(y + .63, .05) * front
    z -= .03 * g(x, .25) * g(y + .58, .012) * front
    return np.stack([x * HX, y * HY, z * HZ], -1)

def surface(fn, nu, nv):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, nu + 1), np.linspace(0, 1, nv + 1))
    P = fn(u, v)
    du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0)
    N = np.cross(dv, du)
    c = P - P.reshape(-1, 3).mean(0)
    s = np.sign((N * c).sum(-1, keepdims=True)); s[s == 0] = 1; N = N * s
    nn = np.linalg.norm(N, axis=-1, keepdims=True); N = np.where(nn > 1e-12, N / np.maximum(nn, 1e-12), c / np.maximum(np.linalg.norm(c, axis=-1, keepdims=True), 1e-9))
    UV = np.stack([u / (2 * np.pi), v], -1)
    return _pack(P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), grid_faces(nu, nv))

def head_mesh():
    return surface(lambda u, v: sculpt(unit_dir(u, v * np.pi)), 72, 56)

def hair_mesh(scale=1.07, seed=5):
    rng = np.random.default_rng(seed)
    def fn(u, v):
        front = np.cos(u)  # 1 at face, -1 at back
        tmax = np.pi * (.47 - .10 * np.clip(front, 0, 1) ** 2 + .17 * np.clip(-front, 0, 1) + .04 * (1 - np.abs(front)))
        d = unit_dir(u, v * tmax)
        P = sculpt(d)
        n = 1 + .015 * np.sin(u * 23 + v * 9) * np.sin(v * 31)
        k = scale + .01 * (1 - v)
        return P * (k * n)[..., None] + np.array([0, .004, -.003])
    return surface(fn, 72, 26)

def lid_mesh():
    """Upper eyelid: a spherical cap covering the top of a unit eyeball (radius 1.08)."""
    return surface(lambda u, v: unit_dir(u, v * np.pi * .5) * 1.08, 24, 10)

def surf_point(x, y):
    """Front surface point near unit (x, y) on the sculpted head."""
    z = np.sqrt(max(1 - x * x - y * y, 0.0))
    return sculpt(np.array([x, y, z]))
