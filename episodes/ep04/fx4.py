"""Ep04 particles (unlit, Nx12: x,y,z,size, r,g,b,a, vx,vy,vz,kind; kind 0 soft additive glow, 1 smoke, 3 streak).
Smoke is coloured per particle: dark charcoal, lifted by the moon and warmed by any fire glow nearby,
so the hot layer reads orange from below and black on top."""
import numpy as np
import house as Hs

def _empty(): return np.zeros((0, 12), np.float32)
def _pack(p, size, col, a, v, kind):
    n = len(p); o = np.zeros((n, 12), np.float32)
    o[:, :3] = p; o[:, 3] = size; o[:, 4:7] = col; o[:, 7] = a; o[:, 8:11] = v; o[:, 11] = kind
    return o
def cat(*a):
    a = [x for x in a if x is not None and len(x)]
    return np.concatenate(a, 0).astype(np.float32) if a else _empty()

def shade(p, glows, base=(.035, .034, .036), moon=(.018, .022, .035)):
    """smoke colour: base + moon + sum of warm glows [(pos, col, radius)] falling off with distance"""
    c = np.tile(np.asarray(base) + np.asarray(moon), (len(p), 1))
    for pos, col, rad in glows:
        d = np.linalg.norm(p - np.asarray(pos), axis=1); k = np.clip(1 - d / rad, 0, 1) ** 2
        c += k[:, None] * np.asarray(col)
    return c

# ---- wisps curling in under the door (continuous)
_r = np.random.default_rng(4); UN = 900
_ub = _r.uniform(-6, 80, UN); _ux = _r.uniform(-.5, .5, UN); _uph = _r.uniform(0, 6.28, UN); _ul = _r.uniform(3.0, 5.5, UN); _us = _r.uniform(.7, 1.3, UN)
def under_door(t, k=1.0, glows=(), rate=1.0, x_off=0.0):
    a = (t - _ub) * rate; m = (a > 0) & (a < _ul)
    if not m.any() or k <= 0: return _empty()
    a = a[m]; x = _ux[m]; ph = _uph[m]; L = _ul[m]; s = _us[m]
    z = Hs.Z0 + .04 + .55 * a ** .7 * s
    y = .015 + .06 * a + .09 * a ** 1.6
    xx = Hs.DOOR_CX + x_off + x * Hs.DOOR_W * (1 + .25 * a) + .12 * np.sin(a * 1.7 + ph) * a
    p = np.c_[xx, y, z + .05 * np.sin(a * 2.3 + ph)]
    fade = np.minimum(a / .4, 1) * np.clip((L - a) / 1.5, 0, 1)
    size = .05 + .16 * a ** .8
    return _pack(p, size, shade(p, glows), .22 * fade * k, np.c_[0 * a, .05 + 0 * a, .15 + 0 * a], 1)

# ---- the hot layer under a ceiling: banked puffs that drift and roll; depth = how far down it reaches
def _bank(seed, n, x0, x1, z0, z1):
    r = np.random.default_rng(seed)
    return np.c_[r.uniform(x0, x1, n), r.uniform(0, 1, n), r.uniform(z0, z1, n)], r.uniform(.6, 1.4, n), r.uniform(0, 6.28, n)
_room = _bank(9, 1500, Hs.X0 + .1, Hs.X1 - .1, Hs.Z0 + .1, Hs.Z1 - .1)
_hall = _bank(10, 2600, Hs.HALL_X0, Hs.HALL_X1, Hs.HALL_Z1 + .05, Hs.HALL_Z0 - .05)
def layer(t, bank, depth, glows=(), k=1.0, drift=(.0, 0, .0), roll=.25, dens=.2, x_off=0.0):
    if depth <= .02 or k <= 0: return _empty()
    p0, s, ph = bank
    p = p0.copy(); p[:, 0] += x_off
    p[:, 1] = Hs.H - .08 - p0[:, 1] ** 1.3 * depth
    p[:, 0] += drift[0] * t + roll * np.sin(t * .5 + ph) * p0[:, 1]
    p[:, 2] += drift[2] * t + roll * .6 * np.cos(t * .4 + ph * 1.3)
    p[:, 1] += .06 * np.sin(t * .9 + ph * 2)
    if drift[0]:
        lo, hi = Hs.HALL_X0 + x_off, Hs.HALL_X1 + x_off
        p[:, 0] = lo + (p[:, 0] - lo) % (hi - lo)
    edge = np.clip((p0[:, 1] * depth) / max(depth, 1e-3), 0, 1)       # thinner at the bottom edge of the layer
    a = dens * k * (1 - .55 * edge ** 2)
    return _pack(p, (.35 + .35 * s) * (1 + .4 * depth), shade(p, glows), a, np.zeros((len(p), 3)), 1)

