"""Ep06 'The ice just broke': a frozen lake at midday. Snow-covered ice sheet with a jagged hole at the origin,
cracks running out from it, floating shards and a tilting slab, dark teal water, a far shore of pines.
Water surface y=0 (engine water), ice top +ICE_TOP, ice bottom -ICE_BOT. The hero faces +z (towards the near edge)."""
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm
from engine3d.gl import Mat
from engine3d import geo

ICE_TOP, ICE_BOT = .025, .11
def _h(x, z, s):
    return np.sin(x * 1.7 * s + 3.1 * s) * np.cos(z * 1.3 * s + 1.7) * .5 + np.sin((x + z) * 2.9 * s + 5.0) * .3 + np.sin((x - 2 * z) * 5.3 * s) * .2

def hole_r(th):
    """jagged hole outline, radius (m) at angle th (0 = +x, pi/2 = +z, near edge)"""
    th = np.asarray(th, float)
    base = .78 + .08 * np.cos(2 * th) + .07 * np.sin(3 * th + .6) + .05 * np.sin(5 * th + 1.3)
    jag = .045 * np.sign(np.sin(11 * th + .4)) * np.abs(np.sin(11 * th + .4)) ** .3 + .025 * np.sin(23 * th + 2.)
    return base + jag

def snow_y(x, z):
    r = np.hypot(x, z)
    drift = .05 * _h(x * .25, z * .25, 1.0) * np.clip((r - 2.5) / 6, 0, 1) + .012 * _h(x * 3, z * 3, 1.0)
    return ICE_TOP + .02 + drift - .018 * np.exp(-np.maximum(r - .9, 0) * 3)   # snow a little thinner at the broken edge

def ice_mesh(nth=180, rmax=90.):
    th = np.linspace(0, 2 * np.pi, nth + 1)
    hr = hole_r(th)
    k = np.concatenate([np.linspace(0, 1, 14) ** 1.6 * 2.2, 2.2 + np.geomspace(.2, rmax, 30)])
    R = hr[None, :] + k[:, None]
    X = R * np.cos(th)[None, :]; Z = R * np.sin(th)[None, :]; Y = snow_y(X, Z)
    Y[0] = ICE_TOP + .004 + .006 * np.sin(th * 17)     # bare ice lip right at the break
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    TR = geo.grid_faces(nth, len(k) - 1)[:, [0, 2, 1]]
    N = geo.vertex_normals(P, TR, np.tile([0, 1., 0], (len(P), 1)))
    UV = np.stack([X, Z], -1).reshape(-1, 2) * .5
    return geo._pack(P, N, UV, TR)

def cap_mesh(nth=96):
    """the intact sheet over the hole (before it gives way): snow surface out to just past the hole outline"""
    th = np.linspace(0, 2 * np.pi, nth + 1); hr = hole_r(th) + .06
    k = np.linspace(0, 1, 8)
    R = hr[None, :] * k[:, None]; X = R * np.cos(th)[None, :]; Z = R * np.sin(th)[None, :]; Y = snow_y(X, Z) + .002
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); TR = geo.grid_faces(nth, len(k) - 1)[:, [0, 2, 1]]
    N = np.tile([0, 1., 0], (len(P), 1)); UV = np.stack([X, Z], -1).reshape(-1, 2) * .5
    return geo._pack(P, N, UV, TR)

def edge_mesh(nth=180):
    """the broken face of the ice: a wall from the lip down under the water, slightly ragged"""
    th = np.linspace(0, 2 * np.pi, nth + 1); hr = hole_r(th)
    rows = []
    for y, dr in ((ICE_TOP + .004, 0.0), (ICE_TOP - .03, -.012), (-ICE_BOT * .6, .01), (-ICE_BOT, .03)):
        rr = hr + dr + .006 * np.sin(th * 31 + y * 40)
        rows.append(np.stack([rr * np.cos(th), np.full_like(th, y), rr * np.sin(th)], -1))
    P = np.stack(rows, 0).reshape(-1, 3)
    TR = geo.grid_faces(nth, len(rows) - 1)
    N = -np.stack([np.cos(np.tile(th, len(rows))), np.zeros(len(P)), np.sin(np.tile(th, len(rows)))], -1)
    UV = np.stack([np.tile(th, len(rows)) * 3, P[:, 1] * 8], -1)
    return geo._pack(P, N, UV, TR)

