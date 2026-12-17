"""Ep06 'The ice just broke': every shot as a function of animation time t (seconds).
Authored on provisional word times (words.json, est_words.py); voice_build.py later writes words_new.json from the
picked take and anim_time() warps the real narration onto these times word by word (as in Ep05)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (HERE, ROOT):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in, clamp01
from engine3d.gl import Mat
import lake6 as LK, hero6 as HE, hiker5 as HK
HK.GROUND = lambda x, z: float(LK.snow_y(x, z)); HK.LITTER = .0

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
FREEZE = (le(4) + .15, lt(5) - .25)
T_BREAK = wt('broke') - .05           # the sheet gives way on "broke"

# ------------------------------------------------------------------ look: bright midday over snow (rule 16)
SUN_TO = norm(np.array([-.55, .62, .55]))
ENV = dict(sunDir=tuple(-SUN_TO), sunCol=(3.1, 2.95, 2.7), skyAmb=(.42, .55, .8), groundAmb=(.6, .62, .66),
           fogCol=(.62, .74, .9), fogDens=.006, shadowRadius=6, envK=.8, skyHi=(.12, .3, .75), skyLo=(.72, .82, .95),
           skyGlow=(.2, .2, .2), glowK=.2, sunDisc=1.0, waterY=0.0, uwCol=(.0, .07, .08), uwDens=.6, horizFog=.4)
POST = dict(tone='agx', punch=1.0, expo=1.15, bloomThr=1.4, bloomK=.25, vig=.22, grain=.02, ca=.0006, contrast=1.12, sat=1.12,
            gain=(1.0, 1.0, 1.02), lift=(.0, .0, .0), ao=.6, aoR=.4, aoStr=1.2, rays=.0)
WATER = dict(amp=.1, deep=(.0, .028, .036), alpha=.97, micro=.08, reflK=.5)
WARM = dict(sunDir=tuple(-norm(np.array([.5, .22, .7]))), sunCol=(3.2, 2.4, 1.6), skyLo=(.95, .78, .62), skyHi=(.25, .38, .75), skyAmb=(.45, .45, .55))

def W(M, p): return (M @ np.r_[p, 1.0])[:3]
FS = 2.1  # face-shot distance scale: the cartoon head is big, keep beanie + shoulders in frame

def cam(eye, target, fov=40, ap=.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=500.)
def lerpcam(a, b, u):
    return dict(eye=mix3(a['eye'], b['eye'], u), target=mix3(a['target'], b['target'], u), fov=lerp(a['fov'], b['fov'], u),
                roll=lerp(a.get('roll', 0), b.get('roll', 0), u), aperture=lerp(a['aperture'], b['aperture'], u), focus=lerp(a['focus'], b['focus'], u), far=500.)
def handheld(c, t, k=1.0):
    c = dict(c); n = np.array([noise1(t * .9, 1), noise1(t * .8, 2) * .6, noise1(t * .7, 3)]) * .012 * k
    c['eye'] = c['eye'] + n; c['target'] = c['target'] + n * .5; c['roll'] = c.get('roll', 0) + noise1(t * .5, 4) * .004 * k; return c

def init_textures(R): LK.register(R); HE.register(R)

def scene(t, c, items, lights=(), env=None, post=None, cracks=1.0, grow=1.0, cap=False, shards=True, rip=(), water=None):
    e = dict(ENV); e['shadowCenter'] = tuple(c['target'] * .7 + c['eye'] * .3)
    if env: e.update(env)
    p = dict(POST)
    if post: p.update(post)
    it = LK.static_items(cracks=cracks, grow=grow, cap=cap) + list(items)
    if shards: it += LK.shard_items(t)
    fill = dict(pos=tuple(c['eye'] + np.array([.3, .5, -.2])), col=(.45, .47, .52), radius=4.0)
    w = dict(WATER); w['ripples'] = list(rip)
    if water: w.update(water)
    return dict(time=t, cam=c, env=e, post=p, items=it, lights=[fill] + list(lights), water=w)

# ------------------------------------------------------------------ poses
IN_WATER = dict(freeFeet=True, lean=.5, footR=(.16, -.85, -.15), footL=(-.16, -.8, .05), kneeR=(.2, -.45, .25), kneeL=(-.2, -.4, .35),
                handR=(.27, .43, .78), handL=(-.3, .43, .74), elbowR=(.55, .3, .35), elbowL=(-.55, .3, .35),
                palmR=(.1, -1, .05), palmL=(-.1, -1, .05), curlR=.3, curlL=.42, head=(0, -.18), look=(0, .15),
                eyes='wide', brow=.95, mouth=.75)
FLAIL = dict(freeFeet=True, lean=.05, footR=(.15, -.85, .1), footL=(-.15, -.75, -.1), kneeR=(.18, -.4, .3), kneeL=(-.18, -.35, .2),
             handR=(.45, .75, .25), handL=(-.45, .8, .2), elbowR=(.6, .3, -.1), elbowL=(-.6, .3, -.1), palmR=(0, 0, 1), palmL=(0, 0, 1),
             curlR=.2, curlL=.2, head=(0, -.25), eyes='wide', brow=1.0, mouth=1.0)
SWIM_Y = -.22
def swim_pose(ph, k=1.0):
    a = 2 * np.pi * ph; s, c = np.sin(a), np.cos(a)
    return dict(freeFeet=True, lean=0.0, footR=(.14, -.85, -.05 + .12 * s * k), footL=(-.14, -.85, -.05 - .12 * s * k), kneeR=(.18, -.4, -.3), kneeL=(-.18, -.4, -.3),
                handR=(.25, .55 + .35 * c * k, .3 + .12 * s * k), handL=(-.25, .55 - .35 * c * k, .3 - .12 * s * k), elbowR=(.5, .4, .4), elbowL=(-.5, .4, .4),
                palmR=(0, 0, 1), palmL=(0, 0, 1), curlR=.15, curlL=.15, head=(0, -.6), eyes='wide', brow=.9, mouth=.6)
PRONE = dict(freeFeet=True, lean=0.0, footR=(.13, -.82, -.05), footL=(-.13, -.82, -.05), kneeR=(.15, -.42, -.05), kneeL=(-.15, -.42, -.05),
             toeR=(0, -1, 0), toeL=(0, -1, 0), handR=(.3, .72, .14), handL=(-.3, .72, .14), elbowR=(.5, .4, .3), elbowL=(-.5, .4, .3),
             palmR=(0, 0, -1), palmL=(0, 0, -1), curlR=.3, curlL=.3, head=(0, -1.15), look=(0, .3), eyes='open', brow=.6, mouth=.2)
PRONE_TILT = 1.45
PRONE_Y = LK.ICE_TOP + .02 + .16

def water_root(face=-1, y=-.33, x=0.0, z=None, bob=0.0):
    """in the hole, facing -z (face=-1, away from the camera side he walked in from) or +z (face=+1)"""
    z = (.02 if face > 0 else -.12) if z is None else z
    return chain(T(x, y + bob, z), Ry(0.0 if face > 0 else np.pi))
def bob(t, k=1.0): return .015 * k * np.sin(t * 2.1)

def hero(P, pose, t, breath=0.0):
    it, info = HE.person(P, pose)
    if breath > 0: it += HE.breath(info, t, k=breath)
    return it, info

def splash(t0, t, at=(0, 0), n=60, k=1.0, seed=3):
    """white water thrown up when he drops in: ballistic droplets and a foam ring"""
    u = t - t0
    if u < 0 or u > 1.6: return []
    rng = np.random.default_rng(seed); it = []; m = Mat((.9, .95, 1.0), .2, alpha=.45 * (1 - u / 1.6), shadow=False, wrap=.6)
    for i in range(n):
        a = rng.uniform(0, 2 * np.pi); v = rng.uniform(1.0, 2.6) * k; up = rng.uniform(1.5, 3.8) * k
        x = at[0] + np.cos(a) * v * u * .6; z = at[1] + np.sin(a) * v * u * .6; y = up * u - 4.9 * u * u
        if y < -.05: continue
        r = rng.uniform(.006, .022) * k
        it.append(('sphLo', chain(T(x, y, z), S(r)), m))
    return it

def footprint_pts(): return [np.array([x, float(LK.snow_y(x, z)) + .01, z]) for x, z, _ in LK.PRINTS]

# ------------------------------------------------------------------ T0 cover frame
THUMB_T = 0.3
def thumb(t):
    P = water_root(face=1)
    p = dict(IN_WATER, look=(.05, .45), mouth=1.0)
    it, info = hero(P, p, t)
    face = info['face']
    eye = np.array([-.5, .95, 2.45]); tgt = face + np.array([.1, -.16, -.2])
    c = cam(eye, tgt, fov=47, ap=.02, focus=float(np.linalg.norm(face - eye)))
    rip = [(face[0], face[2] - .2, t - 1.2, .25), (.3, .55, t - .6, .12)]
    return scene(t, c, it, rip=rip), dict(shot='T0', info=info, P=P, c=c)

# ------------------------------------------------------------------ S1 hook: the sheet cracks, he drops, surfaces gasping
def s1(t):
    tb = T_BREAK; grow = smooth(seg(t, THUMB_T, tb))
    if t < tb:                       # standing on the ice, looking down as the cracks race out
        P = HK.root(0, float(LK.snow_y(0, .1)) + HK.STAND_Y, .1, np.pi)
        p = HK.P_(HK.STAND, head=(0, .55), look=(0, -.5), eyes='wide', brow=.8, mouth=.25, handR=(.3, .05, .15), handL=(-.3, .05, .15))
        it, info = hero(P, p, t)
        c = cam((2.6, 1.55, 1.9), W(P, (0, .2, 0)), fov=42)
        return scene(t, handheld(c, t, .6), it, grow=grow, cap=True, shards=False), dict(shot='S1', info=info, P=P, c=c)
    u = t - tb
    if u < .9:                       # the drop: straight down through the hole, arms up, under and back up
        y = lerp(HK.STAND_Y + .05, -.9, ease_in(clamp01(u / .35))) + (.55 * ease_out(clamp01((u - .35) / .55)) if u > .35 else 0)
        P = chain(T(0, y, -.05), Ry(np.pi)); it, info = hero(P, FLAIL, t)
        c0 = cam((2.6, 1.55, 1.9), (0, .9, 0), fov=42); c1 = cam((1.5, .55, -1.6), (0, .1, 0), fov=44)
        c = lerpcam(c0, c1, ease_io(clamp01(u / .9)))
        it += splash(tb + .25, t, (0, -.05))
        rip = [(0, -.05, tb + .25, .8)]
        return scene(t, handheld(c, t, 2.0), it, rip=rip, shards=u > .3), dict(shot='S1', info=info, P=P, c=c)
    # surfaced: gasping, close on his face (shock)
    P = water_root(-1, bob=bob(t, 2)); k = clamp01((u - .9) / .5)
    p = dict(IN_WATER, mouth=1.0, brow=1.0, curlR=.2, curlL=.2, head=(.1 * np.sin(t * 5) * (1 - k * .5), -.1))
    it, info = hero(P, p, t, breath=.8 * k)
    face = info['face']
    c0 = cam((1.5, .55, -1.6), face, fov=44); c1 = cam(face + FS * np.array([.45, .12, -1.45]), face - np.array([0, .12, 0]), fov=38, ap=.04)
    c = lerpcam(c0, c1, ease_out(clamp01((u - .9) / 1.0)))
    it += splash(tb + .25, t, (0, -.05))
    rip = [(0, -.05, tb + .25, .8), (face[0], face[2] - .3, tb + 1.0, .3)]
    return scene(t, handheld(c, t, 1.6), it, rip=rip), dict(shot='S1', info=info, P=P, c=c)

# ------------------------------------------------------------------ S2: crane up, how alone and how far
def s2(t):
    P = water_root(-1, bob=bob(t)); it, info = hero(P, dict(IN_WATER, mouth=.6), t)
    u = ease_io(seg(t, lt(2), lt(3)))
    c0 = cam((2.0, 1.6, 2.6), (0, -.1, -.2), fov=46); c1 = cam((5.5, 16.0, 13.0), (0, 0, -1.5), fov=38)
    c = lerpcam(c0, c1, u)
    return scene(t, c, it, rip=[(0, -.1, t - 1.0, .1)]), dict(shot='S2', info=info, P=P, c=c)

# ------------------------------------------------------------------ S3: the three options, one beat each
def s3(t):
    tA, tB, tC = wt('Pull'), wt('Take'), wt('swim')
    P = water_root(-1, bob=bob(t)); p = dict(IN_WATER, mouth=.4, brow=.8)
    if t < tB:            # A: hands slap the edge
        sl = np.exp(-max(t - tA, 0) * 6) * (t > tA)
        p['handR'] = (.27, .43 + .18 * (1 - smooth(seg(t, tA - .2, tA))), .78); p['handL'] = (-.3, .43 + .18 * (1 - smooth(seg(t, tA - .2, tA))), .74)
        it, info = hero(P, p, t); face = info['face']
        c = cam(face + FS * np.array([-.7, .5, -1.7]), face + np.array([0, -.3, -.3]), fov=42)
        rip = [(0, -.9, tA, .25 * sl)]
    elif t < tC:          # B: tugs at the jacket zip
        k = smooth(seg(t, tB, tB + .4))
        p['handR'] = (lerp(.27, .05, k), lerp(.43, .3, k), lerp(.78, .32, k)); p['elbowR'] = (.5, -.1, .2); p['palmR'] = (-.6, 0, -.8); p['curlR'] = .7
        p['head'] = (0, lerp(-.18, .25, k)); p['look'] = (0, -.4 * k)
        it, info = hero(P, p, t); face = info['face']
        c = cam(face + FS * np.array([.55, .05, -1.35]), face + np.array([0, -.28, 0]), fov=40); rip = []
    else:                 # C: looks at the far shore
        k = smooth(seg(t, tC - .1, tC + .5))
        p['head'] = (.55 * k, -.25); p['look'] = (.6 * k, .1)
        it, info = hero(P, p, t); face = info['face']
        c = cam(np.array([.45, .95, 1.5]), np.array([-1.0, -1.2, -25]), fov=44); rip = []
    return scene(t, handheld(c, t), it, rip=rip), dict(shot='S3', info=info, P=P, c=c)

# ------------------------------------------------------------------ S4: freeze on his face for the countdown
def s4(t):
    tt = min(t, FREEZE[0])
    P = water_root(-1, bob=bob(tt)); it, info = hero(P, dict(IN_WATER, mouth=.85, look=(0, .4), head=(0, -.25)), tt, breath=.7)
    face = info['face']
    dr = .02 * (t - lt(4))
    c = cam(face + FS * np.array([.3 + dr, .12, -1.35]), face + np.array([0, -.15, 0]), fov=36, ap=.04)
    return scene(tt, c, it), dict(shot='S4', info=info, P=P, c=c, frozen=1 if t >= FREEZE[0] else 0)

# ------------------------------------------------------------------ S5: pull straight up, the edge snaps, again
def heave(t, t0, dur=1.0):
    """0 -> 1 -> 0: up onto straight arms, then the drop"""
    u = (t - t0) / dur
    if u <= 0 or u >= 1.4: return 0.0
    return smooth(clamp01(u / .6)) if u < .62 else 1 - ease_in(clamp01((u - .62) / .25))
def s5(t):
    t1, t2 = wt('weight') - .5, wt('Again') - .7
    h = max(heave(t, t1), heave(t, t2))
    P = water_root(-1, y=-.33 + .32 * h); p = dict(IN_WATER, lean=.5 + .4 * h, mouth=.5 + .4 * h, brow=1.0,
                                                    handR=(.27, .43 - .3 * h, .78 - .05 * h), handL=(-.3, .43 - .3 * h, .74 - .05 * h),
                                                    elbowR=(.4, .6, .1), elbowL=(-.4, .6, .1))
    it, info = hero(P, p, t)
    for tb in (t1 + .62, t2 + .62):
        if t > tb - .1: it += LK.edge_chunk(tb, t, at=(0, -.92))
    if t1 + .62 < t: it += splash(t1 + .7, t, (0, -.7), n=18, k=.7, seed=5)
    if t2 + .62 < t: it += splash(t2 + .7, t, (0, -.7), n=18, k=.7, seed=6)
    c = cam((2.9, .5, -.4), (0, .5, -.3), fov=50)
    rip = [(0, -.7, t1 + .7, .4), (0, -.7, t2 + .7, .4)]
    return scene(t, handheld(c, t), it, rip=rip), dict(shot='S5', info=info, P=P, c=c, heave=h)

# ------------------------------------------------------------------ S6: the jacket traps air; below the waterline
BUB = Mat((.85, .95, 1.0), .1, alpha=.55, shadow=False, wrap=.6, emis=(.15, .2, .22))
def bubbles(info, t, t0, t1, k=1.0):
    B = info['B']; it = []; rng = np.random.default_rng(11)
    for i in range(40):
        st = t0 + rng.uniform(0, t1 - t0); u = t - st
        if u < 0 or u > 1.2: continue
        src = W(B, (rng.uniform(-.15, .15), rng.uniform(.05, .5), .16)); p = src + np.array([.05 * np.sin(u * 9 + i), u * .9, .1 * u])
        if p[1] > -.02: continue
        r = (.008 + .018 * rng.random()) * k
        it.append(('sphLo', chain(T(*p), S(r)), BUB))
    return it
def s6(t):
    tk = wt('Keep'); sink = smooth(seg(t, wt('trapping'), tk)) * (1 - smooth(seg(t, tk, tk + .8)))
    P = water_root(-1, y=-.33 - .18 * sink, bob=bob(t))
    k = smooth(seg(t, lt(6), lt(6) + .4)) * (1 - smooth(seg(t, tk, tk + .3)))
    p = dict(IN_WATER, mouth=.5, brow=.9, handR=(.12, .3, .3), handL=(-.1, .2, .3), elbowR=(.45, -.1, .1), elbowL=(-.45, -.1, .1),
             palmR=(-.7, 0, -.7), palmL=(.7, 0, -.7), curlR=.75, curlL=.75)
    if t > tk: p['handR'] = (.05, .32, .32); p['handL'] = (-.05, .22, .33)
    it, info = hero(P, p, t)
    it += bubbles(info, t, lt(6) + .2, tk, k=1.0) if k > .01 else []
    c = cam((1.25, -.42, -1.35), W(P, (0, .15, .1)), fov=50)
    return scene(t, handheld(c, t, .7), it), dict(shot='S6', info=info, P=P, c=c)

# ------------------------------------------------------------------ S7: swim for shore, top-down pull back
def s7(t):
    """he tries to swim for it: strokes in the hole that shorten and stop; the crane shows how far the shore is"""
    u = seg(t, lt(7), lt(8)); sp = 1 - .85 * smooth(u)
    ph = (t - lt(7)) * 1.2 * (1 - .5 * u)
    P = chain(T(0, SWIM_Y, -.25), Ry(np.pi), Rx(1.15 - .35 * smooth(u)))
    it, info = hero(P, swim_pose(ph, k=sp), t)
    c0 = cam((.25, 1.9, 3.0), (0, -.3, -6.0), fov=44); c1 = cam((.5, 3.4, 8.5), (0, -.3, -22.0), fov=46)
    c = lerpcam(c0, c1, ease_io(u))
    rip = [(0, -.6, t - .3, .2 * sp), (0, -.6, t - .9, .15 * sp)]
    return scene(t, c, it, rip=rip), dict(shot='S7', info=info, P=P, c=c, shore=np.array([0, 0, -52.0]))

# ------------------------------------------------------------------ S8: reset, still, first breathe
def s8(t):
    tb = wt('breathe', 2); calm = smooth(seg(t, tb, tb + 1.2))
    P = water_root(-1, bob=bob(t, 1 - .6 * calm))
    p = dict(IN_WATER, mouth=lerp(.9, .3, calm), brow=lerp(1.0, .55, calm), eyes='wide' if calm < .5 else 'open', head=(0, -.15))
    it, info = hero(P, p, t, breath=.6 + .3 * calm)
    face = info['face']; u = ease_io(seg(t, wt('First') - .4, le(8) + .3))   # hold wide while the crossed cards show
    c = lerpcam(cam(face + FS * np.array([.9, .4, -2.4]), face + np.array([0, -.3, 0]), fov=40), cam(face + FS * np.array([.35, .12, -1.6]), face + np.array([0, -.02, 0]), fov=38, ap=.04), u)
    return scene(t, c, it), dict(shot='S8', info=info, P=P, c=c)

# ------------------------------------------------------------------ S9: the gasp eases; then the hands fade
def s9(t):
    tt = wt('Then'); fade = smooth(seg(t, tt, le(9)))
    P = water_root(-1, bob=bob(t, .4))
    p = dict(IN_WATER, mouth=.3, brow=.5, eyes='open', head=(0, -.15), curlR=lerp(.3, .85, fade), curlL=lerp(.42, .9, fade))
    it, info = hero(P, p, t, breath=.9 if t < tt else .4)
    face = info['face']
    if t < tt: c = cam(face + FS * np.array([.3, .1, -1.5]), face + np.array([0, -.02, 0]), fov=36, ap=.05)
    else:
        hR = info['handR']; hp = np.asarray(hR['palm'] if isinstance(hR, dict) and 'palm' in hR else W(P, (.27, .43, .78)))
        c = cam(hp + np.array([.35, .22, -.45]), hp, fov=30, ap=.05)
    return scene(t, c, it), dict(shot='S9', info=info, P=P, c=c, fade=fade)

# ------------------------------------------------------------------ S10: turn back the way you came
def s10(t):
    u = smooth(seg(t, wt('Turn') - .1, wt('Turn') + 1.4)); yaw = np.pi * (1 - u)
    z = lerp(-.12, .02, u)
    P = chain(T(0, -.33 + bob(t), z), Ry(yaw))
    p = dict(IN_WATER, mouth=.3, brow=.5, eyes='open', head=(0, -.1))
    if 0 < u < 1:
        p.update(handR=(.35, .25, .45), handL=(-.35, .25, .45), palmR=(0, -1, 0), palmL=(0, -1, 0))
    it, info = hero(P, p, t)
    a = lerp(-2.3, -.5, ease_io(seg(t, lt(10), le(10) + .2)))
    eye = np.array([2.6 * np.cos(a), 1.3, 2.6 * np.sin(a)])
    c = cam(eye, np.array([0, .0, 1.2]), fov=46)
    return scene(t, c, it), dict(shot='S10', info=info, P=P, c=c, prints=footprint_pts())

# ------------------------------------------------------------------ S11: arms flat, kick, slide out on the belly
def s11(t):
    ka = smooth(seg(t, wt('Kick') - .2, wt('Slide') - .1)); ks = smooth(seg(t, wt('Slide'), le(11) + .3))
    y = lerp(-.33, -.12, ka); y = lerp(y, PRONE_Y, ks); z = lerp(.02, 1.75, ks)
    tilt = lerp(.0, .9, ka); tilt = lerp(tilt, PRONE_TILT, ks)
    P = chain(T(0, y, z), Rx(tilt))
    kick = np.sin(t * 9) * .12 * ka * (1 - ks)
    base = dict(IN_WATER, lean=lerp(.5, .1, ka), handR=(.27, .43 - .2 * ka, .78), handL=(-.3, .43 - .2 * ka, .74), mouth=.4, brow=.7, eyes='open',
                footR=(.15, -.82, -.1 - .2 * ka + kick), footL=(-.15, -.82, -.1 - .2 * ka - kick))
    p = HK.pose_mix(base, PRONE, ks) if ks > 0 else base
    it, info = hero(P, p, t)
    c = cam((3.4, 1.2, lerp(.2, 1.6, ks)), (0, .1, lerp(.3, 1.5, ks)), fov=46)
    rip = [(0, -.4, t - .2, .2 * ka * (1 - ks))]
    return scene(t, handheld(c, t, .5), it, rip=rip), dict(shot='S11', info=info, P=P, c=c)

# ------------------------------------------------------------------ S12: don't stand; roll away from the hole
ROLL_R = .17
def prone_root(x, z, roll=0.0): return chain(T(x, PRONE_Y, z), Rz(-roll), Rx(PRONE_TILT))
def s12(t):
    u = smooth(seg(t, wt('Roll') - .1, wt('warm') + .2)); ang = u * 4 * np.pi
    x = ang * ROLL_R
    P = prone_root(x, 1.75, ang); it, info = hero(P, PRONE, t)
    c = cam((x * .6 + .3, 7.5, 1.0), (x * .6, 0, .7), fov=44)
    return scene(t, c, it), dict(shot='S12', info=info, P=P, c=c)

# ------------------------------------------------------------------ S13: someone on the shore; the recap
SHORE_FIG = np.array([1.5, 0, 33.5])
DOG = Mat((.35, .2, .1), .8, wrap=.4); DOG_DK = Mat((.12, .07, .04), .8)
def dog_items(p, t):
    j = abs(np.sin(t * 7)) * .06; it = []
    it.append(('sph', chain(T(*(p + [0, .45 + j, 0])), S(.32, .17, .14)), DOG))
    it.append(('sph', chain(T(*(p + [.33, .62 + j, 0])), S(.13, .12, .11)), DOG))
    it.append(('sph', chain(T(*(p + [.45, .6 + j, 0])), S(.08, .05, .06)), DOG_DK))
    for dx in (-.2, .2):
        for dz in (-.07, .07):
            it.append(('cyl', chain(T(*(p + [dx, 0, dz])), S(.035, .4 + j, .035)), DOG))
    it.append(('cyl', chain(T(*(p + [-.3, .5 + j, 0])), Rz(.9 + .4 * np.sin(t * 12)), S(.025, .25, .025)), DOG))
    return it
_FIG = dict(shell=Mat((.08, .25, .6), .55, wrap=.4), shellDk=Mat((.04, .12, .3), .6, wrap=.35), shellHi=Mat((.1, .3, .7), .5, wrap=.4))
def figure_items(t):
    old = dict(HK.OM); HK.OM.update(_FIG)
    try:
        P = HK.root(SHORE_FIG[0], float(LK.snow_y(SHORE_FIG[0], SHORE_FIG[2])) + HK.STAND_Y, SHORE_FIG[2], np.pi)
        p = HK.P_(HK.WAVE, handR=(.32, 1.15 + .1 * np.sin(t * 6), .12 + .15 * np.sin(t * 6)))
        it, _ = HK.person(P, p, pack=None, whistle=None)
    finally:
        HK.OM.clear(); HK.OM.update(old)
    return it
def s13(t):
    x = 4 * np.pi * ROLL_R; lift = smooth(seg(t, lt(13), lt(13) + .8))
    P = prone_root(x, 1.75); it, info = hero(P, dict(PRONE, head=(0, lerp(-1.15, -1.45, lift)), look=(0, .4), mouth=.3), t)
    it += figure_items(t) + dog_items(SHORE_FIG + np.array([2.2, 0, -1.0]), t)
    u = ease_io(seg(t, lt(13), lt(14)))
    c = lerpcam(cam((x + .35, 1.4, -1.9), (x, .1, 9), fov=40), cam((x + .6, 2.6, -1.9), (x, 0, 5), fov=40), u)
    return scene(t, c, it, env=WARM), dict(shot='S13', info=info, P=P, c=c)

# ------------------------------------------------------------------ S14: hold on the lake, the hole behind him
def s14(t):
    x = 4 * np.pi * ROLL_R; P = prone_root(x, 1.75)
    it, info = hero(P, dict(PRONE, head=(0, -1.4), eyes='open', mouth=.1), t)
    it += figure_items(t) + dog_items(SHORE_FIG + np.array([2.2, 0, -1.0]), t)
    d = .15 * (t - lt(14))
    c = cam((x + 1.8 + d, 3.0, -2.2), (x, 0, 3.0), fov=46)
    return scene(t, c, it, env=WARM), dict(shot='S14', info=info, P=P, c=c)

def build(t):
    if t < THUMB_T: return thumb(t)
    if t < lt(2): return s1(t)
    if t < lt(3): return s2(t)
    if t < lt(4): return s3(t)
    if t < lt(5): return s4(t)
    if t < lt(6): return s5(t)
    if t < lt(7): return s6(t)
    if t < lt(8): return s7(t)
    if t < lt(9): return s8(t)
    if t < lt(10): return s9(t)
    if t < lt(11): return s10(t)
    if t < lt(12): return s11(t)
    if t < lt(13): return s12(t)
    if t < lt(14): return s13(t)
    return s14(t)
