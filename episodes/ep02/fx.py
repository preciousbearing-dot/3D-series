"""Particle systems for ep02. Every function returns a float32 array Nx12:
x,y,z,size, r,g,b,a, vx,vy,vz,kind (0 soft, 1 smoke, 2 shard, 3 streak). Times are quake time q unless noted."""
import numpy as np
import models as md, physics as ph
R = md.ROOM; H = R['h']
def _empty(): return np.zeros((0, 12), np.float32)
def _pack(p, size, col, a, v, kind):
    n = len(p); o = np.zeros((n, 12), np.float32)
    o[:, :3] = p; o[:, 3] = size; o[:, 4:7] = col; o[:, 7] = a; o[:, 8:11] = v; o[:, 11] = kind
    return o

# ---- dust trickling from the ceiling while it shakes
_rng = np.random.default_rng(5)
DUST_SRC = np.c_[_rng.uniform(R['x0'] + .5, R['x1'] - .5, 26), np.full(26, H - .02), _rng.uniform(R['z0'] + .5, R['z1'] - .5, 26)]
DUST_N = 2600
_d_birth = _rng.uniform(0.0, 38.0, DUST_N); _d_src = _rng.integers(0, 26, DUST_N)
_d_vel = _rng.uniform(.35, .9, DUST_N); _d_jit = _rng.normal(0, 1, (DUST_N, 3)); _d_life = _rng.uniform(2.0, 4.0, DUST_N)
def ceiling_dust(q, k=1.0, near=None, rad=99.):
    a = q - _d_birth; m = (a > 0) & (a < _d_life)
    keep = np.array([ph.intensity(b) > .35 for b in _d_birth])
    m &= keep
    if near is not None: m &= np.linalg.norm(DUST_SRC[_d_src][:, [0, 2]] - np.asarray(near)[[0, 2]], axis=1) < rad
    if not m.any(): return _empty()
    a = a[m]; src = DUST_SRC[_d_src[m]]; j = _d_jit[m]; v = _d_vel[m]; life = _d_life[m]
    spread = .04 + .12 * a
    p = src + np.c_[j[:, 0] * spread + .05 * np.sin(a * 2 + j[:, 2]), -v * a, j[:, 1] * spread]
    p[:, 1] = np.maximum(p[:, 1], .02)
    fade = np.minimum(a / .3, 1) * np.clip((life - a) / 1.2, 0, 1)
    col = np.array([.62, .58, .52]); size = .05 + .09 * a
    return _pack(p, size, col, .16 * fade * k, np.c_[0 * a, -v, 0 * a], 1)

# ---- motes hanging in the air (more after the quake starts)
MOTE_N = 900
_m = np.random.default_rng(9)
_mp = np.c_[_m.uniform(R['x0'], R['x1'], MOTE_N), _m.uniform(.1, H - .1, MOTE_N), _m.uniform(R['z0'], R['z1'], MOTE_N)]
_mph = _m.uniform(0, 6.28, MOTE_N); _ms = _m.uniform(.004, .012, MOTE_N)
def motes(q, t, k=1.0, col=(1.0, .8, .55)):
    amt = min(1.0, .25 + .9 * max(0.0, min(1.0, q / 6.0)))
    n = int(MOTE_N * amt)
    p = _mp[:n] + np.c_[.12 * np.sin(t * .4 + _mph[:n]), .06 * np.sin(t * .3 + _mph[:n] * 2), .12 * np.cos(t * .35 + _mph[:n])]
    return _pack(p, _ms[:n], col, .55 * k, np.zeros((n, 3)), 0)

# ---- dust puff when a ceiling tile or a monitor hits the floor
def puff(t, t0, pos, n=60, seed=1, size=.35, col=(.6, .56, .5), alpha=.32, dur=2.2):
    a = t - t0
    if a < 0 or a > dur: return _empty()
    r = np.random.default_rng(seed); d = r.normal(0, 1, (n, 3)); d[:, 1] = np.abs(d[:, 1]) * .5
    sp = r.uniform(.4, 1.2, n)[:, None]
    p = np.asarray(pos) + d * sp * (1 - np.exp(-a * 3.0)) * .5
    fade = (1 - a / dur) ** 1.5
    return _pack(p, size * (.4 + a * .8) * r.uniform(.7, 1.3, n), col, alpha * fade, d * .1, 1)

