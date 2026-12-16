"""Ep05 'Lost in the forest at night': every shot as a function of animation time t (seconds).
Authored on provisional word times (words.json, est_words.py). When the voice take is picked, voice_build.py
writes words_new.json and anim_time() maps the real narration onto these times word by word (as in Ep01 v3)."""
import os, sys, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in, clamp01
from engine3d.gl import Mat
import forest5 as F, hiker5 as HK, fx5 as fx, tex5 as TX
HK.GROUND = lambda x, z: float(F.height(x, z))

HERE = os.path.dirname(os.path.abspath(__file__))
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
def lt(i): return WORDS['lines'][i - 1]['s']        # start of script line i (1-based)
def le(i): return WORDS['lines'][i - 1]['e']

FREEZE = (le(4) + .15, lt(5) - .25)                 # 3-2-1 on screen in the countdown gap

# ------------------------------------------------------------------ look: moonlit HDRI sky, AgX
MOON = np.array([-0.3534, 0.6613, -0.6617])          # direction TO the moon (matches the HDRI moon with hdriRot)
ENV = dict(sunDir=tuple(-MOON), sunCol=(.62, .76, 1.12), skyAmb=(0, 0, 0), groundAmb=(0, 0, 0),
           fogCol=(.018, .026, .045), fogDens=.035, stars=0.0, horizFog=0.0, shadowRadius=13, envK=.6,
           hdri=os.path.join(ROOT, 'assets/3d/env/moonlit_golf.npz'), hdriRot=.3818, hdriK=.16, hdriBg=.55, hdriGround=.15)
POST = dict(tone='agx', punch=1.0, expo=1.55, bloomThr=1.6, bloomK=.4, vig=.42, grain=.03, ca=.0008, contrast=1.06, sat=.95,
            gain=(.92, 1.0, 1.1), lift=(.002, .004, .009), ao=.75, aoR=.5, aoStr=1.5, rays=.0)

def moon_k(t):
    """moonlight dims while the bad choices play out and comes back at the answer."""
    return 1.0 - .45 * smooth(seg(t, lt(5) - .3, lt(5) + .4)) + .45 * smooth(seg(t, wt('stop') - .3, wt('stop') + .6))

def W(M, p): return (M @ np.r_[p, 1.0])[:3]
def gy(x, z): return float(F.height(x, z))
def cam(eye, target, fov=38, ap=.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=400.)
def lerpcam(a, b, u):
    return dict(eye=mix3(a['eye'], b['eye'], u), target=mix3(a['target'], b['target'], u), fov=lerp(a['fov'], b['fov'], u),
                roll=lerp(a.get('roll', 0), b.get('roll', 0), u), aperture=lerp(a['aperture'], b['aperture'], u), focus=lerp(a['focus'], b['focus'], u), far=400.)
def handheld(c, t, k=1.0):
    c = dict(c); n = np.array([noise1(t * .9, 1), noise1(t * .8, 2) * .6, noise1(t * .7, 3)]) * .016 * k
    c['eye'] = c['eye'] + n; c['target'] = c['target'] + n * .5; c['roll'] = c.get('roll', 0) + noise1(t * .5, 4) * .005 * k; return c

_TEX = {}
def init_textures(R):
    F.register(R); HK.register(R)
    for k in ('torch', 'calling', 'text', 'sending', 'sent', 'dark'):
        _TEX[k] = R.texture('scr_' + k, TX.phone_screen(k, bars=1 if k in ('sending', 'sent') else 0, batt=battery(lt(10)) if k != 'torch' else 9))
def screen_mat(kind, k=1.0):
    return Mat((1, 1, 1), .3, tex=_TEX[kind], unlit=True, emis=(0, 0, 0), shadow=False) if kind != 'dark' else Mat((.01, .01, .012), .2)

def battery(t):
    """battery % shown on screen: walking with the light on burns it; stopping and light off nearly stops it."""
    v = 9.0 - 1.0 * seg(t, 0, lt(5)) - 5.0 * seg(t, lt(5), lt(8)) - .3 * seg(t, lt(8), wt('Light'))
    return max(1, int(np.ceil(v - 1e-6)))

