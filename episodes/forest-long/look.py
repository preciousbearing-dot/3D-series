"""Look-dev key stills for the long video 'Could You Survive 3 Days Lost in a Forest?'.
python3 look.py OUTDIR [shot ...] [--size W H]. Reuses Ep05's forest, hero and engine, and upgrades them in place
(see README.md): pines, painted finish, soft fog layers, expressive face (head2), human body (jacket/sleeve/trouser
cloth meshes, boots, neck), cloth pack cover, detailed helicopter, an X of logs."""
import os, sys
ROOT = os.environ.get('SERIES', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))); EP = os.path.join(ROOT, 'episodes', 'ep05-forest')
sys.path[:0] = [EP, os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT]
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine3d.gl import Renderer, Mat
from engine3d import geo
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm
import shots as SH, forest5 as F, hiker5 as HK, fx5 as fx, tex5 as TX
gy = SH.gy; cam = SH.cam; W_ = SH.W

# ------------------------------------------------------------ thicker forest + a bigger rescue clearing
CLR = (1.0, 5.5, 5.6)                 # x, z, radius of the open clearing (the X goes here)
def _thicken(seed=77):
    rng = np.random.default_rng(seed); pts = list(F.TREE_POS)
    pts = [p for p in pts if (p[0] - CLR[0]) ** 2 + (p[1] - CLR[1]) ** 2 > CLR[2] ** 2 or (p[0], p[1]) == F.HERO_TREE]
    tries = 0
    while tries < 9000:
        tries += 1; x, z = rng.uniform(-33, 33), rng.uniform(-39, 33)
        if abs(x - F.stream_x(z)) < 2.4 or (z < F.CLIFF_Z + 1.2 and abs(x - F.STREAM_X) < 11): continue
        if (x - CLR[0]) ** 2 + (z - CLR[1]) ** 2 < (CLR[2] + 1.2) ** 2 or F._clear(x, z): continue
        if (x - 2.0) ** 2 + (z - F.WALK_Z) ** 2 < 3.0 ** 2: continue
        if all((x - a) ** 2 + (z - b) ** 2 > 2.3 ** 2 for a, b, _ in pts):
            pts.append((x, z, int(rng.choice([0, 1, 3, 4, 6, 7, 8, 0, 1]))))
    return pts
F.TREE_POS[:] = _thicken()
# ------------------------------------------------------------ pine trees (layered tiers of needle cards)
PINE_K = []
for _s, _h, _r in ((31, 19, .36), (32, 15, .28), (33, 23, .44), (34, 12.5, .22), (35, 21, .4)):
    F.TREES.append(dict(seed=_s, h=_h, r=_r, crown=1.0, dead=0, pine=1)); PINE_K.append(len(F.TREES) - 1)
_tree_mesh0 = F.tree_mesh
def pine_mesh(sp):
    key = sp['seed']
    if key in F._tree_cache: return F._tree_cache[key]
    rng = np.random.default_rng(sp['seed'] * 7 + 3); H, R0 = sp['h'], sp['r']
    ys = np.linspace(-.3, H, 30); lean = rng.normal(0, .012, 2)
    path = np.stack([lean[0] * ys, ys, lean[1] * ys], -1)
    rad = R0 * (1 - .88 * ys / H) + R0 * .7 * np.exp(-np.maximum(ys, 0) / .3)
    parts = [F._tube(path, rad, 14)]
    quad = geo.quad_xy(1, 1); cards = []
    y0 = H * rng.uniform(.2, .3); Rb = H * .2; y = y0
    while y < H - .2:
        u = (y - y0) / (H - y0); Rl = Rb * (1 - u) ** .9 + .3
        nb = int(5 + 3 * (1 - u)) + int(rng.integers(0, 2)); a0 = rng.uniform(0, 6.283)
        base = np.array([lean[0] * y, y, lean[1] * y])
        for b in range(nb):
            a = a0 + b / nb * 6.283 + rng.uniform(-.3, .3); d = np.array([np.cos(a), 0, np.sin(a)])
            L = Rl * rng.uniform(.75, 1.1); dr = rng.uniform(.2, .45)
            ts = np.linspace(0, 1, 5)
            bp = np.array([base + d * L * t + np.array([0, .12 * L * t - dr * L * t * t, 0]) for t in ts])
            parts.append(F._tube(bp, np.linspace(R0 * .14 * (1 - u) + .02, .008, 5), 5))
            nc = max(4, int(L / .15))
            for kk in range(nc):
                t = (kk + .7) / nc; p = base + d * L * t + np.array([0, .12 * L * t - dr * L * t * t, 0]) + rng.normal(0, .08, 3)
                s = rng.uniform(1.25, 1.75) * (.85 + .5 * min(L, 3) / 3)
                flat = rng.random() < .7
                tilt = (-1.5708 + rng.uniform(-.3, .3) + dr * t) if flat else rng.uniform(-.7, -.2)
                Mq = chain(T(*p), Ry(-a + rng.uniform(-.4, .4)), Rx(tilt), Rz(rng.uniform(-.6, .6)), S(s * 1.35, s, 1))
                q = geo.transform(quad, Mq); nrm = norm(d * .9 + np.array([0, 1.0, 0]))
                q[:, 3:6] = q[:, 3:6] * .25 + nrm * .75; q[:, 3:6] /= np.linalg.norm(q[:, 3:6], axis=1, keepdims=True); cards.append(q)
        y += rng.uniform(.42, .62) * (1 - .3 * u)
    q = geo.transform(quad, chain(T(*path[-1]), Rz(.0), S(.5, 1.1, 1))); cards.append(q)
    q = geo.transform(quad, chain(T(*path[-1]), Ry(1.57), S(.5, 1.1, 1))); cards.append(q)
    out = (geo.merge(*parts), geo.merge(*cards)); F._tree_cache[key] = out; return out
F.tree_mesh = lambda sp: pine_mesh(sp) if sp.get('pine') else _tree_mesh0(sp)

def needle_tex(seed=9, size=512):
    rng = np.random.default_rng(seed); im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cols = [np.array(c) for c in ((30, 62, 46), (24, 50, 40), (44, 78, 50), (36, 70, 58), (54, 86, 48))]
    for i in range(30):
        x0, y0 = rng.uniform(.12, .88) * size, rng.uniform(.15, .85) * size; ang = rng.uniform(0, 6.283); L = rng.uniform(.22, .4) * size
        dx, dy = np.cos(ang), np.sin(ang)
        d.line([(x0 - dx * L / 2, y0 - dy * L / 2), (x0 + dx * L / 2, y0 + dy * L / 2)], fill=(58, 44, 30, 255), width=3)
        base = cols[rng.integers(0, len(cols))]
        for k in range(60):
            t = k / 59 - .5; px, py = x0 + dx * L * t, y0 + dy * L * t
            for sg in (1, -1):
                a2 = ang + sg * rng.uniform(.55, 1.05) + .25; l = rng.uniform(.045, .085) * size * (1 - .5 * abs(t))
                g = rng.uniform(.8, 1.25); col = tuple(int(c) for c in np.clip(base * g, 0, 255)) + (255,)
                d.line([(px, py), (px + np.cos(a2) * l, py + np.sin(a2) * l)], fill=col, width=2)
    return np.asarray(im)
NEEDLE_MAT = [None]

def _repine(seed=123, frac=.6):
    rng = np.random.default_rng(seed); out = []
    for x, z, k in F.TREE_POS:
        if (x, z) != F.HERO_TREE[:2] and k not in F.UNDER_T and not F.TREES[k]['dead'] and rng.random() < frac:
            k = int(rng.choice(PINE_K))
        out.append((x, z, k))
    F.TREE_POS[:] = out
_repine()
# ------------------------------------------------------------ a livelier face: real lids, wet glossy eyes, shaped brows, a mouth that smiles
import hero_rt as HR
from models import seg_cap as _seg
HR.HM['skin'].base = (.2, .082, .045); HR.HM['skin'].wrap = .6; HR.HM['skin'].rough = .45
HR.HM['skinDk'].wrap = .55
FM = dict(eyeW=Mat((.9, .88, .84), .05, wrap=.35), irisO=Mat((.085, .032, .012), .1), irisI=Mat((.30, .13, .04), .08),
          pupil=Mat((.004, .003, .003), .05), hl=Mat((1, 1, 1), .1, emis=(3.2, 3.2, 3.2), shadow=False),
          lash=Mat((.012, .006, .004), .7), wet=Mat((.34, .16, .13), .12, wrap=.4), teeth=Mat((.8, .77, .7), .25, wrap=.4),
          tongue=Mat((.32, .07, .06), .35, wrap=.4), mouth=Mat((.03, .006, .006), .7), lip=Mat((.17, .065, .045), .78, wrap=.5),
          nost=Mat((.06, .02, .01), .8))