# ---- window pane bursting inward (t in seconds of the shot clock, ballistic)
def shards(t, t0, center, n=700, seed=3, inward=1.0, dur=4.0):
    a = t - t0
    if a < 0 or a > dur: return _empty()
    r = np.random.default_rng(seed)
    p0 = np.asarray(center) + np.c_[r.uniform(-.7, .7, n), r.uniform(-1.2, 1.2, n), np.zeros(n)]
    v0 = np.c_[r.normal(0, .6, n), r.uniform(-.2, 1.2, n), inward * r.uniform(.8, 3.2, n)]
    tl = a
    p = p0 + v0 * tl + np.c_[0 * tl + np.zeros(n), -4.9 * tl * tl * np.ones(n), np.zeros(n)]
    v = v0 + np.c_[np.zeros(n), -9.8 * tl * np.ones(n), np.zeros(n)]
    landed = p[:, 1] < .012
    if landed.any():   # rest where they would have hit the floor
        tg = np.array([max((v0[i, 1] + np.sqrt(max(v0[i, 1] ** 2 + 19.6 * (p0[i, 1] - .012), 0))) / 9.8, 0) for i in np.where(landed)[0]])
        idx = np.where(landed)[0]
        p[idx] = p0[idx] + v0[idx] * tg[:, None] * np.array([1, 0, 1]) * .8; p[idx, 1] = .012; v[idx] = 0
    sz = r.uniform(.012, .045, n)
    tw = .55 + .45 * np.sin(t * 40 + r.uniform(0, 6.3, n)) ** 2   # glints
    col = np.c_[.75 * tw, .88 * tw, 1.0 * tw] * 1.6
    out = _pack(p, sz, (1, 1, 1), .85, v * .02, 2); out[:, 4:7] = col
    return out

# ---- sprinkler spray (t seconds since the sprinklers came on)
SPRINK = [(-1.5, 1.2), (1.5, 1.2), (-4.5, 1.2), (4.5, 1.2), (-1.5, -3.2), (1.5, -3.2), (-4.5, -3.2), (4.5, -3.2), (-1.5, 4.4), (1.5, 4.4), (4.5, 4.4), (-4.5, 4.4)]
def sprinklers(a, n_per=180, seed=7, k=1.0):
    if a <= 0: return _empty()
    r = np.random.default_rng(seed); out = []
    for j, (x, z) in enumerate(SPRINK):
        ang = r.uniform(0, 6.283, n_per); el = r.uniform(.05, 1.2, n_per)
        spd = r.uniform(2.0, 4.0, n_per); ph0 = r.uniform(0, 1, n_per)
        tt = ((a * 1.3 + ph0) % 1.0) * .9 + .02
        v0 = np.c_[np.cos(ang) * np.cos(el) * spd, -np.sin(el) * spd * .6, np.sin(ang) * np.cos(el) * spd]
        p = np.array([x, H - .06, z]) + v0 * tt[:, None] + np.c_[0 * tt, -4.9 * tt * tt, 0 * tt]
        v = v0 + np.c_[0 * tt, -9.8 * tt, 0 * tt]
        m = p[:, 1] > .02
        ramp = min(1.0, a / .4)
        out.append(_pack(p[m], .012, (.75, .85, 1.0), .45 * k * ramp, v[m] * .02, 3))
    return np.concatenate(out) if out else _empty()

# ---- water drops on the camera-near air (mist)
def mist(a, k=1.0, seed=11, n=500):
    if a <= 0: return _empty()
    r = np.random.default_rng(seed)
    p = np.c_[r.uniform(R['x0'], R['x1'], n), r.uniform(.2, H - .2, n), r.uniform(R['z0'], R['z1'], n)]
    p[:, 1] = (p[:, 1] - a * 1.5) % (H - .2) + .1
    return _pack(p, .18, (.7, .75, .85), .05 * min(1, a) * k, np.zeros((n, 3)), 1)

def cat(*xs):
    xs = [x for x in xs if x is not None and len(x)]
    return np.concatenate(xs).astype(np.float32) if xs else _empty()