def scene(t, c, items, lights, near=None, rad=34, noleaf=None, env=None, post=None, parts=None, water=True, keep=None):
    e = dict(ENV); mk = moon_k(t); e['sunCol'] = tuple(np.array(ENV['sunCol']) * mk); e['hdriK'] = ENV['hdriK'] * (.6 + .4 * mk)
    e['shadowCenter'] = tuple(c['target'] * .6 + c['eye'] * .4)
    if env: e.update(env)
    p = dict(POST)
    if post: p.update(post)
    nr = near if near is not None else (c['eye'][0] * .5 + c['target'][0] * .5, c['eye'][2] * .5 + c['target'][2] * .5)
    d = c['target'] - c['eye']; dl = np.linalg.norm(d); subj = c['eye'] + d / max(dl, 1e-6) * min(dl, c['focus'] + .3)
    clr = ((c['eye'][0], c['eye'][2]), (subj[0], subj[2])) if keep is None else keep
    it = F.static_items(near=nr, rad=rad, noleaf=noleaf, water=water, clear=clr, cam_y=c['eye'][1]) + list(items)
    sc = dict(time=t, cam=c, env=e, post=p, items=it, lights=lights[:16])
    if parts is not None and len(parts):
        al = parts[(parts[:, 11] == 1) | (parts[:, 11] == 2) | (parts[:, 11] == 3)]; add = parts[parts[:, 11] == 0]
        sc['particles'] = [(al, 'alpha'), (add, 'add')]; sc['partSoft'] = .4
    return sc

def torchfx(L, power=1.0): return (L['pos'], L['dir'], L['cone'], power)

def hero_lights(info, c, torch=1.0, screen=0.0, rim=1.0, fill=1.0, bounce=1.0):
    out = []
    if torch > .01 and 'phone' in info:
        L, _, _ = HK.torch_light(info, torch); out.append(L)
        # torch spill bouncing back off the litter keeps the face readable
        Fp = info['phone']; d = -Fp[:3, 2]; hit = W(Fp, (0, 0, -1.6)); hit[1] = min(hit[1], info['B'][1, 3] - .3)
        b = torch * bounce
        if b > .01: out.append(dict(pos=tuple(hit + np.array([0, .4, 0])), col=(.55 * b, .48 * b, .4 * b), radius=1.6))
    if screen > .01 and 'phone' in info: out.append(HK.screen_light(info, screen))
    if rim > .01: out.append(HK.rim_light(info, c['eye'], rim))
    if fill > .01:   # soft moonlight bounce on the camera side, so the face always reads (Ep01's key-light trick, kept cool)
        B = info['B'][:3, 3]; v = np.asarray(c['eye'], float) - B; v[1] = 0; v /= max(np.linalg.norm(v), 1e-6)
        side = np.cross([0, 1, 0], v)
        out.append(dict(pos=tuple(B + v * 2.0 + side * 1.2 + np.array([0, 1.4, 0])), col=(.26 * fill, .34 * fill, .55 * fill), radius=5.0))
    return out

# ================================================================== the hero's spot (he stays here from S8 on)
HS = (0.35, 1.7)                 # standing spot in the clearing
SIT_AT = (0.0, -1.05 + .42 + .33)   # sat against the hero tree, facing +z
EYES = np.array([-4.6, 0.0, 6.2]); EYES[1] = gy(EYES[0], EYES[2]) + .95   # eye-shine in the trees (the deer)

def stand_root(yaw=0.0, x=None, z=None, bob=0.0):
    x = HS[0] if x is None else x; z = HS[1] if z is None else z
    return HK.root(x, gy(x, z) + HK.STAND_Y + bob, z, yaw)

# ------------------------------------------------------------------ S1 hook: face in phone glow, then eyes in the trees (0 - L2)
def s1(t):
    t_turn = wt('moved') - .05
    P = stand_root(.25 + .03 * np.sin(t * .7), bob=.004 * np.sin(t * 1.6))
    turn = smooth(seg(t, t_turn, t_turn + .35))
    p = HK.P_(HK.LOOK_PHONE, head=(lerp(0, .75, turn), lerp(.32, -.02, turn)), look=(lerp(0, 1, turn), lerp(-.6, .1, turn)),
              eyes='wide' if t > t_turn else 'open', brow=.55 + .3 * turn, mouth=.18 * turn)
    p = HK.blink(p, t, 2.7)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    face = info['face']
    if t < wt('something'):
        u = ease_io(seg(t, 0, wt('something')))
        a = cam(face + np.array([.2, -.1, 1.45]), face + np.array([0, -.1, 0]), fov=34, ap=.1)
        b = cam(face + np.array([.12, -.06, 1.05]), face + np.array([0, -.07, 0]), fov=32, ap=.12)
        c = handheld(lerpcam(a, b, u), t, .7)
    else:   # over the shoulder toward the trees where something moved
        u = ease_out(seg(t, wt('something'), lt(2)))
        hp = W(P, (0, .5, 0)); toE = norm(EYES - hp); sd = norm(np.cross([0, 1, 0], toE))
        a = cam(hp - toE * 2.1 - sd * .75 + np.array([0, .62, 0]), hp + toE * 3, fov=40, ap=.05)
        b = cam(hp - toE * 1.9 - sd * .7 + np.array([0, .6, 0]), EYES, fov=32, ap=.05, focus=np.linalg.norm(EYES - hp) + 1.9)
        c = handheld(lerpcam(a, b, u), t, 1.2 + 1.5 * seg(t, t_turn, t_turn + .3) * (1 - seg(t, t_turn + .3, t_turn + 1)))
    ek = smooth(seg(t, wt('moved') - .1, wt('moved') + .1)) * (1 - smooth(seg(t, lt(2) - .3, lt(2))))
    it += eyeshine(EYES, ek)
    L = hero_lights(info, c, torch=1.0, screen=1.6, rim=1.2, fill=.15, bounce=0.0)
    Lt = L[0]
    parts = fx.cat(fx.mist(t, (HS[0], 0, HS[1]), 10, torchfx(Lt), moon=moon_k(t)), fx.beam_motes(t, torchfx(Lt)))
    return scene(t, c, it, L, parts=parts, noleaf=(HS[0], HS[1] + 2, 3.5), env=dict(hdriK=ENV['hdriK'] * .45), post=dict(expo=1.25)), dict(shot='S1', info=info, P=P)

