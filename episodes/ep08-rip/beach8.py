"""Ep08 'A rip current has you': a sunny surf beach at midday (Lagos / Gold Coast / Cape Town in December).
Shore runs along x. Dry sand at z < 0, the sea at z > 0, engine water surface y = 0.
A sandbar at z ~ 38 makes the waves break; a gap in it at |x| < RIP_W is the rip channel, where the water the waves
pushed in runs back out to sea (calm-looking, darker, foam streaming out, mushroom head past the bar).
All dressing is procedural: painted sand texture, foam texture, palms, umbrellas, towels, flags, a far skyline."""
import os
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, noise1
from engine3d.gl import Mat
from engine3d import geo

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
RIP_W = 4.5          # half width of the channel (m)
BAR_Z = 38.0         # sandbar crest
HEAD_Z = 52.0        # where the rip spreads into its head
X0, X1, Z0, Z1 = -70.0, 70.0, -48.0, 92.0     # painted texture area

def _fbm(x, z, oct=5, seed=0.0):
    s, a, f = 0.0, .5, 1.0
    for i in range(oct):
        s = s + a * (np.sin(x * f * 1.3 + seed + i * 1.7) * np.cos(z * f * 1.1 - seed * .7 + i * 2.3) * .5
                     + np.sin((x * .7 + z * 1.3) * f + i * 3.1 + seed) * .5)
        f *= 2.03; a *= .5
    return s

def bar_k(x):
    """1 on the sandbar, 0 inside the rip channel (soft edges)"""
    ax = np.abs(np.asarray(x, float))
    return np.clip((ax - RIP_W) / 6.0, 0, 1) ** 1.2