def _hemi(up=True):
    m = geo.sphere(1, 48, 32); t = m.reshape(-1, 3, m.shape[1]); y = t[:, :, 1]
    keep = (y.min(1) >= -.02) if up else (y.max(1) <= .02)
    return t[keep].reshape(-1, m.shape[1])
def _P(H, p): return (H @ np.r_[p, 1.0])[:3]
def _curve(H, pts, r, mat, rr=None):
    out = []; W = [_P(H, p) for p in pts]
    for i in range(len(W) - 1): out += _seg(W[i], W[i + 1], r if rr is None else rr[i], mat)
    return out

_RR = [None]; _DYN = [0]
def _crom(P, n=18):
    P = np.asarray(P, float); P2 = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P2) - 2):
        p0, p1, p2, p3 = P2[i - 1], P2[i], P2[i + 1], P2[i + 2]
        for t in np.linspace(0, 1, max(2, n // (len(P) - 1)), endpoint=False):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1]); return np.array(out)
def tube(Wpts, radii, mat, n=18):
    """one smooth tapered tube through world points (no capsule joints): brows, lashes, lips."""
    C = _crom(Wpts, n); r = np.interp(np.linspace(0, 1, len(C)), np.linspace(0, 1, len(radii)), radii) * _HS[0]
    r[0] *= .55; r[-1] *= .55
    _DYN[0] += 1; key = 'dyn%d' % _DYN[0]; _RR[0].mesh(key, lambda C=C, r=r: F._tube(C, r, 10))
    return [(key, np.eye(4), mat)]
def head2(H, pose):
    tilt = pose.get('tilt', 0.0); H = H @ Rz(tilt)
    it = []; HMm = HR.HM; sph = lambda p, s, m, k='sphHi': ('%s' % k, H @ chain(T(*p), S(*s)), m)
    eyes = pose.get('eyes', 'open'); lx, ly = pose.get('look', (0, 0)); br = pose.get('brow', 0.0)
    sm = pose.get('smile', 0.0); mo = pose.get('mouth', 0.0); fr = pose.get('frown', 0.0); rs = pose.get('raise', 0.0)
    it.append(sph((0, .01, 0), (.2, .205, .19), HMm['skin']))
    it.append(sph((0, -.075, .035), (.165, .13, .15), HMm['skin']))
    for sx in (1, -1):
        it.append(sph((sx * .195, -.01, -.005), (.034, .052, .03), HMm['skin'], 'sph'))
        it.append(sph((sx * .19, -.01, .0), (.018, .03, .02), HMm['skinDk'], 'sph'))
        it.append(sph((sx * .092, -.05 + .016 * max(sm, 0), .1 + .025 * max(sm, 0)), (.055, .04, .05), HMm['skin'], 'sph'))           # cheeks lift with a smile
        it.append(sph((sx * .112, -.046 + .012 * max(sm, 0), .148 + .012 * max(sm, 0)), (.028, .012, .008), HMm['blush'], 'sph'))
    it.append(sph((0, -.035, .192), (.027, .023, .03), HMm['skin'], 'sph'))
    it.append(sph((0, .0, .182), (.013, .032, .013), HMm['skin'], 'sph'))                                              # bridge
    for sx in (1, -1): it.append(sph((sx * .012, -.052, .204), (.0065, .004, .004), FM['nost'], 'sphLo'))
    upper = dict(wide=-.95, open=-.55, soft=-.3, shut=.18)[eyes] + pose.get('lid', 0.0)
    lower = .62 - .3 * max(sm, 0) - .12 * (eyes == 'soft')
    for sx in (1, -1):
        ex, ey, ez = sx * .07, .025, .152; sc = (.052, .058, .036)
        it.append(sph((ex, ey, ez), sc, FM['eyeW']))
        ix, iy = ex + lx * .017, ey + ly * .015
        it.append(sph((ix, iy, .184), (.03, .033, .007), FM['irisO'], 'sph'))
        it.append(sph((ix, iy, .1875), (.022, .024, .005), FM['irisI'], 'sph'))
        it.append(sph((ix, iy, .1905), (.0125, .0135, .003), FM['pupil'], 'sph'))
        it.append(sph((ix + .011, iy + .013, .1925), (.0085, .0085, .003), FM['hl'], 'sphLo'))
        it.append(sph((ix - .009, iy - .011, .192), (.004, .004, .002), FM['hl'], 'sphLo'))
        ls = np.array(sc) * np.array([1.025, 1.03, 1.08])
        Mu = H @ chain(T(ex, ey, ez), Rz(sx * (.05 - .1 * br + .08 * fr)), S(*ls), Rx(upper))
        it.append(('lidU', Mu, HMm['skin']))
        Ml = H @ chain(T(ex, ey, ez), Rz(sx * -.05), S(*(ls * np.array([1, .98, .99]))), Rx(lower))
        it.append(('lidL', Ml, HMm['skin']))
        def rim(Mm, a0, a1, n=7): return [(Mm @ np.r_[np.sin(a), 0, np.cos(a), 1])[:3] for a in np.linspace(a0, a1, n)]
        if eyes != 'shut':
            Wr = rim(Mu, -1.25, 1.25); rr = [.004, .0055, .0062, .0064, .0062, .006, .0072]
            if sx < 0: rr = rr[::-1]
            it += tube(Wr, rr, FM['lash'])
            it += _seg(Wr[-1 if sx > 0 else 0], Wr[-1 if sx > 0 else 0] + _P(H, (sx * .012, .009, 0)) - _P(H, (0, 0, 0)), .003, FM['lash'])
            Wl = rim(Ml, -1.1, 1.1, 6)
            it += tube(Wl, [.0024] * 6, FM['wet'])
        else:
            Wr = rim(Mu, -1.2, 1.2)
            it += tube(Wr, [.005] * 7, FM['lash'])
        # brows: thick at the inner end, tapering out; worry lifts the inner end, a frown pulls it down and in
        lift = .03 * rs + (.01 if eyes == 'wide' else 0)
        pts = [(ex - sx * (.05 - .008 * fr), ey + .098 + .034 * br - .022 * fr + lift, .182),
               (ex - sx * .02, ey + .112 + .02 * br - .01 * fr + lift, .19),
               (ex + sx * .015, ey + .114 + .004 * br + lift, .188),
               (ex + sx * .05, ey + .098 - .01 * br + lift * .6, .172)]
        it += tube([_P(H, p) for p in pts], [.0125, .0115, .0095, .0065] if sx > 0 else [.0125, .0115, .0095, .0065], HMm['brow'])
    # mouth
    yc = -.108 + .017 * sm - .004 * mo; z = lambda x: .186 - 2.8 * x * x
    yu, yl = -.1015 + .004 * mo, -.113 - .032 * mo + .006 * max(sm, 0)
    wdt = .036 + .016 * max(sm, 0) + .004 * mo
    yu = yu + (yc + .003 - yu) * max(sm, 0) * .85        # a real smile: the upper lip runs flat to lifted corners (D shape)
    xs = np.linspace(-wdt, wdt, 7)
    up = [(x, yc + (yu - yc) * (1 - (x / wdt) ** 2) ** .6 - .002 * np.cos(x / wdt * 9) * (abs(x) < .012), z(x) + .002) for x in xs]
    lo = [(x, yc + (yl - yc) * (1 - (x / wdt) ** 2) ** .7, z(x) + .001) for x in xs]
    if mo > .08:
        mid = (yu + yl) / 2; hh = (yu - yl) / 2
        it.append(sph((0, mid, .162), (wdt * .92, hh * .95 + .002, .022), FM['mouth'], 'sph'))
        if mo > .18:
            it.append(sph((0, yu - .006, .172), (wdt * (.7 + .15 * max(sm, 0)), .0075, .012), FM['teeth'], 'sph'))
            if mo > .45: it.append(sph((0, yl + .005, .164), (wdt * .55, .006, .012), FM['teeth'], 'sph'))
            it.append(sph((0, yl + .008, .158), (wdt * .6, .009, .016), FM['tongue'], 'sph'))
    it += tube([_P(H, p) for p in up], [.004, .0052, .0058, .0058, .0058, .0052, .004], FM['lip'], 24)
    it += tube([_P(H, p) for p in lo], [.0045, .0066, .0078, .008, .0078, .0066, .0045], FM['lip'], 24)
    for sx in (1, -1): it.append(sph((sx * (wdt + .002), yc - .001, z(wdt) - .002), (.005, .005, .004), HMm['skinDk'], 'sphLo'))   # corner creases
    # hair (as before)
    it.append(sph((0, .06, -.02), (.208, .175, .2), HMm['hair']))
    rng = np.random.default_rng(5)
    for i in range(30):
        a = rng.uniform(-np.pi, np.pi); el = rng.uniform(.3, 1.3)
        if np.cos(a) > .55 and el < .75: continue
        d = np.array([np.sin(a) * np.cos(el), np.sin(el), np.cos(a) * np.cos(el) * .85 - .12]); d /= np.linalg.norm(d)
        base = np.array([0, .06, -.02]) + d * np.array([.19, .16, .18]) * .9
        Fm = np.eye(4); Fm[:3, :3] = HR._yalign(d); Fm[:3, 3] = base
        it.append(('cone', H @ Fm @ S(.04, rng.uniform(.07, .12), .04), HMm['hair']))
    return it
_HS = [1.0]
def head_s(H, pose):
    _HS[0] = float(np.cbrt(abs(np.linalg.det(H[:3, :3]))))
    try: return head2(H, pose)
    finally: _HS[0] = 1.0
HK.head = head_s
# ---------------------------------------------------------------- body v3: a human shape instead of balls and tubes
# Swept cloth meshes with real folds for jacket, sleeves and trousers; adult proportions (smaller head, a neck);
# matte fabric. Replaces parts of hiker5.person by source rewrite so grips, IK and poses stay as they are.
import inspect as _insp
HEAD_S = .7
HK.OM['shell'].rough = .78; HK.OM['shell'].wrap = .5; HK.OM['shell'].base = (.44, .12, .04); HK.OM['shellDk'].base = (.26, .065, .02)
HK.OM['shellDk'].rough = .8; HK.OM['trou'].rough = .92
_BODY_KEYS = {}

def _grid_mesh(P, close_u=True):
    """P: (nv, nu+1, 3) rings along v. Normals from the surface itself so folds shade."""
    du = np.roll(P, -1, 1) - np.roll(P, 1, 1); du[:, 0] = P[:, 1] - P[:, -2]; du[:, -1] = du[:, 0]
    dv = np.gradient(P, axis=0)
    N = np.cross(dv, du); Ln = np.linalg.norm(N, axis=-1, keepdims=True)
    fb = P - P.reshape(-1, 3).mean(0); fb /= np.maximum(np.linalg.norm(fb, axis=-1, keepdims=True), 1e-9)
    N = np.where(Ln > 1e-7, N / np.maximum(Ln, 1e-12), fb)
    N = np.where(np.isfinite(N), N, np.array([0, -1.0, 0]))
    nv, nu1 = P.shape[:2]
    u, v = np.meshgrid(np.linspace(0, 1, nu1), np.linspace(0, 1, nv))
    UV = np.stack([u, v], -1).reshape(-1, 2)
    tr = geo.grid_faces(nu1 - 1, nv - 1)
    return geo._pack(P.reshape(-1, 3), N.reshape(-1, 3), UV, tr)

def _flip(m):
    m = m.copy(); m[:, 3:6] *= -1; t = m.reshape(-1, 3, 8)[:, [0, 2, 1]]; return t.reshape(-1, 8)

def _loft(rows, nu=48, fold=None, ex=2.4):
    """rows: (y, half width, front depth, back depth, z shift). Superellipse sections stacked up y."""
    rows = np.asarray(rows, float); ys = np.linspace(rows[0, 0], rows[-1, 0], 60)
    col = [np.interp(ys, rows[:, 0], rows[:, k]) for k in range(1, 5)]
    t = np.linspace(0, 2 * np.pi, nu + 1)
    c, s = np.cos(t), np.sin(t)
    sc_ = np.sign(c) * np.abs(c) ** (2 / ex); ss = np.sign(s) * np.abs(s) ** (2 / ex)
    P = np.zeros((len(ys), nu + 1, 3))
    for i, y in enumerate(ys):
        a, bf, bb, zs = col[0][i], col[1][i], col[2][i], col[3][i]
        z = np.where(ss > 0, ss * bf, ss * bb)
        f = 1.0 if fold is None else fold(y, t)
        P[i, :, 0] = sc_ * a * f; P[i, :, 1] = y; P[i, :, 2] = z * f + zs
    return P

def _jacket_fold(y, t):
    side = np.abs(np.cos(t)) ** 2
    waist = np.exp(-((y - .12) / .09) ** 2)
    pit = np.exp(-((y - .36) / .05) ** 2) * side
    return (1 + .03 * waist * np.sin(y * 70 + 2.5 * np.sin(t * 3)) * (.4 + side)
              + .025 * pit * np.sin(t * 9) + .012 * np.sin(y * 31 + t * 2))

def jacket_mesh():
    rows = [(-.075, .188, .148, .14, .005), (-.02, .19, .148, .14, 0), (.03, .18, .14, .135, 0), (.1, .172, .135, .128, 0),
            (.2, .182, .145, .13, .005), (.3, .198, .152, .132, .01), (.38, .206, .148, .13, .005), (.43, .2, .135, .12, 0),
            (.47, .175, .115, .11, -.005), (.505, .12, .085, .09, -.01), (.53, .085, .07, .075, -.01)]
    P = _loft(rows, fold=_jacket_fold)
    out = _grid_mesh(P)
    bot = P[0].copy(); cap = np.stack([bot, np.repeat(bot.mean(0, keepdims=True) + [0, .03, 0], len(bot), 0)])
    return geo.merge(out, _flip(_grid_mesh(cap)))

def hips_mesh():
    rows = [(-.17, .15, .12, .125, .0), (-.12, .172, .13, .135, 0), (-.06, .18, .132, .138, 0), (.0, .176, .13, .13, 0), (.06, .168, .125, .122, 0)]
    return _grid_mesh(_loft(rows, fold=lambda y, t: 1 + .008 * np.sin(t * 6 + y * 40)))

def _sweep(C, r, amp, k=55.0, seed=0, n=22):
    """cloth tube along C with radius r; amp (per point) sets how deep the ring folds are."""
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 3)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    t = np.linspace(0, 2 * np.pi, n + 1)
    P = np.zeros((len(C), n + 1, 3)); a0 = None
    for i, p in enumerate(C):
        d = norm(C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)])
        if a0 is None: a0 = norm(np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)))
        a = a0 - d * (a0 @ d)
        if np.linalg.norm(a) < 1e-3: a = np.cross(d, (1, 0, 0) if abs(d[0]) < .9 else (0, 0, 1))
        a = norm(a); a0 = a; b = np.cross(d, a)
        f = 1 + amp[i] * np.sin(L[i] * k + 1.8 * np.sin(t * 2 + ph[0]) + ph[1]) + .5 * amp[i] * np.sin(t * 3 + L[i] * 23 + ph[2])
        P[i] = p + (np.outer(np.cos(t), a) + np.outer(np.sin(t), b)) * (r[i] * f)[:, None]
    return _grid_mesh(P)

