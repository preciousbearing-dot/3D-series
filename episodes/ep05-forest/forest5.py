"""Ep05 world (built from the Ep03 forest): night forest on a heightfield, procedural trees (bark + alpha leaf
cards that cast dappled moon shadows), ferns, rocks, logs, fallen-leaf litter, exposed roots and a hole on the
walking line, a stream that runs to a ledge and a waterfall, a ridge to climb, a deer and two searchers."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import numpy as np, sys
sys.path.insert(0, ROOT)
from engine3d import geo
from engine3d.gl import Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm
import tex5 as TX
# ---------------------------------------------------------------- terrain
def _h2(x, z, s):
    return np.sin(x * 1.7 * s + 1.3) * np.sin(z * 1.3 * s + .7) + .5 * np.sin(x * 3.1 * s + z * 2.3 * s + 2.1) + .25 * np.sin(x * 6.7 * s - z * 5.9 * s)
STREAM_X = -9.0; CLIFF_Z = -14.0
def height(x, z):
    x = np.asarray(x, float); z = np.asarray(z, float)
    h = .22 * _h2(x, z, .18) + .08 * _h2(x + 3, z - 5, .6) + .02 * _h2(x, z, 2.3)
    h = h + .015 * (x + 9)                                   # slopes gently down toward the stream
    d = np.abs(x - STREAM_X - .6 * np.sin(z * .25))
    ch = np.clip(1 - (d - 1.0) / 1.4, 0, 1); ch = ch * ch * (3 - 2 * ch)
    h = h * (1 - ch) + (-.62 + .04 * _h2(x, z, 2)) * ch       # channel
    cl = np.clip((CLIFF_Z - z) / .9, 0, 1) * np.clip(1 - (np.abs(x - STREAM_X) - 9) / 3, 0, 1)
    h = h * (1 - cl) - 8.5 * cl ** 1.5 + .4 * cl * _h2(x * 2, z * 2, 1.2)
    rg = np.clip((x - 8.0) / 12.0, 0, 1); h = h + 4.2 * rg * rg * (3 - 2 * rg) + .25 * rg * _h2(x * 1.3, z * 1.1, .9)   # ridge
    # hero hollow: flatten around the sitting tree
    hb = np.exp(-((x) ** 2 + (z + .4) ** 2) / 3.0); h = h * (1 - hb) + .0 * hb
    return h
def terrain_mesh(x0, x1, z0, z1, n):
    xs = np.linspace(x0, x1, n + 1); zs = np.linspace(z0, z1, n + 1); X, Z = np.meshgrid(xs, zs); Y = height(X, Z)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); e = .05
    nx = height(X - e, Z) - height(X + e, Z); nz = height(X, Z - e) - height(X, Z + e)
    N = np.stack([nx, np.full_like(nx, 2 * e), nz], -1).reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True)
    UV = np.stack([X, Z], -1).reshape(-1, 2) * .25
    return geo._pack(P, N, UV, geo.grid_faces(n, n))
# ---------------------------------------------------------------- stream + waterfall
WATER_Y = -.53
def stream_x(z): return STREAM_X + .6 * np.sin(np.asarray(z, float) * .25)
def stream_mesh():
    zs = np.linspace(30, CLIFF_Z + .02, 160); us = np.linspace(-1, 1, 9)
    Z, U = np.meshgrid(zs, us, indexing='ij'); X = stream_x(Z) + U * 1.12
    Y = np.full_like(X, WATER_Y) + .012 * np.sin(Z * 3.1 + U * 2) 
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); N = np.tile([0, 1, 0], (len(P), 1)).astype(float)
    UV = np.stack([U, Z * .3], -1).reshape(-1, 2)
    return geo._pack(P, N, UV, geo.grid_faces(8, 159))
def fall_mesh():
    vs = np.linspace(0, 1, 40); us = np.linspace(-1, 1, 9); V, U = np.meshgrid(vs, us, indexing='ij')
    z0 = CLIFF_Z + .02; zz = z0 - 1.6 * V ** 1.6 - .25 * V; yy = WATER_Y - 8.3 * V ** 1.15
    X = stream_x(z0) + U * (1.0 + .5 * V)
    P = np.stack([X, yy, zz], -1).reshape(-1, 3); N = np.tile([0, .3, 1], (len(P), 1)).astype(float); N /= np.linalg.norm(N[0])
    UV = np.stack([U, V * 4], -1).reshape(-1, 2)
    return geo._pack(P, N, UV, geo.grid_faces(8, 39))
def pool_mesh():
    m = geo.plane(9, 7, 8, 8); m[:, 0] += stream_x(CLIFF_Z); m[:, 1] += -8.45; m[:, 2] += CLIFF_Z - 4.5; return m
# ---------------------------------------------------------------- materials
M = dict(
    ground=Mat((.2, .145, .095), .9, wrap=.25, pat=7, patP=(1.0, .7, 1, 1), pat2=(.08, .1, .05)),
    bank=Mat((.16, .13, .10), .8, wrap=.2, pat=7, patP=(1.6, .4, 1, 1), pat2=(.07, .09, .05)),
    bark=Mat((.17, .125, .085), .9, wrap=.2, pat=8, patP=(1.4, .5, 3.0, 1), pat2=(.07, .10, .045)),
    barkD=Mat((.15, .13, .115), .9, wrap=.2, pat=8, patP=(1.6, .2, 3.2, 1), pat2=(.1, .1, .09)),
    rock=Mat((.15, .15, .145), .8, wrap=.2, pat=9, patP=(2.0, .8, 1, 1), pat2=(.12, .2, .07)),
    stick=Mat((.14, .1, .07), .9, wrap=.3),
    water=Mat((.012, .02, .03), .05, wrap=.1, shadow=False),
    fall=Mat((.25, .3, .36), .3, wrap=.6, emis=(.05, .07, .1), alpha=.55, shadow=False),
    pitM=Mat((.012, .009, .006), 1.0, wrap=.0),
)
def register(R):
    lt = [R.texture('leafA', TX.to_lin(TX.leaves(1))), R.texture('leafB', TX.to_lin(TX.leaves(7, hue=1))), R.texture('fern', TX.to_lin(TX.fern()))]
    M['leafA'] = Mat((1, 1, 1), .7, wrap=.7, tex=lt[0], atest=.5); M['leafB'] = Mat((1, 1, 1), .7, wrap=.7, tex=lt[1], atest=.5)
    M['fern'] = Mat((1, 1, 1), .65, wrap=.75, tex=lt[2], atest=.5)
    lit = R.texture('litter', TX.to_lin(TX.litter()))
    M['litter'] = Mat((1, 1, 1), .85, wrap=.3, tex=lit, atest=.5)
    for i in range(4): R.mesh('litter%d' % i, lambda i=i: litter_mesh(i))
    R.mesh('roots', roots_mesh); R.mesh('pit', pit_mesh)
    R.mesh('terrain', lambda: terrain_mesh(-34, 34, -40, 34, 240))
    R.mesh('rock', rock_mesh); R.mesh('fernM', fern_mesh); R.mesh('bushM', bush_mesh); R.mesh('log', log_mesh)
    R.mesh('torus', lambda: geo.torus(1, .25, 40, 12)); R.mesh('stickM', lambda: geo.cylinder(1, 1, 6)); R.mesh('waterfallLip', lambda: geo.plane(1, 1, 4, 4))
    R.mesh('stream', stream_mesh); R.mesh('fallM', fall_mesh); R.mesh('pool', pool_mesh)
    for i, spec in enumerate(TREES):
        R.mesh('trunk%d' % i, lambda s=spec: tree_mesh(s)[0]); R.mesh('leaves%d' % i, lambda s=spec: tree_mesh(s)[1])
# ---------------------------------------------------------------- trees
TREES = [dict(seed=s, h=h, r=r, crown=c, dead=d) for s, h, r, c, d in
         [(1, 15, .34, 1.0, 0), (2, 13, .27, .9, 0), (3, 17, .42, 1.1, 0), (4, 11, .2, .8, 0), (5, 14, .3, 1.0, 0), (6, 10, .24, .0, 1), (7, 16, .38, 1.0, 0),
          (8, 4.2, .07, 1.0, 0), (9, 5.5, .09, 1.1, 0)]]
UNDER_T = (7, 8)
_tree_cache = {}
def _tube(path, rad, n=14):
    """swept tube along polyline with per-point radius, uv: u around, v along length."""
    P = []; N = []; UV = []; L = 0
    for i, p in enumerate(path):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; d = norm(d)
        a = norm(np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))); b = np.cross(d, a)
        if i: L += np.linalg.norm(path[i] - path[i - 1])
        for k in range(n + 1):
            t = k / n * 2 * np.pi; nn = a * np.cos(t) + b * np.sin(t)
            wob = 1 + .06 * np.sin(t * 5 + i * .7) + .04 * np.sin(t * 9 + i * 1.3)
            P.append(p + nn * rad[i] * wob); N.append(nn); UV.append((k / n, L))
    P, N, UV = map(np.array, (P, N, UV))
    tr = geo.grid_faces(n, len(path) - 1)[:, [0, 2, 1]]
    return geo._pack(P, N, UV, tr)
def tree_mesh(sp):
    key = sp['seed']
    if key in _tree_cache: return _tree_cache[key]
    rng = np.random.default_rng(sp['seed'] * 13 + 5); H, R0 = sp['h'], sp['r']
    ys = np.linspace(-.3, H, 26); lean = rng.normal(0, .025, 2)
    path = np.stack([lean[0] * ys + .15 * np.sin(ys * .4 + rng.uniform(0, 6)), ys, lean[1] * ys + .15 * np.sin(ys * .33 + rng.uniform(0, 6))], -1)
    rad = R0 * (1 - .75 * (ys / H)) + R0 * .9 * np.exp(-np.maximum(ys, 0) / .35)   # root flare
    parts = [_tube(path, rad, 16)]
    # root buttresses
    for k in range(5):
        a = k / 5 * 6.283 + rng.uniform(-.3, .3); d = np.array([np.cos(a), 0, np.sin(a)])
        rp = np.array([d * R0 * .5 + np.array([0, .45, 0]), d * (R0 + .25) + np.array([0, .12, 0]), d * (R0 + .6) + np.array([0, -.02, 0]), d * (R0 + .95) + np.array([0, -.15, 0])])
        parts.append(_tube(rp, np.array([R0 * .5, R0 * .38, R0 * .2, .03]), 8))
    leaf_q = []
    nb = 9 if not sp['dead'] else 6
    for b in range(nb):
        y0 = H * rng.uniform(.42, .92) if not sp['dead'] else H * rng.uniform(.4, .95)
        if H < 7: y0 = H * rng.uniform(.3, .85)
        i0 = int(np.searchsorted(ys, y0)); base = path[min(i0, len(path) - 1)]
        a = rng.uniform(0, 6.283); up = rng.uniform(.35, .8); L = rng.uniform(2.2, 4.2) * (1.1 - y0 / H * .5) * (.45 if H < 7 else 1)
        dr = norm(np.array([np.cos(a), up, np.sin(a)])); m = 7
        bp = np.array([base + dr * L * t + np.array([0, -.25 * np.sin(np.pi * t) * L * .2, 0]) for t in np.linspace(0, 1, m)])
        br = np.linspace(R0 * .42 * (1 - y0 / H * .6), .025, m)
        parts.append(_tube(bp, br, 8))
        # twigs
        for tw in range(3):
            t = rng.uniform(.4, .9); p0 = bp[int(t * (m - 1))]; d2 = norm(dr + rng.normal(0, .6, 3)); l2 = L * .35
            parts.append(_tube(np.array([p0, p0 + d2 * l2 * .5, p0 + d2 * l2]), np.array([.035, .02, .008]), 5))
            if not sp['dead']: leaf_q.append((p0 + d2 * l2 * .7, 1.3))
        if not sp['dead']: leaf_q.append((bp[-1], 1.8)); leaf_q.append((bp[m // 2] + np.array([0, .3, 0]), 1.4))
    if not sp['dead']: leaf_q.append((path[-1], 2.2))
    trunk = geo.merge(*parts)
    lv = []
    quad = geo.quad_xy(1, 1)
    for c, rad_c in leaf_q:
        nq = int(rad_c * 30 * sp['crown'])
        for _ in range(nq):
            p = c + rng.normal(0, 1, 3) * np.array([rad_c, rad_c * .55, rad_c]) * .55
            s = rng.uniform(.7, 1.25)
            Mq = chain(T(*p), Ry(rng.uniform(0, 6.283)), Rx(rng.uniform(-1.3, 1.3)), Rz(rng.uniform(0, 6.283)), S(s))
            q = geo.transform(quad, Mq); nrm = norm(p - c + np.array([0, .4, 0])); q[:, 3:6] = q[:, 3:6] * .3 + nrm * .7   # rounder crown shading
            q[:, 3:6] /= np.linalg.norm(q[:, 3:6], axis=1, keepdims=True); lv.append(q)
    leaves = geo.merge(*lv) if lv else geo.transform(quad, S(.001))
    _tree_cache[key] = (trunk, leaves); return trunk, leaves
# ---------------------------------------------------------------- small things
def rock_mesh():
    s = geo.sphere(1, 22, 14); p = s[:, :3]; rng = np.random.default_rng(3)
    k = np.array([rng.normal(0, 1, 3) for _ in range(6)])
    f = 1 + sum(.12 * np.sin(p @ kk * 2.5 + i) for i, kk in enumerate(k)); p *= f[:, None]; p[:, 1] = np.where(p[:, 1] < -.2, -.2 + (p[:, 1] + .2) * .2, p[:, 1])
    s[:, :3] = p; return s
def fern_mesh():
    rng = np.random.default_rng(9); out = []; q = geo.plane(1, 1, 8, 1)  # along x 0..1 after shift
    for i in range(9):
        m = q.copy(); x = m[:, 0] + .5; w = m[:, 2]
        L = rng.uniform(.55, .85); arch = rng.uniform(.25, .45)
        m[:, 0] = x * L; m[:, 2] = w * .32; m[:, 1] = np.sin(x * np.pi * .65) * arch * L - x * x * .15
        m[:, 3:6] = (0, 1, 0); m[:, 6] = x; m[:, 7] = m[:, 7]
        out.append(geo.transform(m, chain(Ry(i / 9 * 6.283 + rng.uniform(-.2, .2)), Rz(rng.uniform(.0, .25)))))
    return geo.merge(*out)
def bush_mesh():
    rng = np.random.default_rng(4); quad = geo.quad_xy(1, 1); lv = []
    for _ in range(120):
        p = rng.normal(0, 1, 3) * np.array([.55, .35, .55]); p[1] = abs(p[1]) + .15
        q = geo.transform(quad, chain(T(*p), Ry(rng.uniform(0, 6.3)), Rx(rng.uniform(-1, 1)), S(rng.uniform(.35, .55))))
        n = norm(p - np.array([0, -.2, 0])); q[:, 3:6] = q[:, 3:6] * .3 + n * .7; q[:, 3:6] /= np.linalg.norm(q[:, 3:6], axis=1, keepdims=True); lv.append(q)
    return geo.merge(*lv)
def log_mesh():
    path = np.array([[x, .03 * np.sin(x * 2), .05 * np.sin(x * 1.3)] for x in np.linspace(-2, 2, 12)])
    return _tube(path, np.full(12, .22) * (1 - .1 * np.linspace(0, 1, 12)), 12)
def litter_mesh(i):
    """a few flat leaf-litter cards hugging the ground (one rotation per variant; instanced)."""
    rng = np.random.default_rng(40 + i); out = []
    for k in range(3):
        q = geo.plane(1, 1); q = geo.transform(q, chain(T(rng.uniform(-.4, .4), .01 + .004 * k, rng.uniform(-.4, .4)), Ry(rng.uniform(0, 6.283) + i * 1.57), Rx(rng.uniform(-.08, .08)), S(rng.uniform(.7, 1.1))))
        out.append(q)
    return geo.merge(*out)
WALK_Z = -6.0; ROOT_X = 2.6; HOLE = (1.55, -5.75)
def roots_mesh():
    """roots snaking across the walking line (world space, they follow the ground)."""
    rng = np.random.default_rng(12); parts = []
    for k in range(6):
        x0 = ROOT_X + rng.uniform(-1.6, 1.2); a = rng.uniform(-.6, .6) + 1.5708
        xs = np.linspace(-1.4, 1.4, 14); pts = []
        for u in xs:
            x = x0 + np.cos(a) * u + .08 * np.sin(u * 4 + k); z = WALK_Z + np.sin(a) * u + .1 * np.sin(u * 3 + k * 2)
            pts.append((x, float(height(x, z)) + .03 + .05 * max(0, np.sin(u * 2.2 + k)), z))
        r = rng.uniform(.035, .075) * (1 - .4 * np.abs(xs) / 1.4)
        parts.append(_tube(np.array(pts), r, 8))
    return geo.merge(*parts)
def pit_mesh():
    """a dark hole hidden in the litter: a ragged black opening drawn just above the ground (reads as depth at night)."""
    n = 28; m = 6; P = []; N = []; UV = []
    for j in range(m + 1):
        v = j / m
        for i in range(n + 1):
            a = i / n * 2 * np.pi; rr = .42 * (1 - v) * (1 + .12 * np.sin(a * 5) + .06 * np.sin(a * 11))
            x, z = HOLE[0] + np.cos(a) * rr * 1.25, HOLE[1] + np.sin(a) * rr
            P.append((x, float(height(x, z)) + .018, z)); N.append((0, 1, 0)); UV.append((i / n, v))
    P, N, UV = (np.array(P, float), np.array(N, float), np.array(UV, float)); N /= np.linalg.norm(N, axis=1, keepdims=True)
    return geo._pack(P, N, UV, geo.grid_faces(n, m))
# ---------------------------------------------------------------- layout
CLEAR = [(-3.5, 7.5, -7.6, -2.6), (-.5, 3.5, 4.0, 8.5), (-7.5, -1.5, .6, 4.2)]   # x0,x1,z0,z1 kept free of undergrowth for camera moves
def _clear(x, z): return any(a <= x <= b and c <= z <= d for a, b, c, d in CLEAR)
HERO_TREE = (0.0, -1.05)          # trunk the hero sits against (tree type 3)
def _scatter(seed=21):
    rng = np.random.default_rng(seed); pts = []
    while len(pts) < 120:
        x, z = rng.uniform(-32, 32), rng.uniform(-38, 32)
        if abs(x - STREAM_X) < 2.6 or (z < CLIFF_Z + 1.2 and abs(x - STREAM_X) < 11): continue
        if (x ** 2 + (z - 1.5) ** 2) < 2.6 ** 2: continue                 # hero clearing (open toward +z)
        if all((x - a) ** 2 + (z - b) ** 2 > 3.6 ** 2 for a, b, _ in pts): pts.append((x, z, int(rng.integers(0, 7))))
    pts = [(x, z, k if k not in (2, 5) else 0) for x, z, k in pts]
    for i in range(260):   # understory saplings fill the mid-ground
        x, z = rng.uniform(-30, 30), rng.uniform(-36, 30)
        if _clear(x, z): continue
        if abs(x - STREAM_X) < 2.2 or (z < CLIFF_Z + 1.2 and abs(x - STREAM_X) < 11) or (x ** 2 + (z - 2) ** 2) < 3.2 ** 2: continue
        if all((x - a) ** 2 + (z - b) ** 2 > 1.0 for a, b, _ in pts): pts.append((x, z, UNDER_T[i % 2]))
    pts.append((HERO_TREE[0], HERO_TREE[1], 2))
    pts.append((1.6, 6.5, 5))   # dead tree, owl branch, in the gap toward the moon
    return pts
TREE_POS = _scatter()
def _under(seed=5):
    rng = np.random.default_rng(seed); ferns = []; bushes = []; rocks = []; sticks = []; logs = []
    for i in range(520):
        x, z = rng.uniform(-28, 28), rng.uniform(-34, 28)
        if abs(x - STREAM_X) < 1.5 or z < CLIFF_Z + .5 and abs(x - STREAM_X) < 11: continue
        if x * x + (z - .6) ** 2 < 1.3 ** 2 or _clear(x, z): continue
        r = rng.random()
        if r < .55: ferns.append((x, z, rng.uniform(.7, 1.4)))
        elif r < .75: bushes.append((x, z, rng.uniform(.7, 1.5)))
        elif r < .87: rocks.append((x, z, rng.uniform(.12, .55)))
        else: sticks.append((x, z, rng.uniform(0, 6.3), rng.uniform(.4, 1.2)))
    logs = [(2.6, 3.2, .4), (-4.5, 6.0, 1.9), (5.5, -2.0, 2.6), (-2.2, 11.0, .9)]
    # stream-side rocks and ferns along the bank
    for z in np.linspace(-13, 18, 26):
        for sgn in (1, -1):
            xb = STREAM_X + .6 * np.sin(z * .25) + sgn * rng.uniform(1.0, 1.6)
            rocks.append((xb, z + rng.uniform(-.5, .5), rng.uniform(.15, .45)))
            if rng.random() < .6: ferns.append((xb + sgn * rng.uniform(.4, 1.2), z, rng.uniform(.6, 1.1)))
    return ferns, bushes, rocks, sticks, logs
FERNS, BUSHES, ROCKS, STICKS, LOGS = _under()
def _litter(seed=17):
    """leaf-litter cards: dense in the clearing, along the walking line and the stream bank."""
    rng = np.random.default_rng(seed); out = []
    for cx, cz, r, n in ((0, 1.0, 7, 900), (2.0, WALK_Z, 6, 700), (STREAM_X + 1.6, -8, 9, 500), (STREAM_X - 1.6, -8, 9, 300), (10, 6, 7, 500), (0, 10, 12, 700)):
        for _ in range(n):
            a = rng.uniform(0, 6.283); d = r * np.sqrt(rng.uniform(0, 1)); x, z = cx + np.cos(a) * d, cz + np.sin(a) * d
            if abs(x - stream_x(z)) < 1.25 or z < CLIFF_Z + .4: continue
            out.append((x, z, rng.uniform(.55, .95)))
    return out
LITTER = _litter()
def inst(lst, ysh=0.0):
    a = np.zeros((len(lst), 8), 'f4')
    for i, (x, z, s) in enumerate(lst): a[i, :4] = (x, height(x, z) + ysh * s, z, s); a[i, 4:] = (1, 1, 1, 1)
    return a
_STATIC = None
def _segd(x, z, a, b):
    """distance in xz from (x,z) to segment a->b, and how far along it (0..1)."""
    ab = np.array(b, float) - a; L2 = float(ab @ ab) + 1e-9; u = float(np.clip(((x - a[0]) * ab[0] + (z - a[1]) * ab[1]) / L2, 0, 1))
    return float(np.hypot(x - a[0] - u * ab[0], z - a[1] - u * ab[1])), u

def static_items(near=None, rad=60., water=True, noleaf=None, clear=None, cam_y=None):
    """near=(x,z): drop things farther than rad (speed).
    clear=((ex,ez),(sx,sz)): a film-set cheat. Whatever stands between the camera and the subject is pulled out of
    shot (trees within 1.3 m of the sight line, undergrowth within .9 m), and crowns right above a high camera go too."""
    def ok_n(x, z): return near is None or (x - near[0]) ** 2 + (z - near[1]) ** 2 < rad * rad
    def blocked(x, z, r):
        if clear is None: return False
        if np.hypot(x - clear[0][0], z - clear[0][1]) < r + .9: return True
        for tgt in clear[1:]:     # one or more subjects, all seen from the same eye
            d, u = _segd(x, z, np.array(clear[0], float), np.array(tgt, float))
            if d < r and u < .88: return True
        return False
    def ok(x, z, r=.9): return ok_n(x, z) and not blocked(x, z, r)
    it = [('terrain', np.eye(4), M['ground'])]
    if water: it += [('stream', np.eye(4), M['water']), ('fallM', np.eye(4), M['fall']), ('pool', np.eye(4), M['water'])]
    for x, z, k in TREE_POS:
        if not ok(x, z, 1.3): continue
        y = height(x, z); Mt = chain(T(x, y, z), Ry((x * 7.1 + z * 3.3) % 6.283))
        it.append(('trunk%d' % k, Mt, M['barkD'] if TREES[k]['dead'] else M['bark']))
        if k in UNDER_T and near is not None and (x - near[0]) ** 2 + (z - near[1]) ** 2 > 28 ** 2: continue
        if noleaf is not None and (x - noleaf[0]) ** 2 + (z - noleaf[1]) ** 2 < noleaf[2] ** 2: continue
        if clear is not None and (cam_y or 0) > height(x, z) + 2.2 and np.hypot(x - clear[0][0], z - clear[0][1]) < 3.4: continue
        if not TREES[k]['dead']: it.append(('leaves%d' % k, Mt, M['leafA'] if k % 2 else M['leafB']))
    for i in range(4):
        L = [p for j, p in enumerate(LITTER) if j % 4 == i and ok_n(p[0], p[1]) and (near is None or (p[0] - near[0]) ** 2 + (p[1] - near[1]) ** 2 < 22 ** 2)]
        if L: it.append(('litter%d' % i, np.eye(4), M['litter'], inst(L)))
    it.append(('roots', np.eye(4), M['bark'])); it.append(('pit', np.eye(4), M['pitM']))
    f = [p for p in FERNS if ok(p[0], p[1])]; b = [p for p in BUSHES if ok(p[0], p[1])]; r = [p for p in ROCKS if ok(p[0], p[1])]
    it.append(('fernM', np.eye(4), M['fern'], inst(f)))
    it.append(('bushM', np.eye(4), M['leafA'], inst(b, -.05)))
    it.append(('rock', np.eye(4), M['rock'], inst(r, .1)))
    for x, z, a, L in STICKS:
        if ok(x, z): it.append(('stickM', chain(T(x, height(x, z) + .02, z), Ry(a), Rz(1.5708), S(.025, L, .025)), M['stick']))
    for x, z, a in LOGS:
        if ok(x, z): it.append(('log', chain(T(x, height(x, z) + .14, z), Ry(a)), M['bark']))
    return it
# ---------------------------------------------------------------- creatures
def owl_items(P, look=0.0, blink=0.0, mats=None):
    mb = Mat((.30, .24, .18), .9, wrap=.4); mf = Mat((.55, .48, .38), .9, wrap=.4); me = Mat((1, .75, .2), .2, emis=(1.6, 1.0, .25), shadow=False)
    it = [('sph', P @ chain(T(0, .14, 0), S(.11, .16, .1)), mb), ('sph', P @ chain(T(0, .13, .04), S(.085, .12, .07)), mf)]
    H = P @ chain(T(0, .31, 0), Ry(look))
    it += [('sph', H @ S(.09, .08, .085), mb), ('sph', H @ chain(T(0, -.005, .05), S(.072, .06, .04)), mf)]
    for sx in (1, -1):
        it.append(('cone', H @ chain(T(sx * .05, .06, 0), Rz(-sx * .35), S(.022, .07, .022)), mb))
        it.append(('sph', H @ chain(T(sx * .03, .005, .085), S(.017, .017 * (1 - blink) + .001, .01)), me))
        it.append(('sph', P @ chain(T(sx * .03, -.03, .03), S(.012, .03, .012)), Mat((.2, .17, .1), .6)))
    it.append(('cone', H @ chain(T(0, -.02, .085), Rx(1.9), S(.012, .03, .012)), Mat((.25, .22, .15), .5)))
    return it
def deer_items(P, ph=0.0, moving=0.0, head_up=1.0, eyes=1.0):
    """white-tailed doe from overlapping ellipsoids and tapered limbs. P: root on the ground, +z forward.
    ph: walk phase. head_up 1 = alert, 0 = head down sniffing the litter. eyes: eye-shine strength.
    Proportions from a doe: shoulder ~.95 m, chest depth ~.45 m, hock ~.36 m, body ~1.05 m chest to rump."""
    from engine3d import limb as LB
    c = Mat((.38, .245, .14), .82, wrap=.5)          # grey-brown winter coat
    cd = Mat((.27, .17, .1), .82, wrap=.5)           # darker back, top of the tail
    wh = Mat((.82, .79, .73), .85, wrap=.5)          # belly, throat, under the tail, nose band
    dk = Mat((.035, .03, .028), .45)                 # nose, hooves
    ey = Mat((.02, .02, .025), .15, emis=(2.8 * eyes, 3.2 * eyes, 2.0 * eyes), shadow=False)
    ear_in = Mat((.5, .38, .3), .8, wrap=.6)
    R3 = P[:3, :3]
    def w(*q): return (P @ np.array([q[0], q[1], q[2], 1.0]))[:3]
    def E(cen, rad, m, Rl=None):                      # ellipsoid at a local centre, optional local rotation
        RR = R3 if Rl is None else R3 @ Rl
        return LB.ball(w(*cen), 1.0, m, rad[0], rad[1], rad[2], RR)
    it = []
    # body: one smooth lofted torso (deep chest, tucked waist, round rump), then a pale belly and chest
    it += LB.loft('deerTorso', c, P,
                  zc=(-.58, -.52, -.42, -.3, -.16, -.02, .14, .28, .4, .5),
                  ytop=(.83, .92, .965, .975, .94, .925, .94, .965, .93, .84),
                  ybot=(.75, .63, .555, .525, .535, .525, .49, .47, .5, .64),
                  hw=(.03, .1, .145, .155, .142, .135, .142, .148, .125, .05))
    it += E((0, .55, .02), (.075, .032, .2), Mat((.62, .58, .52), .95, wrap=.5))                    # pale belly
    # tail: brown top, white underside flared (alarm flag)
    it += E((0, .87, -.535), (.045, .095, .03), cd, Rx(.5)[:3, :3])
    it += E((0, .85, -.555), (.06, .085, .022), wh, Rx(.5)[:3, :3])
    # neck swings about its base from alert (up and forward) to head down
    hu = float(np.clip(head_up, 0, 1)); a = -1.0 + 2.1 * hu
    nb = np.array([0, .84, .42]); nt = nb + .37 * np.array([0, np.sin(a), np.cos(a)])
    it += LB.limb(w(*(nb + np.array([0, -.08, -.07]))), w(*nt), .12, .072, c)
    fwd = np.array([0, -.5, .87]) * hu + np.array([0, -.97, .25]) * (1 - hu); fwd /= np.linalg.norm(fwd)
    up = np.cross(fwd, np.array([1.0, 0, 0])); up /= np.linalg.norm(up)
    if up[1] < 0: up = -up
    Rh = np.c_[np.array([1.0, 0, 0]), up, fwd]                     # head frame: x right, y up, z along the muzzle
    hc = nt + fwd * .03 + up * .01
    it += E(hc, (.07, .075, .095), c, Rh)                           # skull
    it += E(hc - up * .062 - fwd * .02, (.042, .028, .04), wh, Rh)  # white throat patch under the jaw
    mz = hc + fwd * .165 - up * .015
    it += LB.limb(w(*(hc + fwd * .03)), w(*mz), .06, .03, c)         # muzzle, tapering
    it += E(mz - fwd * .03, (.03, .027, .018), wh, Rh)              # pale band behind the nose
    it += E(mz + fwd * .008, (.026, .021, .02), dk, Rh)              # nose
    for sx in (1, -1):
        it += E(hc + fwd * .035 + up * .03 + np.array([sx * .062, 0, 0]), (.017, .017, .02), ey, Rh)   # eyes
        er = Rh @ Rz(-sx * .7)[:3, :3] @ Rx(-.25)[:3, :3]
        ep = hc - fwd * .03 + up * .07 + np.array([sx * .06, 0, 0]) + er @ np.array([0, .07, 0])
        it += E(ep, (.034, .085, .014), c, er)                      # big ears, cupped forward
        it += E(ep + er @ np.array([0, 0, .006]), (.024, .066, .009), ear_in, er)
    # legs: slim, knee forward on the front legs, hock back on the hind legs; hooves on the ground plane
    legs = (((.06, .7, .3), (.088, .46, .27), (.085, .27, .3), (.083, .065, .31), (.083, 0, .345), 0.0, (.058, .036, .023, .02, .018)),
            ((-.06, .7, .3), (-.088, .46, .27), (-.085, .27, .3), (-.083, .065, .31), (-.083, 0, .345), .5, (.058, .036, .023, .02, .018)),
            ((.06, .72, -.34), (.095, .46, -.22), (.088, .345, -.43), (.083, .065, -.4), (.083, 0, -.365), .5, (.068, .044, .027, .021, .019)),
            ((-.06, .72, -.34), (-.095, .46, -.22), (-.088, .345, -.43), (-.083, .065, -.4), (-.083, 0, -.365), 0.0, (.068, .044, .027, .021, .019)))
    for top, j1, j2, j3, j4, off, rr in legs:
        sw = np.sin(2 * np.pi * (ph + off)) * .3 * moving; lift = max(0., np.cos(2 * np.pi * (ph + off))) * .08 * moving
        t0 = np.array(top); pts = [t0]; cs, sn = np.cos(sw), np.sin(sw)
        for j in (j1, j2, j3, j4):
            d = np.array(j) - t0
            pts.append(t0 + np.array([d[0], d[1] * cs - d[2] * sn, d[1] * sn + d[2] * cs]))
        g = min(p[1] for p in pts[3:])                                # keep the planted hoof on the ground
        for k in (3, 4): pts[k] = pts[k] + np.array([0, lift - (g if lift == 0 else 0), 0])
        pts[2] = pts[2] + np.array([0, lift * .5, 0])
        Wp = np.array([w(*q) for q in pts])
        it += LB.chain_limb(Wp[:4], np.array(rr[:4]), c)
        it += LB.limb(Wp[3], Wp[4], rr[3] * .95, rr[4], dk)           # pastern to hoof, dark
        it += E(pts[4] + np.array([0, .012, -.006]), (.021, .016, .03), dk)
    return it

def searcher_items(P, ph=0.0, moving=1.0, lamp=1.0):
    """a searcher in a dark jacket with a headlamp, smooth limbs; P root at the ground, +z forward. Boots on the ground."""
    from engine3d import limb as LB
    jk = Mat((.12, .2, .32), .75, wrap=.45); hv = Mat((.8, .75, .2), .5, wrap=.4, emis=(.9, .85, .25))   # rescue jacket, reflective tape
    pk = Mat((.25, .08, .05), .8, wrap=.4)
    sk = Mat((.2, .12, .08), .6, wrap=.4); tr = Mat((.05, .05, .06), .85); bt = Mat((.04, .035, .03), .7)
    lampM = Mat((1, 1, 1), .2, emis=(40 * lamp, 38 * lamp, 32 * lamp), shadow=False)
    R3 = P[:3, :3]
    def w(x, y, z): return (P @ np.array([x, y, z, 1.0]))[:3]
    it = LB.limb(w(0, 1.0, 0), w(0, 1.5, .01), .17, .2, jk)                             # torso
    it += LB.ball(w(0, 1.2, 0), 1.0, hv, .195, .03, .158, R3)                             # reflective band
    it += LB.ball(w(0, 1.3, -.17), 1.0, pk, .15, .19, .08, R3)                            # rescue pack
    it += LB.limb(w(0, 1.62, .0), w(0, 1.7, .01), .055, .055, sk)                        # neck
    it += LB.ball(w(0, 1.8, .01), 1.0, sk, .115, .135, .125, R3)                         # head
    it += LB.ball(w(0, 1.86, -.01), 1.0, tr, .123, .095, .13, R3)                        # beanie
    it += LB.ball(w(0, 1.84, .125), 1.0, lampM, .025, .02, .012, R3)
    for sx in (1, -1):
        q = 2 * np.pi * ph + (0 if sx > 0 else np.pi)
        sw = np.sin(q) * .32 * moving; lift = max(0., np.cos(q)) * .09 * moving
        hip = np.array([sx * .1, .95, 0]); ank = np.array([sx * .1, .1 + lift, sw * .5])
        kn = (hip + ank) / 2 + np.array([0, 0, .05 + .05 * lift / .09])
        it += LB.chain_limb(np.array([w(*hip), w(*kn), w(*ank)]), np.array([.095, .075, .058]), tr)
        it += LB.ball(w(*(ank + np.array([0, -.05, .05]))), 1.0, bt, .055, .05, .12, R3)   # boot, sole at y=0
        sh = np.array([sx * .23, 1.5, 0]); el = np.array([sx * .27, 1.22, -sw * .25]); hd = np.array([sx * .27, 1.06, -sw * .4 + .08])
        it += LB.chain_limb(np.array([w(*sh), w(*el), w(*hd)]), np.array([.068, .056, .046]), jk)
        it += LB.ball(w(*(sh * .45 + el * .55)), 1.0, hv, .072, .018, .072, R3)             # arm tape
        it += LB.ball(w(*(kn * .4 + ank * .6)), 1.0, hv, .07, .016, .07, R3)               # leg tape
        it += LB.ball(w(*(hd + np.array([0, -.06, .01]))), 1.0, sk, .04, .055, .035, R3)
    return it

def headlamp(P, power=1.0, pitch=.18):
    pos = (P @ np.r_[0, 1.85, .15, 1])[:3]; d = norm(P[:3, 2] * np.cos(pitch) - np.array([0, 1, 0]) * np.sin(pitch))
    return dict(pos=tuple(pos), col=(9 * power, 8.6 * power, 7.6 * power), radius=26, dir=tuple(d), cone=16), pos, d
