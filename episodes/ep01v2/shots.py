"""Episode 1 'Your car just went off a bridge': every shot as a function of global time t (seconds)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import numpy as np, json
from engine3d.mathx import *
from engine3d.gl import Mat
import models as md
from models import M
import hero_rt
md.person = hero_rt.person   # studio-style hero, same pose interface

WORDS = json.load(open(os.path.join(ROOT, 'episodes/ep01/words.json')))
SPLASH = 2.0
CLOCK_STOP = 52.93
FREEZE = (17.3, 18.6)   # 3-2-1 countdown window (animation time)

# ---- time warp: the animation is authored on the original take's word times ("animation time").
# A new narration (words_new.json, same script) is mapped onto it word by word, so every action stays on its word.
_NEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'words_new.json')
END_ANIM = 59.6
if os.path.exists(_NEW):
    _nw = json.load(open(_NEW))
    _old = [w['s'] for w in WORDS['words']]; _new = [w['s'] for w in _nw['words']]
    assert len(_old) == len(_new), (len(_old), len(_new))
    WARP_N = np.array([0.0] + _new + [_nw['dur']]); WARP_O = np.array([0.0] + _old + [END_ANIM])
    END_OUT = _nw['dur']
else:
    WARP_N = WARP_O = np.array([0.0, END_ANIM]); END_OUT = END_ANIM
def anim_time(t_out):
    return float(np.interp(t_out, WARP_N, WARP_O))

def wt(word, n=1):
    """start time of the n-th occurrence of a word (case-insensitive, punctuation stripped)."""
    k = 0
    for w in WORDS['words']:
        if w['w'].strip('.,?!').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError(word)

ENV = dict(sunDir=(-.35, -.55, -.75), sunCol=(.07, .085, .12), skyAmb=(0, 0, 0), groundAmb=(0, 0, 0),
           fogCol=(.04, .045, .08), fogDens=.004, waterY=0.0, stars=0.0, horizFog=0.0,
           uwCol=(.008, .042, .045), uwDens=.13, shadowRadius=12, envK=1.0,
           hdri=os.path.join(ROOT, 'assets/3d/env/shanghai_bund.npz'), hdriRot=.35, hdriK=.32, hdriBg=.9, hdriGround=.06)
POST = dict(tone='agx', punch=1.0, bloomThr=2.2, bloomK=.3, vig=.3, grain=.02, ca=.0008, contrast=1.02, sat=1.05, ao=.5)
WATER = dict(reflect=True, amp=1.0, deep=(.001, .004, .006), alpha=.98, rDist=(.03, .22), micro=.32, streak=9.0, reflK=.6)

def W(P, p):
    return (P @ np.r_[p, 1.0])[:3]

def cam(eye, target, fov=38, ap=.22, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus)

def lerpcam(a, b, u):
    return dict(eye=mix3(a['eye'], b['eye'], u), target=mix3(a['target'], b['target'], u), fov=lerp(a['fov'], b['fov'], u),
                roll=lerp(a.get('roll', 0), b.get('roll', 0), u), aperture=lerp(a['aperture'], b['aperture'], u),
                focus=lerp(a['focus'], b['focus'], u))

def shake(c, t, amt, freq=17):
    if amt <= 0: return c
    c = dict(c); o = np.array([noise1(t * freq, 1), noise1(t * freq, 2), noise1(t * freq, 3)]) * amt
    c['eye'] = c['eye'] + o; c['target'] = c['target'] + o * .5; return c

# ---------------- car motion
def float_P(t, y=-.72, pitch=7.0):
    return chain(T(0, y + .03 * np.sin(t * 1.7), 0), Rx(np.radians(pitch) + .012 * np.sin(t * 1.3)), Rz(.018 * np.sin(t * 1.1)))

def air_P(t):
    tau = 1.04 * (t / SPLASH) ** 1.5
    pos = np.array([0, 5.3 + .4 * tau - 4.9 * tau * tau, -5.6 + 4.2 * tau])
    pitch = np.radians(20 + 20 * tau / 1.04)
    return chain(T(*pos), Rx(pitch), Rz(.06 * tau))

def settle_P(t):
    u = t - SPLASH
    y = -.72 - .9 * np.exp(-2.2 * u) * np.cos(u * 3.4) + .03 * np.sin(t * 1.7)
    z = -1.2 * np.exp(-2.5 * u)
    pitch = 7 + 31 * np.exp(-2.6 * u) * np.cos(u * 2.6)
    return chain(T(0, y, z), Rx(np.radians(pitch)), Rz(.06 * np.exp(-u) + .018 * np.sin(t * 1.1)))

def car_main(t):
    if t < SPLASH: return air_P(t)
    if t < SPLASH + 4: return settle_P(t)
    return float_P(t)

def cabin_level(t):
    """water inside the cabin (car-local y): a slow leak from the splash on, still well below the side-window sill (1.02)."""
    return .37 + .27 * smooth(seg(t, SPLASH + .5, 53.0))

# ---------------- particles
def splash_particles(t, t0, origin, n=320, seed=1, power=1.0, mat=None, size=1.0):
    u = t - t0
    if u < 0 or u > 2.6: return []
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0, 2 * np.pi, n); sp = rng.uniform(1.5, 6.5, n) * power; up = rng.uniform(2, 8.5, n) * power
    r0 = rng.uniform(.3, 1.6, n)
    x = origin[0] + np.cos(ang) * (r0 + sp * u * .55); z = origin[2] + np.sin(ang) * (r0 + sp * u * .55)
    y = origin[1] + up * u - 4.9 * u * u
    s = rng.uniform(.02, .06, n) * size * (1 - np.clip(u / 2.6, 0, 1)) ** .5 * (y > -.05)
    inst = np.stack([x, y, z, s, np.ones(n), np.ones(n), np.ones(n), np.ones(n)], 1).astype('f4')
    inst = inst[s > .005]
    return [('sphLo', np.eye(4), mat or M['splash'], inst)] if len(inst) else []

def bubbles(t, P, n=60, seed=4, src=((0, 1.2, 0),), spread=(.8, .3, 1.6), rate=1.0):
    """air escaping the car: many tiny bubbles and a few large wobbling ones. Rise speed grows with size,
    large bubbles flatten and wobble, streams leave from the given leak points at irregular moments."""
    rng = np.random.default_rng(seed)
    m = int(n * 1.6)
    size = np.exp(rng.normal(np.log(.018), .55, m)).clip(.005, .09)
    speed = (.5 + 7.5 * np.sqrt(size)) * rate
    life = 4.5 / speed + .5
    ph = rng.uniform(0, 1, m) * life
    s0 = np.array([src[i % len(src)] for i in range(m)], float) + rng.normal(0, 1, (m, 3)) * np.array(spread) * .35
    u = (t + ph) % life
    base = np.array([W(P, s0[i]) for i in range(m)])
    pts = base.copy(); pts[:, 1] += u * speed
    wob = rng.uniform(2, 6, m); amp = .02 + .6 * size
    pts[:, 0] += np.sin(u * wob + ph) * amp; pts[:, 2] += np.cos(u * wob * .8 + ph) * amp
    keep = pts[:, 1] < -.03
    small = keep & (size < .035); big = keep & (size >= .035)
    out = []
    if small.any():
        inst = np.c_[pts[small], size[small] * (1 + .15 * np.sin(u[small] * 9)), np.ones((small.sum(), 4))].astype('f4')
        out.append(('sphLo', np.eye(4), M['bubble'], inst))
    for i in np.where(big)[0]:   # flattened, wobbling caps
        sq = .62 + .12 * np.sin(u[i] * 14 + ph[i])
        out.append(('sph', chain(T(*pts[i]), Ry(u[i] * 3), Rz(.25 * np.sin(u[i] * 7)), S(size[i] * 1.15, size[i] * sq, size[i])), M['bubble']))
    return out

def light_cone(P, local, d=7, r=1.6, alpha=.12):
    tip = W(P, local); fwd = P[:3, 2] * .97 - P[:3, 1] * .25; fwd = norm(fwd)
    F = md.frame_of(fwd)
    # cone mesh is along +y with base at y=0 radius 1 and tip at y=1. Put tip at lamp: flip.
    m = chain(T(*(tip + fwd * d)), F, Rx(-np.pi / 2), S(r, d, r))
    return ('cone', m, M['ray'].but(alpha=alpha), None, -5)

def head_lights(P, on=1.0):
    if on <= 0.01: return []
    f = norm(P[:3, 2] - P[:3, 1] * .18)
    return [dict(pos=tuple(W(P, (x, .66, 2.3))), col=(9 * on, 8 * on, 6.5 * on), radius=30, dir=tuple(f), cone=26) for x in (.6, -.6)]

def cabin_light(P, k=1.0):
    return [dict(pos=tuple(W(P, (.2, 1.15, .45))), col=(.18 * k, .55 * k, .8 * k), radius=1.8)]

def key_light(P, local=(-.4, 1.6, 1.2), col=(.9, .75, .6), r=3.0):
    return [dict(pos=tuple(W(P, local)), col=col, radius=r)]

def hl_frame(P, x=.8, y0=1.02, y1=1.46, z0=-.1, z1=.9, k=1.0, th=.035):
    """emissive yellow frame around the driver's front side window."""
    mat = Mat((1, .85, .2), .5, emis=(6 * k, 4.6 * k, .9 * k), shadow=False)
    xx = x + .03
    return [md.box(xx, y0, (z0 + z1) / 2, th, th, z1 - z0, mat, P, 'box'), md.box(xx, y1, (z0 + z1 - .45) / 2, th, th, z1 - .45 - z0, mat, P, 'box'),
            md.seg_box((xx, y0, z0), (xx, y1, z0), th, th, mat, P), md.seg_box((xx, y0, z1), (xx, y1 - .02, z1 - .45), th, th, mat, P)]

