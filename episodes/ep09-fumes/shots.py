"""Ep09 'Generator fumes are filling your room': every shot as a function of animation time t (seconds).
Authored on provisional word times (words.json from est_words.py); voice_build.py later writes words_new.json from the
picked take and anim_time() warps the real narration onto these times word by word (as Ep05-Ep08).
World: set9.py (Ep04 bedroom re-dressed, parlour + generator beyond the door, yard outside). Hero: hero9.py.
Carbon monoxide has no colour; the video shows it as a dull red haze and the overlay says so on screen every time it is
first seen ("SHOWN IN RED. IN REAL LIFE YOU CAN'T SEE IT")."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (HERE, ROOT, os.path.join(ROOT, 'episodes', 'ep01v2')):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in, clamp01
from engine3d.gl import Mat
import set9 as St, hero9 as HE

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
        if w['w'].strip('.,?!":').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError(word)
def lt(i): return WORDS['lines'][i - 1]['s']
def le(i): return WORDS['lines'][i - 1]['e']
FREEZE = (le(5) + .15, lt(6) - .25)
T_OFF = wt('switch') + .25           # he flips the generator's switch on his way out
THUMB_T = 0.3

def W(M, p): return (M @ np.r_[p, 1.0])[:3]
def cam(eye, target, fov=40, ap=.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=200.)
def setcam(c): CAM_EYE[0] = np.asarray(c['eye'], float); return c
def lerpcam(a, b, u):
    u = float(np.clip(u, 0, 1))
    return dict(eye=mix3(a['eye'], b['eye'], u), target=mix3(a['target'], b['target'], u), fov=lerp(a['fov'], b['fov'], u),
                roll=lerp(a.get('roll', 0), b.get('roll', 0), u), aperture=lerp(a['aperture'], b['aperture'], u), focus=lerp(a['focus'], b['focus'], u), far=200.)
def handheld(c, t, k=1.0):
    c = dict(c); n = np.array([noise1(t * .9, 1), noise1(t * .8, 2) * .6, noise1(t * .7, 3)]) * .012 * k
    c['eye'] = c['eye'] + n; c['target'] = c['target'] + n * .5; c['roll'] = c.get('roll', 0) + noise1(t * .5, 4) * .006 * k; return c

def init_textures(R): St.register(R); HE.register(R)

# ------------------------------------------------------------------ how much CO is in the bedroom (0..1) over the story
def co_level(t):
    k = .35 + .35 * smooth(seg(t, 0, lt(3))) + .15 * smooth(seg(t, lt(3), lt(5)))
    k -= .06 * smooth(seg(t, lt(6) + .5, le(6)))             # A: the open window barely thins it
    k += .3 * smooth(seg(t, lt(7), le(7)))                     # B: lying back down, it keeps building
    return float(np.clip(k, 0, 1))

# ------------------------------------------------------------------ particles: the CO haze (red, shown only so you can see it) and exhaust smoke
_r = np.random.default_rng(9); HN = 1100
_hx = _r.uniform(-1.95, 1.95, HN); _hy = _r.uniform(.05, 2.4, HN); _hz = _r.uniform(-1.95, 2.15, HN)
_hph = _r.uniform(0, 6.28, HN); _hs = _r.uniform(.22, .55, HN); _hd = _r.uniform(0, 1, HN)
def _pack(p, size, col, a, kind=1):
    n = len(p); o = np.zeros((n, 12), np.float32)
    o[:, :3] = p; o[:, 3] = size; o[:, 4:7] = col; o[:, 7] = a; o[:, 11] = kind
    return o
CO_COL = np.array([1.15, .16, .2])
CAM_EYE = [np.zeros(3)]
def _near_fade(p, r0=.7, r1=1.6):
    d = np.linalg.norm(p - CAM_EYE[0], axis=1); return np.clip((d - r0) / (r1 - r0), 0, 1)
def co_haze(t, level, dens=1.0, parlour=True):
    """the room fills from the door: particles nearer the door appear first"""
    if level <= 0: return np.zeros((0, 12), np.float32)
    dist = (_hz - St.Z0) / (St.Z1 - St.Z0)                  # 0 at the door, 1 at the bed head
    on = np.clip((level * 1.25 - dist * .9 - _hd * .25) * 3, 0, 1)
    m = on > .01
    p = np.c_[_hx + .12 * np.sin(t * .23 + _hph), _hy + .06 * np.sin(t * .31 + _hph * 1.3), _hz + .1 * np.cos(t * .19 + _hph)][m]
    a = .075 * on[m] * dens * (.6 + .4 * level) * _near_fade(p)
    col = np.tile(CO_COL, (m.sum(), 1)) * (.8 + .4 * _hd[m, None])
    out = [_pack(p, _hs[m] * (1 + .3 * level), col, a)]
    # the stream through the door gap
    n = 160; rr = np.random.default_rng(int(t * 3) % 7 + 11)
    u = (t * .25 + np.linspace(0, 1, n) + rr.uniform(0, .02, n)) % 1.0
    gx = St.DOOR_X0 + St.DOOR_W * .82 + rr.uniform(-.12, .12, n); gy = rr.uniform(.1, 2.0, n)
    gp = np.c_[gx + .3 * u, gy, St.Z0 - .5 + 1.6 * u]
    out.append(_pack(gp, .18 + .25 * u, np.tile(CO_COL * 1.1, (n, 1)), .14 * dens * np.sin(np.pi * u) * _near_fade(gp)))
    if parlour:
        pp = np.c_[_r.uniform(-2.5, 3.0, 300), _r.uniform(.05, 2.4, 300), _r.uniform(-5.4, -2.3, 300)]
        pp = pp + np.c_[.1 * np.sin(t * .3 + np.arange(300)), 0 * pp[:, 1], 0 * pp[:, 1]]
        out.append(_pack(pp, .45, np.tile(CO_COL, (300, 1)), .08 * dens * _near_fade(pp)))
    return np.concatenate(out).astype(np.float32)

def exhaust(t, src, k=1.0, n=140):
    """grey puffs from the muffler, rising and drifting toward the bedroom door"""
    i = np.arange(n); per = 2.6; u = ((t / per) + i / n) % 1.0
    d = np.array([St.DOOR_CX, 1.2, St.Z0]) - src; d[1] = .0; d = d / np.linalg.norm(d)
    p = src + np.outer(u, d * 1.4) + np.c_[.1 * np.sin(i * 1.7 + t), .9 * u ** .8, .1 * np.cos(i * 2.3 + t)]
    col = np.tile([.75, .72, .7], (n, 1))
    return _pack(p, .06 + .35 * u, col, .32 * k * (1 - u) * np.minimum(u * 8, 1) * _near_fade(p, .4, 1.0))

# ------------------------------------------------------------------ looks
ENV_IN = dict(sunDir=tuple(norm(np.array([.4, -.8, .3]))), sunCol=(.05, .06, .09), skyAmb=(.16, .13, .1), groundAmb=(.09, .07, .05),
              fogCol=(.06, .03, .03), fogDens=.02, shadowRadius=6.0, envK=.25, skinRim=.6, stars=0.0,
              skyHi=(.002, .004, .01), skyLo=(.01, .015, .03))
POST_IN = dict(tone='agx', punch=1.05, expo=1.35, bloomThr=1.2, bloomK=.35, vig=.3, grain=.03, ca=.0005, contrast=1.12, sat=1.08,
               gain=(1.0, 1.0, .98), lift=(.004, .002, .0), ao=.75, aoR=.4, aoStr=1.4, mblur=.0)
ENV_OUT = dict(sunDir=tuple(norm(np.array([-.35, -.6, -.4]))), sunCol=(.5, .62, 1.0), skyAmb=(.16, .2, .32), groundAmb=(.08, .07, .07),
               fogCol=(.05, .06, .1), fogDens=.012, shadowRadius=16.0, envK=.4, skinRim=1.0, stars=.8,
               skyHi=(.01, .02, .06), skyLo=(.06, .08, .16), skyGlow=(.04, .03, .03), glowK=.3)

def bulb_light(k=1.0): return dict(pos=tuple(St.BULB + np.array([0, -.08, 0])), col=(2.6 * k, 1.85 * k, .95 * k), radius=7.0)
def scene(t, c, items, lights, env=None, post=None, parts=None):
    e = dict(ENV_IN); e['shadowCenter'] = tuple(c['target'])
    if env: e.update(env)
    p = dict(POST_IN)
    if post: p.update(post)
    sc = dict(time=t, cam=c, env=e, post=p, items=list(items), lights=lights[:16])
    CAM_EYE[0] = np.asarray(c['eye'], float)
    if parts is not None and len(parts):
        sc['particles'] = [(parts, 'alpha')]; sc['partSoft'] = .45
    return sc

def bulb_k(t):
    """the bulb runs off the generator; in B (lying back down) the picture itself fades as he does"""
    return 1.0
def gen_on(t): return 0.0 if t >= T_OFF else 1.0
def room(t, door=.8, duvet_back=0.0, window_open=0.0, ceiling=True, kid=True, kid_pose=None, kid_on=True):
    it = St.bedroom(t, door=door, duvet_back=duvet_back, window_open=window_open)
    if not ceiling: it = [x for x in it if not (x[0] == 'box' and x[1][1, 3] > St.H - .01)]
    it += St.parlour(); g, src = St.generator(t, running=gen_on(t)); it += g
    if kid and kid_on:
        P = chain(T(-1.45, .27, -.45), Ry(np.pi), Rx(-np.pi / 2))
        k_it, _ = HE.person(P, kid_pose or HE.LIE, kid=True); it += k_it
    return it, src
FILL = [None]
def room_lights(t, extra=()):
    fl = [dict(pos=tuple(CAM_EYE[0] + np.array([0, .35, 0])), col=(.3, .31, .35), radius=2.6)]
    return fl + [bulb_light(bulb_k(t)), dict(pos=(1.4, 1.6, -3.0), col=(.35, .3, .26), radius=4.0),        # spill into the parlour
            dict(pos=(-1.5, 1.6, .55), col=(.12, .15, .28), radius=3.0)] + list(extra)                  # cool night at the window

# hero in bed: lying (head at +z, against the headboard) or sitting up (pelvis on the mattress, facing the door)
BEDX = St.Hs.BED['x'] + .25
def hero_lying(t, pose=None):
    P = chain(T(BEDX, .62, 1.05), Ry(np.pi), Rx(-np.pi / 2))
    P = chain(T(0, 0, 0), P)
    return HE.person(P, pose or HE.LIE)
def hero_sitting(t, pose=None, u=1.0):
    """u 0 lying .. 1 sat up (the root pitches up around the hips)"""
    P = chain(T(BEDX, .6, 1.05 + .5 * u), Ry(np.pi), Rx(-np.pi / 2 * (1 - u) - .05 * u))
    return HE.person(P, pose or HE.SITUP)

# ------------------------------------------------------------------ T0 cover: sat up, hand on his head, red haze around him, the door behind
def thumb(t):
    tt = 8.5
    it, info = hero_sitting(tt, dict(HE.SITUP, eyes='open', brow=1.0, mouth=.3)); f = info['face']
    r, src = room(tt); it += r
    c = cam(f + np.array([.55, .05, -1.45]), f + np.array([-.1, -.12, 0]), fov=46)
    setcam(c); parts = np.concatenate([co_haze(tt, .9, 1.1), exhaust(tt, src)])
    return scene(tt, c, it, room_lights(tt), parts=parts), dict(shot='T0', info=info, c=c)

# ------------------------------------------------------------------ S1 "Generator fumes are filling your room": over the sleeper to the door
def s1(t):
    it, info = hero_lying(t); f = info['face']
    r, src = room(t); it += r
    t_cut = wt('And') - .1                  # hold on his sleeping face, then cut to the door where the haze comes in
    if t < t_cut:
        u = ease_io(seg(t, THUMB_T, t_cut))
        c = lerpcam(cam(f + np.array([.12, .95, -.38]), f + np.array([0, -.04, -.12]), fov=44),
                    cam(f + np.array([.1, .8, -.32]), f + np.array([0, -.04, -.12]), fov=42), u)
    else:
        u = ease_io(seg(t, t_cut, lt(2)))
        c = lerpcam(cam(np.array([BEDX - .2, 1.55, 2.05]), np.array([St.DOOR_CX, .95, St.Z0]), fov=48),
                    cam(np.array([BEDX - .1, 1.45, 1.75]), np.array([St.DOOR_CX, .9, St.Z0]), fov=44), u)
    c = handheld(c, t, .5)
    setcam(c); parts = np.concatenate([co_haze(t, co_level(t)), exhaust(t, src)])
    return scene(t, c, it, room_lights(t), parts=parts), dict(shot='S1', info=info, c=c)

# ------------------------------------------------------------------ S2 "Power's out, so the generator's running in the next room."
def s2(t):
    r, src = room(t); it = list(r)
    u = ease_io(seg(t, lt(2), le(2)))
    g = St.GEN + np.array([0, .3, 0])
    a = cam(g + np.array([.85, .05, -1.25]), g + np.array([-.15, -.02, .3]), fov=42)
    b = cam(g + np.array([.75, .4, -1.75]), g + np.array([-.4, .15, .95]), fov=46)
    c = handheld(lerpcam(a, b, u), t, .8)
    L = room_lights(t, [dict(pos=tuple(g + np.array([.8, .9, .9])), col=(.9, .8, .7), radius=3.0)])
    setcam(c); parts = np.concatenate([co_haze(t, co_level(t), .8), exhaust(t, src, 1.3)])
    return scene(t, c, it, L, parts=parts), dict(shot='S2', info={}, c=c, gen=True)

# ------------------------------------------------------------------ S3 "Two A.M. You wake up. Pounding headache. Dizzy. Sick."
def s3(t):
    u = smooth(seg(t, wt('wake') - .1, wt('wake') + .9))
    pose = HE.SITUP if u > .6 else dict(HE.LIE, eyes='open' if t > wt('wake') else 'shut')
    it, info = hero_sitting(t, pose, u); f = info['face']
    r, src = room(t); it += r
    c = cam(f + np.array([.75, .25, -1.9]), f + np.array([-.1, -.25, 0]), fov=44)
    c = handheld(c, t, .5)
    setcam(c); parts = np.concatenate([co_haze(t, co_level(t)), exhaust(t, src)])
    return scene(t, c, it, room_lights(t), parts=parts), dict(shot='S3', info=info, c=c)

# ------------------------------------------------------------------ S4 the choice: the room from above (ceiling off), brother on his mattress, cards
def s4(t):
    it, info = hero_sitting(t, HE.SITUP_LOOK); r, src = room(t); it += r
    u = ease_io(seg(t, lt(4), le(4)))
    f = info['face']
    a = cam((1.25, 2.05, -1.15), f + np.array([.35, -.3, -.35]), fov=50); b = cam((1.1, 1.95, -.85), f + np.array([.3, -.32, -.3]), fov=48)   # high corner by the door: him, his brother, the haze
    c = handheld(lerpcam(a, b, u), t, .4)
    setcam(c); parts = co_haze(t, co_level(t), .6)
    return scene(t, c, it, room_lights(t), parts=parts), dict(shot='S4', info=info, c=c)

def s4f(t):
    """'Pick one. Right now.' and the 3-2-1: back on his face"""
    it, info = hero_sitting(t, dict(HE.SITUP, handR=(.3, -.05, .32), elbowR=(.5, .15, -.05), palmR=(0, -1, 0), curlR=.5, eyes='wide', look=(0, 0)))
    f = info['face']; r, src = room(t); it += r
    c = cam(f + np.array([.3, .05, -1.25]), f + np.array([0, -.2, 0]), fov=46)
    frozen = 1.0 if FREEZE[0] <= t < FREEZE[1] else 0.0
    setcam(c); parts = co_haze(t, co_level(t))
    return scene(t, handheld(c, t, .3), it, room_lights(t), parts=parts), dict(shot='S4F', info=info, c=c, frozen=frozen)

# ------------------------------------------------------------------ S5 A: he opens the window; the haze barely thins
WIN_SPOT = np.array([-1.5, .0, 1.3])
def s5(t):
    P = chain(T(WIN_SPOT[0], .86, WIN_SPOT[2]), Ry(-2.07))
    it, info = HE.person(P, HE.WINDOW); f = info['face']
    wo = smooth(seg(t, lt(6) + .1, lt(6) + 1.1))
    r, src = room(t, window_open=wo); it += r
    c = cam(np.array([.4, 1.5, -.8]), np.array([-1.5, 1.3, 1.1]), fov=50)
    L = room_lights(t, [dict(pos=(-2.6, 1.6, .5), col=(.25, .32, .6), radius=3.5)])
    setcam(c); parts = co_haze(t, co_level(t), .3)
    return scene(t, handheld(c, t, .5), it, L, parts=parts), dict(shot='S5', info=info, c=c)

# ------------------------------------------------------------------ S6 B: painkiller and bed; he lies back, eyes close, the room fades
def s6(t):
    u = 1 - smooth(seg(t, lt(7), lt(7) + 1.0))
    it, info = hero_sitting(t, HE.LIE if u < .4 else HE.SITUP, u); f = info['face']
    r, src = room(t); it += r
    c = cam(f + np.array([.35, .95, -.75]), f + np.array([0, -.05, 0]), fov=46)
    fade = smooth(seg(t, wt('Asleep') - .2, le(7)))
    post = dict(expo=1.35 - .55 * fade, vig=.3 + .5 * fade, sat=1.15 - .5 * fade)
    setcam(c); parts = co_haze(t, co_level(t), 1.2)
    return scene(t, c, it, room_lights(t), post=post, parts=parts), dict(shot='S6', info=info, c=c)

# ------------------------------------------------------------------ S7 C: get out. He shakes his brother awake
def s7(t):
    P = chain(T(-.85, .8, .5), Ry(-np.pi / 2 - .55))
    it, info = HE.person(P, HE.SHAKE); f = info['face']
    kp = dict(HE.LIE, eyes='open' if t > wt('everyone', 2) + .3 else 'shut', brow=.6)
    r, src = room(t, door=1.25, kid_pose=kp); it += r
    c = cam((-1.75, 1.05, -1.0), (-1.15, .75, .35), fov=58)
    setcam(c); parts = co_haze(t, co_level(t), .45)
    return scene(t, handheld(c, t, 1.0), it, room_lights(t), parts=parts), dict(shot='S7', info=info, c=c)

# ------------------------------------------------------------------ S7b on the way out: past the generator, he switches it off
def s7b(t):
    gp = St.GEN; yaw = St.GEN_YAW
    dvec = np.array([np.cos(yaw), 0, -np.sin(yaw)])
    P = chain(T(gp[0] + .5 * dvec[0], .86, gp[2] + .5 * dvec[2]), Ry(-1.07))
    sw = (chain(T(*gp), Ry(yaw)) @ np.array([.29, .3, -.08, 1.0]))[:3]
    reach = smooth(seg(t, wt('switch') - .5, wt('switch') + .1))
    Pin = np.linalg.inv(P)
    hl = (Pin @ np.r_[sw + np.array([.04, .02, 0]), 1])[:3]
    pose = dict(HE.STAND, lean=.55 * reach, handR=tuple(lerp(np.array([.27, -.03, .06]), hl, reach)), elbowR=(.5, .15, -.2), palmR=(0, 0, 1), curlR=.35,
                head=(0, .25 * reach), look=(0, -.3 * reach), eyes='open', brow=.8, mouth=.3)
    it, info = HE.person(P, pose); f = info['face']
    Pk = chain(T(2.75, .86 * .84, -2.75), Ry(-1.9)); k_it, _ = HE.person(Pk, dict(HE.STAND, eyes='open', brow=.7), kid=True); it += k_it
    r, src = room(t, door=1.3, kid_on=False); it += r
    g = St.GEN + np.array([0, .3, 0])
    c = cam(gp - dvec * 1.7 + np.array([.3, 1.55, .45]), (g * .4 + f * .6) + np.array([0, .12, 0]), fov=52)
    L = room_lights(t, [dict(pos=tuple(g + np.array([.8, 1.1, -.9])), col=(.9, .8, .7), radius=3.2)])
    setcam(c); parts = np.concatenate([co_haze(t, co_level(t), .5), exhaust(t, src, 1.0 * gen_on(t))])
    return scene(t, handheld(c, t, .8), it, L, parts=parts), dict(shot='S7b', info=info, c=c, gen=True)

# ------------------------------------------------------------------ S8 outside in the yard: fresh air, then the call
def yard_scene(t, c, it, extra=()):
    o = St.YARD
    L = [dict(pos=tuple(o + np.array([.8, 2.3, .2])), col=(2.2, 1.6, .8), radius=8.0)] + list(extra)
    return scene(t, c, it, L, env=ENV_OUT, post=dict(expo=1.25, sat=1.1))
def s8(t):
    o = St.YARD
    P = chain(T(o[0] + .4, .86, o[2] + 3.0), Ry(.25))
    shout = smooth(seg(t, wt('shout') - .3, wt('shout'))) * (1 - smooth(seg(t, wt('call') - .4, wt('call'))))
    pose = dict(HE.BREATHE, handR=tuple(lerp(np.array([.27, -.03, .06]), np.array([.1, .72, .24]), shout)), elbowR=(.5, .2, -.2), palmR=(-1, 0, 0), curlR=.4,
                head=(-.5 * shout, -.1 * shout), mouth=.45 + .5 * shout)
    scr = Mat((.6, .8, 1.0), .2, emis=(2.2, 2.6, 3.0), shadow=False)
    it, info = HE.person(P, pose, screen=scr if pose is HE.PHONE else None); f = info['face']
    Pk = chain(T(o[0] - .55, .86, o[2] + 2.7), Ry(.5))
    k_it, _ = HE.person(Pk, dict(HE.BREATHE, mouth=.4), kid=True); it += k_it
    it += St.yard(t)
    c = cam(f + np.array([.8, -.05, 2.3]), f + np.array([-.45, -.25, 0]), fov=48)
    return yard_scene(t, handheld(c, t, .6), it), dict(shot='S8', info=info, c=c)

# ------------------------------------------------------------------ S9 the rule: generator outside, 20 ft (6 m) from the house
def s9(t):
    o = St.YARD
    P = chain(T(o[0] + .4, .86, o[2] + 3.0), Ry(.25))
    it, info = HE.person(P, dict(HE.STAND, head=(.4, 0), look=(.5, 0)))
    it += St.yard(t)
    G = chain(T(*(St.GEN_YARD - St.GEN)))
    g, src = St.generator(t); it += [(k, G @ m, mt) for k, m, mt in g]
    u = ease_io(seg(t, lt(10), le(10)))
    a = cam(o + np.array([4.6, 5.0, 12.5]), o + np.array([3.4, .4, 3.2]), fov=56)
    b = cam(o + np.array([4.4, 6.2, 13.5]), o + np.array([3.4, .3, 3.3]), fov=58)
    c = lerpcam(a, b, u)
    sc = yard_scene(t, c, it, [dict(pos=tuple(St.GEN_YARD + np.array([.8, 1.5, .8])), col=(.6, .55, .5), radius=3.5)])
    sc['particles'] = [(exhaust(t, src + (St.GEN_YARD - St.GEN), .9), 'alpha')]
    return sc, dict(shot='S9', info=info, c=c, wide=True)

# ------------------------------------------------------------------ S10 recap, S11 share (wide yard, both safe on the step)
def s10(t):
    o = St.YARD
    P = chain(T(o[0] + .3, .86, o[2] + 3.0), Ry(.15)); it, info = HE.person(P, dict(HE.STAND, head=(0, -.05)))
    Pk = chain(T(o[0] - .45, .86, o[2] + 2.9), Ry(.3)); k_it, _ = HE.person(Pk, HE.STAND, kid=True); it += k_it
    it += St.yard(t)
    c = cam(o + np.array([.6, 1.2, 9.5]), o + np.array([0, 1.4, 2.0]), fov=50)
    return yard_scene(t, c, it), dict(shot='S10', info=info, c=c, wide=True)

def s11(t):
    sc, inf = s10(t)
    u = ease_io(seg(t, lt(12), END_ANIM))
    o = St.YARD
    sc['cam'] = lerpcam(cam(o + np.array([.6, 1.2, 9.5]), o + np.array([0, 1.4, 2.0]), fov=50), cam(o + np.array([.4, 2.5, 13.0]), o + np.array([0, 1.6, 1.0]), fov=50), u)
    inf['shot'] = 'S11'
    return sc, inf

# ------------------------------------------------------------------ the edit
def shot_table():
    return [('T0', 0.0, THUMB_T, thumb), ('S1', THUMB_T, lt(2) - .05, s1), ('S2', lt(2) - .05, lt(3) - .05, s2),
            ('S3', lt(3) - .05, lt(4) - .05, s3), ('S4', lt(4) - .05, lt(5) - .1, s4), ('S4F', lt(5) - .1, lt(6) - .05, s4f),
            ('S5', lt(6) - .05, lt(7) - .05, s5), ('S6', lt(7) - .05, lt(8) - .05, s6), ('S7', lt(8) - .05, wt('If') - .1, s7),
            ('S7b', wt('If') - .1, lt(9) - .05, s7b), ('S8', lt(9) - .05, lt(10) - .05, s8), ('S9', lt(10) - .05, lt(11) - .05, s9),
            ('S10', lt(11) - .05, lt(12) - .05, s10), ('S11', lt(12) - .05, END_ANIM + 5, s11)]

def build(t):
    for name, a, b, fn in shot_table():
        if a <= t < b: return fn(t)
    return s11(t)