def room_layer(t, depth, glows=(), k=1.0, x_off=0.0): return layer(t, _room, depth, glows, k, roll=.2, dens=.16, x_off=x_off)
def hall_layer(t, depth, glows=(), k=1.0): return layer(t, _hall, depth, glows, k, drift=(.35, 0, 0), roll=.35, dens=.26)

# ---- flames: additive tongues rising from a base area (stair opening, doorway)
_f = np.random.default_rng(21); FN = 1600
_fu = _f.uniform(-1, 1, (FN, 2)); _fph = _f.uniform(0, 1, FN); _fsp = _f.uniform(.7, 1.3, FN)
def flames(t, base, size=(1.6, 1.0), height=1.4, k=1.0, n=FN, lean=(0, 0, 0)):
    if k <= 0: return _empty()
    a = (_fph[:n] + t * 1.1 * _fsp[:n]) % 1.0
    p = np.c_[base[0] + _fu[:n, 0] * size[0] / 2 * (1 - .6 * a), base[1] + a * height * _fsp[:n], base[2] + _fu[:n, 1] * size[1] / 2 * (1 - .6 * a)]
    p += np.asarray(lean) * a[:, None] ** 2
    p[:, 0] += .08 * np.sin(t * 9 + _fu[:n, 1] * 12) * a
    hot = 1 - a
    col = np.c_[1.0 + 0 * a, .28 + .5 * hot ** 2, .05 + .25 * hot ** 4]
    alpha = k * np.sin(np.pi * np.clip(a * 1.15, 0, 1)) * .55
    return _pack(p, .07 + .16 * (1 - a) * _fsp[:n], col * 1.6, alpha, np.c_[0 * a, .6 + 0 * a, 0 * a], 0)

_e = np.random.default_rng(23); EN = 260
_ep = _e.uniform(-1, 1, (EN, 3)); _eph = _e.uniform(0, 1, EN)
def embers(t, base, spread=(1.5, 1.0), height=2.4, k=1.0):
    if k <= 0: return _empty()
    a = (_eph + t * .45) % 1.0
    p = np.c_[base[0] + _ep[:, 0] * spread[0] + .3 * np.sin(t * 2 + _ep[:, 2] * 9) * a, base[1] + a * height, base[2] + _ep[:, 1] * spread[1]]
    return _pack(p, .012, (2.2, .8, .2), k * (1 - a) * .9, np.c_[0 * a, .8 + 0 * a, 0 * a], 3)

# ---- the door is opened on a fire: a jet of smoke and flame pours in along the top of the doorway
_b = np.random.default_rng(31); BN = 1400
_bu = _b.uniform(-1, 1, (BN, 3)); _bt = _b.uniform(0, 1.6, BN); _bs = _b.uniform(.7, 1.3, BN)
def burst(t, t0, k=1.0, x_off=0.0):
    a = t - t0 - _bt * .6
    m = a > 0
    if not m.any() or k <= 0: return _empty()
    a = a[m]; u = _bu[m]; s = _bs[m]
    reach = 3.6 * (1 - np.exp(-a * 1.6)) * s
    p = np.c_[Hs.DOOR_CX + x_off + u[:, 0] * (.35 + .5 * reach / 3.6), np.clip(1.95 - .25 * reach * (.5 + .5 * u[:, 1]) + .12 * u[:, 2], .3, Hs.H - .08),
              Hs.Z0 + .05 + reach]
    glow = [((Hs.DOOR_CX + x_off, 1.2, Hs.Z0 - .3), (1.8, .65, .15), 2.2)]
    smoke = _pack(p, .25 + .45 * reach / 3.6, shade(p, glow), np.clip(a / .2, 0, 1) * .5 * k, np.c_[0 * a, 0 * a, 3 + 0 * a], 1)
    fm = (u[:, 2] > .3) & (a < 1.6)
    q = p[fm] * [1, 1, 1] + np.c_[0 * a[fm], .15 + 0 * a[fm], -.4 * reach[fm]]
    fire = _pack(q, .2 + .2 * s[fm], np.tile([1.8, .6, .12], (fm.sum(), 1)), np.clip(1 - a[fm] / 1.6, 0, 1) * .55 * k, np.c_[0 * q[:, 0], 0 * q[:, 0], 2 + 0 * q[:, 0]], 0)
    return cat(smoke, fire)