def door_panel(P, ang, glow=0.0):
    """driver door drawn as its own slab so it can swing (hinge at front edge z=.93)."""
    H = P @ chain(T(.915, 0, .93), Ry(-ang))
    out = [('rbox', H @ chain(T(0, .66, -.53), S(.05, .64, 1.04)), M['car'] if glow <= 0 else M['car'].but(emis=(glow * 2.5, glow * 1.6, .1)))]
    if ang > .01:   # outer handle and inner trim travel with the door
        out.append(('rbox', H @ chain(T(.03, .86, -.83), S(.03, .035, .2)), M['chrome']))
        out.append(('box', H @ chain(T(-.12, .72, -.53), S(.02, .52, .98)), M['trim']))
        out.append(('rbox', H @ chain(T(-.145, .82, -.83), S(.05, .04, .4)), M['trim']))
        out.append(('quad', H @ chain(T(.0, 1.235, -.55), Ry(np.pi / 2), S(1.0, .46, 1)), M['glass'], None, .3))
    return out

# ---------------- 2D outline anchors (drawn by the UI, never glowing 3D objects)
def WIN_POLY(P): return [W(P, p) for p in ((.83, 1.03, -.08), (.83, 1.03, .88), (.83, 1.44, .44), (.83, 1.46, -.08))]
def DOOR_POLY(P): return [W(P, p) for p in ((.95, .36, -.1), (.95, .36, .92), (.95, 1.0, .92), (.95, 1.0, -.1))]
def WS_POLY(P):
    R_ = chain(T(0, 1.24, .705), Rx(-np.radians(54)))
    return [W(P, (R_ @ np.r_[x * .76, y * .32, 0, 1])[:3]) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

# ---------------- person poses
SEAT = md.SEATED
def pose(base=None, **k):
    p = dict(SEAT if base is None else base); p.update(k); return p

def person_at(P, p, root=None):
    R = md.driver_root(P) if root is None else root
    return md.person(R, p)

# ---------------- environment helpers
def base_scene(t, c, items, lights, water=True, under=False, wkw=None, env=None, post=None, hole=None):
    it, L = md.world(t)
    e = dict(ENV); e.update(env or {})
    p = dict(POST); p.update(post or {})
    w = dict(WATER, ripples=[], hole=hole)
    if wkw: w.update(wkw)
    return dict(time=t, cam=c, env=e, lights=(L + lights)[:16], water=w if water else None, items=it + items, post=p)

def ripples_for(t):
    r = [(0, -1.2, SPLASH, 1.4), (0, -1.2, SPLASH + .35, .7)]
    return [x for x in r if t >= x[2]]

# ======================================================================= SHOTS
def s1_fall(t):
    P = car_main(t)
    cp = W(P, (0, .8, 0))
    a = cam((2.4, 2.3, 8.8), (0, 5.0, -5.0), fov=50, ap=.04)
    b = cam((6.2, .8, 5.4), (0, 1.0, -1.0), fov=48, ap=.08)
    u = ease_io(seg(t, .2, 2.1))
    c = lerpcam(a, b, u)
    c['target'] = mix3(c['target'], cp, .55)
    c = shake(c, t, .12 * np.exp(-3 * max(0, t - SPLASH)) * (t > SPLASH))
    items = md.car_items(P, lights_on=1.0)
    items += person_at(P, pose(eyes='wide', brow=.45, mouth=.8, handR=(.2, .62, .5), handL=(-.2, .62, .5)))
    # bits of broken guard-rail falling with the car
    for i, (dx, dz, sp) in enumerate(((-1.3, .4, 1.0), (1.1, -.2, .8), (.5, 1.2, 1.3))):
        if t < SPLASH + .1:
            tau = 1.04 * (t / SPLASH) ** 1.5
            items.append(('box', chain(T(dx, 6.3 + .2 * i - 4.9 * tau * tau * sp, -6.6 + dz + 3 * tau), Rz(t * 3 + i), Rx(t * 2), S(.9, .08, .06)), M['rail']))
    items += splash_particles(t, SPLASH, (0, 0, -1.2), n=260, power=.7, size=.6)
    L = head_lights(P) + cabin_light(P)
    sc = base_scene(t, c, items, L, wkw=dict(ripples=ripples_for(t)))
    return sc, dict(shot='S1', P=P)

def s2_float(t):
    P = car_main(t)
    face = W(P, (.42, 1.3, -.2))
    a = cam((6.8, 1.6, 6.2), W(P, (0, .9, 0)), fov=40, ap=.12)
    b = cam((3.0, .85, 1.5), face, fov=30, ap=.42)
    u = ease_io(seg(t, 3.0, 6.6))
    c = lerpcam(a, b, u)
    c = shake(c, t, .025 + .05 * seg(t, 6.3, 6.9))
    eyes = 'wide' if t > 4.4 else 'open'
    items = md.car_items(P, cabin_water=cabin_level(t)) + person_at(P, pose(eyes=eyes, brow=.35 + .2 * seg(t, 4.5, 5), head=(.35 * smooth(seg(t, 3.5, 4.4)), 0), look=(1, 0), mouth=.4 * seg(t, 5, 5.4)))
    L = head_lights(P) + cabin_light(P) + key_light(P, (1.6, 1.6, 1.2), (.7, .55, .4), 3.5)
    sc = base_scene(t, c, items, L, wkw=dict(ripples=ripples_for(t)), hole=P)
    return sc, dict(shot='S2', P=P)

def phone_matrix(P, t):
    lift = smooth(seg(t, 7.3, 7.9))
    p0 = np.array([.15, .75, -.05]); p1 = np.array([.3, 1.2, .12])
    pos = mix3(p0, p1, lift)
    return P @ chain(T(*pos), Ry(np.pi - np.radians(25)), Rx(np.radians(-(75 - 55 * lift))))

def s3_phone(t):
    P = float_P(t)
    # cutaway from the passenger side: the whole seated driver, footwell, pedals and the first water on the floor
    c = cam(W(P, (-1.9, 1.2, .75)), W(P, (.42, .9, -.02)), fov=50, ap=.15)
    c['eye'] = c['eye'] + (W(P, (-1.45, 1.22, .55)) - c['eye']) * ease_io(seg(t, 7.0, 10.7))  # slow push
    c['focus'] = float(np.linalg.norm(W(P, (.42, 1.0, 0)) - c['eye']))
    Mph = phone_matrix(P, t)
    hand = np.linalg.inv(md.driver_root(P)) @ Mph[:, 3]
    p = pose(handR=tuple(hand[:3] + np.array([0, -.06, -.02])), elbowR=(.3, -.25, -.05), head=(-.1, .3), eyes='wide', brow=.55, mouth=.35, lean=-.02)
    if t > wt("Don't"):
        p['handR'] = tuple(hand[:3] + np.array([0, -.06, -.02]) - np.array([0, .25, .1]) * smooth(seg(t, 8.5, 9.1)))
    items = md.car_items(P, cabin_water=cabin_level(t), cut_left=True) + person_at(P, p)
    tex = TEX['phone']
    glow = 1.0
    if t > 9.1: Mph = P @ chain(T(.26, .95, .05), Ry(np.pi - np.radians(25)), Rx(np.radians(-60)))
    items += md.phone_items(Mph, tex, glow)
    L = head_lights(P) + cabin_light(P, 1.3) + [dict(pos=tuple(W(P, (.3, 1.25, .05))), col=(.4, 1.0, .6), radius=1.0)]
    sc = base_scene(t, c, items, L, hole=P)
    return sc, dict(shot='S3', P=P, phone=Mph[:3, 3])

def s4_choice(t):
    frz = wt('Pick')
    tw = min(t, frz) if t < 18.6 else t
    P = float_P(tw)
    ang = np.radians(20 + 95 * ease_io(seg(t, 10.75, frz)))
    rad = 6.6 - 1.2 * seg(t, frz, 18.6)
    ctr = W(P, (0, .95, 0))
    c = cam(ctr + np.array([np.sin(ang) * rad, 1.75 - .3 * seg(t, frz, 18.6), np.cos(ang) * rad]), ctr, fov=40, ap=.15)
    items = md.car_items(P, cabin_water=cabin_level(t))
    glow_door = seg(t, wt('door'), wt('door') + .25) * (1 - seg(t, wt('Smash'), wt('Smash') + .3))
    glow_ws = seg(t, wt('windshield'), wt('windshield') + .25) * (1 - seg(t, wt('Or'), wt('Or') + .3))
    items += door_panel(P, 0.0, 0.0)
    items += person_at(P, pose(eyes='wide', brow=.5, head=(.25 * np.sin(tw * 1.5), .05), look=(np.sin(tw * 2), 0)))
    L = head_lights(P) + cabin_light(P) + key_light(P, (1.8, 2, 1.5), (.6, .5, .4), 3.5)
    frozen = seg(t, frz, frz + .35)
    sc = base_scene(tw, c, items, L, post=dict(sat=1.05 - .55 * frozen, contrast=1.08 + .1 * frozen, vig=.42 + .25 * frozen), hole=P)
    return sc, dict(shot='S4', P=P, frozen=frozen, door_poly=DOOR_POLY(P), door_k=glow_door, ws_poly=WS_POLY(P), ws_k=glow_ws)

def s5_door(t):
    split = 22.45
    if t < split:
        # open the door: water pours in, the car sinks faster
        ang = np.radians(38) * smooth(seg(t, wt('Open', 2), wt('Open', 2) + .55))
        sink = ease_in(seg(t, 20.3, 22.4))
        P = chain(T(0, -.72 - 1.7 * sink, 0), Rx(np.radians(7 + 14 * sink)), Rz(np.radians(-6 * sink)))
        c = cam((3.6, 1.5, -2.6), W(P, (.8, .7, .2)), fov=40, ap=.2)
        c['target'] = c['target'] + np.array([0, .25 * sink, 0])
        c = shake(c, t, .02 + .03 * sink)
        items = md.car_items(P, door_cut=ang > .01, cabin_water=cabin_level(t) + .7 * ease_in(seg(t, 20.0, 22.4))) + door_panel(P, ang)
        p = pose(handL=(.0, .4, .55), handR=(.48, .3, .3), elbowR=(.6, .1, -.2), head=(.5, -.1), eyes='wide', brow=.5, mouth=.5 * sink)
        items += person_at(P, p)
        # inflow stream
        if t > 20.0:
            rng = np.random.default_rng(9); n = 420; ph = rng.uniform(0, 1, n)
            u = (t * 1.6 + ph) % 1.0
            gap = W(P, (1.0, .62, .5)); inn = W(P, (.5, .45, .0))
            pts = mix3(np.tile(gap, (n, 1)).T, np.tile(inn, (n, 1)).T, u).T + rng.normal(0, .05, (n, 3))
            pts[:, 1] -= u * u * .25
            inst = np.c_[pts, rng.uniform(.01, .028, n), np.ones((n, 4))].astype('f4')
            items.append(('sphLo', np.eye(4), M['splash'], inst))
        L = head_lights(P) + cabin_light(P) + key_light(P, (2.2, 1.6, 1.4), (.7, .6, .45), 3.5)
        sc = base_scene(t, c, items, L, wkw=dict(alpha=.5, ripples=[(1.1, .3, 20.0, .8)]))
        return sc, dict(shot='S5a', P=P, sink=sink)
    # the water pins it shut: car deeper (water above the door), x-ray water, pressure arrows
    P = chain(T(0, -1.05 + .02 * np.sin(t * 1.7), 0), Rx(np.radians(9)))
    # side-on at the waterline: the surface cuts across the closed door, arrows press on the part under water
    c = cam((4.6, -.55, 2.4), W(P, (.9, .75, .2)), fov=40, ap=.08)
    c['eye'] = c['eye'] + np.array([-.45, -.05, -.35]) * ease_io(seg(t, split, 26.1))
    items = md.car_items(P, cabin_water=cabin_level(t)) + door_panel(P, 0.0)
    push = .5 + .5 * np.sin(t * 9)
    p = pose(handL=(.38, .45, .35), handR=(.42, .3, .05), elbowL=(-.1, .0, .1), elbowR=(.2, -.1, -.3), head=(.6, .1), eyes='shut' if push > .6 else 'wide', brow=.6, mouth=.6, lean=-.25)
    items += person_at(P, p)
    k = seg(t, wt('pins'), wt('pins') + .4)
    arrows = []
    for iy, y in enumerate((.32, .58, .84)):
        for iz, z in enumerate((-.05, .35, .75)):
            L_ = .6 * (1 + .08 * np.sin(t * 6 + iy + iz))
            arrows.append((W(P, (.97 + L_, y, z)), W(P, (.99, y, z))))
    L = cabin_light(P) + key_light(P, (2.4, 2.0, 1.6), (.7, .6, .45), 4)
    sc = base_scene(t, c, items, L, wkw=dict(alpha=.45, ripples=[]))
    return sc, dict(shot='S5b', P=P, arrows=W(P, (1.3, .9, .3)), k=k, arrow_pairs=arrows)

def s6_windshield(t):
    P = float_P(t)
    c = cam(W(P, (-.9, 1.85, 3.9)), W(P, (.15, 1.15, .4)), fov=38, ap=.25)
    c['eye'] = c['eye'] + (W(P, (-.3, 1.55, 2.6)) - c['eye']) * ease_io(seg(t, 26.1, 31.8))
    hit = wt('crack'); prog = ease_out(seg(t, hit - .05, hit + .6)) * .65 + .35 * seg(t, hit + .6, 31.5)
    if t < hit - .05: prog = 0
    items = md.car_items(P, cabin_water=cabin_level(t), wind_crack=crack_mat(prog))
    sw = seg(t, hit - .4, hit - .05) * (1 - seg(t, hit + .1, hit + .5))
    p = pose(handR=tuple(mix3((.15, .45, .56), (.05, .62, .78), sw)), elbowR=(.4, .3, .1), eyes='wide' if t < hit else 'shut' if t < hit + .2 else 'wide', brow=.5, mouth=.5 * sw, head=(0, .1))
    items += person_at(P, p)
    L = head_lights(P) + cabin_light(P, 1.2) + key_light(P, (-1.0, 2.4, 2.6), (.75, .65, .55), 4.5)
    sc = base_scene(t, c, items, L, hole=P)
    return sc, dict(shot='S6', P=P, ws=W(P, (0, 1.25, .7)))

def s7_wait(t):
    u = seg(t, 31.8, 36.7)
    P = chain(T(0, -2.0 - 3.2 * u, 1.0 * u), Rx(np.radians(26 + 6 * u)), Rz(.05 * np.sin(t * .8)))
    eye = np.array([5.4, -2.6 - 2.6 * u, 6.2 - .8 * u])
    c = cam(eye, W(P, (0, .8, .3)), fov=38, ap=.08)
    off = smooth(seg(t, wt('dark') - .05, wt('dark') + .05))
    flick = 1.0 if t < wt('dark') - .25 else (0.3 + .7 * (np.sin(t * 60) > 0)) * (1 - off)
    items = md.car_items(P, lights_on=flick) + person_at(P, pose(eyes='shut' if t > 35 else 'wide', brow=.6, mouth=.3, head=(.3, .3)))
    if flick > .05:
        items += [light_cone(P, (x, .66, 2.2), d=8, r=1.8, alpha=.10 * flick) for x in (.6, -.6)]
    items += bubbles(t, P, n=110, src=((0, 1.45, .4), (.82, 1.0, .1), (-.82, 1.0, .1), (0, 1.3, -1.3), (.8, .7, .9)), spread=(.4, .2, .8))
    # god rays from the surface
    for i, x in enumerate((-3, -.5, 2.5, 5)):
        items.append(('cyl', chain(T(x, -9, -2 + i * 1.5), Rz(.15), Rx(.1), S(.9, 9, .9)), M['ray'].but(alpha=.05), None, -8))
    L = head_lights(P, flick) + cabin_light(P, .8) + [dict(pos=(1, -.5, 1), col=(.1, .3, .35), radius=12)]
    sc = base_scene(t, c, items, L, env=dict(uwCol=(.0, .03 - .015 * off, .04 - .015 * off), uwDens=.11), post=dict(contrast=1.15, sat=.9, gain=(.95, 1.02, 1.08)))
    return sc, dict(shot='S7', P=P)

def s8_traps(t):
    P = float_P(t)
    u = ease_out(seg(t, 36.6, 38.15))
    c = cam((5.5 - 1.2 * u, 1.3, 4.8 - 1.0 * u), W(P, (0, .9, 0)), fov=42, ap=.9, focus=2.0)
    items = md.car_items(P, cabin_water=cabin_level(t)) + person_at(P, pose(eyes='wide', brow=.5))
    L = head_lights(P) + cabin_light(P)
    sc = base_scene(t, c, items, L, post=dict(sat=.5, vig=.7, expo=.8), hole=P)
    return sc, dict(shot='S8', P=P)

def s9_window(t):
    P = float_P(t)
    a = cam((4.4, .5, 3.2), W(P, (.8, .95, .25)), fov=38, ap=.2)
    b = cam((2.8, .42, 1.6), W(P, (.8, 1.0, .3)), fov=36, ap=.3)
    c = lerpcam(a, b, ease_io(seg(t, 38.1, 43.7)))
    k = smooth(seg(t, wt('window', 1), wt('window', 1) + .3))
    items = md.car_items(P, cabin_water=cabin_level(t)) + person_at(P, pose(eyes='open', brow=.2, head=(.7, 0), look=(1, 0)))
    L = head_lights(P) + cabin_light(P) + key_light(P, (2.0, 1.8, 1.2), (.8, .65, .5), 3.5)
    sc = base_scene(t, c, items, L, hole=P)
    return sc, dict(shot='S9', P=P, win_poly=WIN_POLY(P), win_k=k, win=W(P, (.85, 1.24, .38)), sill=W(P, (.85, 1.0, .38)), wl=np.array([W(P, (.85, 1.0, .38))[0], 0.0, W(P, (.85, 1.0, .38))[2]]))

def s10_escape(t):
    P = float_P(t)
    tb, td = wt('Seatbelt'), wt('Window', 2)
    tnp, thit = wt('No', 2), wt('glass', 2)
    tout = wt('Then')
    belt = 1 - smooth(seg(t, tb + .35, tb + .7))
    drop = .55 * ease_io(seg(t, td + .2, tnp))
    tsh = wt('breaker') + .1          # crazed glass gives way
    shatter = t > tsh
    dash = 1.0 if t < tnp else (0.0 if t > tnp + .35 else float(np.sin(t * 70) > 0))
    hpos = (.15, .45, .56)
    if t < tb + .7: hpos = mix3(hpos, (-.18, .1, .02), smooth(seg(t, tb - .1, tb + .3)) * (1 - smooth(seg(t, tb + .5, tb + .9))))
    elif t < tnp: hpos = mix3(hpos, (.36, .42, .42), smooth(seg(t, td - .2, td + .15)))
    else:
        reach = smooth(seg(t, tnp + .3, tnp + .7)); swing = smooth(seg(t, thit - .35, thit))
        hpos = mix3(mix3(hpos, (.1, .1, .3), reach), (.5, .62, .5), swing)
    p = pose(handR=tuple(hpos), elbowR=(.5, .0, -.2), head=(.4 + .3 * (t > tnp), .05), eyes='wide', brow=.35, look=(1, 0))
    if t < tout:
        # cutaway from the passenger side: hands on the buckle, the window dropping behind him, water at his shins
        c = cam(W(P, (-1.85, 1.22, .45)), W(P, (.5, .92, -.05)), fov=50, ap=.15)
        c['eye'] = c['eye'] + (W(P, (-1.4, 1.2, .25)) - c['eye']) * ease_io(seg(t, 43.7, 52.1))
        c['focus'] = float(np.linalg.norm(W(P, (.45, 1.0, -.1)) - c['eye']))
        brk = t > tnp + .25            # 'No power?': cut outside to the side window for the strike
        sg = False if shatter else (side_crack_mat(ease_out(seg(t, thit - .03, thit + .25)) * .55 + .45 * seg(t, thit + .25, tsh)) if t > thit - .03 else None)
        if brk:
            c = cam(W(P, (2.5, 1.45, 1.25)), W(P, (.75, 1.18, .32)), fov=38, ap=.18)
            c['eye'] = c['eye'] + (W(P, (2.1, 1.38, 1.0)) - c['eye']) * ease_io(seg(t, tnp + .25, tout))
            c = shake(c, t, .03 * (thit - .02 < t < thit + .25) + .04 * (tsh < t < tsh + .3))
        items = md.car_items(P, cabin_water=cabin_level(t), window_drop=drop, interior=True, glass_hi=True, cut_left=not brk, side_glass=sg)
        items += md.belt_items(P, (.36, 1.1, .1), None, (.68, .66, .0), belt) if belt > 0 else md.belt_items(P, 0, 0, 0, 0)
        items += person_at(P, p)
        if t > tnp + .3 and not (t > tsh + .3):
            items += md.window_breaker(md.driver_root(P) @ T(*hpos) @ Rx(-.6))
        items += glass_shards(t, P, tsh)
        if dash < 1: items = [it if it[2] is not M['dashGlow'] else (it[0], it[1], M['dashGlow'].but(emis=tuple(np.array(M['dashGlow'].emis) * dash))) for it in items]
        L = cabin_light(P, .5 + .5 * dash) + key_light(P, (1.9, 1.7, 1.0), (.85, .7, .55), 3.2) + head_lights(P, dash)
        sc = base_scene(t, c, items, L, hole=P)
        tool = (md.driver_root(P) @ np.r_[hpos, 1.0])[:3]
        return sc, dict(shot='S10', P=P, belt=W(P, (.12, .72, -.25)), win=W(P, (.82, 1.15, .38)), drop=drop, tool=tool)
    # climb out + swim (exterior)
    return escape_ext(t, P)

def swimmer(t, start, heading=np.radians(80), t0=0.0):
    """front crawl: arms pull under the body and recover over the water, body rolls with each stroke,
    head turns to breathe every second stroke, legs flutter. Speed surges a little with each pull."""
    u = max(0.0, t - t0)
    a = 2 * np.pi * .55 * u                      # stroke phase (right arm)
    dist = .62 * u + .05 * np.sin(2 * a)          # surge
    fwd = np.array([np.sin(heading), 0, np.cos(heading)])
    pos = np.array(start, float) + fwd * dist
    pos[1] = -.03 + .025 * np.sin(2 * a + .6)
    roll = .32 * np.sin(a)
    ease_in_ = smooth(seg(u, 0, .5))              # settle from the dive into the stroke
    R = chain(T(*pos), Ry(heading), Rx(np.radians(80)), Ry(roll * ease_in_), S(.8))
    def arm(ph, side):
        return (side * .17, .36 + .4 * np.cos(ph), .1 + .26 * np.sin(ph))
    hr = arm(a, 1); hl = arm(a + np.pi, -1)
    breathe = max(0.0, np.sin(a / 2)) ** 3        # every second right-arm stroke
    k = 2 * np.pi * 2.4 * u
    p = dict(lean=0, eyes='open', head=(.9 * breathe, -1.35 + .3 * breathe), brow=.25, mouth=.35 * breathe,
             handR=hr, handL=hl, elbowR=(.5, .3, -.3), elbowL=(-.5, .3, -.3), curlR=.25, curlL=.25,
             footR=(.12, -.72, .12 + .08 * np.sin(k)), footL=(-.12, -.72, .12 - .08 * np.sin(k)),
             kneeR=(.16, -.3, -.3), kneeL=(-.16, -.3, -.3), toe=(0, -1, .15))
    return md.person(R, p), pos

def escape_ext(t, P):
    tout = wt('Then')
    k = [(tout, (.42, .58, -.12), 0.0, 0.0), (tout + .3, (.62, .78, -.08), 1.2, .8), (tout + .65, (1.2, .86, .0), 1.5, 1.25), (tout + 1.05, (2.1, .35, .05), 1.57, 1.5)]
    items = md.car_items(P, cabin_water=cabin_level(t), window_drop=1.5)
    c = cam((4.8, 1.1, 3.6), W(P, (1.2, .8, 0)), fov=40, ap=.18)
    c = lerpcam(c, cam((5.6, 1.4, 4.4), W(P, (1.8, .5, 0)), fov=40, ap=.15), ease_io(seg(t, tout, 53.8)))
    if t < k[-1][0]:
        for i in range(len(k) - 1):
            if k[i][0] <= t <= k[i + 1][0]:
                u = smooth((t - k[i][0]) / (k[i + 1][0] - k[i][0]))
                pos = mix3(k[i][1], k[i + 1][1], u); yaw = lerp(k[i][2], k[i + 1][2], u); lean = lerp(k[i][3], k[i + 1][3], u)
        R = P @ chain(T(*pos), Ry(yaw), Rx(lean), S(.8))
        pz = dict(SEAT); pz.update(lean=0, handR=(.2, .55, .75), handL=(-.2, .55, .75), elbowR=(.5, .4, 0), elbowL=(-.5, .4, 0),
                                   footR=(.14, -.3, -.55), footL=(-.14, -.3, -.6), kneeR=(.18, -.4, .1), kneeL=(-.18, -.4, .1), eyes='wide', brow=.4, toe=(0, -.3, 1))
        items += md.person(R, pz)
        sw_pos = None
    else:
        sp, sw_pos = swimmer(t, W(P, (2.1, .7, 0)) * [1, 0, 1], t0=k[-1][0])
        items += sp
    items += splash_particles(t, k[-1][0] - .05, W(P, (2.1, .0, 0)) * [1, 0, 1], n=160, power=.35, seed=5, size=.45)
    L = head_lights(P) + cabin_light(P, .2) + key_light(P, (2.8, 2.2, 1.8), (.8, .65, .5), 4)
    sc = base_scene(t, c, items, L, hole=P, wkw=dict(ripples=[(W(P, (2.1, 0, 0))[0], W(P, (2.1, 0, 0))[2], k[-1][0], .22)]))
    return sc, dict(shot='S10x', P=P)

def s11_recap(t):
    t0 = wt('Then') + 1.05
    u = seg(t, 53.4, 59.6)
    sink = ease_in(u)
    P = chain(T(0, -.72 - 2.6 * sink, 0), Rx(np.radians(7 + 16 * sink)))
    Pref = float_P(t0)
    start = W(Pref, (2.1, .7, 0)) * [1, 0, 1]
    sp, pos = swimmer(t, start, t0=t0)
    # close on the swimmer, the sinking car behind him; slow rise at the very end
    car = W(P, (0, .8, 0)); fwd = np.array([np.sin(np.radians(80)), 0, np.cos(np.radians(80))])
    mid = pos * .88 + car * .12 + np.array([0, .38, 0])
    c = cam(pos + fwd * (2.2 + .5 * u) + np.array([0, .55 + .25 * ease_io(u), .55 + .2 * u]), mid, fov=44, ap=.12)
    items = md.car_items(P, window_drop=1.5, lights_on=1 - .7 * u) + sp + bubbles(t, P, n=30, src=((0, 1.3, 0),), rate=1.4)
    L = head_lights(P, 1 - .7 * u) + [dict(pos=(pos[0] + .5, 1.2, pos[2] + .5), col=(.5, .45, .35), radius=3)]
    sc = base_scene(t, c, items, L, wkw=dict(ripples=[(0, 0, 54.0, .5), (pos[0], pos[2], t - .8, .25)]))
    return sc, dict(shot='S11', P=P)

TIMELINE = [(0.0, s1_fall), (3.0, s2_float), (7.05, s3_phone), (10.72, s4_choice), (18.6, s5_door), (26.15, s6_windshield),
            (31.85, s7_wait), (36.6, s8_traps), (38.15, s9_window), (43.72, s10_escape), (53.55, s11_recap)]
END = END_OUT

def shot_at(t):
    f = TIMELINE[0][1]
    for t0, fn in TIMELINE:
        if t >= t0: f = fn
    return f

def build(t):
    return shot_at(t)(t)

# textures need a renderer; set by the caller
TEX = {}
_crack_cache = {}
_side_cache = {}
def side_crack_mat(prog):
    i = int(round(np.clip(prog, 0, 1) * 10))
    return M['glass'].but(tex=_side_cache[i], base=(1, 1, 1), alpha=.95, emis=(.08, .1, .12)) if i > 0 else None

def glass_shards(t, P, t0, n=70, seed=11):
    """tempered glass bursting into small irregular flat pieces that tumble and fall into the water."""
    u = t - t0
    if u < 0 or u > 1.6: return []
    rng = np.random.default_rng(seed); out = []
    for i in range(n):
        o = W(P, (.86, rng.uniform(1.04, 1.44), rng.uniform(-.05, .85)))
        v = P[:3, 0] * rng.uniform(.6, 2.2) + np.array([rng.normal(0, .5), rng.uniform(-.2, 1.2), rng.normal(0, .5)])
        p = o + v * u + np.array([0, -4.9 * u * u, 0])
        if p[1] < -.02: continue
        sz = rng.uniform(.012, .04); ax = rng.normal(0, 1, 3); ang = rng.uniform(6, 16) * u + rng.uniform(0, 6)
        R_ = chain(Rx(ax[0] * ang), Ry(ax[1] * ang), Rz(ax[2] * ang))
        out.append(('box', chain(T(*p), R_, S(sz, .003, sz * rng.uniform(.5, 1.0))), M['shard']))
    return out

def init_textures(R):
    import tex
    for i in range(1, 11):
        _side_cache[i] = R.texture(f'scrack{i}', tex.side_crack_tex(i / 10))
    TEX['phone'] = R.texture('phone', tex.phone_screen())
    for i in range(13):
        _crack_cache[i] = R.texture(f'crack{i}', tex.crack_tex(i / 12))
def crack_mat(prog):
    i = int(round(np.clip(prog, 0, 1) * 12))
    return M['glass'].but(tex=_crack_cache[i], base=(1, 1, 1), alpha=.95 if i > 0 else M['glass'].alpha, emis=(.08, .1, .12)) if i > 0 else None