EYE_MAT = Mat((.9, 1, .8), .2, emis=(3.5, 4.2, 2.6), shadow=False)
def eyeshine(p, k=1.0, gap=.11, r=.03):
    if k <= .01: return []
    m = Mat((.85, 1, .8), .2, emis=(4.5 * k, 5.2 * k, 3.4 * k), shadow=False)
    return [('sph', chain(T(p[0] + s * gap / 2, p[1], p[2]), S(r)), m) for s in (1, -1)]

# ------------------------------------------------------------------ S2 wide: tiny figure, crane up (L2)
def s2(t):
    P = stand_root(.9 + .2 * np.sin(t * .5))
    p = HK.P_(HK.TORCH_FWD, head=(.35 * np.sin(t * .8), .05)); p = HK.blink(p, t, 3.1)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    u = ease_io(seg(t, lt(2), lt(3))); hp = W(P, (0, 0, 0))
    a = cam(hp + np.array([1.6, 1.4, 3.2]), hp + np.array([0, .6, 0]), fov=42, ap=.04)
    b = cam(hp + np.array([3.5, 9.5, 7.5]), hp + np.array([0, 0, -.5]), fov=46)
    c = handheld(lerpcam(a, b, u), t, .5)
    L = hero_lights(info, c, 1.0, 0, rim=.6)
    parts = fx.cat(fx.mist(t, (HS[0], 0, HS[1]), 14, torchfx(L[0]), moon=moon_k(t), hmax=1.6), fx.beam_motes(t, torchfx(L[0])))
    return scene(t, c, it, L, parts=parts, noleaf=(HS[0], HS[1], 5.0)), dict(shot='S2', info=info, P=P)

# ------------------------------------------------------------------ S3 the three ways out (L3): pans over his shoulder
DIR_A = np.array([0.15, 0, 1.0]); DIR_B = np.array([-1.0, -.12, -.25]); DIR_C = np.array([1.0, .3, .35])   # trail back, stream (west, downhill), ridge (east, up)
def s3_dir(t):
    tA, tB, tC = wt('Walk'), wt('Follow'), wt('climb')
    d = DIR_A * 1.0
    d = mix3(d, DIR_B, ease_io(seg(t, tB - .35, tB + .15)))
    d = mix3(d, DIR_C, ease_io(seg(t, tC - .35, tC + .15)))
    return norm(d)
def s3(t):
    d = s3_dir(t); yaw = np.arctan2(d[0], d[2])
    P = stand_root(yaw * .7); p = HK.P_(HK.TORCH_FWD, head=(yaw * .3, .0)); p = HK.blink(p, t, 2.9)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    hp = W(P, (0, .55, 0)); side = np.cross(d, [0, 1, 0]); side = side / max(np.linalg.norm(side), 1e-6)
    c = cam(hp - d * 1.7 + side * .55 + np.array([0, .5, 0]), hp + d * 8 + np.array([0, -.3 + 3 * d[1], 0]), fov=44, ap=.03, focus=7)
    c = handheld(c, t, .9)
    L = hero_lights(info, c, 1.0, 0, rim=.7)
    parts = fx.cat(fx.mist(t, (HS[0], 0, HS[1]), 13, torchfx(L[0]), moon=moon_k(t), hmax=1.4), fx.beam_motes(t, torchfx(L[0])))
    return scene(t, c, it, L, parts=parts, noleaf=(HS[0], HS[1], 6.0)), dict(shot='S3', info=info, P=P, dir=d)