def ground(x, z):
    """sand height at (x, z); the sea floor under water"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    dry = .05 + .055 * np.clip(-z, 0, 22) + .045 * np.clip(-z - 22, 0, 30) + .12 * _fbm(x * .08, z * .08, 3, 1.0) * np.clip(-z / 10, 0, 1)
    wet = -.052 * z
    # sandbar with a gap (the rip channel), plus the channel scoured a little deeper
    bump = np.exp(-((z - BAR_Z) / 9.0) ** 2) * 1.2 * bar_k(x)
    chan = -np.exp(-(x / (RIP_W * 1.8)) ** 2) * np.clip((z - 6) / 14, 0, 1) * np.clip((HEAD_Z + 8 - z) / 14, 0, 1) * .2
    deep = -.03 * np.clip(z - 45, 0, None)
    sea = wet + bump + chan + deep + .015 * _fbm(x * .3, z * .3, 3, 4.0)
    k = np.clip((z + 1.5) / 3.0, 0, 1); k = k * k * (3 - 2 * k)
    return dry * (1 - k) + sea * k

def vnoise(n, cells, seed=0, octaves=5):
    """tileable value noise in [0, 1], n x n, starting at `cells` cells across"""
    rng = np.random.default_rng(seed); out = np.zeros((n, n)); a = 1.0; tot = 0.0
    for o in range(octaves):
        c = cells * 2 ** o; g = rng.random((c, c))
        u = np.arange(n) * c / n; i0 = np.floor(u).astype(int); f = u - i0; f = f * f * (3 - 2 * f); i1 = (i0 + 1) % c; i0 = i0 % c
        r0 = g[i0][:, i0] * (1 - f[None, :]) + g[i0][:, i1] * f[None, :]
        r1 = g[i1][:, i0] * (1 - f[None, :]) + g[i1][:, i1] * f[None, :]
        out += a * (r0 * (1 - f[:, None]) + r1 * f[:, None]); tot += a; a *= .5
    return out / tot

def _srgb2lin(c): c = np.asarray(c, float) / 255.0; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

def sand_tex(n=2048):
    """one painted texture over the whole beach (5.9 cm a texel): dry sand, wet band, ripple marks, footprints, shells"""
    u = np.linspace(X0, X1, n); v = np.linspace(Z0, Z1, n); X, Z = np.meshgrid(u, v)
    h = ground(X, Z); rng = np.random.default_rng(3)
    grain = rng.random((n, n)) * .08 - .04
    dry = np.array([224, 196, 146.]); damp = np.array([186, 150, 104.]); wet = np.array([150, 118, 82.]); floor = np.array([200, 178, 130.])
    wetk = np.clip((.32 - h) / .3, 0, 1)                    # sand gets darker towards the waterline
    col = dry[None, None] * (1 - wetk[..., None]) + damp[None, None] * wetk[..., None]
    lw = np.clip((.06 - h) / .08, 0, 1); col = col * (1 - lw[..., None]) + wet[None, None] * lw[..., None]
    uw = np.clip((-h - .05) / .3, 0, 1); col = col * (1 - uw[..., None]) + floor[None, None] * uw[..., None]
    rip = np.sin(Z * 9 + (vnoise(n, 32, 4, 3) - .5) * 14) * .5 + .5                       # ripple marks in the wet sand
    col *= (1 - .07 * rip * np.clip(wetk + uw, 0, 1))[..., None]
    col *= (1 + .16 * (vnoise(n, 64, 9, 5) - .5) + grain)[..., None]
    dryk = 1 - wetk
    for _ in range(900):                                   # footprints and shells on the dry sand
        x, z = rng.uniform(-45, 45), rng.uniform(-30, -1.5)
        i, j = int((z - Z0) / (Z1 - Z0) * n), int((x - X0) / (X1 - X0) * n)
        r = rng.integers(2, 4)
        if rng.random() < .8: col[i - r:i + r, j - 1:j + 2] *= .86
        else: col[i - 1:i + 1, j - 1:j + 1] = (250, 240, 228)
    col = np.clip(col, 0, 255)
    lin = (_srgb2lin(col) * 255).astype('u1')
    return np.concatenate([lin, np.full((n, n, 1), 255, 'u1')], 2)

def beach_mesh(nx=240, nz=240):
    xs = np.concatenate([np.linspace(X0, -30, 24, endpoint=False), np.linspace(-30, 30, nx), np.linspace(30, X1, 24)[1:]])
    zs = np.concatenate([np.linspace(Z0, -12, 30, endpoint=False), np.linspace(-12, 62, nz), np.linspace(62, Z1, 20)[1:]])
    X, Z = np.meshgrid(xs, zs); Y = ground(X, Z)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    TR = geo.grid_faces(len(xs) - 1, len(zs) - 1)[:, [0, 2, 1]]
    N = geo.vertex_normals(P, TR, np.tile([0, 1., 0], (len(P), 1)))
    UV = np.stack([(X - X0) / (X1 - X0), (Z - Z0) / (Z1 - Z0)], -1).reshape(-1, 2)
    return geo._pack(P, N, UV, TR)

def outer_mesh():
    """plain sea floor and far beach beyond the painted area"""
    xs = np.concatenate([-np.geomspace(500, 60, 12), np.linspace(-60, 60, 30), np.geomspace(60, 500, 12)])
    zs = np.concatenate([np.linspace(-200, -40, 12), np.linspace(-40, 90, 30), np.geomspace(90, 600, 12)])
    X, Z = np.meshgrid(xs, zs); Y = ground(X, Z) - .04
    inside = (X > X0 + 2) & (X < X1 - 2) & (Z > Z0 + 2) & (Z < Z1 - 2)
    Y = np.where(inside, Y - 1.5, Y); Y = np.where(Z > 85, -3.5, Y)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    TR = geo.grid_faces(len(xs) - 1, len(zs) - 1)[:, [0, 2, 1]]
    N = np.tile([0, 1., 0], (len(P), 1)); UV = np.stack([X, Z], -1).reshape(-1, 2) * .1
    return geo._pack(P, N, UV, TR)

def blob_tex(n=256, seed=2):
    """soft-edged cloud of sandy water (sediment), alpha fades to 0 at every edge"""
    u = np.linspace(-1, 1, n); X, Y = np.meshgrid(u, u)
    f = _fbm(X * 3, Y * 3, 4, seed) * .35
    a = np.clip(1 - (X ** 2 + Y ** 2) ** .5 * 1.05 + f, 0, 1) ** 1.3
    rgb = np.full((n, n, 3), 255, 'u1')
    return np.concatenate([rgb, (a * 255).astype('u1')[..., None]], 2)

def tiled_plane(rep_u=40, rep_v=1, nu=48, nv=2):
    m = geo.plane(1, 1, nu, nv); m[:, 6] *= rep_u; m[:, 7] *= rep_v; return m

def foam_tex(n=1024, seed=5):
    """a band of whitewater: u runs along the wave, v across it (v=0 the front). Ragged front, soft tired back,
    lace holes inside; tileable along u only. Alpha in the texture."""
    f = vnoise(n, 4, seed, 6); g = vnoise(n, 16, seed + 1, 4); lace = vnoise(n, 40, seed + 2, 2)
    v = np.linspace(0, 1, n)[:, None]
    front = .06 + .10 * vnoise(n, 7, seed + 3, 3)[:1, :]                 # ragged leading edge, per column
    prof = np.clip((v - front) / .05, 0, 1) * np.clip((1 - v) / .55, 0, 1) ** 1.4
    a = np.clip((f - .25) * 2.4, 0, 1) * (.5 + .5 * g) * (.65 + .35 * np.clip((lace - .4) * 5, 0, 1))
    a = np.clip(a * 1.3 + .25 * prof, 0, 1) * prof
    rgb = np.full((n, n, 3), 250, 'u1')
    return np.concatenate([rgb, (a * 255).astype('u1')[..., None]], 2)

def streak_tex(n=256, seed=8):
    """foam streaks and sediment that the rip drags out: long thin bands along v"""
    rng = np.random.default_rng(seed); x = np.linspace(0, 1, n)
    a = np.zeros((n, n))
    for _ in range(26):
        c = rng.uniform(.05, .95); w = rng.uniform(.004, .02); s, e = sorted(rng.uniform(0, 1, 2))
        band = np.exp(-((x[None, :] - c - .03 * np.sin(x[:, None] * 9 + c * 20)) / w) ** 2)
        a += band * ((x[:, None] > s) & (x[:, None] < e + .3)) * rng.uniform(.3, 1)
    a = np.clip(a, 0, 1) * (np.sin(np.pi * x)[None, :] ** 1.5) * (np.sin(np.pi * x)[:, None] ** .6)
    rgb = np.full((n, n, 3), 240, 'u1')
    return np.concatenate([rgb, (a * 255).astype('u1')[..., None]], 2)

# ------------------------------------------------------------------ materials
SAND = [None]; FOAM = [None]; STREAK = [None]; MURK = [None]
OUTER = Mat((.48, .38, .24), .95, wrap=.3)
SEDIMENT = [None]
ROLLER = Mat((.07, .38, .38), .08, alpha=.78, shadow=False, wrap=.5, emis=(.01, .05, .05))
TRUNK = Mat((.32, .24, .16), .9, wrap=.35); TRUNK_DK = Mat((.2, .14, .09), .9, wrap=.3)
FROND = Mat((.12, .32, .07), .7, wrap=.55); FROND_DK = Mat((.07, .2, .04), .75, wrap=.5); COCO = Mat((.22, .17, .06), .6)
POLE = Mat((.85, .85, .82), .4); FLAGRED = Mat((.75, .04, .03), .7, wrap=.5)
CANOPY = [Mat(c, .7, wrap=.5) for c in ((.8, .06, .05), (.95, .62, .03), (.05, .3, .7), (.9, .35, .02), (.05, .5, .35), (.85, .85, .8))]
TOWEL = [Mat(c, .9, wrap=.4) for c in ((.9, .25, .4), (.1, .5, .8), (.95, .75, .1), (.2, .7, .4), (.8, .4, .1))]
FACADES = [Mat((.55, .6, .66), .3, wrap=.45), Mat((.72, .7, .66), .45, wrap=.45), Mat((.45, .52, .6), .2, wrap=.4)]

def register(R):
    R.mesh('beach8', beach_mesh); R.mesh('outer8', outer_mesh)
    R.mesh('plane1', lambda: geo.plane(1, 1, 48, 2)); R.mesh('frond8', frond_mesh)
    R.mesh('foamU', lambda: tiled_plane(1, 1)); R.mesh('streakU', lambda: tiled_plane(1, 1))
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1)); R.mesh('sph', lambda: geo.sphere(1, 28, 18))
    R.mesh('sphLo', lambda: geo.sphere(1, 10, 7)); R.mesh('cyl', lambda: geo.cylinder(1, 1, 16))
    R.mesh('cyl24', lambda: geo.cylinder(1, 1, 24)); R.mesh('canopy8', lambda: geo.cylinder(1, 1, 24, r2=0.02))
    SAND[0] = Mat((1, 1, 1), .9, wrap=.35, tex=R.texture('sand8', sand_tex()))
    FOAM[0] = Mat((1, 1, 1), .5, wrap=.7, tex=R.texture('foam8', foam_tex()), shadow=False, emis=(.18, .19, .2))
    MURK[0] = Mat((.0, .0, .0), .9, wrap=.6, tex=R.texture('blob8', blob_tex()), shadow=False, emis=(.035, .2, .21))
    SEDIMENT[0] = Mat((.42, .4, .28), .9, wrap=.6, tex=R.texture('blob8', blob_tex()), shadow=False)
    STREAK[0] = Mat((.92, .86, .74), .5, wrap=.7, tex=R.texture('streak8', streak_tex()), shadow=False, emis=(.12, .12, .12))

# ------------------------------------------------------------------ props
def frond_mesh(n=14):
    """one palm leaf: a drooping strip with a centre fold, pinnate edge"""
    t = np.linspace(0, 1, n); w = np.sin(t * np.pi) ** .7 * .34
    rows = []
    for k, s in ((-1, 1), (0, 0), (1, 1)):
        x = t * 2.6; y = -.9 * t ** 2 + .25 * t - (.06 if k == 0 else 0) * 0; z = k * w
        y = y - .08 * s * w * 0 + (-.05 * abs(k) * w * 3)
        rows.append(np.stack([x, y, z], -1))
    P = np.stack(rows, 0).reshape(-1, 3); TR = geo.grid_faces(n - 1, 2)
    N = geo.vertex_normals(P, TR, np.tile([0, 1., 0], (len(P), 1)))
    UV = np.stack([np.tile(t, 3), np.repeat([0, .5, 1], n)], -1)
    return geo._pack(P, N, UV, TR)

def palm(x, z, h=7.0, lean=(.1, .0), seed=0, t=0.0):
    rng = np.random.default_rng(seed); it = []; y0 = float(ground(x, z))
    pts = [np.array([x + lean[0] * h * (u ** 1.6) * 1.6, y0 + h * u, z + lean[1] * h * (u ** 1.6) * 1.6]) for u in np.linspace(0, 1, 9)]
    for i in range(8):
        a, b = pts[i], pts[i + 1]; d = b - a; L = np.linalg.norm(d); r = .2 - .08 * i / 8
        ax = norm(np.cross([0, 1, 0], d)) if abs(d[1]) < L * .999 else np.array([1, 0, 0]); ang = np.arccos(np.clip(d[1] / L, -1, 1))
        Mrot = _axis_rot(ax, ang)
        it.append(('cyl', chain(T(*((a + b) / 2)), Mrot, S(r, L / 2 + .03, r)), TRUNK if i % 2 else TRUNK_DK))
    top = pts[-1]
    for k in range(11):
        yaw = k / 11 * 2 * np.pi + rng.uniform(-.2, .2); pitch = rng.uniform(-.25, .35) + .12 * np.sin(t * 1.3 + k)
        sc = rng.uniform(.85, 1.15)
        it.append(('frond8', chain(T(*top), Ry(yaw), Rz(pitch), S(sc)), FROND if k % 2 else FROND_DK))
    for k in range(4):
        a = k * np.pi / 2 + .4; it.append(('sph', chain(T(*(top + np.array([np.cos(a) * .22, -.25, np.sin(a) * .22]))), S(.13, .15, .13)), COCO))
    return it

def _axis_rot(ax, ang):
    ax = norm(np.asarray(ax, float)); c, s = np.cos(ang), np.sin(ang); x, y, z = ax
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                  [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                  [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4); M[:3, :3] = R; return M

def umbrella(x, z, ci, tilt=.12, yaw=0.0):
    y = float(ground(x, z)); it = []
    it.append(('cyl', chain(T(x, y + 1.1, z), Rz(tilt), S(.03, 1.15, .03)), POLE))
    top = np.array([x - np.sin(tilt) * 2.2, y + 2.2, z])
    it.append(('canopy8', chain(T(*top), Ry(yaw), Rz(tilt), T(0, .05, 0), S(1.25, .32, 1.25)), CANOPY[ci % len(CANOPY)]))
    it.append(('canopy8', chain(T(*top), Ry(yaw + .26), Rz(tilt), T(0, .052, 0), S(1.26, .321, 1.26)), CANOPY[(ci + 5) % len(CANOPY)].but(alpha=1.0)) if ci % 2 else None)
    return [i for i in it if i is not None]

def towel(x, z, ci, yaw=0.0):
    y = float(ground(x, z)); return [('box', chain(T(x, y + .01, z), Ry(yaw), S(.9, .02, 1.8)), TOWEL[ci % len(TOWEL)])]

def flag(x, z, t, col=FLAGRED):
    y = float(ground(x, z)); it = [('cyl', chain(T(x, y + 1.6, z), S(.035, 1.6, .035)), POLE)]
    for i in range(6):
        u = i / 6; wv = .08 * np.sin(t * 6 - u * 5) * u
        it.append(('box', chain(T(x + .12 + u * .9, y + 2.85 + wv * .3, z + wv), Ry(wv * 2), S(.16, .55, .015)), col))
    return it

HILL = Mat((.2, .3, .14), .9, wrap=.5); HILL_DK = Mat((.14, .22, .1), .9, wrap=.5)
def skyline():
    """a far green headland to the left, softened by sea haze (a skyline of plain boxes read as glass pillars)"""
    rng = np.random.default_rng(21); it = []
    for i in range(9):
        x = -230 - i * 14 + rng.uniform(-4, 4); z = -40 + i * 22 + rng.uniform(-6, 6); h = rng.uniform(14, 30); w = rng.uniform(40, 70)
        it.append(('sph', chain(T(x, -2, z), S(w, h, w * .8)), HILL if i % 2 else HILL_DK))
    return it

def surface_foam(t, cx, cz, n=26, seed=6, r=14.0, cam=None):
    """patches of lace foam drifting out with the rip around the hero (close shots: flecks read as dark dots there)"""
    rng = np.random.default_rng(seed); it = []
    for i in range(n):
        x0 = cx + rng.uniform(-r, r); z0 = cz + rng.uniform(-r, r); sz = rng.uniform(.8, 2.4)
        vx, vz = B_flow(x0, z0)
        x = x0 + vx * (t % 30); z = z0 + vz * (t % 30)
        z = cz - r + ((z - (cz - r)) % (2 * r))
        al = rng.uniform(.35, .7); rot = rng.uniform(0, 3.14); sq = rng.uniform(.5, 1.5)
        if cam is not None:                  # a patch right under a lens at the water fills the frame: fade it out near the camera
            d = np.hypot(x - cam[0], z - cam[2]) - sz * .8
            al *= float(np.clip((d - 1.5) / 3.0, 0, 1))
            if al <= .02: continue
        it.append(('plane1', chain(T(x, .16 + .02 * i / n, z), Ry(rot), S(sz, 1, sz * sq)), FOAM[0].but(alpha=al)))
    return it

def static_items(t=0.0, crowd_items=()):
    it = [('beach8', np.eye(4), SAND[0]), ('outer8', np.eye(4), OUTER)]
    rng = np.random.default_rng(12)
    for i in range(18):
        x = -60 + i * 7.3 + rng.uniform(-2, 2); z = rng.uniform(-40, -30)
        it += palm(x, z, h=rng.uniform(6, 9), lean=(rng.uniform(-.12, .12), rng.uniform(.02, .12)), seed=i, t=t)
    for i, (x, z) in enumerate([(-24, -11), (-17, -14), (-9, -12), (6, -13), (13, -10), (21, -15), (29, -12), (-33, -13), (38, -14)]):
        it += umbrella(x, z, i, yaw=i * .7)
        it += towel(x + 1.3, z + 1.2, i, yaw=rng.uniform(-.3, .3))
    it += flag(-7.5, -2.2, t)                 # red flag on the rip: no swimming here
    it += flag(9.0, -2.6, t)
    it += skyline()
    return it

# ------------------------------------------------------------------ waves and the rip, moving with time t
WAVE_DT = 6.5
def _wave_front(age):
    """z of a wave front age s after it broke on the bar; then it reforms and breaks again on the shore"""
    if age < 6.0: return BAR_Z - 1.0 - 34.0 * (1 - np.exp(-age / 3.6)) / (1 - np.exp(-6 / 3.6)), 1.0 - .55 * smooth(seg(age, 1.0, 6.0))
    a2 = age - 6.0
    z = 3.0 - 6.5 * smooth(seg(a2, 0, 2.2)) + 4.0 * smooth(seg(a2, 2.2, 4.5))
    return z, (1.0 - smooth(seg(a2, 2.4, 4.8))) * .9

AVOID = [None]   # (x, z, r): close shots set the camera's spot so no foam band sweeps under the lens
def waves(t, x_span=(-70, 70), avoid=None):
    AVOID[0] = avoid
    it = []; fm = FOAM[0]
    k0 = int(np.floor(t / WAVE_DT))
    for k in range(k0 - 2, k0 + 1):
        t0 = k * WAVE_DT; age = t - t0
        if age < 0 or age > 10.5: continue
        z, a = _wave_front(age)
        if a <= .01: continue
        for side in (-1, 1):                 # two halves: no break over the rip channel past the bar
            gap = RIP_W + 4.0 if z > 20 else (2.0 if z > 8 else 0.0)
            xa, xb = (x_span[0], -gap) if side < 0 else (gap, x_span[1])
            if xb - xa < 1: continue
            depth = 3.0 + 6.0 * smooth(seg(age, 0, 3))
            it.append(_strip(xa, xb, z + depth / 2 - .3, depth, min(.97, a * 1.15), fm, taper_lo=side > 0, taper_hi=side < 0))
            cx = (xa + xb) / 2; L = xb - xa
            if age < 1.3 and z > 20:         # the green lip just before it tumbles
                u = age / 1.3
                it.append(('cyl24', chain(T(cx, .15 + .25 * (1 - u), z - .6), Rz(np.pi / 2), S(.42 * (1 - .5 * u), L / 2, .55)), ROLLER))
        if z < 8:                            # shore break wash: one strip all along
            it.append(_strip(-70, 70, z + 1.3, 2.8, min(.97, a * .7), fm, y=.18 + max(0, -z) * .05))
    return it

def B_flow(x, z): return rip_flow(x, z)

def _strip(xa, xb, zc, depth, alpha, mat, y=.2, n=20, taper_lo=True, taper_hi=True, fade=9.0):
    """a foam band from xa to xb as n instanced pieces whose alpha fades out over `fade` m at the open ends (no hard cut
    where the band stops at the rip channel)"""
    L = (xb - xa) / n; xs = xa + L * (np.arange(n) + .5)
    a = np.ones(n)
    if taper_lo: a *= np.clip((xs - xa) / fade, 0, 1)
    if taper_hi: a *= np.clip((xb - xs) / fade, 0, 1)
    if AVOID[0] is not None:
        ax, az, r = AVOID[0]; d = np.hypot(xs - ax, np.maximum(0, np.abs(zc - az) - depth / 2))
        a *= np.clip((d - r) / 6.0, 0, 1)
    inst = np.zeros((n, 8), 'f4'); inst[:, 0] = xs; inst[:, 1] = y; inst[:, 2] = zc; inst[:, 3] = 1.0; inst[:, 4:7] = 1.0; inst[:, 7] = a
    return ('foamU', S(L * 1.04, 1, depth), mat.but(alpha=alpha), inst)

def rip_flow(x, z):
    """surface current (m/s) seaward up the channel, spreading at the head; feeder currents along the shore"""
    ch = np.exp(-(x / (RIP_W * 1.15)) ** 2)
    vz = 1.1 * ch * np.clip((z + 1) / 6, 0, 1) * np.exp(-np.clip(z - HEAD_Z, 0, None) / 9)
    vx = -np.sign(x) * .35 * np.exp(-((z - 4) / 5) ** 2) * np.clip(np.abs(x) / 12, 0, 1) * np.exp(-np.abs(x) / 25)  # feeders run in along the beach
    vx = vx + np.sign(x) * .5 * np.clip((z - HEAD_Z + 4) / 8, 0, 1) * np.exp(-np.clip(z - HEAD_Z, 0, None) / 12) * (1 - ch * .6)
    return vx, vz

def rip_items(t, n=1400, seed=4, k=1.0, streaks=True, cam_eye=None):
    """foam flecks and sediment carried out by the rip (instanced, advected along rip_flow)"""
    rng = np.random.default_rng(seed); it = []
    life = 28.0
    born = rng.uniform(0, life, n); x0 = rng.normal(0, RIP_W * .55, n); z0 = rng.uniform(-.5, 6, n)
    age = (t + born) % life
    x, z = x0.copy(), z0.copy()
    for s in range(14):                      # simple integration along the flow
        dt = age / 14; vx, vz = rip_flow(x, z); x = x + vx * dt + .15 * np.sin(z * .7 + s) * dt; z = z + vz * dt
    a = np.clip(age / 2, 0, 1) * np.clip((life - age) / 4, 0, 1)
    inst = np.zeros((n, 8), 'f4'); inst[:, 0] = x; inst[:, 1] = .2; inst[:, 2] = z
    if cam_eye is not None:                 # no fleck right in front of a low lens: they read as plates
        d = np.hypot(x - cam_eye[0], z - cam_eye[2]); a = a * np.clip((d - 8.0) / 8.0, 0, 1) * (1 if cam_eye[1] > 6 else .5)
    inst[:, 3] = rng.uniform(.03, .08, n); inst[:, 4:7] = 1.0; inst[:, 7] = a * k
    it.append(('sphLo', chain(S(1.0, .04, 3.5)), Mat((.95, .96, .95), .4, alpha=.5, shadow=False, wrap=.7, emis=(.15, .15, .15)), inst))
    # sediment: wide translucent tongues of sandy water up the channel and in the head
    for j, (z_, w, l, a_) in enumerate(((10, 7.5, 16, .16), (24, 8.5, 18, .18), (40, 10, 18, .17), (56, 20, 16, .14))):
        it.append(('plane1', chain(T(.4 * np.sin(t * .2 + j), .16, z_), Ry(.03 * np.sin(t * .3 + j)), S(w, 1, l)), SEDIMENT[0].but(alpha=a_ * k)))
        if False and streaks: it.append(('streakU', chain(T(.6 * np.sin(t * .17 + j * 2), .17, z_ + ((t * 1.1 + j * 7) % l) - l / 2), S(w * .8, 1, l)), STREAK[0].but(alpha=.2 * k)))
    return it

def murk(x, z, y=-.22, r=9.0, a=.88):
    """a soft turquoise veil just under the surface around the hero: hides the body below the waterline the way
    sunlit sea water does (the engine water alone is too clear at short range)"""
    return [('plane1', chain(T(x, y, z), S(r * 2, 1, r * 2)), MURK[0].but(alpha=a))]

def ripples(t, hero_xz=None):
    """chop in the channel (the engine takes 6 ripple sources): where the rip meets the waves it looks choppy"""
    out = []
    for i in range(4):
        ph = (t * .45 + i * .25) % 1.0
        out.append((np.sin(i * 2.1) * RIP_W * .7, BAR_Z - 4 + i * 3, t - ph * 2.2, .18))
    if hero_xz is not None:
        out.append((hero_xz[0], hero_xz[1], t - (t % 1.1), .12)); out.append((hero_xz[0], hero_xz[1], t - ((t + .55) % 1.1), .1))
    return out

# ------------------------------------------------------------------ light and look: bright midday (rule 16)
SKY = os.path.join(ROOT, 'assets/3d/env/kloofendal_48d_partly_cloudy_puresky.npz')
SUN_PEAK_U, SUN_ELEV = .5947, np.radians(90 - .2334 * 180)
def hdri_rot_for(az):
    """hdriRot that puts the HDRI's sun at azimuth az (radians, atan2(z, x) of the direction TO the sun)"""
    return float((SUN_PEAK_U - .5 - az / (2 * np.pi)) % 1.0)