def _dyn(mesh_fn, mat):
    _DYN[0] += 1; key = 'body%d' % _DYN[0]; _RR[0].mesh(key, mesh_fn); return [(key, np.eye(4), mat)]

def _path(pts, n):
    return _crom([np.asarray(p, float) for p in pts], n)

def sleeve(B, side, Wsh, el, wr, cd, sc):
    a0 = HK.W(B, (side * .13, .43, -.005)); cuff = wr - cd * .07 * sc
    up = norm(el - Wsh)
    C = _path([a0, Wsh + up * .02, Wsh * .5 + el * .5, el, el * .5 + cuff * .5, cuff], 70)
    s = np.linspace(0, 1, len(C))
    ctrl_s = [0, .2, .4, .52, .75, 1]; ctrl_r = [.06, .062, .052, .047, .049, .045]
    r = np.interp(s, ctrl_s, ctrl_r) * sc
    amp = .025 + .06 * np.exp(-((s - .52) / .08) ** 2) + .05 * np.exp(-((s - .93) / .06) ** 2)
    sd = int(abs(Wsh[0] * 100)) + (side > 0)
    return _dyn(lambda C=C, r=r, amp=amp: _sweep(C, r, amp, 70, sd), HK.OM['shell'])

def trouser(Whp, k, a, sc, seed):
    top = Whp + np.array([0, .08, 0]) * sc
    C = _path([top, Whp, Whp * .5 + k * .5, k, k * .45 + a * .55, a + np.array([0, .06, 0]) * sc], 80)
    s = np.linspace(0, 1, len(C))
    r = np.interp(s, [0, .2, .45, .58, .72, 1], [.084, .084, .074, .06, .062, .056]) * sc
    amp = .015 + .05 * np.exp(-((s - .58) / .07) ** 2) + .07 * np.exp(-((s - .95) / .06) ** 2)
    return _dyn(lambda C=C, r=r, amp=amp: _sweep(C, r, amp, 60, seed), HK.OM['trou'])