# ------------------------------------------------------------------ S4 pick one: freeze + 3-2-1
def s4(t):
    tf = min(t, FREEZE[0])                       # the world holds still in the countdown
    P = stand_root(.1); p = HK.P_(HK.TORCH_FWD, head=(-.1, -.05), eyes='wide', brow=.8)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    face = info['face']; u = ease_io(seg(t, lt(4), lt(5)))
    a = cam(face + np.array([.5, -.15, 1.9]), face + np.array([0, .2, 0]), fov=40, ap=.1)
    b = cam(face + np.array([.3, -.1, 1.35]), face + np.array([0, .14, 0]), fov=38, ap=.12)
    c = lerpcam(a, b, u)
    L = hero_lights(info, c, 1.0, .3, rim=.9)
    parts = fx.cat(fx.mist(tf, (HS[0], 0, HS[1]), 10, torchfx(L[0]), moon=moon_k(t)), fx.beam_motes(tf, torchfx(L[0])))
    sc = scene(tf, c, it, L, parts=parts, noleaf=(HS[0], HS[1] + 1, 3.0), post=dict(sat=.95 - .35 * smooth(seg(t, FREEZE[0], FREEZE[0] + .3))))
    return sc, dict(shot='S4', info=info, P=P, frozen=seg(t, FREEZE[0], FREEZE[0] + .2))

# ------------------------------------------------------------------ S5 A: walking in the dark -> roots, hole, one bad step
X5 = 6.4; V5 = .85
def t_trip(): return wt('bad') - .1
def walk5(t):
    s = min(t, t_trip()) - lt(5); return X5 - V5 * s, s * 1.2
def s5(t):
    z = F.WALK_Z; x, ph = walk5(t); tt = t_trip()
    if t < tt:
        P = HK.root(x, gy(x, z) + HK.walk_y(ph), z, -np.pi / 2); p = HK.walk(ph, look=(0, .3)); k = 0.0
    else:
        k = ease_in(seg(t, tt, tt + .4)); xf = x - .55 * ease_out(seg(t, tt, tt + .55))
        yy = lerp(HK.walk_y(ph), .42, k)
        P = HK.root(xf, gy(xf, z) + yy, z, -np.pi / 2)
        p = HK.pose_mix(HK.walk(ph), HK.STUMBLE, k)
        if t > tt + .8: p = HK.P_(p, head=(.25, -.1 + .1 * np.sin(t * 2.3)), mouth=.45)
    p = HK.blink(p, t, 3.0)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    if t < wt('One'):    # low dolly at his boots: the roots come at you
        bx = x - .9; c = cam((bx - .6, gy(bx, z) + .32, z + .7), (x - .2, gy(x, z) + .35, z), fov=46, ap=.18, focus=1.2)
    else:                # side wide: the step, the fall
        xx, _ = walk5(tt); u = smooth(seg(t, wt('One'), le(5)))
        c = cam((xx - 1.0 - .2 * u, gy(xx, z) + 1.1 - .2 * u, z + 3.0), (xx - .7, gy(xx, z) + .5, z), fov=40, ap=.06)
    c = handheld(c, t, 1.3)
    L = hero_lights(info, c, torch=1.0 - .4 * k, rim=.7)
    parts = fx.cat(fx.mist(t, (x, 0, z), 10, torchfx(L[0]), moon=moon_k(t)), fx.beam_motes(t, torchfx(L[0])))
    return scene(t, c, it, L, parts=parts), dict(shot='S5', info=info, P=P, k=k)

# ------------------------------------------------------------------ S6 B: follow the stream downhill -> the ledge
def s6(t):
    t0, t1 = lt(6), lt(7); s = t - t0
    z = -6.5 - .8 * s; z = max(z, F.CLIFF_Z + 1.6); x = F.stream_x(z) + 1.75
    ph = s * 1.15 * (z > F.CLIFF_Z + 1.61)
    P = HK.root(x, gy(x, z) + HK.walk_y(ph), z, np.pi + .1)
    p = HK.walk(ph, look=(-.2, .25)) if z > F.CLIFF_Z + 1.61 else HK.P_(HK.TORCH_FWD, head=(-.2, .35))
    p = HK.blink(p, t, 3.2)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    tl = wt('Ledges')
    if t < tl:          # behind him, low, the water beside him
        c = cam((x + .5, gy(x, z) + 1.25, z + 2.6), (x - .6, gy(x, z) + .6, z - 3.0), fov=44, ap=.05)
    else:               # from out over the drop, looking back up at him: the lip he can't see sits between us
        u = ease_io(seg(t, tl, t1)); xl = F.stream_x(F.CLIFF_Z) + 1.75; yl = gy(xl, F.CLIFF_Z + .3)
        a = cam((xl + 1.2, yl + 1.9, F.CLIFF_Z - 3.2), (x - .6, gy(x, z) + .6, z), fov=46, ap=.02)
        b = cam((xl + .9, yl + 1.55, F.CLIFF_Z - 2.5), (x - .5, gy(x, z) + .35, z), fov=44, ap=.02)   # slow push over the lip, he stays in frame
        c = lerpcam(a, b, u)
    c = handheld(c, t, .9)
    L = hero_lights(info, c, 1.0, 0, rim=.6)
    parts = fx.cat(fx.mist(t, (x, 0, z), 12, torchfx(L[0]), moon=moon_k(t)), fx.beam_motes(t, torchfx(L[0])), fx.stream_flow(t, near=(x, z), rad=22),
                   fx.waterfall(t))
    return scene(t, c, it, L, parts=parts, rad=40), dict(shot='S6', info=info, P=P,
                                                         edge=[np.array([F.stream_x(F.CLIFF_Z) + dx, gy(F.stream_x(F.CLIFF_Z) + dx, F.CLIFF_Z + .05) + .02, F.CLIFF_Z + .05]) for dx in np.linspace(-3.2, 3.2, 9)])