def shard_mesh(seed):
    rng = np.random.default_rng(seed); n = rng.integers(5, 8)
    a = np.sort(rng.uniform(0, 2 * np.pi, n)); r = rng.uniform(.6, 1.0, n)
    top = np.stack([r * np.cos(a), np.full(n, .5), r * np.sin(a)], -1); bot = top * [1, -1, 1]
    P = np.concatenate([top, bot, [[0, .5, 0], [0, -.5, 0]]])
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [[2 * n, j, i], [2 * n + 1, n + i, n + j], [i, j, n + j], [i, n + j, n + i]]
    TR = np.array(tris)
    v = P[TR]; fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True)
    Pf = v.reshape(-1, 3); Nf = np.repeat(fn, 3, 0); UV = Pf[:, [0, 2]]
    return np.hstack([Pf, Nf, UV]).astype('f4')

def pine_mesh():
    parts = []
    for i, (y, r, h) in enumerate(((.25, .5, .55), (.55, .42, .5), (.85, .32, .45), (1.1, .2, .4))):
        parts.append(geo.transform(geo.cylinder(r, h, 9, r2=.02), chain(T(0, y, 0))))
    return geo.merge(*parts)

M = dict(
    snow=Mat((.86, .9, .96), .78, wrap=.35),
    ice=Mat((.55, .78, .86), .12, wrap=.3),
    iceDk=Mat((.08, .3, .38), .15, wrap=.25),
    crack=Mat((.05, .2, .27), .25, wrap=.2, shadow=False),
    crackHi=Mat((.55, .85, .95), .2, wrap=.3, shadow=False, emis=(.06, .1, .12)),
    shardTop=Mat((.8, .88, .94), .35, wrap=.35),
    pine=Mat((.02, .055, .04), .9, wrap=.3), pineSnow=Mat((.8, .85, .92), .8, wrap=.4),
    trunk=Mat((.08, .05, .035), .9), bank=Mat((.82, .86, .93), .85, wrap=.4),
    print=Mat((.5, .58, .7), .9, wrap=.4, shadow=False))

def register(R):
    R.mesh('ice6', ice_mesh); R.mesh('cap6', cap_mesh); R.mesh('iceEdge6', edge_mesh)
    for s in range(6): R.mesh(f'shard{s}', lambda s=s: shard_mesh(100 + s))
    R.mesh('pine6', pine_mesh)
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1)); R.mesh('sph', lambda: geo.sphere(1, 28, 18))
    R.mesh('sphLo', lambda: geo.sphere(1, 10, 7)); R.mesh('cyl', lambda: geo.cylinder(1, 1, 16))

def _cracks(seed=7):
    """crack polylines on the ice top, out from the hole edge"""
    rng = np.random.default_rng(seed); out = []
    for k in range(14):
        th = k / 14 * 2 * np.pi + rng.uniform(-.15, .15); r = hole_r(th) - .01
        p = np.array([r * np.cos(th), r * np.sin(th)]); d = np.array([np.cos(th), np.sin(th)])
        L = rng.uniform(1.0, 4.5) * (1.4 if np.sin(th) > .3 else 1.0); seg = []
        while L > 0:
            st = rng.uniform(.12, .35); d = norm(np.r_[d + rng.normal(0, .35, 2), 0])[:2]
            q = p + d * st; seg.append((p, q)); p = q; L -= st
            if rng.random() < .18 and L > .6:   # a branch
                bd = norm(np.r_[d + rng.normal(0, 1.0, 2), 0])[:2]; out.append([(p, p + bd * rng.uniform(.2, .6))])
        out.append(seg)
    return out
CRACKS = _cracks()

def _pines(seed=3):
    rng = np.random.default_rng(seed); out = []
    for i in range(260):
        x = rng.uniform(-90, 90); z = -55 - rng.uniform(0, 25) - 8 * np.sin(x * .05)
        out.append((x, z, rng.uniform(5, 13)))
    for i in range(80):        # a thinner shore to the left, further round
        z = rng.uniform(-60, 10); x = -70 - rng.uniform(0, 20)
        out.append((x, z, rng.uniform(5, 12)))
    return out