def body_extras(B, H, sc):
    it = [('jacket3', B, HK.OM['shell']), ('hips3', B, HK.OM['trou'])]
    # neck into the collar, seams, hem drawcords
    nb = HK.W(B, (0, .47, -.01)); nt = HK.W(H, (0, -.13, -.035))
    it += HK.LB.limb(nb, nt, .056 * sc, .05 * sc, HR.HM['skin'])
    for sx in (1, -1):
        it += tube([HK.W(B, (sx * .1, .5, -.02)), HK.W(B, (sx * .16, .47, -.01)), HK.W(B, (sx * .2, .44, 0))], [.004, .004, .004], HK.OM['shellDk'], 8)
        it += tube([HK.W(B, (sx * .19, -.03, .06)), HK.W(B, (sx * .2, -.07, .07)), HK.W(B, (sx * .195, -.1, .075))], [.004, .004, .004], HK.OM['cord'], 6)
        it.append(('sph', chain(T(*HK.W(B, (sx * .195, -.105, .075))), S(.009 * sc, .014 * sc, .009 * sc)), HK.OM['buckle']))
    return it

def boot_mesh():
    return HK.LB.loft_mesh([-.125, -.09, -.03, .03, .09, .13, .152], [.065, .07, .072, .05, .035, .028, .012],
                           [-.046, -.047, -.047, -.047, -.046, -.044, -.04], [.044, .048, .05, .053, .052, .045, .03], nu=32)
def sole_mesh():
    return HK.LB.loft_mesh([-.135, -.1, 0, .1, .145, .165], [-.036, -.036, -.036, -.036, -.034, -.03],
                           [-.066, -.067, -.066, -.066, -.062, -.05], [.05, .053, .05, .058, .05, .035], nu=28, smooth=2)
def boot_items(F, a, up, sc):
    O = HK.OM; it = [('boot3', F @ S(sc), O['boot']), ('sole3', F @ S(sc), O['sole'])]
    it += HK.LB.limb(a - up * .07 * sc, a + up * .055 * sc, .056 * sc, .06 * sc, O['boot'])
    it.append(('torus', chain(T(*(a + up * .055 * sc)), S(.058 * sc, .05 * sc, .058 * sc)), O['bootDk']))
    for k in range(4):     # laces across the instep
        z = -.04 + k * .035; y = .072 - k * .011
        it += tube([HK.W(F, (-.028 * sc, y * sc, z * sc)), HK.W(F, (0, (y + .004) * sc, (z + .012) * sc)), HK.W(F, (.028 * sc, y * sc, z * sc))], [.004] * 3, O['lace'], 6)
    return it
def flat_strap(pts, w, th, mat, B):
    it = []; fwd = B[:3, 2]
    for p, q in zip(pts[:-1], pts[1:]):
        d = q - p; L = np.linalg.norm(d); d /= L; n = norm(fwd - d * (fwd @ d)); x = np.cross(d, n)
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2] = x * w, d * (L + w * .3), n * th; M[:3, 3] = (p + q) / 2
        it.append(('rbox', M, mat))
    return it

_src = _insp.getsource(HK._person0 if hasattr(HK, '_person0') else HK.person)
_rep = [
    ("    it.append(_sph(B, (0, .25, .005), (.19, .295, .15), O['shell']))\n", "    pass\n"),
    ("        it.append(('sphHi', B @ chain(T(sx * .08, .25, -.005), Rz(sx * .05), S(.128, .3, .148)), O['shell']))\n", ""),
    ("    it.append(_sph(B, (0, -.015, 0), (.196, .062, .156), O['shellDk']))", "    pass"),
    ("    it.append(_sph(B, (0, .03, 0), (.172, .12, .137), O['trou']))\n", ""),
    ("    H = B @ chain(T(0, .76, .01), Ry(hy), Rx(hp)); info['H'] = H\n",
     "    H = B @ chain(T(0, .725, .015), Ry(hy), Rx(hp), S(HEAD_S)); info['H'] = H\n    it += body_extras(B, H, sc)\n"),
    ("        it += LB.limb(Whp, k, .078 * sc, .066 * sc, O['trou']) + LB.limb(k, a, .0635 * sc, .05 * sc, O['trou'])",
     "        it += trouser(Whp, k, a, sc, 3 + side)"),
    ("        it.append(('sph', chain(T(*Wsh), S(.06 * sc)), O['shell']))\n", ""),
    ("    B = P @ chain(Ry(turn), Rx(lean)); info['B'] = B", "    B = P @ chain(Ry(turn), Rx(lean), Rz(pose.get('bend', 0.0))); info['B'] = B"),
    ("        sh = np.array([side * .2, .45, 0])", "        sh = np.array([side * .2, .45, 0]) + np.asarray(pose.get('sh' + key, (0, 0, 0)), float)"),
    ("        it.append(('cyl', chain(T(*(a + np.array([0, -.05, 0]) * sc)), S(.062 * sc, .1 * sc, .062 * sc)), O['boot']))   # ankle cuff\n", ""),
    ("        it.append(('sph', F @ S(.07 * sc, .06 * sc, .135 * sc), O['boot']))\n", "        it += boot_items(F, a, up, sc)\n"),
    ("        it.append(('sph', F @ chain(T(0, .03, .05), S(.045 * sc, .03 * sc, .07 * sc)), O['lace']))\n", ""),
    ("        it.append(('sph', F2 @ S(.074 * sc, .024 * sc, .14 * sc), O['sole']))\n", ""),
    ("            it += LB.chain_limb([top, a, b], [.026 * sc] * 3, O['strap'])", "            it += flat_strap([top, a, b], .05 * sc, .014 * sc, O['strap'], B)"),
    ("T(sx * .085, .34, .128)", "T(sx * .085, .34, .156)"),
    ("        it += LB.limb(Wsh, el, .056 * sc, .049 * sc, O['shell']) + LB.limb(el, wr - cd * .075 * sc, .047 * sc, .04 * sc, O['shell'])",
     "        it += sleeve(B, side, Wsh, el, wr, cd, sc)"),
]
for _a, _b in _rep:
    assert _a in _src, _a[:60]; _src = _src.replace(_a, _b)
_ns = dict(HK.__dict__); _ns.update(HEAD_S=HEAD_S, body_extras=body_extras, trouser=trouser, sleeve=sleeve, boot_items=boot_items, flat_strap=flat_strap)
exec(_src, _ns)
HK._person0 = getattr(HK, '_person0', HK.person)
HK.person = _ns['person']

F.FERNS[:] = [p for p in F.FERNS if (p[0] - CLR[0]) ** 2 + (p[1] - CLR[1]) ** 2 > (CLR[2] - .8) ** 2]
F.BUSHES[:] = [p for p in F.BUSHES if (p[0] - CLR[0]) ** 2 + (p[1] - CLR[1]) ** 2 > (CLR[2] - .5) ** 2]
F.LOGS[:] = [p for p in F.LOGS if (p[0] - CLR[0]) ** 2 + (p[1] - CLR[1]) ** 2 > (CLR[2] + .5) ** 2]
_r = np.random.default_rng(91)
for _ in range(700):   # more undergrowth for a deeper, layered floor
    x, z = _r.uniform(-30, 30), _r.uniform(-36, 30)
    if abs(x - F.stream_x(z)) < 1.6 or (z < F.CLIFF_Z + .5 and abs(x - F.STREAM_X) < 11) or F._clear(x, z): continue
    if (x - CLR[0]) ** 2 + (z - CLR[1]) ** 2 < (CLR[2] + .3) ** 2 or x * x + (z - .6) ** 2 < 1.6 ** 2: continue
    (F.FERNS if _r.random() < .6 else F.BUSHES).append((x, z, _r.uniform(.8, 1.6)))