# ------------------------------------------------------------------ S7 C: climb for signal (away from where they'll look)
def s7(t):
    t0 = lt(7); s = t - t0; x = 10.2 + .55 * s; z = 5.6 + .1 * s
    ph = s * 1.0
    P = HK.root(x, gy(x, z) + HK.walk_y(ph) - .06, z, np.pi / 2 - .15)
    p = HK.walk(ph, look=(0, -.15)); p['lean'] = .38
    p = HK.P_(p, phone='R', handR=(.12, .62, .3), elbowR=(.45, .3, .0), palmR=(-.2, .6, -.8), head=(0, -.05))   # phone held up, hunting a bar
    p = HK.blink(p, t, 2.6)
    it, info = HK.person(P, p, screen=screen_mat('calling'), torch=False)
    u = smooth(seg(t, t0, lt(8)))
    c = cam((x - 1.8 - .4 * u, gy(x - 1.8, z) + .7, z + 2.3), (x + .5, gy(x, z) + 1.0, z), fov=42, ap=.05)
    c = handheld(c, t, 1.1)
    L = hero_lights(info, c, 0, .7, rim=1.0)
    return scene(t, c, it, L, rad=30), dict(shot='S7', info=info, P=P, u=u)

# ------------------------------------------------------------------ S8 twist: all three keep you moving -> stop
def s8(t):
    ts = wt('stop')
    walking = t < ts - .5
    s = min(t, ts - .5) - lt(8); x = HS[0] - 1.6 + .55 * s; z = HS[1] - .3
    stopk = smooth(seg(t, ts - .5, ts + .2))
    ph = s * 1.1
    P = HK.root(x, gy(x, z) + lerp(HK.walk_y(ph), HK.STAND_Y, stopk), z, np.pi / 2 - .5 * stopk)
    p = HK.pose_mix(HK.walk(ph, look=(0, .2)), HK.P_(HK.TORCH_FWD, head=(-.35, .0), eyes='open', brow=.2), stopk)
    p = HK.blink(p, t, 3.3)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    face = info['face']; u = ease_io(seg(t, ts - .3, le(8) + .3))
    a = cam((x + 1.6, gy(x, z) + 1.5, z + 3.3), (x - .2, gy(x, z) + 1.2, z), fov=44, ap=.04)
    b = cam(face + np.array([.9, -.05, 1.5]), face + np.array([0, -.08, 0]), fov=36, ap=.12)
    c = handheld(lerpcam(a, b, u), t, .8 * (1 - .6 * stopk))
    L = hero_lights(info, c, 1.0, 0, rim=.8 + .4 * stopk)
    parts = fx.cat(fx.mist(t, (x, 0, z), 11, torchfx(L[0]), moon=moon_k(t)), fx.beam_motes(t, torchfx(L[0])),
                   fx.breath(t - ts, info['mouthPos'], info['H'][:3, 2], k=stopk) if t > ts else None)
    return scene(t, c, it, L, parts=parts, noleaf=(HS[0], HS[1], 3.5)), dict(shot='S8', info=info, P=P, stopk=stopk)

# ------------------------------------------------------------------ S9 searchers start where you were last seen: overhead, ring on the ground
def s9(t):
    P = stand_root(-.3); p = HK.P_(HK.TORCH_FWD, head=(0, -.2), eyes='open', brow=.2); p = HK.blink(p, t, 3.0)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    hp = W(P, (0, -HK.STAND_Y, 0)); u = ease_io(seg(t, lt(9), lt(10)))
    a = cam(hp + np.array([.3, 12.0, 3.0]), hp, fov=36)
    b = cam(hp + np.array([.25, 9.0, 2.3]), hp, fov=36)
    c = handheld(lerpcam(a, b, u), t, .4)
    L = hero_lights(info, c, 1.0, 0, rim=.8)
    parts = fx.mist(t, (HS[0], 0, HS[1]), 12, torchfx(L[0]), moon=moon_k(t), hmax=1.0)
    ring = [hp + np.array([np.cos(a_) * 1.5, 0, np.sin(a_) * 1.5]) for a_ in np.linspace(0, 2 * np.pi, 49)]
    for q in ring: q[1] = gy(q[0], q[2]) + .03
    return scene(t, c, it, L, parts=parts, noleaf=(HS[0], HS[1], 7.0)), dict(shot='S9', info=info, P=P, ring=ring, pin=hp + np.array([0, 2.3, 0]))

