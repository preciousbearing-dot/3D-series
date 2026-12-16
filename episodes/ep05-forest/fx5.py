"""Ep03 particles (unlit, Nx12: x,y,z,size, r,g,b,a, vx,vy,vz,kind 0 soft 1 smoke 2 shard 3 streak).
Mist is brightened where it sits inside the torch cone, so the beam reads as a shaft of light in fog."""
import numpy as np
import forest5 as F
def _empty(): return np.zeros((0, 12), np.float32)
def _pack(p, size, col, a, v, kind):
    n = len(p); o = np.zeros((n, 12), np.float32)
    o[:, :3] = p; o[:, 3] = size; o[:, 4:7] = col; o[:, 7] = a; o[:, 8:11] = v; o[:, 11] = kind
    return o
def cat(*a):
    a = [x for x in a if x is not None and len(x)]
    return np.concatenate(a, 0).astype(np.float32) if a else _empty()
def cone_k(p, torch, rng=7.0):
    """0..1 how much each point sits inside the torch beam (soft edges, falls off with distance)."""
    if torch is None: return np.zeros(len(p))
    pos, d, cone, power = torch
    v = p - np.asarray(pos); L = np.linalg.norm(v, axis=1) + 1e-6; c = (v @ np.asarray(d)) / L
    edge = np.cos(np.radians(cone)); k = np.clip((c - edge) / (1 - edge) * 2.2, 0, 1)
    return k * np.clip(1 - L / rng, 0, 1) ** 1.3 * power
# ---- ground mist: layered banks that drift slowly
_r = np.random.default_rng(31); MN = 2600
_mp = np.c_[_r.uniform(-26, 26, MN), _r.uniform(0, 1, MN), _r.uniform(-30, 26, MN)]
_ms = _r.uniform(.9, 2.4, MN); _mph = _r.uniform(0, 6.28, MN)
def mist(t, center, rad=14.0, torch=None, k=1.0, moon=1.0, hmax=1.8, col=(.075, .095, .14), warm=(.75, .62, .45)):
    c = np.asarray(center, float)
    m = (np.abs(_mp[:, 0] - c[0]) < rad) & (np.abs(_mp[:, 2] - c[2]) < rad)
    p = _mp[m].copy(); s = _ms[m]; ph = _mph[m]
    p[:, 0] += .18 * t + .4 * np.sin(t * .1 + ph); p[:, 2] += .25 * np.sin(t * .07 + ph * 2)
    p[:, 1] = F.height(p[:, 0], p[:, 2]) + .15 + p[:, 1] ** 1.6 * hmax
    kk = cone_k(p, torch)
    cl = np.asarray(col) * moon + kk[:, None] * np.asarray(warm)
    a = (.09 + .22 * kk) * k
    return _pack(p, s * (1 + .3 * kk), cl, a, np.zeros((len(p), 3)), 1)
# ---- dust and spores floating in the beam (additive)
_d = np.random.default_rng(7); DN = 1800
_dp = _d.normal(0, 1, (DN, 3)); _dph = _d.uniform(0, 6.28, DN); _dl = _d.uniform(.2, 1, DN)
def beam_motes(t, torch, k=1.0, rng=5.0):
    if torch is None: return _empty()
    pos, d, cone, power = torch; d = np.asarray(d) / np.linalg.norm(d)
    up = np.array([0, 1, 0]) if abs(d[1]) < .95 else np.array([1, 0, 0]); r = np.cross(d, up); r /= np.linalg.norm(r); u = np.cross(r, d)
    L = .3 + _dl * rng; sp = np.tan(np.radians(cone)) * L * .9
    p = np.asarray(pos) + d * L[:, None] + (r * _dp[:, :1] + u * _dp[:, 1:2]) * (sp[:, None] * .5)
    p += np.c_[.05 * np.sin(t * .6 + _dph), .03 * np.sin(t * .4 + _dph * 2) - .01 * t % .3, .05 * np.cos(t * .5 + _dph)]
    kk = cone_k(p, torch, rng + 1)
    tw = .6 + .4 * np.sin(t * 2 + _dph * 3) ** 2
    return _pack(p, .006 + .006 * _dl, (1.0, .9, .72), kk * tw * .9 * k, np.zeros((DN, 3)), 0)