# ------------------------------------------------------------ grass tufts
def grass_tex(seed=4, size=256):
    rng = np.random.default_rng(seed); im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(140):
        x0 = rng.uniform(.08, .92) * size; h = rng.uniform(.45, .98) * size; lean = rng.normal(0, .18) * size; w = rng.uniform(3, 7)
        g = rng.uniform(.75, 1.25); base = np.array([52, 92, 30]) if rng.random() < .75 else np.array([110, 104, 48])
        n = 8; pts_l = []; pts_r = []
        for k in range(n + 1):
            u = k / n; x = x0 + lean * u * u; y = size - u * h; ww = w * (1 - u) ** .8
            pts_l.append((x - ww, y)); pts_r.append((x + ww, y))
        top = tuple(int(c) for c in np.clip(base * g * 1.35, 0, 255)); bot = tuple(int(c) for c in np.clip(base * g * .55, 0, 255))
        d.polygon(pts_l + pts_r[::-1], fill=top + (255,))
        d.polygon(pts_l[:4] + pts_r[:4][::-1], fill=bot + (255,))
    return np.asarray(im)
def grass_mesh():
    q = geo.quad_xy(1, 1); out = []
    for a in (0, 1.047, 2.094):
        m = geo.transform(q, chain(Ry(a), T(0, .5, 0)))
        m[:, 3:6] = m[:, 3:6] * .25 + np.array([0, .97, 0]); m[:, 3:6] /= np.linalg.norm(m[:, 3:6], axis=1, keepdims=True)
        out.append(m)
    return geo.merge(*out)
def _grass_pts(seed=13):
    rng = np.random.default_rng(seed); out = []
    for cx, cz, r, n in ((CLR[0], CLR[1], CLR[2] + 1.5, 2600), (0.3, 1.5, 3.2, 500), (2.0, F.WALK_Z, 5, 500), (0, 10, 12, 900), (-4, 3, 6, 400), (6, 0, 7, 400)):
        for _ in range(n):
            a = rng.uniform(0, 6.283); d = r * np.sqrt(rng.uniform(0, 1)); x, z = cx + np.cos(a) * d, cz + np.sin(a) * d
            if abs(x - F.stream_x(z)) < 1.3 or z < F.CLIFF_Z + .4: continue
            if (x - F.HOLE[0]) ** 2 + (z - F.HOLE[1]) ** 2 < .6: continue
            out.append((x, z, rng.uniform(.25, .55)))
    return out
GRASS = _grass_pts()

# ------------------------------------------------------------ helicopter (red and white rescue livery)
HM_ = dict(red=Mat((.55, .03, .025), .32, wrap=.25), white=Mat((.82, .82, .8), .35, wrap=.25), dark=Mat((.05, .05, .055), .5),
           glass=Mat((.02, .03, .04), .06, wrap=.1), metal=Mat((.25, .26, .28), .4), black=Mat((.02, .02, .02), .6),
           disc=Mat((.12, .12, .13), .6, alpha=.16, shadow=False, wrap=.5),
           blade=Mat((.04, .04, .045), .5),
           beacon=Mat((1, .1, .05), .3, emis=(30, 2, 1), shadow=False, unlit=True),
           strobe=Mat((1, 1, 1), .3, emis=(40, 40, 40), shadow=False, unlit=True))
def heli(Mh, t=0.0, lights=True):
    s = lambda *a: chain(Mh, *a)
    it = [('sphHi', s(T(0, 0, .1), S(.92, .9, 2.0)), HM_['red']),
          ('sphHi', s(T(0, .32, .15), S(.86, .62, 1.85)), HM_['white']),            # white upper body
          ('sphHi', s(T(0, .18, 1.15), S(.74, .62, .95)), HM_['glass']),            # cockpit glass
          ('rbox', s(T(0, .88, -.35), S(.95, .46, 1.6)), HM_['white']),             # engine housing
          ('rbox', s(T(.47, .95, -.35), S(.05, .12, .9)), HM_['dark']), ('rbox', s(T(-.47, .95, -.35), S(.05, .12, .9)), HM_['dark']),
          ('boomM', s(T(0, .38, -1.4), Rx(-1.5708), S(.36, 4.3, .36)), HM_['red']),
          ('rbox', s(T(0, .95, -5.45), Rx(-.35), S(.09, 1.25, .62)), HM_['red']),     # fin
          ('rbox', s(T(0, .42, -4.9), S(1.5, .07, .36)), HM_['white']),              # stabiliser
          ('cyl', s(T(0, 1.1, -.2), S(.07, .42, .07)), HM_['metal']),                 # mast
          ('sph', s(T(0, 1.52, -.2), S(.16, .09, .16)), HM_['dark'])]
    for sx in (1, -1):    # skids and struts
        it += [('cyl', s(T(sx * .82, -1.12, -1.6), Rx(1.5708), S(.055, 3.3, .055)), HM_['metal']),
               ('cyl', s(T(sx * .82, -1.12, 1.7), Rx(.9), S(.055, .35, .055)), HM_['metal'])]
        for zz in (-.9, .75):
            it.append(('cyl', s(T(sx * .82, -1.12, zz), Rz(sx * .42), S(.045, .95, .045)), HM_['metal']))
    for sx in (1, -1):    # side windows, sliding door seam, white stripe, exhausts
        it += [('rbox', s(T(sx * .82, .28, .35), Ry(sx * .1), S(.03, .38, .55)), HM_['glass']),
               ('rbox', s(T(sx * .86, .05, -.35), S(.012, .62, .02)), HM_['dark']),
               ('rbox', s(T(sx * .86, -.22, -.1), S(.01, .07, 1.7)), HM_['white']),
               ('cyl', s(T(sx * .3, 1.0, -1.05), Rx(-1.2), S(.09, .22, .09)), HM_['dark'])]
    it += [('cyl', s(T(0, 1.15, .4), S(.012, .22, .012)), HM_['dark']),                   # antenna
           ('rbox', s(T(0, -.72, .25), S(.5, .08, .9)), HM_['dark']),                    # belly
           ('sph', s(T(0, -.35, 1.85), S(.08, .06, .04)), Mat((1, .95, .8), .2, emis=(6, 5.6, 4.6), shadow=False))]
    a = t * 38.0
    it.append(('cyl', s(T(0, 1.55, -.2), S(5.6, .015, 5.6)), HM_['disc']))
    for k in range(2):   # tail rotor blades
        it.append(('rbox', s(T(.24, 1.0, -5.5), Rz(1.5708), Ry(a * 1.7 + k * 1.5708), S(.9, .02, .1)), HM_['blade']))
    for k in range(4):
        it.append(('rbox', s(T(0, 1.56, -.2), Ry(a + k * 1.5708), T(2.75, 0, 0), S(5.5, .03, .26)), HM_['blade']))
    it.append(('cyl', s(T(.22, 1.0, -5.5), Rz(1.5708), S(.95, .012, .95)), HM_['disc']))
    if lights:
        it.append(('sph', s(T(0, 1.18, -1.4), S(.07)), HM_['beacon']))
        if (t * 1.3) % 1.0 < .12: it.append(('sph', s(T(0, 1.65, -5.6), S(.07)), HM_['strobe']))
    return it
def heli_root(x, y, z, yaw=0.0, bank=0.0, pitch=0.0): return chain(T(x, y, z), Ry(yaw), Rz(bank), Rx(pitch))

# ------------------------------------------------------------ the log-and-rock X
def x_items():
    cx, cz = CLR[0], CLR[1]; it = []; mat = F.M['bark']
    for a in (.785, -.785):
        y = gy(cx, cz) + .16; it.append(('log', chain(T(cx, y, cz), Ry(a), S(1.05, 1.0, 1.0)), mat))
    for a in (.785, -.785, 2.356, -2.356):
        for k in range(3):
            d = 2.4 + k * .55; x, z = cx + np.cos(a) * d, cz + np.sin(a) * d
            it.append(('rock', chain(T(x, gy(x, z) + .08, z), S(.26 - k * .03)), F.M['rock']))
    return it