# ------------------------------------------------------------------ S10 sit, call, text, light off
def sit_root(yaw=0.0):
    x, z = SIT_AT; return HK.root(x, gy(x, z) + HK.SIT_Y, z, yaw)
def s10_screen(t):
    if t < wt("Won't"): return 'calling'
    if t < wt('Text'): return 'calling'
    if t < wt('slip'): return 'text'
    if t < wt('Light'): return 'sent'
    return 'dark'
def s10(t):
    P = sit_root(); off = smooth(seg(t, wt('Light') + .15, wt('Light') + .35))
    p = HK.P_(HK.SIT_PHONE); p = HK.blink(p, t, 3.4)
    if t > wt('Light'): p = HK.P_(p, head=(0, lerp(.38, .05, smooth(seg(t, wt('Light') + .2, le(10) + .2)))), look=(0, 0))
    kind = s10_screen(t)
    it, info = HK.person(P, p, screen=screen_mat(kind), torch=t < wt('Light') + .25, pack='back')
    Fp = info['phone']; scr = W(Fp, (0, 0, 0)); face = info['face']
    if t < wt('Light') - .1:     # over the shoulder onto the screen
        c = cam(face + np.array([.28, .2, -.22]), scr, fov=30, ap=.06, focus=float(np.linalg.norm(scr - face - np.array([.28, .2, -.22]))))
        c = handheld(c, t, .5)
    else:                        # light off: pull back, he goes to a moonlit silhouette against the trunk
        u = ease_io(seg(t, wt('Light'), lt(11) + .2))
        a = cam(face + np.array([.6, .05, 1.2]), face + np.array([0, -.1, 0]), fov=36, ap=.1)
        b = cam(face + np.array([1.3, .2, 2.8]), face + np.array([0, -.3, 0]), fov=40, ap=.06)
        c = handheld(lerpcam(a, b, u), t, .5)
    L = hero_lights(info, c, torch=1.0 - off, screen=(1.0 - off) * (1.2 if kind != 'dark' else 0), rim=.9 + .6 * off)
    return scene(t, c, it, L, noleaf=(SIT_AT[0], SIT_AT[1] + 2, 3.0)), dict(shot='S10', info=info, P=P, screen=kind, off=off)

# ------------------------------------------------------------------ S11 off the cold ground: pack under him, leaves piled on
def s11(t):
    tp, tl = wt('Sit'), wt('Pile')
    under = t > tp + .2
    lift = smooth(seg(t, tp - .2, tp + .4)) * (1 - smooth(seg(t, tp + .4, tp + .7)))
    P = HK.root(SIT_AT[0], gy(*SIT_AT) + lerp(.2, HK.SIT_Y, smooth(seg(t, tp, tp + .6))) + .12 * lift, SIT_AT[1] + .15, 0)
    p = HK.P_(HK.SIT, head=(0, .25), eyes='open', brow=.3)
    if t > tl:   # scooping leaves onto his legs
        sw = np.sin((t - tl) * 7.0)
        p = HK.P_(p, lean=-.05, handR=(.35, -.25 + .12 * sw, .55), handL=(-.35, -.25 - .12 * sw, .55), palmR=(-.3, 1, 0), palmL=(.3, 1, 0), curlR=.3, curlL=.3, head=(0, .35))
    p = HK.blink(p, t, 3.1)
    it, info = HK.person(P, p, pack='under' if under else None)
    # the leaf pile grows over his legs
    pk = smooth(seg(t, tl, le(11) + .3))
    if pk > 0:
        rng = np.random.default_rng(3); n = int(70 * pk)
        for i in range(n):
            q = W(P, (rng.uniform(-.35, .35), rng.uniform(-.25, .05), rng.uniform(.1, .7)))
            it.append(('litter%d' % (i % 4), chain(T(*q), Ry(rng.uniform(0, 6.3)), Rx(rng.uniform(-.6, .6)), S(.35)), F.M['litter']))
    face = info['face']
    c = cam(face + np.array([1.0, .25, 2.4]), face + np.array([-.05, -.5, 0]), fov=42, ap=.06)
    c = handheld(c, t, .4)
    L = hero_lights(info, c, 0, 0, rim=1.3)
    parts = fx.cat(fx.leaf_toss(t, tl + .1, W(P, (.3, -.3, .5)), seed=2), fx.leaf_toss(t, tl + .5, W(P, (-.3, -.3, .5)), seed=5),
                   fx.breath(t, info['mouthPos'], info['H'][:3, 2], k=.8))
    ground = [W(P, (x_, -.25, z_)) for x_, z_ in ((-.25, .2), (0, .05), (.25, .2))]
    return scene(t, c, it, L, parts=parts, noleaf=(SIT_AT[0], SIT_AT[1] + 2, 3.0)), dict(shot='S11', info=info, P=P, ground=ground, under=under)