# ---- heat shimmer / glow seeping around a hot shut door (additive, thin lines at the gaps)
def door_seep(t, k=1.0, x_off=0.0):
    if k <= 0: return _empty()
    n = 160; r = np.random.default_rng(int(t * 24) % 5 + 70)
    u = r.uniform(0, 1, n)
    x = Hs.DOOR_X0 + x_off + u * Hs.DOOR_W
    p = np.c_[x, np.full(n, .012), np.full(n, Hs.Z0 + .03)]
    side = r.uniform(0, 1, 60); ps = np.c_[np.full(60, Hs.DOOR_X0 + Hs.DOOR_W + x_off - .01), side * Hs.DOOR_H, np.full(60, Hs.Z0 + .03)]
    fl = .7 + .3 * np.sin(t * 13 + u * 20)
    return cat(_pack(p, .03, (2.0, .7, .15), .35 * k * fl, np.zeros((n, 3)), 0), _pack(ps, .02, (1.6, .55, .12), .18 * k, np.zeros((60, 3)), 0))

# ---- coughing puff in front of the mouth
def cough(t, t0, mouth, fwd, k=1.0):
    a = t - t0
    if a < 0 or a > 1.2: return _empty()
    r = np.random.default_rng(int(t0 * 10)); n = 30
    p = np.asarray(mouth) + np.asarray(fwd) * (.05 + .4 * a) + r.normal(0, .03 + .08 * a, (n, 3))
    return _pack(p, .05 + .12 * a, (.09, .085, .085), .15 * (1 - a / 1.2) * k, np.zeros((n, 3)), 1)

# ---- outside: smoke pouring from the eaves and a window, lit orange from below
_x = np.random.default_rng(41); XN = 900
_xu = _x.uniform(-1, 1, (XN, 3)); _xph = _x.uniform(0, 1, XN)
def exterior_smoke(t, k=1.0):
    a = (_xph + t * .12) % 1.0
    src = np.c_[Hs.EXT_X + .1 + 0 * a, Hs.H + .3 + 0 * a, _xu[:, 2] * 5]
    p = src + np.c_[-.6 * a - .3 * _xu[:, 0] * a, a * 7.5, 1.6 * a * _xu[:, 1]] + np.c_[.4 * np.sin(t * .3 + _xu[:, 2] * 5) * a, 0 * a, 0 * a]
    glow = [((Hs.EXT_X + .5, -1.5, 0), (1.0, .38, .1), 5.5)]
    return _pack(p, .5 + 1.6 * a, shade(p, glow, base=(.03, .03, .033), moon=(.03, .035, .05)), np.sin(np.pi * a) * .35 * k, np.zeros((XN, 3)), 1)

def phone_beam(pos, d, k=1.0, n=220, rng=4.0, t=0.0):
    """dust/smoke motes lit inside a phone flashlight cone (additive)"""
    r = np.random.default_rng(5); L = r.uniform(.1, 1, n) * rng
    d = np.asarray(d) / np.linalg.norm(d); up = np.array([0, 1, 0]) if abs(d[1]) < .95 else np.array([1, 0, 0])
    a1 = np.cross(d, up); a1 /= np.linalg.norm(a1); a2 = np.cross(a1, d)
    off = r.normal(0, 1, (n, 2)) * (L[:, None] * .18)
    p = np.asarray(pos) + d * L[:, None] + a1 * off[:, :1] + a2 * off[:, 1:] + np.c_[np.sin(t + L), np.cos(t * .7 + L), 0 * L] * .02
    return _pack(p, .01 + .004 * L, (1, .95, .85), k * .5 * np.clip(1 - L / rng, 0, 1), np.zeros((n, 3)), 0)