PINES = _pines()
def _pines_near(seed=9):
    rng = np.random.default_rng(seed); out = []
    for i in range(160):
        x = rng.uniform(-80, 80); z = 38 + rng.uniform(0, 20) + 5 * np.sin(x * .07)
        out.append((x, z, rng.uniform(6, 14)))
    return out
PINES_NEAR = _pines_near()
SHORE_NEAR_Z = 36.0
def _prints():
    out = []; z = 1.05; k = 0
    while z < 14:
        side = 1 if k % 2 else -1; x = .12 * side + .1 * np.sin(z * .4)
        out.append((x, z, .05 * np.sin(z))); z += .36; k += 1
    return out
PRINTS = _prints()        # his own footprints: from the near shore (+z) to the hole

def static_items(cracks=1.0, grow=1.0, cap=False, prints=True):
    it = [('ice6', np.eye(4), M['snow']), ('iceEdge6', np.eye(4), M['ice'])]
    if cracks > 0:
        for seg in CRACKS:
            nshow = int(np.ceil(grow * len(seg) - 1e-6))
            for i, (a, b) in enumerate(seg[:nshow]):
                c = (a + b) / 2; d = b - a; ln = np.linalg.norm(d); ang = np.arctan2(d[0], d[1])
                y = float(snow_y(c[0], c[1])) + .006; w = .014 * (1 - .06 * i) * cracks
                if w < .004: continue
                it.append(('box', chain(T(c[0], y, c[1]), Ry(ang), S(w, .004, ln + .02)), M['crack']))
                it.append(('box', chain(T(c[0], y + .002, c[1]), Ry(ang), S(w * .35, .004, ln + .01)), M['crackHi']))
    for x, z, h in PINES:
        it.append(('pine6', chain(T(x, -.1, z), S(h * .42, h, h * .42)), M['pine']))
    for x, z, h in PINES_NEAR:
        it.append(('pine6', chain(T(x, -.1, z), S(h * .42, h, h * .42)), M['pine']))
    if cap:      # the sheet before it gives way: snow over the hole
        it.append(('cap6', np.eye(4), M['snow']))
    if prints:
        for x, z, yaw in PRINTS:
            it.append(('sph', chain(T(x, float(snow_y(x, z)) + .004, z), Ry(yaw), S(.06, .012, .135)), M['print']))
    for i in range(40):   # snow banks along both shores
        x = -100 + i * 5.2; z = -52 - 6 * np.sin(x * .05)
        it.append(('sphLo', chain(T(x, 0, z), S(4.5, 1.6, 3.0)), M['bank']))
        it.append(('sphLo', chain(T(x + 2, 0, SHORE_NEAR_Z + 1 + 4 * np.sin(x * .07)), S(4.5, 1.4, 3.0)), M['bank']))
    return it

SHARDS = [  # (x, z, yaw, size, tilt) floating pieces of the broken sheet
    (-.45, -.35, .3, .2, .1), (.5, -.25, 1.2, .16, -.15), (-.55, .2, 2.1, .13, .2), (.25, -.62, .8, .22, .05), (-.15, -.68, 2.6, .12, -.1)]
def edge_chunk(t0, t, at=(0, -.82), yaw=0.0):
    """a piece of the edge that snaps off under his weight at t0 and tips into the water"""
    u = float(np.clip((t - t0) / .45, 0, 1)); fall = u * u * (3 - 2 * u)
    x, z = at; Mx = chain(T(x, .0 - .09 * fall, z), Ry(yaw), Rx(-.9 * fall), S(.3, .055, .2))
    return [('shard3', Mx, M['shardTop'])]

def shard_items(t, slab_tilt=.35):
    it = []
    for i, (x, z, yaw, s, tl) in enumerate(SHARDS):
        bob = .012 * np.sin(t * 1.7 + i * 1.3); rock = .06 * np.sin(t * 1.3 + i)
        Mx = chain(T(x, .01 + bob, z), Ry(yaw), Rx(tl + rock), Rz(rock * .7), S(s, .045, s * .8))
        it.append((f'shard{i}', Mx, M['shardTop']))
    # the slab: a big tilted piece at the right of the hole, one edge under the water
    Mx = chain(T(.62, .02, .1), Ry(.4), Rz(-slab_tilt - .04 * np.sin(t * 1.1)), S(.42, .06, .32))
    it.append(('shard5', Mx, M['ice']))
    return it