# ------------------------------------------------------------------ S12 that rustle? just a deer (rack focus)
DEER_AT = (-3.6, 6.8)
def s12(t):
    P = sit_root(); look = smooth(seg(t, wt('rustle') - .1, wt('rustle') + .3)) * (1 - smooth(seg(t, wt('Stay', 3) - .2, wt('Stay', 3) + .4)))
    p = HK.P_(HK.SIT, head=(-.55 * look, .0), eyes='wide' if look > .5 and t < wt('deer') + .4 else 'open', brow=.6 * look)
    p = HK.blink(p, t, 3.5)
    it, info = HK.person(P, p, pack='under')
    s = t - lt(12); dx = DEER_AT[0] + .25 * s; dz = DEER_AT[1] - .1 * s
    D = chain(T(dx, gy(dx, dz), dz), Ry(np.pi / 2 + .4))
    it += F.deer_items(D, ph=s * .9, moving=.5, head_up=1.0 - .6 * smooth(seg(t, wt('deer'), wt('deer') + .6)), eyes=0.0)
    face = info['face']; deer = np.array([dx, gy(dx, dz) + 1.1, dz])
    c = cam(face + np.array([.95, .12, -.45]), deer + np.array([.15, -.15, 0]), fov=25, ap=.12)
    fd = lerp(np.linalg.norm(face - c['eye']), np.linalg.norm(deer - c['eye']), smooth(seg(t, wt('Just') - .2, wt('Just') + .4)))
    c['focus'] = float(fd); c = handheld(c, t, .5)
    L = hero_lights(info, c, 0, 0, rim=1.2) + [dict(pos=tuple(deer + np.array([-1.2, 1.4, 1.5])), col=(.3, .38, .6), radius=4.0)]
    return scene(t, c, it, L, noleaf=(SIT_AT[0], SIT_AT[1] + 2, 3.0), keep=((c['eye'][0], c['eye'][2]), (deer[0], deer[2]))), dict(shot='S12', info=info, P=P, deer=deer)

# ------------------------------------------------------------------ S13 hear voices: headlamps far off, three blasts, pause, three
SEARCH0 = [(-1.3, 17.0), (1.7, 18.5)]
def searchers(t, t0):
    out = []; lights = []
    for i, (x0, z0) in enumerate(SEARCH0):
        s = max(0.0, t - t0); zs = 4.2 + .35 * i; dist = z0 - zs; v = dist / (lt(14) + .6 - t0)
        go = min(s * v, dist); mv = clamp01((dist - s * v) / .4)
        z = z0 - go; x = x0 * (1 - .58 * go / dist)
        aim = np.arctan2(SIT_AT[0] - x, SIT_AT[1] - z)
        yaw = lerp(np.pi + .15 * np.sin(t * .7 + i), aim, smooth(seg(t, lt(14) - 1.0, lt(14))))
        P = chain(T(x, gy(x, z), z), Ry(yaw))
        out += F.searcher_items(P, ph=go * .9 + i * .37, moving=mv)
        L, pos, d = F.headlamp(P, 1.0, pitch=lerp(.12 + .08 * np.sin(t * 1.3 + i), .22, smooth(seg(t, lt(14) - 1.0, lt(14)))))
        lights.append(L)
    return out, lights
def blasts(t):
    """times of the six whistle blasts (3, pause, 3)."""
    a = wt('Three') + .05; b = wt('Three', 2) + .05
    return [a + .02, a + .42, a + .82, b, b + .4, b + .8]
def s13(t):
    P = sit_root(); bl = blasts(t)
    blowing = bl[0] - .3 < t < bl[-1] + .5
    p = HK.P_(HK.SIT_WHISTLE) if blowing else HK.P_(HK.SIT, head=(0, -.15), eyes='wide', brow=.5)
    p = HK.blink(p, t, 3.0)
    it, info = HK.person(P, p, pack='under', whistle=None if not blowing else 'strap')
    s_it, s_L = searchers(t, lt(13) - 2.5); it += s_it
    face = info['face']
    if bl[0] - .25 <= t < bl[-1] + .4:     # front: the whistle is the visible cause of every blast
        c = cam(face + np.array([-.85, -.12, .95]), face + np.array([.05, -.04, .05]), fov=36, ap=.1)
    else:                                  # beside his head: the headlamps between the trees
        c = cam(face + np.array([-.55, .28, -.42]), np.array([.2, gy(0, 12) + 1.0, 12]), fov=46, ap=.05, focus=1.0)
    c = handheld(c, t, .5)
    L = hero_lights(info, c, 0, 0, rim=1.0) + s_L
    parts = fx.mist(t, (0, 0, 12), 14, None, k=.45, moon=moon_k(t), hmax=1.2)
    for Ls in s_L: parts = fx.cat(parts, fx.far_beam(Ls['pos'], Ls['dir'], L=14, k=2.5, t=t), fx.lamp_glow(Ls['pos']))
    return scene(t, c, it, L, parts=parts, rad=40, noleaf=(SIT_AT[0], SIT_AT[1] + 2, 3.0), keep=((c['eye'][0], c['eye'][2]), (0, 15), *[(l['pos'][0], l['pos'][2] + .9) for l in s_L]) if t < bl[0] - .25 or t >= bl[-1] + .4 else None), dict(shot='S13', info=info, P=P, blasts=bl)