SUN_AZ = np.radians(55)           # high over the sea and to the right: faces turned to the sea are lit, the beach seen from the sea is lit
SUN_TO = norm(np.array([np.cos(SUN_AZ) * np.cos(SUN_ELEV), np.sin(SUN_ELEV), np.sin(SUN_AZ) * np.cos(SUN_ELEV)]))
ENV = dict(sunDir=tuple(-SUN_TO), sunCol=(3.6, 3.3, 2.9), skyAmb=(.5, .62, .85), groundAmb=(.75, .65, .5),
           fogCol=(.72, .82, .92), fogDens=.0025, shadowRadius=18, envK=.9, waterY=0.0, uwCol=(.03, .32, .34), uwDens=.35,
           hdri=SKY, hdriRot=hdri_rot_for(SUN_AZ), hdriK=.42, hdriBg=1.0, hdriGround=.2, horizFog=.25, skinRim=1.2)
POST = dict(tone='agx', punch=1.05, expo=1.12, bloomThr=1.5, bloomK=.22, vig=.18, grain=.018, ca=.0005, contrast=1.12, sat=1.2,
            gain=(1.02, 1.0, .98), lift=(0, 0, .0), ao=.6, aoR=.4, aoStr=1.1, rays=.0)
WATER = dict(amp=.7, deep=(.0, .07, .085), alpha=.7, micro=.12, reflK=.6, reflect=True)
