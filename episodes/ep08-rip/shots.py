"""Ep08 'A rip current has you' (movie vs real life): every shot as a function of animation time t (seconds).
Authored on provisional word times (words.json, est_words.py); voice_build.py later writes words_new.json from the
picked take and anim_time() warps the real narration onto these times word by word (as in Ep05/Ep06).
World: beach8.py (shore along x, sea at +z, rip channel at |x| < 4.5). Hero: hero8.py (orange rash vest).
Shots: T0 S1 S2(movie) S3(real) S4(drone + cards) S4F(face + 3-2-1) S5 S6 S7 S8 S9 S10 S11 S12 (PLAN.md section 5)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (HERE, ROOT, os.path.join(ROOT, 'episodes', 'ep01v2')):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in, clamp01
from engine3d.gl import Mat
from engine3d import cards as CD
import beach8 as B, hero8 as HE

WORDS = json.load(open(os.path.join(HERE, 'words.json')))
_NEW = os.path.join(HERE, 'words_new.json')
END_ANIM = WORDS['dur']
if os.path.exists(_NEW):
    _nw = json.load(open(_NEW)); _old = [w['s'] for w in WORDS['words']]; _new = [w['s'] for w in _nw['words']]
    assert len(_old) == len(_new), (len(_old), len(_new))
    WARP_N = np.array([0.0] + _new + [_nw['dur']]); WARP_O = np.array([0.0] + _old + [END_ANIM]); END_OUT = _nw['dur']
else:
    WARP_N = WARP_O = np.array([0.0, END_ANIM]); END_OUT = END_ANIM
END = END_OUT
def anim_time(t_out): return float(np.interp(t_out, WARP_N, WARP_O))

def wt(word, n=1):
    k = 0
    for w in WORDS['words']:
        if w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError(word)
def lt(i): return WORDS['lines'][i - 1]['s']
def le(i): return WORDS['lines'][i - 1]['e']
FREEZE = (le(5) + .15, lt(6) - .25)
THUMB_T = 0.3

def W(M, p): return (M @ np.r_[p, 1.0])[:3]
def cam(eye, target, fov=40, ap=.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=900.)
def lerpcam(a, b, u):
    u = float(np.clip(u, 0, 1))
    return dict(eye=mix3(a['eye'], b['eye'], u), target=mix3(a['target'], b['target'], u), fov=lerp(a['fov'], b['fov'], u),
                roll=lerp(a.get('roll', 0), b.get('roll', 0), u), aperture=lerp(a['aperture'], b['aperture'], u), focus=lerp(a['focus'], b['focus'], u), far=900.)
def handheld(c, t, k=1.0):
    c = dict(c); n = np.array([noise1(t * .9, 1), noise1(t * .8, 2) * .6, noise1(t * .7, 3)]) * .03 * k
    c['eye'] = c['eye'] + n; c['target'] = c['target'] + n * .5; c['roll'] = c.get('roll', 0) + noise1(t * .5, 4) * .01 * k; return c
def bob(t, k=1.0): return .05 * k * np.sin(t * 1.7) + .02 * k * np.sin(t * 3.1 + 1)

def init_textures(R): B.register(R); HE.register(R)

# ------------------------------------------------------------------ the hero's position in the world over the whole story
def hero_xz(t):
    """drifts out up the rip, fights it (still drifting), then swims sideways out of it and angles back in"""
    z = float(np.interp(t, [0, lt(4), lt(6), le(7), lt(9), lt(10)], [27, 33, 36, 41, 41.5, 41.5]))
    x = .5 + 9.5 * smooth(seg(t, lt(9) + .3, lt(9) + 2.6))
    z = z - 7.0 * smooth(seg(t, lt(9) + 2.2, le(9) + .4))
    return x, z
def shore_m(t):
    """the on-screen distance to the beach (the episode's clock): the water's edge is at z ~ 0"""
    return max(0.0, hero_xz(t)[1] - .5)

# ------------------------------------------------------------------ scene assembly
def scene(t, c, items, env=None, post=None, water=None, hero_at=None, close=False, flecks=True, waves=True):
    e = dict(B.ENV); e['shadowCenter'] = tuple(c['target']); e['shadowRadius'] = 7.0 if close else 45.0
    if env: e.update(env)
    p = dict(B.POST)
    if post: p.update(post)
    w = dict(B.WATER); w['ripples'] = B.ripples(t, hero_at); w['center'] = (c['target'][0], c['target'][2])
    if close: w.update(alpha=1.0, reflect=False)
    elif c['eye'][1] > 8: w.update(reflect=False)
    if water: w.update(water)
    it = B.static_items(t) + beach_people(t) + list(items)
    if waves: it += B.waves(t, avoid=(c['eye'][0], c['eye'][2], 6.0) if close else None)
    if close and hero_at is not None: it += B.surface_foam(t, hero_at[0], hero_at[1], cam=c['eye'])
    elif flecks: it += B.rip_items(t, cam_eye=c['eye'])
    L = []
    if close:                                   # a soft bounce from the bright water and sand onto faces turned away from the sun
        L.append(dict(pos=tuple(c['eye'] + np.array([0, .6, 0]) + norm(c['eye'] - c['target']) * .5), col=(.9, .85, .75), radius=5.0))
    return dict(time=t, cam=c, env=e, post=p, items=it, lights=L, water=w)

def root(t, y=-.45, face=1.0, xz=None, yaw_off=0.0):
    x, z = hero_xz(t) if xz is None else xz
    return chain(T(x, y + bob(t), z), Ry((0.0 if face > 0 else np.pi) + yaw_off))

# beach goers (Ep01 people in swim colours), small in frame; one friend points at the water later
import models as md
_SWIM = [(Mat((.9, .1, .3), .7, wrap=.4), Mat((.05, .05, .07), .7)), (Mat((.1, .55, .85), .7, wrap=.4), Mat((.9, .9, .88), .7)),
         (Mat((.95, .75, .1), .7, wrap=.4), Mat((.2, .1, .4), .7)), (Mat((.15, .6, .3), .7, wrap=.4), Mat((.1, .1, .3), .7))]
def _recolor(items, top, bot):
    mp = {id(md.M['hoodie']): top, id(md.M['jeans']): bot, id(md.M['shoe']): md.M['skin']}
    return [(x[0], x[1], mp.get(id(x[2]), x[2]), *x[3:]) for x in items]
PEOPLE = [(-14, -6, .3), (-6, -8, -.4), (3, -5.5, .2), (11, -7, -.2), (17, -4.5, .5), (-20, -5, .1), (24, -9, 0.0)]
def beach_people(t, friend_point=0.0):
    it = []
    for i, (x, z, yaw) in enumerate(PEOPLE):
        y = float(B.ground(x, z)) + .84
        pose = dict(head=(.2 * np.sin(t * .5 + i), 0), eyes='open')
        if i == 2 and friend_point > 0:
            pose = dict(handR=(.25, .62 + .3 * friend_point, .62), elbowR=(.5, .4, .2), handL=(-.2, .1, .1), eyes='wide', brow=.6, mouth=.7)
            yaw = 0.0
        top, bot = _SWIM[i % 4]
        it += _recolor(md.person(chain(T(x, y, z), Ry(yaw)), pose), top, bot)
    return it

# ------------------------------------------------------------------ effects
SPRAY = Mat((.92, .96, 1.0), .2, alpha=.5, shadow=False, wrap=.6, emis=(.25, .27, .3))
def splashes(t, P, k=1.0, seed=3, n=150):
    """white water thrown up by flailing arms (the movie version): thin streaks of spray along their flight, re-spawning,
    plus lace foam churned around him"""
    rng = np.random.default_rng(seed); it = []
    c = W(P, (0, .3, 0))
    for i in range(n):
        per = rng.uniform(.45, .8); ph = (t / per + rng.random()) % 1.0; u = ph * per
        a = rng.uniform(0, 2 * np.pi); v = rng.uniform(.8, 2.2) * k; up = rng.uniform(1.6, 3.4) * k
        ox, oz = np.cos(a) * (.25 + .2 * rng.random()), np.sin(a) * (.25 + .2 * rng.random())
        x = c[0] + ox + np.cos(a) * v * u; z = c[2] + oz + np.sin(a) * v * u; y = up * u - 4.9 * u * u
        if y < -.03: continue
        vel = np.array([np.cos(a) * v, up - 9.8 * u, np.sin(a) * v]); sp = np.linalg.norm(vel); d = vel / sp
        ax = norm(np.cross([0, 1, 0], d)) if abs(d[1]) < .999 else np.array([1, 0, 0]); ang = np.arccos(np.clip(d[1], -1, 1))
        r = rng.uniform(.006, .016) * k; ln = r * (2 + sp * 2.5)
        it.append(('sphLo', chain(T(x, y, z), B._axis_rot(ax, ang), S(r, ln, r)), SPRAY))
    for j in range(5):
        it.append(('plane1', chain(T(c[0] + .3 * np.sin(t * 3 + j), .17 + .01 * j, c[2] + .3 * np.cos(t * 2.6 + j)), Ry(t * .7 + j), S(1.6 + .3 * j, 1, 1.3 + .2 * j)), B.FOAM[0].but(alpha=.75)))
    return it

# ------------------------------------------------------------------ T0 cover frame: his scared face, the beach far behind, the rip around him
def thumb(t):
    tt = 2.0
    x, z = hero_xz(tt); P = root(tt, y=-.42, xz=(x, z))
    p = dict(HE.tread(.2), eyes='wide', brow=1.0, mouth=.55, look=(0, .05))
    it, info = HE.person(P, p); f = info['face']
    c = cam(f + np.array([.42, .1, 1.5]), f + np.array([-.15, -.08, -1.0]), fov=50)
    return scene(tt, c, it, hero_at=(x, z), close=True), dict(shot='T0', info=info, P=P, c=c)

# ------------------------------------------------------------------ S1 hook: "A rip current has you. And the beach is pulling away."
def s1(t):
    x, z = hero_xz(t); P = root(t, y=-.42)
    p = dict(HE.tread(t * .7), eyes='wide', brow=1.0, mouth=.4 + .2 * np.sin(t * 2), look=(.15 * np.sin(t * .8), .05))
    if t > wt('pulling') - .2: p['head'] = (-.35 * smooth(seg(t, wt('pulling') - .2, wt('pulling') + .5)), .05); p['look'] = (-.5, .1)  # looks back at the beach
    it, info = HE.person(P, p); f = info['face']
    u = ease_io(seg(t, THUMB_T, le(1) + .2))
    a = cam(f + np.array([.42, .1, 1.5]), f + np.array([-.15, -.08, -1.0]), fov=50)
    b = cam(f + np.array([2.2, .9, 4.6]), f + np.array([-.8, .2, -6]), fov=46)
    c = handheld(lerpcam(a, b, u), t, .7)
    return scene(t, c, it, hero_at=(x, z), close=True), dict(shot='S1', info=info, P=P, c=c)

# ------------------------------------------------------------------ S2 MOVIE: "In the movies, you'd thrash, scream, and wave."
def s2(t):
    x, z = hero_xz(t); P = root(t, y=-.3)
    p = HE.movie_flail(t * 1.6); it, info = HE.person(P, p); f = info['face']
    it += splashes(t, P, k=1.1)
    u = seg(t, lt(2), lt(3))
    c = cam(f + np.array([1.0 - .5 * u, .25 - .15 * u, 2.2 - .7 * u]), f + np.array([0, .15, 0]), fov=44, roll=.12)
    c = handheld(c, t, 2.2)
    k = CD.letterbox
    return scene(t, c, it, hero_at=(x, z), close=True, post=CD.MOVIE_POST, water=dict(ripples=[(x, z, t - (t % .4), .5), (x + .3, z, t - ((t + .2) % .4), .4)])), \
        dict(shot='S2', info=info, P=P, c=c, movie=1.0)

# ------------------------------------------------------------------ S3 REAL LIFE: "Real life? Drowning is silent. ... Just your mouth, slipping under."
def s3(t):
    x, z = hero_xz(t)
    sink = smooth(seg(t, wt('slipping') - .1, le(3) + .1)) * .12
    P = root(t, y=-.64 - sink - .02 * np.sin(t * 2.6))
    p = HE.real_idr(t * .9); it, info = HE.person(P, p); f = info['face']
    u = seg(t, lt(3), lt(4))
    c = cam(f + np.array([1.1, .25, 2.6 - .3 * u]), f + np.array([-.05, -.22, 0]), fov=46)
    return scene(t, c, it, hero_at=(x, z), close=True), dict(shot='S3', info=info, P=P, c=c, real=1.0)

# ------------------------------------------------------------------ S4 drone: the three choices over the rip
def s4(t):
    x, z = hero_xz(t); P = root(t, y=-.42)
    it, info = HE.person(P, HE.tread(t * .7))
    u = ease_io(seg(t, lt(4), le(4) + .3))
    a = cam((x + 14, 30, z + 40), (x, 0, z + 2), fov=48); b = cam((x + 8, 22, z + 26), (x, 0, z + 1), fov=48)   # hero in the upper half, cards below him
    c = lerpcam(a, b, u)
    return scene(t, c, it, hero_at=(x, z)), dict(shot='S4', info=info, P=P, c=c, drone=True)

def s4f(t):
    """'Pick one. Right now.' and the 3-2-1: back on his face"""
    x, z = hero_xz(t); P = root(t, y=-.42)
    p = dict(HE.tread(t * .7), eyes='wide', brow=1.0, mouth=.3, look=(0, .1))
    it, info = HE.person(P, p); f = info['face']
    c = cam(f + np.array([.3, .12, 1.7]), f + np.array([0, -.25, 0]), fov=48)
    frozen = 1.0 if FREEZE[0] <= t < FREEZE[1] else 0.0
    return scene(t, handheld(c, t, .4), it, hero_at=(x, z), close=True), dict(shot='S4F', info=info, P=P, c=c, frozen=frozen)

# ------------------------------------------------------------------ S5 A: swim straight back (and still go out)
def s5(t):
    x, z = hero_xz(t)
    P = chain(T(x, -.25 + .02 * np.sin(t * 6), z), Ry(np.pi))      # facing the beach, swimming hard
    p = HE.swim_front(t * 1.3); it, info = HE.person(P, p)
    c = cam((x + .9, .9, z + 2.6), (x - .1, -.9, z - 4.0), fov=48)
    return scene(t, handheld(c, t, .6), it, hero_at=(x, z), close=True, water=dict(ripples=[(x, z - .6, t - (t % .5), .3)])), \
        dict(shot='S5', info=info, P=P, c=c)

# ------------------------------------------------------------------ S6 B: dive under? Under water: the pull is out, not down
def s6(t):
    """B played out: he dives under, head-first toward the beach, and the current still carries him out to sea"""
    x, z = hero_xz(t); u = smooth(seg(t, lt(7) - .05, lt(7) + .8))
    z = z + 1.6 * smooth(seg(t, lt(7) + .4, lt(8)))           # carried out while under
    y = -.55 - .95 * u
    P = chain(T(x, y, z), Ry(np.pi), Rx(.45 * u))
    it, info = HE.person(P, dict(HE.swim_front(t * 1.1, .6), eyes='wide', mouth=.0))
    c = cam((x + 3.8, -1.3, z - .6), (x, -1.3, z - .3), fov=58)
    env = dict(fogCol=(.05, .32, .34), fogDens=.09)
    return scene(t, c, it, hero_at=(x, z), env=env, water=dict(alpha=.85), flecks=True), dict(shot='S6', info=info, P=P, c=c, under=True, z=z)

# ------------------------------------------------------------------ S7 C: sideways. "Rips are narrow." Top-down over the channel
def s7(t):
    x, z = hero_xz(t); P = root(t, y=-.42)
    it, info = HE.person(P, HE.tread(t * .7))
    u = ease_io(seg(t, lt(8), le(8)))
    c = lerpcam(cam((x + 2, 16, z + 7), (x, 0, z - 3), fov=50), cam((x + 1, 22, z + 6), (x, 0, z - 5), fov=50), u)
    return scene(t, c, it, hero_at=(x, z)), dict(shot='S7', info=info, P=P, c=c, drone=True)

# ------------------------------------------------------------------ S8: swim along the beach until the pull lets go, then angle back in
def s8(t):
    x, z = hero_xz(t)
    yaw = -np.pi / 2 if t < lt(9) + 2.4 else -np.pi / 2 - .6 * smooth(seg(t, lt(9) + 2.2, lt(9) + 2.8))
    P = chain(T(x, -.25, z), Ry(yaw + np.pi))
    p = HE.swim_front(t * 1.2, k=.9); it, info = HE.person(P, p)
    c = cam((x + 2, 15, z + 8), (x + 1.5, 0, z - 2.5), fov=50)
    return scene(t, c, it, hero_at=(x, z)), dict(shot='S8', info=info, P=P, c=c, drone=True)

# ------------------------------------------------------------------ S9: too tired? float
def s9(t):
    xz = (.5, 44.0); P = chain(T(xz[0], -.06 + .03 * np.sin(t * 1.4), xz[1]), Ry(.4), Rx(-1.45))
    it, info = HE.person(P, HE.float_back(t))
    u = ease_io(seg(t, lt(10), le(10)))
    f = info['face']
    a = cam(f + np.array([.5, 2.7, 1.6]), f + np.array([0, -.2, -.35]), fov=48)
    b = cam(f + np.array([3, 20, 9]), f + np.array([0, 0, -9]), fov=52)
    c = lerpcam(a, b, smooth(seg(t, wt('Many') - .2, le(10))))
    return scene(t, c, it, hero_at=xz, water=dict(alpha=.97)), dict(shot='S9', info=info, P=P, c=c, drone=c['eye'][1] > 8)

# ------------------------------------------------------------------ S10: raise one arm and shout
def s10(t):
    xz = (.5, 42.0); P = root(t, y=-.42, xz=xz, face=-1)
    it, info = HE.person(P, HE.raise_arm(t * 1.3, shout=.6 + .4 * np.sin(t * 5)))
    f = info['face']
    c = cam(f + np.array([.9, .25, -2.0]), f + np.array([-.1, .38, 0]), fov=50)
    sc = scene(t, handheld(c, t, .5), it, hero_at=xz, close=True)
    sc['items'] = [x for x in sc['items']] + []
    return sc, dict(shot='S10', info=info, P=P, c=c)

# ------------------------------------------------------------------ S11 recap (wide), S12 safe in the shallows
def s11(t):
    xz = (12.0, 18.0); P = root(t, y=-.3, xz=xz, face=-1)
    it, info = HE.person(P, HE.swim_front(t * 1.2))
    c = cam((6, 30, 58), (2, 0, 14), fov=50)
    return scene(t, c, it, hero_at=xz), dict(shot='S11', info=info, P=P, c=c, drone=True)

def s12(t):
    u = seg(t, lt(13), END_ANIM)
    x, z = 12.0, 1.2 - 2.6 * u
    y = float(B.ground(x, z)) + .86
    ph = (t * 1.1) % 1.0
    pose = dict(freeFeet=True, lean=.18, footR=(.13, -.8, .25 * np.sin(2 * np.pi * ph)), footL=(-.13, -.8, -.25 * np.sin(2 * np.pi * ph)),
                kneeR=(.16, -.4, .6), kneeL=(-.16, -.4, .6), handR=(.2, -.05, .2), handL=(-.2, -.05, .2), elbowR=(.45, .1, -.1), elbowL=(-.45, .1, -.1),
                curlR=.5, curlL=.5, head=(0, .15), look=(0, -.1), eyes='open', brow=.5, mouth=.45)
    P = chain(T(x, y, z), Ry(np.pi))
    it, info = HE.person(P, pose); f = info['face']
    c = cam(f + np.array([1.3, .1, -2.6]), f + np.array([0, -.3, 0]), fov=44)
    return scene(t, c, it, hero_at=(x, z), close=True), dict(shot='S12', info=info, P=P, c=c)

# ------------------------------------------------------------------ the edit
def shot_table():
    return [('T0', 0.0, THUMB_T, thumb), ('S1', THUMB_T, lt(2) - .05, s1), ('S2', lt(2) - .05, lt(3) - .1, s2),
            ('S3', lt(3) - .1, lt(4) - .05, s3), ('S4', lt(4) - .05, lt(5) - .1, s4), ('S4F', lt(5) - .1, lt(6) - .05, s4f),
            ('S5', lt(6) - .05, lt(7) - .05, s5), ('S6', lt(7) - .05, lt(8) - .05, s6), ('S7', lt(8) - .05, lt(9) - .05, s7),
            ('S8', lt(9) - .05, lt(10) - .05, s8), ('S9', lt(10) - .05, lt(11) - .05, s9), ('S10', lt(11) - .05, lt(12) - .05, s10),
            ('S11', lt(12) - .05, lt(13) - .05, s11), ('S12', lt(13) - .05, END_ANIM + 5, s12)]

def build(t):
    for name, a, b, fn in shot_table():
        if a <= t < b: return fn(t)
    return s12(t)