# ---- moonlit flow lines on the stream (streaks drifting downstream)
_w = np.random.default_rng(3); WN = 900
_wz = _w.uniform(F.CLIFF_Z, 26, WN); _wu = _w.uniform(-.9, .9, WN); _wsp = _w.uniform(.8, 1.6, WN)
def stream_flow(t, k=1.0, near=None, rad=30):
    z = F.CLIFF_Z + (_wz - F.CLIFF_Z - t * _wsp) % (26 - F.CLIFF_Z)
    x = F.stream_x(z) + _wu * (1 - .3 * np.abs(_wu)); y = np.full(WN, F.WATER_Y + .015)
    p = np.c_[x, y, z]
    if near is not None:
        m = np.hypot(x - near[0], z - near[1]) < rad; p = p[m]; sp = _wsp[m]
    else: sp = _wsp
    v = np.c_[np.zeros(len(p)), np.zeros(len(p)), -sp * .12]
    return _pack(p, .012, (.45, .55, .7), .35 * k, v, 3)
# ---- waterfall: falling streaks over the lip + spray at the bottom
_f = np.random.default_rng(11); FN = 1400
_fu = _f.uniform(-1, 1, FN); _ft = _f.uniform(0, 1, FN); _fs = _f.uniform(.85, 1.15, FN)
def waterfall(t, k=1.0):
    z0 = F.CLIFF_Z + .02; a = (_ft + t * .55 * _fs) % 1.0
    zz = z0 - 1.6 * a ** 1.6 - .25 * a; yy = F.WATER_Y - 8.3 * a ** 1.15
    x = F.stream_x(z0) + _fu * (1.0 + .5 * a) + .05 * np.sin(t * 3 + _fu * 20)
    p = np.c_[x, yy, zz]; v = np.c_[np.zeros(FN), -2 - 6 * a, -.5 * np.ones(FN)] * .08
    fall = _pack(p, .02 + .02 * a, (.6, .7, .85), .28 * k, v, 3)
    r = np.random.default_rng(int(t * 30) % 7 + 50); n = 260
    sp = np.c_[F.stream_x(z0) + r.normal(0, 1.4, n), -8.3 + np.abs(r.normal(0, .8, n)), z0 - 2.2 + r.normal(0, 1.0, n)]
    spray = _pack(sp, r.uniform(.5, 1.4, n), (.22, .27, .35), .07 * k, np.zeros((n, 3)), 1)
    return cat(fall, spray)
# ---- cold breath from the mouth
def breath(t, mouth, fwd, period=3.2, k=1.0):
    out = []
    for i in range(3):
        a = (t - i * period) % period
        if a > 1.6: continue
        r = np.random.default_rng(i * 13 + int((t - a) * 10)); n = 26
        p = np.asarray(mouth) + np.asarray(fwd) * (.05 + .35 * a) + r.normal(0, .03 + .06 * a, (n, 3)) + np.array([0, .08 * a, 0])
        out.append(_pack(p, .04 + .1 * a, (.4, .45, .55), .11 * (1 - a / 1.6) * k, np.zeros((n, 3)), 1))
    return cat(*out)
# ---- leaves scooped into a pile (shards)
def leaf_toss(t, t0, base, n=40, seed=2, dur=.8):
    a = t - t0
    if a < 0 or a > dur: return _empty()
    r = np.random.default_rng(seed); v = np.c_[r.normal(0, .5, n), r.uniform(.8, 1.6, n), r.normal(0, .5, n)]
    p = np.asarray(base) + v * a + np.array([0, -4.9, 0]) * a * a + r.normal(0, .05, (n, 3))
    p[:, 1] = np.maximum(p[:, 1], base[1])
    return _pack(p, .035, (.16, .1, .05), .95, np.zeros((n, 3)), 2)
# ---- a beam from a distant rescuer torch (additive streak dots along the beam)
def far_beam(pos, d, L=9.0, n=60, k=1.0, t=0.0):
    d = np.asarray(d) / np.linalg.norm(d); s = np.linspace(.3, L, n)
    j = np.random.default_rng(1).normal(0, 1, (n, 3)) * (s[:, None] * .05)
    p = np.asarray(pos) + d[None] * s[:, None] + j
    return _pack(p, .25 + .03 * s, (.9, .85, .7), .05 * k * (1 - s / L), np.zeros((n, 3)), 0)
def lamp_glow(pos, k=1.0, col=(1.0, .95, .82)):
    """the bright point and soft halo of a headlamp seen from far off (reads through fog like a real lamp)."""
    p = np.array([pos, pos], float)
    return _pack(p, np.array([.10, .9]), col, np.array([1.0, .16]) * k, np.zeros((2, 3)), 0)