# ------------------------------------------------------------ looks
def look_env(kind, t=0.0):
    if kind == 'night':
        return dict(SH.ENV), dict(SH.POST)
    if kind == 'dawn':
        to_sun = norm(np.array([.32, .2, 1.0]))
        e = dict(sunDir=tuple(-to_sun), sunCol=(3.1, 2.35, 1.55), skyAmb=(.30, .34, .46), groundAmb=(.16, .14, .11),
                 fogCol=(.66, .58, .52), fogDens=.008, shadowRadius=26, envK=.5, skyHi=(.30, .45, .72), skyLo=(.95, .78, .62),
                 skyGlow=(1.0, .62, .32), glowK=.9, sunGlow=.9, sunDisc=3.0, horizFog=.55, clouds=.45, cloudCol=(1.0, .78, .62), stars=0.0, waterY=-50.)
        p = dict(tone='agx', punch=1.0, expo=1.25, bloomThr=1.3, bloomK=.45, vig=.3, grain=.02, ca=.0006, contrast=1.14, sat=1.18,
                 gain=(1.03, 1.0, .95), lift=(.01, .008, .01), ao=.8, aoR=.5, aoStr=1.5, rays=1.0, raysLen=.95)
        return e, p
    if kind == 'golden':
        to_sun = norm(np.array([-.9, .32, -.35]))
        e = dict(sunDir=tuple(-to_sun), sunCol=(3.3, 2.5, 1.5), skyAmb=(.32, .4, .56), groundAmb=(.17, .15, .11),
                 fogCol=(.55, .55, .55), fogDens=.008, shadowRadius=24, envK=.5, skyHi=(.25, .42, .72), skyLo=(.85, .78, .66),
                 skyGlow=(.9, .55, .25), glowK=.6, sunGlow=.6, sunDisc=2.0, horizFog=.5, clouds=.5, cloudCol=(.95, .85, .75), stars=0.0, waterY=-50.)
        p = dict(tone='agx', punch=1.0, expo=1.2, bloomThr=1.4, bloomK=.35, vig=.3, grain=.02, ca=.0006, contrast=1.15, sat=1.15,
                 gain=(1.02, 1.0, .96), lift=(.006, .008, .012), ao=.8, aoR=.5, aoStr=1.5, rays=.8, raysLen=.9)
        return e, p
    if kind == 'morning':
        to_sun = norm(np.array([.45, .55, .7]))
        e = dict(sunDir=tuple(-to_sun), sunCol=(3.0, 2.75, 2.35), skyAmb=(.45, .55, .75), groundAmb=(.2, .2, .15),
                 fogCol=(.66, .72, .8), fogDens=.008, shadowRadius=30, envK=.6, skyHi=(.22, .4, .74), skyLo=(.8, .85, .9),
                 skyGlow=(.4, .3, .2), glowK=.3, sunGlow=.4, sunDisc=1.0, horizFog=.5, clouds=.65, cloudCol=(.95, .95, .97), stars=0.0, waterY=-50.)
        p = dict(tone='agx', punch=1.0, expo=1.15, bloomThr=1.5, bloomK=.3, vig=.26, grain=.02, ca=.0006, contrast=1.18, sat=1.15,
                 gain=(1.0, 1.0, 1.0), lift=(.004, .006, .01), ao=.8, aoR=.5, aoStr=1.4, rays=.5, raysLen=.8)
        return e, p
    if kind == 'storm':
        f = storm_flash(t)
        to_moon = norm(np.array([-.4, .5, .9]))
        e = dict(sunDir=tuple(-to_moon), sunCol=tuple(np.array((.22, .24, .5)) * (1 + 6 * f)), skyAmb=tuple(np.array((.05, .045, .11)) * (1 + 4 * f)),
                 groundAmb=(.025, .022, .04), fogCol=tuple(np.array((.10, .09, .22)) * (1 + 3 * f)), fogDens=.02, shadowRadius=26, envK=.6,
                 skyHi=(.07, .06, .2), skyLo=(.3, .22, .48), skyGlow=(.25, .18, .45), glowK=.5, sunGlow=0.0, sunDisc=0.0,
                 horizFog=.6, clouds=1.0, cloudCol=tuple(np.array((.22, .17, .42)) * (1 + 3.5 * f)), stars=0.0, waterY=-50.)
        p = dict(tone='agx', punch=1.0, expo=1.6, bloomThr=1.2, bloomK=.6, vig=.38, grain=.03, ca=.0008, contrast=1.12, sat=1.25,
                 gain=(.95, .95, 1.08), lift=(.006, .004, .016), ao=.8, aoR=.5, aoStr=1.6)
        return e, p
    raise KeyError(kind)
def storm_flash(t): return 1.0 if t > 0 else 0.0

RAIN_MAT = Mat((.75, .78, .9), .2, emis=(.6, .62, .8), alpha=.35, shadow=False, unlit=True)
def rain(c, n=5200, k=1.0, seed=11):
    rng = np.random.default_rng(seed); eye = np.asarray(c['eye'], float); fwd = norm(np.asarray(c['target'], float) - eye)
    ctr = eye + fwd * 7.0; size = np.array([20.0, 12.0, 18.0]); pos = ctr + (rng.uniform(0, 1, (n, 3)) - .5) * size
    inst = np.zeros((n, 8), 'f4'); inst[:, :3] = pos; inst[:, 3] = 1.0; inst[:, 4:8] = 1.0
    return [('box', chain(Rz(-.18), S(.007 * k, .5, .007 * k)), RAIN_MAT, inst)]

def bolt_items(p0, seed=3):
    rng = np.random.default_rng(seed); pts = [np.asarray(p0, float)]; m = Mat((.85, .8, 1), .3, emis=(60, 55, 90), shadow=False, unlit=True); it = []
    for k in range(14):
        q = pts[-1] + np.array([rng.normal(0, 2.2), -rng.uniform(3.0, 4.5), rng.normal(0, 1.2)]); pts.append(q)
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a; L = np.linalg.norm(d); y = d / L; x = norm(np.cross(y, [0, 0, 1])); z = np.cross(x, y)
        Mr = np.eye(4); Mr[:3, 0], Mr[:3, 1], Mr[:3, 2] = x, y, z; Mr[:3, 3] = a
        it.append(('cyl', Mr @ S(.09, L, .09), m))
    return it

# ------------------------------------------------------------ scene helper
def scene(t, c, items, lights, kind, rad=55, noleaf=None, parts=None, keep=None, grass=True, env_x=None, post_x=None, fog_layers=(.12, 1.0)):
    e, p = look_env(kind, t)
    if env_x: e.update(env_x)
    if post_x: p.update(post_x)
    e['shadowCenter'] = tuple(c['target'] * .6 + c['eye'] * .4)
    nr = (c['eye'][0] * .5 + c['target'][0] * .5, c['eye'][2] * .5 + c['target'][2] * .5)
    d = c['target'] - c['eye']; dl = np.linalg.norm(d); subj = c['eye'] + d / max(dl, 1e-6) * min(dl, c['focus'] + .3)
    clr = ((c['eye'][0], c['eye'][2]), (subj[0], subj[2])) if keep is None else keep
    it = F.static_items(near=nr, rad=rad, noleaf=noleaf, water=True, clear=clr, cam_y=c['eye'][1])
    have = set(m for m, *_ in it)   # a pine stripped of its needles reads as a dead tree: drop the whole pine
    it = [x for x in it if not (x[0].startswith('trunk') and x[0][5:].isdigit() and int(x[0][5:]) in PINE_K and 'leaves' + x[0][5:] not in have)]
    pk = set('leaves%d' % k for k in PINE_K)
    it = [(x[0], x[1], NEEDLE_MAT[0]) + tuple(x[3:]) if x[0] in pk else x for x in it]
    if fog_layers: it += fog_sheets(c, e, *fog_layers)
    if grass:
        g = [q for q in GRASS if (q[0] - nr[0]) ** 2 + (q[1] - nr[1]) ** 2 < 30 ** 2]
        it.append(('grassM', np.eye(4), GRASS_MAT[0], F.inst(g)))
    it += list(items)
    sc = dict(time=t, cam=c, env=e, post=p, items=it, lights=lights[:16])
    if parts is not None and len(parts):
        al = parts[(parts[:, 11] == 1) | (parts[:, 11] == 2) | (parts[:, 11] == 3)]; add = parts[parts[:, 11] == 0]
        sc['particles'] = [(al, 'alpha'), (add, 'add')]; sc['partSoft'] = .4
    return sc
GRASS_MAT = [None]