# ------------------------------------------------------------------ S14/S15 the beams find him; he stands and waves
def s14(t):
    up = smooth(seg(t, lt(14) - .2, lt(14) + .9))
    if up < .5: P = sit_root(); p = HK.P_(HK.SIT, head=(0, -.15), eyes='wide')
    else:
        P = HK.root(SIT_AT[0] + .1, gy(*SIT_AT) + HK.STAND_Y, SIT_AT[1] + .35, 0)
        w = .5 + .5 * np.sin(t * 7)
        p = HK.P_(HK.WAVE, handR=(.32 + .1 * w, 1.2, .12)); p = HK.blink(p, t, 3.1)
    it, info = HK.person(P, p, pack='under' if up < .5 else 'back')
    s_it, s_L = searchers(t, lt(13) - 2.5); it += s_it
    hp = W(P, (0, .3, 0)); u = ease_io(seg(t, lt(14), END_ANIM))
    a = cam(np.array([.15, gy(.15, 6.4) + 1.75, 6.4]), hp + np.array([0, .25, 0]), fov=44, ap=.03)
    b = cam(np.array([.3, gy(.3, 8.6) + 2.4, 8.6]), hp + np.array([0, .45, 1.0]), fov=46, ap=.02)
    c = handheld(lerpcam(a, b, u), t, .5)
    L = hero_lights(info, c, 0, 0, rim=1.1) + s_L
    parts = fx.mist(t, (0, 0, 8), 14, None, k=.6, moon=moon_k(t), hmax=1.4)
    for Ls in s_L: parts = fx.cat(parts, fx.far_beam(Ls['pos'], Ls['dir'], L=8, k=2.2, t=t), fx.lamp_glow(Ls['pos'], .6))
    return scene(t, c, it, L, parts=parts, rad=40, noleaf=(1, 6, 5.0)), dict(shot='S14' if t < lt(15) else 'S15', info=info, P=P)

# ------------------------------------------------------------------ dispatch

# ------------------------------------------------------------------ T0 thumbnail frame (the first ~0.3 s doubles as the Short's cover)
THUMB_T = 0.3
THUMB_CAM = dict(d=1.6, side=-.3, up=-.2, fov=40, look_up=.2, tx=.42, head=.1, lk=.35, ez=3.0, ex=1.6, eh=1.9, env=.2, mist=.15, glow=3.2)
def thumb(t):
    P = stand_root(.25)
    o = W(P, (0, 0, 0)); fwd = norm(W(P, (0, 0, 1)) - o); fwd[1] = 0; fwd = norm(fwd); rt = norm(np.cross(fwd, [0, 1, 0]))
    k = THUMB_CAM
    p = HK.P_(HK.LOOK_PHONE, head=(k['head'], .02), look=(k['lk'], .2), eyes='wide', brow=.95, mouth=.3)
    it, info = HK.person(P, p, screen=screen_mat('torch'), torch=True)
    face = info['face']
    eye = face + fwd * k['d'] + rt * k['side'] + np.array([0, k['up'], 0])
    tgt = face - fwd * .6 + rt * k['tx'] + np.array([0, k['look_up'], 0])
    c = cam(eye, tgt, fov=k['fov'], ap=.0)
    ey_ = face - fwd * k['ez'] + rt * k['ex']; ey_[1] = gy(ey_[0], ey_[2]) + k['eh']
    it += eyeshine(ey_, 2.6, gap=.16, r=.04)
    L = hero_lights(info, c, torch=.6, screen=k['glow'], rim=1.8, fill=.25, bounce=0.0)
    Lt = L[0]
    parts = fx.cat(fx.mist(t, (HS[0], 0, HS[1]), 10, torchfx(Lt), moon=moon_k(t) * k['mist']), fx.beam_motes(t, torchfx(Lt)))
    return scene(t, c, it, L, parts=parts, noleaf=(HS[0], HS[1] - 2, 3.5), env=dict(hdriK=ENV['hdriK'] * k['env']), post=dict(expo=1.3)), dict(shot='T0', info=info, P=P)

def build(t):
    if t < THUMB_T: return thumb(t)
    if t < lt(2): return s1(t)
    if t < lt(3): return s2(t)
    if t < wt('Pick'): return s3(t)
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
