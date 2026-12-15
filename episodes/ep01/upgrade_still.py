"""Visual-upgrade test: re-light and dress one ep01 moment (car floating, before the push-in) and render before/after."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'episodes/ep01')]
import numpy as np
from PIL import Image
from engine3d.gl import Renderer, Mat
from engine3d.mathx import *
import shots as S, models as md
W_, H_ = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (540, 960)
t = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
R = Renderer(W_, H_, shadow_res=2048); md.register(R); S.init_textures(R)
OUT = os.path.join(ROOT, 'work/upg')
rng = np.random.default_rng(7)

def parts(arr): return np.asarray(arr, 'f4').reshape(-1, 12)
def P_(pos, size, col, vel=(0, 0, 0), kind=0):
    n = len(pos); o = np.zeros((n, 12), 'f4'); o[:, :3] = pos; o[:, 3] = size; o[:, 4:8] = col; o[:, 8:11] = vel; o[:, 11] = kind; return o

def upgrade(sc, info, t):
    P = info['P']; c = dict(sc['cam'])
    # camera: low over the water, slight dutch, longer lens look, shallower focus
    car = S.W(P, (0, .9, 0))
    under = c['eye'][1] < 0
    if not under and np.linalg.norm(c['eye'] - car) > 4: c['eye'] = c['eye'] * np.array([1, .6, 1]) + np.array([0, .1, 0])
    c['roll'] = c.get('roll', 0) - .03
    c['fov'] = c['fov'] * .9; c['aperture'] = c['aperture'] * 1.6; c['focus'] = float(np.linalg.norm(c['target'] - c['eye']))
    sc['cam'] = c
    # environment: wet night haze glowing warm from the city, teal river
    sc['env'].update(fogCol=(.05, .075, .1), fogDens=.013, skyLo=(.16, .11, .1), skyAmb=(.05, .07, .11), horizFog=1.2, stars=.6)
    if sc.get('water'): sc['water'].update(amp=1.35, deep=(.004, .028, .036), alpha=.9)
    # glossy clear-coat paint and wet glass
    items = []
    for it in sc['items']:
        m = it[2]
        if m is md.M['car']: it = (it[0], it[1], m.but(rough=.12)) + tuple(it[3:])
        items.append(it)
    sc['items'] = items
    # light: cool moon rim from behind, warm street-lamp key from the bridge side, warm face fill in the cabin
    L = list(sc['lights'])
    L += [dict(pos=tuple(S.W(P, (-2.2, 2.6, -3.5))), col=(1.4, 2.0, 3.2), radius=7),
          dict(pos=tuple(S.W(P, (3.2, 3.8, 1.5))), col=(2.2, 1.2, .45), radius=8),
          dict(pos=tuple(S.W(P, (.5, 1.35, .35))), col=(.3, .2, .12), radius=1.0),
          dict(pos=tuple(S.W(P, (0, .2, 3.6))), col=(1.6, 1.5, 1.3), radius=3.5)]     # headlights spilling on the water
    if np.linalg.norm(c['eye'] - car) < 3.5:      # close-ups: keep the extra light subtle so faces don't burn out
        for l in L[len(sc['lights']):]: l['col'] = tuple(np.asarray(l['col']) * .35)
        sc['post_close'] = True
    sc['lights'] = L[:16]
    # particles
    eye = c['eye']; fwd = norm(c['target'] - eye)
    # rain: streaks in a box in front of the camera, catching the light
    n = 1400; d = rng.uniform(1.2, 14, n); spread = d * .45
    side = norm(np.cross(fwd, [0, 1, 0])); up = np.array([0, 1, 0])
    pos = eye + fwd * d[:, None] + side * (rng.uniform(-1, 1, n) * spread)[:, None] + up * (rng.uniform(-1.2, 1.4, n) * spread)[:, None]
    pos[:, 1] = np.maximum(pos[:, 1], .02)
    br = rng.uniform(.25, .7, n)[:, None]
    rain = P_(pos, .007 + .004 * rng.random(n), np.c_[br * .5, br * .58, br * .7, np.full(n, .35)], vel=(-.01, -.14, 0), kind=3)
    # rain hits on the water: tiny bright crowns
    m = 900; rp = np.c_[car[0] + rng.uniform(-9, 9, m), np.full(m, .03), car[2] + rng.uniform(-8, 10, m)]
    hits = P_(rp, .018 + .02 * rng.random(m), np.c_[np.full((m, 3), .35), rng.uniform(.3, 1, m)], kind=0)
    # foam ring and churn where the car body meets the water
    k = 500; a = rng.uniform(0, 2 * np.pi, k); rr = rng.uniform(.95, 1.25, k)
    loc = np.c_[np.cos(a) * rr * 1.05, np.zeros(k), np.sin(a) * rr * 2.55]
    fp = np.array([S.W(P, p) for p in loc]); fp[:, 1] = .02 + .02 * rng.random(k)
    foam = P_(fp, .05 + .07 * rng.random(k), np.c_[np.full((k, 3), .5), np.full(k, .18)], kind=1)
    # drips running off the sills
    q = 120; dl = np.c_[rng.uniform(-.95, .95, q), rng.uniform(.4, 1.0, q), rng.uniform(-2.2, 2.3, q)]
    dp = np.array([S.W(P, p) for p in dl]); dp[:, 1] = rng.uniform(.05, .6, q)
    drips = P_(dp, .008, np.c_[np.full((q, 3), .7), np.full(q, .5)], vel=(0, -.08, 0), kind=3)
    # low mist hugging the river, lit warm toward the city and cool near us
    s = 260; mp = np.c_[car[0] + rng.uniform(-14, 14, s), rng.uniform(.1, .9, s), car[2] + rng.uniform(-30, 4, s)]
    warm = np.clip(-(mp[:, 2] - car[2]) / 30, 0, 1)[:, None]
    mcol = (1 - warm) * np.array([.18, .26, .32]) + warm * np.array([.42, .3, .22])
    mist = P_(mp, rng.uniform(1.2, 2.6, s), np.c_[mcol, np.full(s, .10)], kind=1)
    # long shimmering reflections of the bridge lamps and city glow on the water
    cols = []
    for lx, lc in ((-18, (1, .55, .2)), (-6, (1, .55, .2)), (6, (1, .55, .2)), (18, (1, .55, .2)), (-30, (.6, .75, 1)), (26, (1, .75, .45))):
        zz = np.linspace(-7.5, car[2] - 2, 60); xx = lx + .7 + .35 * np.sin(zz * 1.7 + t * 2)
        cols.append(P_(np.c_[xx, np.full(60, .03), zz], .08 + .05 * rng.random(60), np.c_[np.tile(lc, (60, 1)) * 1.4, np.full(60, .5)], vel=(0, 0, .25), kind=3))
    if under: al, ad = foam[:0], drips
    else: al = np.concatenate([foam, mist]); ad = np.concatenate([rain, hits, drips] + cols)
    sc['particles'] = [(al, 'alpha'), (ad, 'add')]; sc['partSoft'] = .35
    # grade: teal shadows, warm highlights, more bloom, film grain
    sc['post'].update(bloomThr=1.0 if not sc.get('post_close') else 1.4, bloomK=.95, vig=.55, grain=.045, contrast=1.16, sat=1.12, gain=(1.06, 1.0, .93), lift=(.0, .014, .024), ao=.8, aoR=.5)
    return sc

sc, info = S.build(t)
a = R.render(sc)
sc2, info = S.build(t)
b = R.render(upgrade(sc2, info, t))
Image.fromarray(a).save(f'{OUT}/before_{t}.png'); Image.fromarray(b).save(f'{OUT}/after_{t}.png')
Image.fromarray(np.concatenate([a, b], 1)).save(f'{OUT}/ab_{t}.png')
print('ok')