# ------------------------------------------------------------ layered fog sheets (soft bands between tree rows)
def fog_tex(seed=6, W=512, H=256):
    rng = np.random.default_rng(seed); from scipy.ndimage import gaussian_filter
    n = gaussian_filter(rng.random((H, W)), 18, mode='wrap'); n = (n - n.min()) / (n.max() - n.min())
    n2 = gaussian_filter(rng.random((H, W)), 5, mode='wrap'); n2 = (n2 - n2.min()) / (n2.max() - n2.min())
    y = np.linspace(1, 0, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    vert = np.clip(y / .3, 0, 1) * np.clip((1 - y) / .55, 0, 1) ** 1.4      # 0 at the bottom edge, peak low, fades up
    horiz = np.clip(np.minimum(x, 1 - x) / .12, 0, 1)
    a = np.clip(vert * horiz * (.45 + .75 * n) * (.8 + .3 * n2), 0, 1)
    im = np.zeros((H, W, 4), np.uint8); im[..., :3] = 255; im[..., 3] = (a * 255).astype(np.uint8)
    return im
FOG_TEX = [None]
def fog_sheets(c, e, k=.22, hk=1.0, dists=(10, 17, 26, 38)):
    eye = np.asarray(c['eye'], float); f = np.asarray(c['target'], float) - eye; f[1] = 0; f /= max(np.linalg.norm(f), 1e-6)
    col = np.array(e.get('fogCol', (.5, .5, .5)), float); out = []
    for i, dd in enumerate(dists):
        p = eye + f * dd; side = np.cross([0, 1, 0], f)
        for j in (-1, 0, 1):
            q = p + side * j * dd * .9; g = gy(q[0], q[2]); w = dd * 1.15; h = (3.2 + dd * .14) * hk
            yaw = np.arctan2(eye[0] - q[0], eye[2] - q[2])
            m = Mat(tuple(col * (1.0 + .08 * i)), 1.0, alpha=min(.97, k * (.75 + .1 * i)), tex=FOG_TEX[0], unlit=True, shadow=False)
            out.append(('quad', chain(T(q[0], g - .35 + h * .5, q[2]), Ry(yaw), S(w, h, 1)), m))
    return out

# ------------------------------------------------------------ painted finish (Kuwahara filter: flat brush-like patches, kept edges)
def paint(img, r=3, mix=.75):
    from scipy.ndimage import uniform_filter
    a = np.asarray(img, np.float32) / 255.; L = a @ np.array([.3, .59, .11], np.float32)
    k = r + 1; best = None; bestv = None
    for dy in (-r // 2 - 0.0, r // 2 + 0.0):
        pass
    out = np.zeros_like(a); var_min = np.full(L.shape, 1e9, np.float32)
    for oy in (-(k // 2), k // 2):
        for ox in (-(k // 2), k // 2):
            mL = uniform_filter(L, k); mL = np.roll(np.roll(mL, oy, 0), ox, 1)
            vL = uniform_filter(L * L, k); vL = np.roll(np.roll(vL, oy, 0), ox, 1) - mL * mL
            mc = np.stack([np.roll(np.roll(uniform_filter(a[..., ch], k), oy, 0), ox, 1) for ch in range(3)], -1)
            sel = vL < var_min; var_min = np.where(sel, vL, var_min); out[sel] = mc[sel]
    res = a * (1 - mix) + out * mix
    from scipy.ndimage import gaussian_filter
    bl = np.stack([gaussian_filter(res[..., ch], 1.2) for ch in range(3)], -1); res = res + (res - bl) * .55     # crisp the strokes
    return Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8))

def sun_fill(info, c, col=(.9, .7, .5), k=1.0):
    B = info['B'][:3, 3]; v = np.asarray(c['eye'], float) - B; v[1] = 0; v /= max(np.linalg.norm(v), 1e-6)
    side = np.cross([0, 1, 0], v)
    return [dict(pos=tuple(B + v * 2.2 + side * 1.0 + np.array([0, 1.5, 0])), col=tuple(np.array(col) * k), radius=4.5)]

COVER_MAT = Mat((.95, .32, .03), .6, wrap=.55)
def cloth_mesh(nu=16, nv=12):
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    x = u + .03 * np.sin(v * 5); y = -v + .1 * np.sin(np.pi * u) * v - .06 * u * v
    z = .16 * np.sin(u * 7.5 + v * 2.2) * (.3 + v) + .06 * np.sin(v * 8 + u * 3) + .12 * v * v
    P = np.stack([x, y, z], -1); du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0)
    N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    UV = np.stack([u, v], -1).reshape(-1, 2); P = P.reshape(-1, 3); N = N.reshape(-1, 3)
    tr = geo.grid_faces(nu, nv)
    a = geo._pack(P, N, UV, tr); b = geo._pack(P, -N, UV, tr[:, [0, 2, 1]])
    return geo.merge(a, b)
def cloth_between(a, b, drop=.6):
    """the orange pack cover hanging between two points (hands), billowing a little"""
    a, b = np.asarray(a, float), np.asarray(b, float); x = b - a; w = np.linalg.norm(x); x /= w
    y = np.array([0, 1.0, 0]); y = norm(y - x * (x @ y)); z = np.cross(x, y)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x * w, y * drop, z * drop * .8, a
    return [('clothM', M, COVER_MAT)]

def mist_col(t, center, rad, col, k=1.0, hmax=1.8):
    return fx.mist(t, center, rad, None, k=k, moon=1.0, hmax=hmax, col=col)

# ------------------------------------------------------------ shots
def low_cam(face, fwd, hp, ahead=1.3, side=.45, down=.85, fov=64, wf=1.0, ap=.006):
    """low camera in front of him, looking up past his face to the helicopter overhead"""
    fwd = norm(np.array([fwd[0], 0, fwd[2]])); sd = np.array([fwd[2], 0, -fwd[0]])
    ce = face + fwd * ahead + sd * side + np.array([0, -down, 0])
    uf, uh = norm(face - ce), norm(hp - ce); d = norm(uf * wf + uh)
    ang = lambda u: np.degrees(np.arccos(np.clip(u @ d, -1, 1)))
    print('  low_cam: face %.0f deg, heli %.0f deg off centre (half fov %.0f)' % (ang(uf), ang(uh), fov / 2))
    return cam(ce, ce + d * 6, fov=fov, ap=ap, focus=float(np.linalg.norm(face - ce)))

def cover_item(info, P):
    """the orange pack cover held up in the right hand, flying out like a flag"""
    tips = np.array(info['handR']['tips']); g = tips.mean(0)
    x = info['B'][:3, 0]
    return cloth_between(g, g + x * .75 + np.array([0, -.15, 0]), .5)

def shot_dawn(t=0.3):
    """DAY 3 · 8:40 AM. The hook: he stands in the clearing and watches the helicopter pass over and keep going."""
    P = HK.root(CLR[0] - .6, gy(CLR[0] - .6, CLR[1] - 1.2) + HK.STAND_Y, CLR[1] - 1.2, .35)
    p = HK.P_(HK.STAND, head=(.15, .55), look=(.1, .6), eyes='wide', brow=.7, mouth=.25, smile=.25, tilt=.07,
              handR=(.27, -.03, .1), elbowR=(.5, .2, -.3), curlR=.6)
    it, info = HK.person(P, p)
    fw = np.array([np.sin(.35), 0, np.cos(.35)]); face = info['face']
    hp = np.array([CLR[0] + 1.2, 19.5, CLR[1] + 15]); it += heli(heli_root(*hp, yaw=1.75, bank=-.22, pitch=.1), t)
    c = cam(face + np.array([-2.4, -1.0, -4.0]), np.array([CLR[0] + 1.5, 12.5, CLR[1] + 15]), fov=56, ap=.01, focus=4.6)
    L = sun_fill(info, c, (1.0, .72, .5), .9)
    parts = mist_col(t, (CLR[0], 0, CLR[1] + 12), 24, (.8, .64, .5), k=.35, hmax=2.2)
    return scene(t, c, it, L, 'dawn', parts=parts, noleaf=(CLR[0] + 1.5, CLR[1] + 10, 7), fog_layers=(.07, 1.0)), 'DAY 3 · 8:40 AM'

def shot_golden(t=4.0):
    """DAY 1 · 4:41 PM. He steps off the trail into the trees; the forest is huge, deep and gold."""
    x, z = 1.2, F.WALK_Z - .4; P = HK.root(x, gy(x, z) + HK.walk_y(.2), z, -1.5708 - .25)
    p = HK.walk(.2, torch=False, look=(-.2, .1)); it, info = HK.person(P, p)
    c = cam(np.array([5.6, gy(5.6, -4.6) + 1.35, -4.6]), np.array([-5.0, gy(-5.0, -7.6) + 2.6, -7.6]), fov=46, ap=.02, focus=4.7)
    L = sun_fill(info, c, (1.0, .75, .5), .7)
    parts = mist_col(t, (2, 0, -12), 18, (.7, .58, .42), k=.25, hmax=2.0)
    return scene(t, c, it, L, 'golden', parts=parts, keep=((c['eye'][0], c['eye'][2]), (x, z), (-5.0, -7.6))), 'DAY 1 · 4:41 PM'

def shot_night(t=6.0):
    """DAY 1 · 11:20 PM. Buried in the leaf pile against the tree; eyes in the dark."""
    P = SH.sit_root(); p = HK.P_(HK.SIT, head=(.4, .08), eyes='wide', brow=1.0, mouth=.16, smile=-.45, look=(.7, .05), tilt=-.06); it, info = HK.person(P, p, pack='under')
    eyes = np.array([-3.8, 0, 5.2]); eyes[1] = gy(eyes[0], eyes[2]) + .95; it += SH.eyeshine(eyes, 2.4, gap=.15, r=.04)
    it += F.deer_items(HK.root(eyes[0] - .1, gy(eyes[0], eyes[2] + .6), eyes[2] + .6, 2.6), eyes=0.0)
    face = info['face']; ce = face + np.array([1.75, .28, 1.55]); dd = norm(norm(face - ce) * 1.5 + norm(eyes - ce))
    c = cam(ce, ce + dd * 5 + np.array([0, -.35, 0]), fov=50, ap=.02, focus=float(np.linalg.norm(face - ce)))
    L = SH.hero_lights(info, c, torch=0, screen=0, rim=1.3, fill=.9)
    parts = fx.mist(t, (0, 0, 3), 14, None, k=.7, moon=1.0, hmax=1.3)
    return scene(t, c, it, L, 'night', parts=parts, noleaf=(0, 1, 2.5), grass=False), 'DAY 1 · 11:20 PM'

def shot_storm(t=8.0):
    """DAY 2 · 9:05 PM. Rain, 4 °C, lightning: he curls up under the tree, pack cover over his legs."""
    P = SH.sit_root(); p = HK.P_(HK.SIT, head=(.05, .12), eyes='soft', brow=.9, smile=-.6, look=(.35, -.15), tilt=.12, handR=(.18, .35, .3), handL=(-.18, .35, .3),
                                 elbowR=(.4, -.3, .1), elbowL=(-.4, -.3, .1), restR=None, restL=None)
    it, info = HK.person(P, p, pack='under')
    face = info['face']
    c = cam(face + np.array([.75, .0, 1.75]), face + np.array([-1.6, 1.2, -5.2]), fov=46, ap=.015, focus=1.9)
    it += rain(c, k=1.1) + bolt_items((-10, 52, -30))
    L = SH.hero_lights(info, c, torch=0, screen=0, rim=1.8, fill=.8)
    L += [dict(pos=(-6, 18, -20), col=(7, 6.5, 12), radius=40)]
    parts = mist_col(t, (0, 0, -6), 20, (.16, .13, .3), k=.6, hmax=3.0)
    return scene(t, c, it, L, 'storm', parts=parts, grass=True, noleaf=(0, 2.5, 3.2)), 'DAY 2 · 9:05 PM'

def shot_x(t=10.0):
    """DAY 3 · 9:52 AM. From the helicopter: the X of logs in the clearing, and him waving the orange cover."""
    P = HK.root(CLR[0] + 1.3, gy(CLR[0] + 1.3, CLR[1] - .9) + HK.STAND_Y, CLR[1] - .9, 3.4)
    w = .6; p = HK.P_(HK.WAVE, handR=(.32 + .1 * w, 1.2, .12), head=(0, -.45)); it, info = HK.person(P, p)
    it += cover_item(info, P) + x_items()
    c = cam(np.array([CLR[0] + 1.0, gy(*CLR[:2]) + 6.5, CLR[1] - 2.3]), np.array([CLR[0] + 1.0, gy(*CLR[:2]) + .5, CLR[1] - .4]), fov=44, ap=0.0)
    L = []
    parts = None
    return scene(t, c, it, L, 'morning', parts=parts, env_x=dict(fogDens=.003), fog_layers=None, noleaf=(CLR[0], CLR[1], CLR[2] + 2.5), keep=((c['eye'][0], c['eye'][2]), (CLR[0] + 1.3, CLR[1] - .9))), 'DAY 3 · 9:52 AM'

def shot_rescue(t=12.0):
    """DAY 3 · 9:54 AM. It turns back. Rotor wash, leaves in the air, he waves the cover with both arms."""
    P = HK.root(CLR[0] - 1.2, gy(CLR[0] - 1.2, CLR[1] - .6) + HK.STAND_Y, CLR[1] - .6, 1.11)
    p = HK.P_(HK.WAVE, handR=(.4, 1.22, .15), handL=(-.36, 1.15, .14), elbowL=(-.6, .6, -.1), palmL=(0, 0, 1), curlL=.1,
              head=(.1, .45), look=(.05, .4), mouth=.95, smile=1.0, eyes='wide', brow=.15, tilt=-.06, **{'raise': .45})
    it, info = HK.person(P, p); it += cover_item(info, P) + x_items()
    face = info['face']; fw = np.array([np.sin(1.11), 0, np.cos(1.11)])
    hp = face - fw * .8 + np.array([0, 12.5, 0]); it += heli(heli_root(*hp, yaw=-1.9, bank=.14, pitch=-.05), t)
    sd = np.array([fw[2], 0, -fw[0]]); ce = face + fw * 1.3 + sd * .35 + np.array([0, -.25, 0])
    c = cam(ce, face + np.array([0, .22, 0]) - sd * .08, fov=50, ap=.012, focus=float(np.linalg.norm(face - ce)))
    L = sun_fill(info, c, (.9, .85, .8), .8)
    rng = np.random.default_rng(5); n = 260
    lp = np.c_[hp[0] - 1.5 + rng.normal(0, 3, n), gy(*CLR[:2]) + rng.uniform(.5, 7, n), hp[2] - 1 + rng.normal(0, 3, n)]
    lp = lp[np.hypot(lp[:, 0] - c['eye'][0], lp[:, 2] - c['eye'][2]) > 3.0]; n = len(lp)
    leafs = fx._pack(lp, rng.uniform(.05, .11, n), np.array([.45, .28, .1]) * rng.uniform(.6, 1.2, (n, 1)), np.full(n, .9), np.zeros((n, 3)), 2)
    parts = fx.cat(mist_col(t, (CLR[0], 0, CLR[1]), 14, (.7, .72, .76), k=.35, hmax=2), leafs)
    return scene(t, c, it, L, 'morning', parts=parts, noleaf=(CLR[0], CLR[1], CLR[2] + 1), grass=False, keep=((c['eye'][0], c['eye'][2]), (hp[0], hp[2]))), 'DAY 3 · 9:54 AM'

SHOTS = dict(dawn=shot_dawn, golden=shot_golden, night=shot_night, storm=shot_storm, x=shot_x, rescue=shot_rescue)

# ------------------------------------------------------------ the day counter chip (top left)
def chip(img, text):
    W, H = img.size; s = H / 1080; d = ImageDraw.Draw(img, 'RGBA')
    f = ImageFont.truetype(os.path.join(ROOT, 'fonts', 'Inter-ExtraBold.otf'), int(38 * s))
    x, y = int(54 * s), int(48 * s); bb = d.textbbox((x, y), text, font=f)
    d.rounded_rectangle((bb[0] - 22 * s, bb[1] - 16 * s, bb[2] + 22 * s, bb[3] + 16 * s), radius=int(14 * s), fill=(10, 12, 16, 150))
    d.text((x, y), text, font=f, fill=(255, 255, 255, 255))
    return img

if __name__ == '__main__':
    args = sys.argv[1:]; Wd, Hd = 1920, 1080
    if '--size' in args: i = args.index('--size'); Wd, Hd = int(args[i + 1]), int(args[i + 2]); args = args[:i] + args[i + 3:]
    out = args[0]; os.makedirs(out, exist_ok=True); names = args[1:] or list(SHOTS)
    R = Renderer(Wd, Hd, shadow_res=4096); SH.init_textures(R); _RR[0] = R
    R.mesh('boomM', lambda: geo.cylinder(1, 1, 24, r2=.42)); R.mesh('grassM', grass_mesh)
    R.mesh('clothM', cloth_mesh); R.mesh('jacket3', jacket_mesh); R.mesh('boot3', boot_mesh); R.mesh('sole3', sole_mesh); R.mesh('hips3', hips_mesh); R.mesh('lidU', lambda: _hemi(True)); R.mesh('lidL', lambda: _hemi(False))
    NEEDLE_MAT[0] = Mat((1, 1, 1), .75, wrap=.6, tex=R.texture('needle', TX.to_lin(needle_tex())), atest=.5)
    FOG_TEX[0] = R.texture('fogsheet', fog_tex())
    GRASS_MAT[0] = Mat((1, 1, 1), .8, wrap=.7, tex=R.texture('grass', TX.to_lin(grass_tex())), atest=.5)
    for i, n in enumerate(names):
        sc, label = SHOTS[n]()
        img = paint(Image.fromarray(R.render(sc)), r=max(2, int(round(3 * Hd / 1080)))); img.save(f'{out}/{i + 1:02d}-{n}-clean.png'); chip(img, label).save(f'{out}/{i + 1:02d}-{n}.png')
        print(n, flush=True)
