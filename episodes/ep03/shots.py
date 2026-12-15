"""Ep03 shot list: lost in the forest at night. build(t) -> (scene, info); cam_at(t) for motion blur."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in
from engine3d.gl import Mat
import models as md, forest as F, hiker as Hk, fx3 as fx
WORDS = json.load(open(os.path.join(ROOT, 'episodes/ep03/words.json')))
def wt(word, n=1):
    k = 0
    for w in WORDS['words']:
        if w['w'].strip('.,?!').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError(word)
END = 56.25
MOON = norm(np.array([-.3, -.8, -.5]))
ENV0 = dict(sunDir=MOON, sunCol=(1.5, 1.9, 2.8), skyAmb=(.13, .17, .27), groundAmb=(.035, .04, .055), fogCol=(.07, .095, .15), fogDens=.055,
            skyHi=(.006, .01, .025), skyLo=(.07, .09, .14), skyGlow=(.06, .07, .1), glowK=.3, horizFog=.9, stars=.8, shadowRadius=16, envK=.25)
POST0 = dict(bloomThr=.8, bloomK=.9, vig=.45, grain=.045, contrast=1.1, sat=.75, gain=(.9, 1.0, 1.15), lift=(.004, .007, .014), ao=.8, aoR=.5,
             aoStr=1.6, expo=1.5, rays=0.0, mblur=.5)
def cam(eye, target, fov=40, ap=0.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=400.)
def hand(c, t, k=1.0):
    c = dict(c); n = np.array([noise1(t * .9, 1), noise1(t * .8, 2) * .6, noise1(t * .7, 3)]) * .018 * k
    c['eye'] = c['eye'] + n; c['target'] = c['target'] + n * .5; c['roll'] = c.get('roll', 0) + noise1(t * .5, 4) * .006 * k
    return c
def mixc(a, b, u):
    c = dict(a); c['eye'] = mix3(a['eye'], b['eye'], u); c['target'] = mix3(a['target'], b['target'], u); c['fov'] = lerp(a['fov'], b['fov'], u)
    c['focus'] = float(np.linalg.norm(c['target'] - c['eye'])); return c
def scene(t, c, items, lights, env=None, post=None, parts=None, rad=34, noleaf=None):
    e = dict(ENV0); e['shadowCenter'] = (c['target'][0] * .5 + c['eye'][0] * .5, 0, c['target'][2] * .5 + c['eye'][2] * .5)
    if env: e.update(env)
    p = dict(POST0)
    if post: p.update(post)
    near = (c['eye'][0], c['eye'][2])
    it = F.static_items(near=near, rad=rad, noleaf=noleaf) + list(items)
    sc = dict(time=t, cam=c, env=e, post=p, items=it, lights=lights[:16])
    if parts is not None and len(parts):
        al = parts[(parts[:, 11] == 1) | (parts[:, 11] == 2) | (parts[:, 11] == 3)]; add = parts[parts[:, 11] == 0]
        sc['particles'] = [(al, 'alpha'), (add, 'add')]; sc['partSoft'] = .4
    return sc
def W(M, p): return (M @ np.r_[p, 1.0])[:3]
def torchfx(L, power=1.0): return (L['pos'], L['dir'], L['cone'], power)
def gy(x, z): return float(F.height(x, z))
EYE_MAT = Mat((.9, 1, .8), .2, emis=(3.5, 4.2, 2.6), shadow=False)
def eyeshine(p, k=1.0, gap=.11):
    if k <= .01: return []
    m = Mat((.9, 1, .8), .2, emis=(3.5 * k, 4.2 * k, 2.6 * k), shadow=False)
    return [('sph', chain(T(p[0] + s * gap / 2, p[1], p[2]), S(.022)), m) for s in (1, -1)]
# ================================================================== S1 cover: alone, torch in the mist (0 - 3.2)
H1 = (0.4, 2.4)
def hero1(t):
    P = Hk.root(H1[0], gy(*H1) + Hk.STAND_Y + .004 * np.sin(t * 1.7), H1[1], np.pi + .15 * np.sin(t * .6))
    p = Hk.P_(Hk.TORCH, head=(.25 * np.sin(t * .9), -.02), eyes=1.15, brow=.7)
    if t > 3.0: p = Hk.P_(p, head=(-.5 * seg(t, 3.0, 3.2), 0))
    return P, Hk.blink(p, t, 2.9)
def cam1(t):
    u = ease_io(seg(t, 0, 3.2)); y = gy(*H1)
    a = cam((H1[0] + 1.1, y + 1.6, H1[1] - 2.6), (H1[0] - .05, y + 1.95, H1[1]), fov=36, ap=.06)
    b = cam((H1[0] + .55, y + 1.55, H1[1] - 1.55), (H1[0], y + 1.6, H1[1]), fov=34, ap=.06)
    return hand(mixc(a, b, u), t)
def s1(t):
    P, p = hero1(t); L, lp, ld = Hk.torch_light(P, p)
    it = Hk.hiker(P, p, phone='R', torch=True)
    lights = [L, Hk.bounce_light(P, p, .9), Hk.moon_rim(P, p, 1, 1.2)]
    parts = fx.cat(fx.mist(t, H1 + (0,) if False else (H1[0], 0, H1[1] - 3), 10, torchfx(L)), fx.beam_motes(t, torchfx(L)))
    return scene(t, cam1(t), it, lights, parts=parts), dict(shot='S1', hero=P)
# ================================================================== S2 something moved (3.2 - 5.25)
EYES2 = np.array([-6.0, 1.0, 1.7])
T_MOVE = wt('moved')
def cam2(t):
    y = gy(*H1); u = smooth(seg(t, 4.2, 5.2))
    hp = np.array([H1[0], y, H1[1]]); f = norm(np.array([EYES2[0], 0, EYES2[2]]) - hp * [1, 0, 1]); r = np.array([-f[2], 0, f[0]])
    a = cam(hp - f * 1.9 - r * .55 + [0, 1.95, 0], hp + f * 5 + [0, .9, 0] + r * .8, fov=44)
    b = cam(hp - f * 1.6 - r * .5 + [0, 1.85, 0], EYES2 + [0, .1, 0], fov=36)
    return hand(mixc(a, b, u), t, 1.4)
def s2(t):
    y = gy(*H1); turn = smooth(seg(t, T_MOVE + .25, T_MOVE + .8))
    P = Hk.root(H1[0], y + Hk.STAND_Y, H1[1], -np.pi / 2 - .5 + .35 * np.sin(t * .9) * (1 - turn) + .45 * turn)
    hx = .35 * np.sin(t * 1.3) * (1 - turn)
    p = Hk.P_(Hk.TORCH, head=(hx + .25 * turn, -.02), handR=(.16 - .05 * turn, .2, .42), eyes=1.15 + .2 * turn, brow=.7 - .4 * turn)
    L, lp, ld = Hk.torch_light(P, p)
    k = smooth(seg(t, T_MOVE, T_MOVE + .12)) * (1 - .9 * smooth(seg(t, 4.9, 5.05)))
    it = Hk.hiker(P, p, phone='R', torch=True) + eyeshine(EYES2, k)
    parts = fx.cat(fx.mist(t, (H1[0] - 4, 0, H1[1]), 11, torchfx(L)), fx.beam_motes(t, torchfx(L)))
    return scene(t, cam2(t), it, [L, Hk.bounce_light(P, p, .6), Hk.moon_rim(P, p, 1)], parts=parts), dict(shot='S2', hero=P, eyes=EYES2, eyek=k)
# ================================================================== S3 three choices (5.25 - 10.95): high, slow crane down
def cam3(t):
    u = ease_io(seg(t, 5.25, 10.95)); y = gy(*H1)
    a = cam((H1[0] + 2.4, y + 2.6, H1[1] + 3.4), (H1[0], y + .9, H1[1] - .6), fov=42)
    b = cam((H1[0] + 1.9, y + 1.9, H1[1] + 2.8), (H1[0], y + 1.0, H1[1] - .8), fov=42)
    return hand(mixc(a, b, u), t, .6)
def s3(t):
    y = gy(*H1); P = Hk.root(H1[0], y + Hk.STAND_Y, H1[1], np.pi + .6 * np.sin(t * .45))
    p = Hk.P_(Hk.TORCH, head=(.3 * np.sin(t * .8), -.1)); L, lp, ld = Hk.torch_light(P, p, rng=7)
    parts = fx.cat(fx.mist(t, (H1[0], 0, H1[1]), 13, torchfx(L), hmax=1.4), fx.beam_motes(t, torchfx(L)))
    return scene(t, cam3(t), Hk.hiker(P, p, phone='R', torch=True), [L, Hk.bounce_light(P, p, .8), Hk.moon_rim(P, p, 1, 1.5)], parts=parts), dict(shot='S3', hero=P)
# ================================================================== S4 A: keep walking -> trip, fall (10.95 - 16.85)
Z4 = -6.0; X4A = 6.6; V4 = .9; T_TRIP = wt('bad') - .12; ROOT4 = 2.62
def walk4(t):
    s = min(t, T_TRIP) - 10.95; x = X4A - V4 * s
    return x, s * 1.05
def hero4(t):
    x, ph = walk4(t)
    if t < T_TRIP:
        P = Hk.root(x, gy(x, Z4) + Hk.walk_y(ph), Z4, -np.pi / 2); p = Hk.walk(ph, look=(0, .18))
        return P, Hk.blink(p, t, 3.1), 0.0
    k = ease_in(seg(t, T_TRIP, T_TRIP + .42)); k2 = smooth(seg(t, T_TRIP + .42, T_TRIP + .7))
    xf = x - .75 * ease_out(seg(t, T_TRIP, T_TRIP + .6))
    yy = lerp(Hk.walk_y(ph), Hk.FALLEN_Y, k) + .05 * np.sin(np.pi * k2) * (1 - k2)
    P = Hk.root(xf, gy(xf, Z4) + yy, Z4, -np.pi / 2)
    p = Hk.pose_mix(Hk.walk(ph), Hk.FALLEN, k)
    if t > T_TRIP + .9: p = Hk.P_(p, head=(.3, -.45 + .15 * np.sin(t * 2.2)), mouth=.5, brow=1)
    return P, p, k
def root4_items():
    m = F.M['bark']; y = gy(ROOT4, Z4)
    return [('stickM', chain(T(ROOT4, y + .035, Z4 + .1), Ry(.35), Rx(1.5708), S(.055, 1.5, .055)), m),
            ('stickM', chain(T(ROOT4 - .3, y + .02, Z4 - .4), Ry(-.6), Rx(1.5708), S(.04, 1.1, .04)), m),
            ('stickM', chain(T(ROOT4 + 1.4, gy(ROOT4 + 1.4, Z4) + .03, Z4), Ry(.9), Rx(1.5708), S(.045, 1.3, .045)), m),
            ('stickM', chain(T(ROOT4 - 1.6, gy(ROOT4 - 1.6, Z4) + .03, Z4 + .1), Ry(-.4), Rx(1.5708), S(.05, 1.4, .05)), m),
            ('rock', chain(T(ROOT4 - 1.0, gy(ROOT4 - 1.0, Z4) + .02, Z4 - .3), S(.22)), F.M['rock']),
            ('rock', chain(T(ROOT4 + .8, y + .03, Z4 + .25), S(.16)), F.M['rock'])]
def cam4(t):
    x, _ = walk4(min(t, T_TRIP)); y = gy(x, Z4)
    if t < 13.0:
        c = cam((x - .9, y + 1.3, Z4 + 2.6), (x - .4, y + .95, Z4), fov=42)
    elif t < 14.6:
        c = cam((x + 1.35, y + 2.05, Z4 + .45), (x - 2.2, y + .0, Z4 - .05), fov=50, ap=.0)
    else:
        xx = X4A - V4 * (T_TRIP - 10.95); u = smooth(seg(t, 14.6, 16.85))
        c = cam((xx - 2.9 + .15 * u, y + .95 - .25 * u, Z4 + 1.3), (xx - .9, y + .65 - .3 * u, Z4), fov=44, ap=.03)
    return hand(c, t, 1.2)
def s4(t):
    P, p, k = hero4(t); L, lp, ld = Hk.torch_light(P, p, power=1.0 - .5 * k)
    it = Hk.hiker(P, p, phone='R', torch=True) + root4_items()
    x, _ = walk4(t)
    parts = fx.cat(fx.mist(t, (x, 0, Z4), 9, torchfx(L), hmax=1.2), fx.beam_motes(t, torchfx(L)))
    return scene(t, cam4(t), it, [L, Hk.bounce_light(P, p, .8), Hk.moon_rim(P, p, 1, 1.2)], parts=parts), dict(shot='S4' if t < 13 else 'S4b' if t < 14.6 else 'S4c', hero=P)
# ================================================================== S5 B: follow the stream -> the cliff edge (16.85 - 21.6)
T_EDGE = 19.0
def bank_x(z): return float(F.stream_x(z)) + 2.6
def hero5(t):
    if t < T_EDGE: z = -6.5 - .95 * (t - 16.85)
    else: z = -6.5 - .95 * (T_EDGE - 16.85) - .85 * min(t - T_EDGE, 1.9) * (1 - .4 * seg(t, T_EDGE, T_EDGE + 1.9))
    x = bank_x(z) - .9 * seg(z, -11, F.CLIFF_Z + 1.0)
    moving = t < T_EDGE + 1.9; ph = (t - 16.85) * 1.0
    P = Hk.root(x, gy(x, z) + (Hk.walk_y(ph) if moving else Hk.STAND_Y), z, np.pi - .15)
    p = Hk.walk(ph, look=(-.25, .12)) if moving else Hk.P_(Hk.TORCH, head=(-.2, .1))
    return P, Hk.blink(p, t, 3.0), (x, z)
def cam5(t):
    if t < T_EDGE:
        P, p, (x, z) = hero5(t); xs = float(F.stream_x(z - 4))
        c = cam((x + 1.0, gy(x, z) + 1.75, z + 2.6), (xs + .6, F.WATER_Y + .3, z - 5), fov=46)
    else:
        u = ease_io(seg(t, T_EDGE, 21.6)); xs = float(F.stream_x(F.CLIFF_Z))
        a = cam((xs + 5.5, .6, F.CLIFF_Z - 5.5), (xs + 1.6, -1.2, F.CLIFF_Z + .3), fov=46)
        b = cam((xs + 5.0, -.4, F.CLIFF_Z - 5.0), (xs + 1.2, -2.6, F.CLIFF_Z), fov=50)
        c = mixc(a, b, u)
    return hand(c, t, 1.0)
def s5(t):
    P, p, (x, z) = hero5(t); L, lp, ld = Hk.torch_light(P, p, rng=6)
    it = Hk.hiker(P, p, phone='R', torch=True)
    near = (x, z)
    parts = fx.cat(fx.mist(t, (x, 0, z - 3), 10, torchfx(L), hmax=1.0), fx.beam_motes(t, torchfx(L)), fx.stream_flow(t, near=near, rad=16), fx.waterfall(t))
    lights = [L, Hk.bounce_light(P, p, .7), Hk.moon_rim(P, p, 1, 1.3)]
    env = None
    if t >= T_EDGE:
        xs = float(F.stream_x(F.CLIFF_Z)); env = dict(fogDens=.04)
        lights += [dict(pos=(xs + 3.0, -3.0, F.CLIFF_Z - 4.0), col=(.5, .65, 1.1), radius=9), dict(pos=(xs, -7.0, F.CLIFF_Z - 3.0), col=(.4, .5, .8), radius=6)]
    return scene(t, cam5(t), it, lights, env=env, parts=parts, rad=36), dict(shot='S5' if t < T_EDGE else 'S5b', hero=P, edge=np.array([float(F.stream_x(F.CLIFF_Z)) + .8, -.4, F.CLIFF_Z]))
# ================================================================== S6 C: stop and sit; overhead search area (21.6 - 29.4)
SEAT = (0.0, -.52)
T_SIT = 21.7; T_OVER = 24.4
SIT_TORCH = Hk.P_(Hk.SIT, handR=(.2, .15, .4), elbowR=(.45, -.15, .0), palmR=(-.2, -.1, 1), gripR=.75, head=(0, -.05), lean=-.18)
def hero6(t):
    k = ease_io(seg(t, T_SIT, T_SIT + 1.1))
    sx, sz = SEAT; zs = lerp(sz + .9, sz + .14, k)
    yy = lerp(Hk.STAND_Y, Hk.SIT_Y, k); y0 = gy(sx, sz)
    P = Hk.root(sx, y0 + yy, zs, lerp(.4, 0, k))
    p = Hk.pose_mix(Hk.TORCH, SIT_TORCH, k)
    p = Hk.P_(p, head=(.3 * np.sin(t * .5), -.05 + .05 * np.sin(t * .7)))
    return P, Hk.blink(p, t, 3.3)
def cam6(t):
    y = gy(*SEAT)
    if t < T_OVER:
        u = ease_io(seg(t, T_SIT, T_OVER))
        a = cam((SEAT[0] + .9, y + 1.25, SEAT[1] + 3.0), (SEAT[0], y + .9, SEAT[1]), fov=40, ap=.05)
        b = cam((SEAT[0] + .7, y + .85, SEAT[1] + 2.1), (SEAT[0], y + .65, SEAT[1]), fov=38, ap=.05)
        return hand(mixc(a, b, u), t)
    u = ease_io(seg(t, T_OVER, 29.4))
    a = cam((SEAT[0] + .4, y + 6.5, SEAT[1] + 2.5), (SEAT[0], y, SEAT[1] + .3), fov=45)
    b = cam((SEAT[0] + .3, y + 7.5, SEAT[1] + 3.0), (SEAT[0], y, SEAT[1] + 1.0), fov=50)
    return hand(mixc(a, b, u), t, .5)
def s6(t):
    P, p = hero6(t); L, lp, ld = Hk.torch_light(P, p, rng=6)
    it = Hk.hiker(P, p, phone='R', torch=True)
    sh = 'S6' if t < T_OVER else 'S6b'
    parts = fx.cat(fx.mist(t, (SEAT[0], 0, SEAT[1] + 3), 12 if sh == 'S6' else 16, torchfx(L), hmax=1.3 if sh == 'S6' else 2.2), fx.beam_motes(t, torchfx(L)))
    env = None if sh == 'S6' else dict(fogDens=.03)
    return scene(t, cam6(t), it, [L, Hk.bounce_light(P, p, .8), Hk.moon_rim(P, p, 1, 1.2)], env=env, parts=parts, rad=40, noleaf=None if sh == 'S6' else (SEAT[0], SEAT[1], 3.0)), dict(shot=sh, hero=P, seat=np.array([SEAT[0], gy(*SEAT), SEAT[1] + .3]))
# ================================================================== S7 kill the light; eyes adjust; owl (29.4 - 35.0)
T_OFF = wt('light') - .05; T_OWL = 32.45
OWL_P = np.array([1.6 - .55, 5.55, 6.5 - .1])
def cam7(t):
    y = gy(*SEAT)
    if t < 30.7:
        u = ease_io(seg(t, 29.4, 30.7))
        a = cam((SEAT[0] + .6, y + .85, SEAT[1] + 1.85), (SEAT[0], y + .66, SEAT[1]), fov=33, ap=.04)
        b = cam((SEAT[0] + .7, y + .88, SEAT[1] + 2.15), (SEAT[0], y + .66, SEAT[1]), fov=36, ap=.035)
        return hand(mixc(a, b, u), t, .5)
    if t < T_OWL:
        u = ease_io(seg(t, 30.7, T_OWL))
        a = cam((SEAT[0] + .7, y + .88, SEAT[1] + 2.15), (SEAT[0], y + .66, SEAT[1]), fov=36, ap=.035)
        b = cam((SEAT[0] + 1.4, y + 1.1, SEAT[1] + 3.3), (SEAT[0], y + .65, SEAT[1]), fov=42, ap=.02)
        return hand(mixc(a, b, u), t, .7)
    u = ease_io(seg(t, T_OWL, 35.0))
    a = cam(OWL_P + np.array([.9, -1.3, -2.3]), OWL_P + np.array([0, .2, 0]), fov=36, ap=.05)
    b = cam(OWL_P + np.array([.6, -.9, -1.6]), OWL_P + np.array([0, .25, 0]), fov=34, ap=.05)
    return hand(mixc(a, b, u), t, .5)
def owl_tree_branch():
    return [('stickM', chain(T(1.6 - .2, 5.48, 6.5), Rz(1.35), S(.05, 1.0, .05)), F.M['barkD'])]
def s7(t):
    P, p = hero6(t)
    on = t < T_OFF
    adapt = smooth(seg(t, T_OFF + .3, 34.6))
    if t < T_OWL:
        L, lp, ld = Hk.torch_light(P, p, power=1.0 if on else 0.0, rng=6)
        it = Hk.hiker(P, p, phone='R', torch=on, screen_mat=SCR['torch'] if on else SCR['dark'])
        if t < 30.7:   # thumb reaching to the torch button
            tap = smooth(seg(t, T_OFF - .45, T_OFF)) * (1 - smooth(seg(t, T_OFF + .1, T_OFF + .5)))
            p = Hk.P_(p, handL=(.08 - .03 * tap, .17 + .02 * tap, .4)); it = Hk.hiker(P, Hk.P_(p, handL=(.1, .18, .43), elbowL=(-.3, -.15, .05), palmL=(.3, .2, 1), gripL=.6), phone='R', torch=on, screen_mat=SCR['torch'] if on else SCR['dark'])
        lights = ([L] if on else []) + [Hk.moon_rim(P, p, 1, 1.2 + .8 * adapt), Hk.moon_rim(P, p, -1, .5 + .5 * adapt), Hk.bounce_light(P, p, .8 if on else .1)]
        env = dict(sunCol=tuple(np.array(ENV0['sunCol']) * (1 + .5 * adapt)))
        post = dict(expo=1.5 if on else lerp(.95, 1.85, adapt), sat=.75 if on else lerp(.5, .7, adapt))
        parts = fx.cat(fx.mist(t, (SEAT[0], 0, SEAT[1] + 3), 10, torchfx(L, 1.0 if on else 0.0), moon=.5 + .7 * adapt), fx.beam_motes(t, torchfx(L)) if on else None)
        return scene(t, cam7(t), it, lights + [Hk.screen_light(P, p, col=(.5, .5, .55) if on else (.03, .03, .04))], env=env, post=post, parts=parts), dict(shot='S7' if t < 30.7 else 'S7a', hero=P, adapt=adapt, on=on)
    look = .5 * np.sin((t - T_OWL) * 1.1) - .2; bl = 1.0 if (t - T_OWL) % 2.1 < .12 else 0.0
    Po = chain(T(*OWL_P), Ry(np.pi + .3))
    it = F.owl_items(Po, look=look, blink=bl) + owl_tree_branch()
    env = dict(sunCol=tuple(np.array(ENV0['sunCol']) * 1.5), fogDens=.035)
    post = dict(expo=1.75, sat=.7)
    return scene(t, cam7(t), it, [dict(pos=tuple(OWL_P + np.array([-.8, .9, -1.2])), col=(.45, .55, .9), radius=3.0), dict(pos=tuple(OWL_P + np.array([1.0, .2, .8])), col=(.25, .3, .5), radius=2.5)], env=env, post=post,
                 parts=fx.mist(t, (OWL_P[0], 0, OWL_P[2]), 9, None, moon=1.2)), dict(shot='S7b', owl=OWL_P, adapt=1.0)
# ================================================================== S8 send your location (35.0 - 38.0)
T_TAP = wt('location') + .25; T_SENT = wt('text') - .05
SIT_PH = Hk.SIT_PHONE
def cam8(t):
    P, p = hero8(t); Fp = Hk.phone_frame(P, p); c0 = Fp[:3, 3]
    u = ease_io(seg(t, 35.0, 38.0))
    a = cam(c0 + np.array([.12, .32, .38]), c0 + np.array([0, .02, 0]), fov=34, ap=.05)
    b = cam(c0 + np.array([.32, .3, .6]), c0 + np.array([-.04, .14, -.05]), fov=38, ap=.05)
    return hand(mixc(a, b, u), t, .4)
def hero8(t):
    sx, sz = SEAT; P = Hk.root(sx, gy(sx, sz) + Hk.SIT_Y, sz, 0)
    tap = np.exp(-((t - T_TAP) / .08) ** 2)
    p = Hk.P_(SIT_PH, handL=(-.05, .17 + .03 * tap, .36 - .02 * tap), head=(0, .42 - .05 * np.sin(t)))
    return P, Hk.blink(p, t, 3.0)
SCR = {}
def s8(t):
    P, p = hero8(t)
    sm = SCR['sent'] if t >= T_SENT else SCR['map']
    it = Hk.hiker(P, p, phone='R', screen_mat=sm)
    L = [Hk.screen_light(P, p, col=(.35, .5, .9) if t < T_SENT else (.3, .7, .45), power=1.1), Hk.moon_rim(P, p, 1, 1.2), Hk.moon_rim(P, p, -1, .6)]
    return scene(t, cam8(t), it, L, post=dict(expo=1.7), parts=fx.mist(t, (SEAT[0], 0, SEAT[1] + 3), 8, None, moon=1.1)), dict(shot='S8', hero=P, tap=T_TAP, sent=T_SENT)
# ================================================================== S9 off the cold ground: leaves, sit on the bag (38.0 - 42.9)
T_BAG = wt('bag') - .3; LEAF_T = [38.35, 38.85, 39.35, 39.8]
PILE = (SEAT[0] + .05, SEAT[1] + .1)
def pile_items(t):
    k = min(1.0, max(0.0, sum(seg(t, a, a + .5) for a in LEAF_T) / 4 + .15))
    y = gy(*PILE); m = F.M['ground']
    return [('sph', chain(T(PILE[0], y - .02, PILE[1]), S(.55 * (.6 + .4 * k), .17 * k + .02, .5 * (.6 + .4 * k))), m),
            ('fernM', chain(T(PILE[0] + .25, y, PILE[1] + .25), S(.4 * k + .01)), F.M['fern'])]
def hero9(t):
    sx, sz = SEAT
    if t < T_BAG:
        P = Hk.root(sx + .8, gy(sx + .8, sz + .2) + Hk.CROUCH_Y, sz + .15, -np.pi / 2)
        sw = .5 + .5 * np.sin((t - 38) * 2 * np.pi / .5)
        p = Hk.P_(Hk.CROUCH, handR=(.25 + .1 * sw, -.5 + .15 * sw, .45 + .1 * sw), handL=(-.25 - .1 * sw, -.5 + .15 * sw, .5 + .1 * sw))
        return P, p, 'crouch'
    k = ease_io(seg(t, T_BAG, T_BAG + .8))
    P = Hk.root(lerp(sx + .8, sx, k), gy(sx, sz) + Hk.SIT_Y + .2 * k + (Hk.CROUCH_Y - Hk.SIT_Y - .2) * (1 - k), lerp(sz + .15, sz + .05, k), lerp(-np.pi / 2, 0, k))
    hug = Hk.P_(Hk.SIT, handR=(.12, .25, .45), handL=(-.12, .25, .45), elbowR=(.45, 0, .1), elbowL=(-.45, 0, .1), head=(.15 * np.sin(t * .6), -.05), eyes=.95)
    return P, Hk.pose_mix(Hk.CROUCH, hug, k), 'sit'
def cam9(t):
    y = gy(*SEAT); u = ease_io(seg(t, 38.0, 42.9))
    a = cam((SEAT[0] + 2.3, y + 1.35, SEAT[1] + 2.2), (SEAT[0] + .55, y + .5, SEAT[1] - .05), fov=46, ap=.03)
    b = cam((SEAT[0] + 2.0, y + 1.15, SEAT[1] + 2.5), (SEAT[0] + .15, y + .72, SEAT[1] - .05), fov=44, ap=.03)
    return hand(mixc(a, b, u), t, .6)
def s9(t):
    P, p, mode = hero9(t)
    it = Hk.hiker(P, p, pack=(mode == 'crouch')) + pile_items(t)
    if mode == 'sit':   # the pack now sits under him on the leaf pile
        y = gy(*SEAT); it.append(('rbox', chain(T(SEAT[0], y + .14, SEAT[1] + .05), Rx(-1.45), S(.36, .48, .2)), Hk.PACK))
    H = Hk.head_frame(P, p); mouth = W(H, (0, -.07, .1)); fwd = H[:3, 2]
    parts = fx.cat(fx.mist(t, (SEAT[0], 0, SEAT[1] + 3), 9, None, moon=1.2), fx.breath(t, mouth, fwd, 2.6),
                   *[fx.leaf_toss(t, a, (PILE[0] + .1 * i, gy(*PILE) + .1, PILE[1] + .55), seed=i + 3) for i, a in enumerate(LEAF_T)])
    L = [Hk.moon_rim(P, p, 1, 1.8), Hk.moon_rim(P, p, -1, .9), Hk.bounce_light(P, p, .25)]
    return scene(t, cam9(t), it, L, env=dict(sunCol=(2.2, 2.8, 4.0)), post=dict(expo=1.75, sat=.7), parts=parts), dict(shot='S9', hero=P, mode=mode, ground=np.array([SEAT[0] + .5, gy(*SEAT), SEAT[1] + .6]))
# ================================================================== S10 that sound? eyeshine -> a deer (42.9 - 47.5)
DEER0 = np.array([2.1, 0, 6.3]); T_EYE = wt('sound') - .2; T_STEP = 44.6; T_BOLT = 46.6
def deer10(t):
    if t < T_STEP: pos = DEER0; ph = 0.0; mv = 0.0; up = 1.0
    elif t < T_BOLT:
        a = t - T_STEP; pos = DEER0 + np.array([-.35, 0, -.55]) * min(a / 1.2, 1); ph = a * .9; mv = .5 * (a < 1.2); up = 1.0 - .4 * smooth(seg(a, 1.2, 1.6)) * (1 - smooth(seg(t, T_BOLT - .4, T_BOLT)))
    else:
        a = t - T_BOLT; pos = DEER0 + np.array([-.35, 0, -.55]) + np.array([2.5, 0, 1.8]) * a * 1.6; ph = a * 2.6; mv = 1.0; up = 1.0
    yaw = np.pi + .6 if t < T_BOLT else .95
    P = chain(T(pos[0], gy(pos[0], pos[2]) + (.15 * abs(np.sin(ph * 3.14)) if t >= T_BOLT else 0), pos[2]), Ry(yaw))
    return P, ph, mv, up
def cam10(t):
    y = gy(*SEAT); u = ease_io(seg(t, 42.9, 47.5))
    a = cam((SEAT[0] - .65, y + 1.2, SEAT[1] + .1), (DEER0[0] - .2, y + .9, DEER0[2]), fov=46, ap=.0)
    b = cam((SEAT[0] - .55, y + 1.15, SEAT[1] + .2), (DEER0[0] - .1, y + .85, DEER0[2]), fov=38, ap=.0)
    return hand(mixc(a, b, u), t, .8)
def s10(t):
    sx, sz = SEAT; P = Hk.root(sx, gy(sx, sz) + Hk.SIT_Y + .2, sz + .05, 0)
    p = Hk.P_(Hk.SIT, handR=(.12, .25, .45), handL=(-.12, .25, .45), elbowR=(.45, 0, .1), elbowL=(-.45, 0, .1), head=(.25 * smooth(seg(t, T_EYE, T_EYE + .4)), .05), eyes=1.2)
    it = Hk.hiker(P, p, pack=False) + [('rbox', chain(T(sx, gy(sx, sz) + .14, sz + .05), Rx(-1.45), S(.36, .48, .2)), Hk.PACK)] + pile_items(99)
    Pd, ph, mv, up = deer10(t)
    vis = smooth(seg(t, T_STEP - .3, T_STEP + .6))
    if t >= T_EYE:
        it += F.deer_items(Pd, ph, mv, up, eyes=1.0)
    # before it steps out only the eyes show (it stands in deep shadow)
    env = dict(sunCol=(2.2, 2.8, 4.0))
    L = [Hk.moon_rim(P, p, -1, 1.2), dict(pos=tuple(DEER0 + np.array([-1.2, 2.5, -1.5])), col=(.35 * vis, .45 * vis, .8 * vis), radius=4.0)]
    parts = fx.mist(t, (DEER0[0], 0, DEER0[2] - 2), 10, None, moon=1.2)
    return scene(t, cam10(t), it, L, env=env, post=dict(expo=1.8, sat=.7), parts=parts), dict(shot='S10', hero=P, deer=Pd, vis=vis)
# ================================================================== S11 people searching; three whistle blasts (47.5 - 51.4)
BLASTS = [wt('Three', 2) + .05, wt('blasts') + .05, wt('whistle') + .1]
RESC = [np.array([-1.0, 1.3, 8.9]), np.array([-.6, 1.4, 11.2]), np.array([3.4, 1.3, 12.6])]
T_WH = 48.55   # cut to him blowing the whistle
def cam11(t):
    y = gy(*SEAT)
    if t < T_WH:
        u = ease_io(seg(t, 47.5, T_WH))
        a = cam((SEAT[0] + .7, y + 1.25, SEAT[1] + .05), (SEAT[0] + .6, y + .9, SEAT[1] + 9), fov=48)
        b = cam((SEAT[0] + .65, y + 1.22, SEAT[1] + .15), (SEAT[0] + .55, y + .9, SEAT[1] + 9), fov=44)
        return hand(mixc(a, b, u), t, .5)
    u = ease_io(seg(t, T_WH, 51.4))
    a = cam((SEAT[0] + .75, y + 1.0, SEAT[1] + 2.1), (SEAT[0] + .02, y + .8, SEAT[1] + .1), fov=34, ap=.03)
    b = cam((SEAT[0] + .6, y + .98, SEAT[1] + 1.8), (SEAT[0] + .02, y + .82, SEAT[1] + .1), fov=32, ap=.03)
    return hand(mixc(a, b, u), t, .5)
def s11(t):
    sx, sz = SEAT; P = Hk.root(sx, gy(sx, sz) + Hk.SIT_Y + .2, sz + .14, 0)
    up = smooth(seg(t, 47.7, 48.4))
    p = Hk.pose_mix(Hk.P_(Hk.SIT, handR=(.12, .25, .45), handL=(-.12, .25, .45), lean=-.18), Hk.P_(Hk.SIT_WHISTLE, lean=-.15), up)
    blow = max([np.exp(-((t - b - .2) / .22) ** 4) for b in BLASTS])
    p = Hk.P_(p, mouth=.1, eyes=1.1 + .2 * blow)
    it = Hk.hiker(P, p, pack=False, whistle=up > .5) + [('rbox', chain(T(sx, gy(sx, sz) + .14, sz + .05), Rx(-1.45), S(.36, .48, .2)), Hk.PACK)] + pile_items(99)
    L = [Hk.moon_rim(P, p, 1, 1.5)]; parts = [fx.mist(t, (0, 0, 10), 14, None, moon=1.1)]
    for i, r in enumerate(RESC):
        sw = np.array([np.sin(t * .9 + i * 2), -.15 + .1 * np.sin(t * 1.3 + i), -1]); sw = sw / np.linalg.norm(sw)
        pos = r + np.array([.25 * np.sin(t * .3 + i), 0, -.25 * (t - 47.5)])
        fl = .8 + .2 * np.sin(t * 9 + i * 4) ** 2
        L.append(dict(pos=tuple(pos), col=(2.2 * fl, 2.0 * fl, 1.6 * fl), radius=9, dir=tuple(sw), cone=18))
        it.append(('sph', chain(T(*pos), S(.06)), Mat((1, 1, 1), .2, emis=(60, 54, 42), shadow=False)))
        parts.append(fx.far_beam(pos, sw, 9, k=3.5))
    return scene(t, cam11(t), it, L, env=dict(sunCol=(2.2, 2.8, 4.0)), post=dict(expo=1.75), parts=fx.cat(*parts), rad=40), dict(shot='S11', hero=P, blasts=BLASTS, resc=RESC)
# ================================================================== S12 rise to the moon; recap + share (51.4 - END)
def cam12(t):
    y = gy(*SEAT); u = ease_in(seg(t, 51.4, 54.2)) * .55 + ease_out(seg(t, 53.0, END)) * .45
    a = cam((SEAT[0] + .6, y + 1.8, SEAT[1] + 2.2), (SEAT[0], y + .5, SEAT[1]), fov=44)
    b = cam((SEAT[0] + 1.5, y + 26.0, SEAT[1] + 5.5), (SEAT[0] + 3, y + 40, SEAT[1] + 30), fov=50)
    return hand(mixc(a, b, u), t, .4)
def s12(t):
    sx, sz = SEAT; P = Hk.root(sx, gy(sx, sz) + Hk.SIT_Y + .2, sz + .05, 0)
    p = Hk.P_(Hk.SIT, handR=(.12, .25, .45), handL=(-.12, .25, .45), head=(0, .3))
    it = Hk.hiker(P, p, pack=False) + [('rbox', chain(T(sx, gy(sx, sz) + .14, sz + .05), Rx(-1.45), S(.36, .48, .2)), Hk.PACK)] + pile_items(99)
    L = [Hk.moon_rim(P, p, 1, 1.5)]
    for i, r in enumerate(RESC):
        pos = r + np.array([0, 0, -.3 * (t - 47.5) - 1.0]); L.append(dict(pos=tuple(pos), col=(2.0, 1.8, 1.5), radius=9, dir=(0, -.2, -1), cone=18))
    return scene(t, cam12(t), it, L, env=dict(sunCol=(2.2, 2.8, 4.0), moonDir=tuple(-MOON)), post=dict(expo=1.7), parts=fx.mist(t, (0, 0, 4), 16, None, moon=1.1), rad=44, noleaf=(SEAT[0], SEAT[1], 4.0)), dict(shot='S12', hero=P)
# ------------------------------------------------------------------ timeline
TIMELINE = [(0.0, s1, cam1), (3.2, s2, cam2), (5.25, s3, cam3), (10.95, s4, cam4), (16.85, s5, cam5), (21.6, s6, cam6),
            (29.4, s7, cam7), (35.0, s8, cam8), (38.0, s9, cam9), (42.9, s10, cam10), (47.5, s11, cam11), (51.4, s12, cam12)]
CUTS = [x[0] for x in TIMELINE] + [13.0, 14.6, T_EDGE, T_OVER, T_OWL, T_WH]
def entry(t):
    e = TIMELINE[0]
    for x in TIMELINE:
        if t >= x[0]: e = x
    return e
def build(t): return entry(t)[1](t)
def cam_at(t): return entry(t)[2](t)
def same_shot(a, b): return not any(min(a, b) < c <= max(a, b) for c in CUTS)
def init_textures(R):
    md.register_tapers(R, (71,))
    import tex as TX
    for k in ('map', 'sent', 'torch', 'dark'):
        SCR[k] = Mat((1, 1, 1), .2, tex=R.texture('ph_' + k, TX.phone_screen(k)), emis=(1.6, 1.6, 1.6), unlit=True, shadow=False)
