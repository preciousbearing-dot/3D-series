"""Ep04 shot list: house fire, smoke in the hall. build(t) -> (scene, info); cam_at(t) for motion blur.
Every visual beat is keyed to the real word times in words.json via wt()."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import json, numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in, clamp01
from engine3d.gl import Mat
import models as md, house as Hs, char as C, fx4 as fx
WORDS = json.load(open(os.path.join(ROOT, 'episodes/ep04/words.json')))
def wt(word, n=1, end=False):
    k = 0
    for w in WORDS['words']:
        if w['w'].strip('.,?!:').lower() == word.lower():
            k += 1
            if k == n: return w['e'] if end else w['s']
    raise KeyError(word)
def line(i): return next(l for l in WORDS['lines'] if l['id'] == f'L{i}')
END = round(WORDS['dur'], 2)
CD0, CD1 = WORDS['countdown']['s'], WORDS['countdown']['e']      # the 3-2-1 freeze
T_NOW = wt('now')                                                 # story clock starts (2:00)
def story_clock(t):
    """seconds left on the 2-minute clock (frozen during the countdown)"""
    if t < T_NOW: return 120.0
    run = (t - T_NOW) - max(0.0, min(t, CD1) - CD0) * (t > CD0)
    return max(0.0, 120.0 - run)

MOON = norm(np.array([.55, -.6, -.2]))
ENV0 = dict(sunDir=MOON, sunCol=(.55, .72, 1.15), skyAmb=(.12, .14, .22), groundAmb=(.045, .045, .06), fogCol=(.03, .028, .028), fogDens=.03,
            skyHi=(.004, .008, .02), skyLo=(.03, .04, .07), skyGlow=(.02, .02, .03), glowK=.2, stars=.7, shadowRadius=9, envK=.25)
POST0 = dict(bloomThr=.75, bloomK=1.0, vig=.5, grain=.045, contrast=1.12, sat=.9, gain=(1.0, .98, 1.02), lift=(.006, .006, .01),
             ao=.85, aoR=.4, aoStr=1.7, expo=1.7, mblur=.5)

def cam(eye, target, fov=40, ap=0.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=200.)
def hand(c, t, k=1.0):
    c = dict(c); n = np.array([noise1(t * .9, 1), noise1(t * .8, 2) * .6, noise1(t * .7, 3)]) * .014 * k
    c['eye'] = c['eye'] + n; c['target'] = c['target'] + n * .5; c['roll'] = c.get('roll', 0) + noise1(t * .5, 4) * .005 * k
    return c
def mixc(a, b, u):
    c = dict(a); c['eye'] = mix3(a['eye'], b['eye'], u); c['target'] = mix3(a['target'], b['target'], u); c['fov'] = lerp(a['fov'], b['fov'], u)
    c['aperture'] = lerp(a['aperture'], b['aperture'], u); c['focus'] = float(np.linalg.norm(c['target'] - c['eye'])); return c

SCR = {}; CLOCKM = [None]
def blinkLED(t): return 1.0 if (t * 1.6) % 1.0 < .35 else .0
def room_static(t, door=0.0, duvet_back=0.0, towel_chair=True, alarm=True):
    it = Hs.bedroom_shell() + Hs.door_items(door) + Hs.bed_items(duvet_back) + Hs.nightstand_items(CLOCKM[0]) + Hs.furniture_items(towel_chair) + Hs.hall_items()
    it += Hs.smoke_alarm_items(blinkLED(t) if alarm else 0.0)
    return it
def moon_fill(k=1.0): return dict(pos=(Hs.X0 + .9, 1.9, Hs.WIN_Z), col=(.3 * k, .4 * k, .7 * k), radius=5.5)
def door_glow(t, k=1.0):
    f = .8 + .2 * np.sin(t * 11) * np.sin(t * 7.3)
    return dict(pos=(Hs.DOOR_CX, .03, Hs.Z0 + .14), col=(.9 * k * f, .32 * k * f, .08 * k * f), radius=.9)
def led_light(t): b = blinkLED(t); return dict(pos=tuple(Hs.SMOKE_ALARM - [0, .08, 0]), col=(.5 * b, .03 * b, .02 * b), radius=.9)
DOOR_GLOWS = [((Hs.DOOR_CX, 0, Hs.Z0 - .2), (.55, .2, .05), 1.4)]
def smoke_depth(t):
    """how far the room's ceiling smoke has come down (m) over the story"""
    return .05 + .5 * smooth(seg(t, 2.0, 22.0)) + .25 * smooth(seg(t, 26.0, 56.0))
def scene(t, c, items, lights, env=None, post=None, parts=None):
    e = dict(ENV0); e['shadowCenter'] = tuple(c['target'] * .5 + c['eye'] * .5)
    if env: e.update(env)
    p = dict(POST0)
    if post: p.update(post)
    sc = dict(time=t, cam=c, env=e, post=p, items=list(items), lights=lights[:16])
    if parts is not None and len(parts):
        al = parts[parts[:, 11] >= .5]; add = parts[parts[:, 11] < .5]
        sc['particles'] = [(al, 'alpha'), (add, 'add')]; sc['partSoft'] = .45
    return sc
def room_parts(t, k_under=1.0, glows=DOOR_GLOWS):
    return fx.cat(fx.under_door(t, k_under, glows), fx.room_layer(t, smoke_depth(t), glows + [((Hs.SMOKE_ALARM), (.25 * blinkLED(t), .01, .01), .7)]))

# ================================================================== S1 cover: the smoke alarm, red LED, smoke at the ceiling (0 - 1.72)
T1 = wt('It', 1) if False else wt("It's", 1)
def cam1(t):
    u = ease_io(seg(t, 0, T1)); a = Hs.SMOKE_ALARM
    c0 = cam(a + [-.55, -.5, .9], a + [0, -.05, 0], fov=34, ap=.05)
    c1 = cam(a + [-.45, -.42, .7], a + [0, -.03, 0], fov=30, ap=.05)
    return hand(mixc(c0, c1, u), t, .6)
def s1(t):
    it = room_static(t)
    L = [moon_fill(.8), led_light(t), door_glow(t, .6), dict(pos=tuple(Hs.SMOKE_ALARM + [-.35, -.75, .55]), col=(1.3, 1.5, 2.4), radius=1.8)]
    parts = fx.cat(fx.room_layer(t, .12, DOOR_GLOWS + [((Hs.SMOKE_ALARM), (.9 * blinkLED(t), .04, .02), .9)], k=.6), fx.under_door(t, .4, DOOR_GLOWS))
    return scene(t, cam1(t), it, L, parts=parts), dict(shot='S1')

# ================================================================== S2 you jolt awake, 3:07 on the clock (1.72 - 2.9)
T_UP = T1 - .15
def sleeper(t):
    b = Hs.BED; u = ease_out(seg(t, T_UP, T_UP + .45))
    if u <= 0:
        P = C.root(b['x'], .64, Hs.Z1 - .95, np.pi, -1.5708); return P, C.LIE, 0.0
    P0 = C.root(b['x'], .64, Hs.Z1 - .95, np.pi, -1.5708); P1 = C.root(b['x'], C.SIT_Y + .02, Hs.Z1 - .55, np.pi)
    if u < 1:
        P = C.root(b['x'], lerp(.64, C.SIT_Y + .02, u), lerp(Hs.Z1 - .95, Hs.Z1 - .55, u), np.pi, -1.5708 * (1 - u))
    else: P = P1
    p = C.pose_mix(C.LIE, C.SITUP, u); p = C.P_(p, head=(.35 * smooth(seg(t, T_UP + .5, T_UP + .9)), -.05))
    return P, p, u
def cam2(t):
    u = ease_io(seg(t, T1 - .25, wt('and', 1)))
    c0 = cam((.95, .68, 1.76), (-.45, .92, 1.9), fov=46, ap=.09)
    c1 = cam((.9, .72, 1.74), (-.45, 1.05, 1.75), fov=44, ap=.09)
    c = mixc(c0, c1, u); c['focus'] = lerp(.45, 1.4, smooth(seg(t, T1 + .3, T1 + .7))); c['aperture'] = .09
    return hand(c, t, .8)
def s2(t):
    P, p, u = sleeper(t)
    it = room_static(t, duvet_back=u) + C.person(P, C.blink(p, t, 2.8))
    L = [moon_fill(), led_light(t), door_glow(t, .7), dict(pos=tuple(Hs.CLOCK + [-.05, .05, -.12]), col=(.35, .03, .02), radius=.6)]
    return scene(t, cam2(t), it, L, parts=room_parts(t, .7)), dict(shot='S2', hero=P)

# ================================================================== S3 smoke curling under the door (2.9 - 5.05)
T3 = wt('and', 1) - .1; T4 = line(2)['s'] - .22
def cam3(t):
    u = ease_io(seg(t, T3, T4)); g = np.array([Hs.DOOR_CX, 0, Hs.Z0])
    c0 = cam(g + [.55, .2, 1.25], g + [-.05, .12, 0], fov=36, ap=.08)
    c1 = cam(g + [.3, .13, .72], g + [0, .1, 0], fov=34, ap=.08)
    return hand(mixc(c0, c1, u), t, .5)
def s3(t):
    it = room_static(t)
    L = [moon_fill(.6), door_glow(t, 1.4), led_light(t)]
    parts = fx.cat(fx.under_door(t, 1.6, DOOR_GLOWS), fx.door_seep(t, .5), fx.room_layer(t, smoke_depth(t), DOOR_GLOWS))
    return scene(t, cam3(t), it, L, post=dict(expo=1.9), parts=parts), dict(shot='S3')

# ================================================================== S4 the house from the street; then you stand (5.05 - 8.9)
T4b = wt('Your', 3) - .12
def cam4(t):
    if t < T4b:
        u = ease_io(seg(t, T4, T4b)); x = Hs.EXT_X
        c0 = cam((x - 12.5, -2.2, -5.5), (x, .2, -.2), fov=40)
        c1 = cam((x - 10.0, -1.4, -3.2), (x, .7, .3), fov=40)
        return hand(mixc(c0, c1, u), t, .4)
    u = ease_io(seg(t, T4b, line(3)['s']))
    c0 = cam((1.25, 1.35, -1.45), (.55, 1.25, 1.2), fov=44)
    c1 = cam((1.2, 1.4, -1.25), (.7, 1.35, 1.0), fov=40)
    return hand(mixc(c0, c1, u), t, .7)
def ext_lights(t, k=1.0, truck=0.0):
    """fire light spilling out of the ground-floor windows: placed just inside the glass so it pools on the lawn, not the siding"""
    f = .85 + .15 * np.sin(t * 9) * np.sin(t * 5.7); x = Hs.EXT_X + .35
    L = [dict(pos=(x, -1.5, z), col=(1.3 * k * f, .45 * k * f, .1 * k * f), radius=4.0) for z in (-3.3, -.5, 3.7)]
    L.append(dict(pos=(Hs.EXT_X - 7, 4.0, -6), col=(.05, .07, .13), radius=20))       # faint moon fill on the street side
    if truck > 0:
        ph = (t * 2.6) % 1.0
        L.append(dict(pos=(Hs.EXT_X - 13.5, Hs.GROUND_Y + 3.4, -5.5), col=(2.2 * truck * (ph < .5), .1 * truck, .08 * truck), radius=11))
        L.append(dict(pos=(Hs.EXT_X - 13.5, Hs.GROUND_Y + 3.4, -4.8), col=(.08 * truck, .25 * truck, 2.4 * truck * (ph >= .5)), radius=11))
    return L
def s4(t):
    if t < T4b:
        it = Hs.exterior_items(1.0) + Hs.bedroom_shell() + Hs.bed_items()
        parts = fx.cat(fx.exterior_smoke(t), fx.flames(t, (Hs.EXT_X + .6, -2.1, -.5), (1.0, 1.0), 1.1, k=.6, n=500))
        return scene(t, cam4(t), it, ext_lights(t), env=dict(skyAmb=(.03, .04, .07), fogDens=.012, stars=1.0), post=dict(expo=1.6), parts=parts), dict(shot='S4a')
    a = t - T4b; u = ease_io(seg(a, 0, .9))
    P = C.root(lerp(Hs.BED['x'] + .5, Hs.BED['x'] + .95, u), lerp(C.SIT_Y + .02, C.STAND_Y, u), lerp(Hs.Z1 - .55, Hs.Z1 - .9, u), np.pi + .25 * (1 - u))
    p = C.P_(C.pose_mix(C.SITUP, C.TENSE, u), head=(0, -.05))
    it = room_static(t, duvet_back=1.0) + C.person(P, C.blink(p, t, 3.1))
    L = [moon_fill(), led_light(t), door_glow(t, 1.0)]
    return scene(t, cam4(t), it, L, parts=room_parts(t)), dict(shot='S4b', hero=P)

# ================================================================== S5 the hall: it's the smoke (8.9 - 13.3)
T5 = line(3)['s'] - .1; T5b = wt('A', 1) if False else wt('few') - .15
HALL_GLOWS = [((Hs.STAIR_X, .2, -2.8), (1.6, .6, .14), 4.5), ((Hs.STAIR_X, 2.2, -2.8), (.9, .32, .08), 3.0)]
def hall_fire_lights(t, k=1.0):
    f = .8 + .2 * np.sin(t * 10) * np.sin(t * 6.1)
    return [dict(pos=(Hs.STAIR_X, .3, -2.8), col=(4 * k * f, 1.4 * k * f, .3 * k * f), radius=5.0), dict(pos=(Hs.STAIR_X + 1.5, 2.0, -2.8), col=(1.2 * k, .4 * k, .1 * k), radius=3.5)]
def cam5(t):
    if t < T5b:
        u = ease_io(seg(t, T5, T5b))
        c0 = cam((2.4, .5, -2.85), (-3.5, 1.4, -2.8), fov=52)
        c1 = cam((1.2, .55, -2.8), (-3.5, 1.7, -2.8), fov=48)
        return hand(mixc(c0, c1, u), t, .6)
    u = ease_io(seg(t, T5b, line(4)['s']))
    hp = np.array([Hs.BED['x'] + .95, 1.62, Hs.Z1 - .9])
    c0 = cam(hp + [.2, -.08, -.8], hp + [0, -.12, 0], fov=44, ap=.07)
    c1 = cam(hp + [.15, -.06, -.62], hp + [0, -.1, 0], fov=40, ap=.07)
    c = mixc(c0, c1, u); w = smooth(seg(t, T5b + .4, T5b + 1.0)) * (1 - smooth(seg(t, line(4)['s'] - .4, line(4)['s'])))
    c['roll'] = .05 * np.sin(t * 2.1) * w; c['aperture'] = .07 + .5 * w * (.5 + .5 * np.sin(t * 3))   # vision swims
    return hand(c, t, 1 + 2 * w)
def s5(t):
    if t < T5b:
        it = room_static(t)
        d = .9 + .35 * smooth(seg(t, T5, T5b))
        parts = fx.cat(fx.hall_layer(t, d, HALL_GLOWS, k=1.3), fx.flames(t, (Hs.STAIR_X + .2, 0.0, -2.8), (1.7, 1.2), 1.7, k=.45, n=1200), fx.embers(t, (Hs.STAIR_X, 0, -2.8)))
        return scene(t, cam5(t), it, hall_fire_lights(t), env=dict(fogCol=(.05, .03, .02), fogDens=.09), post=dict(expo=1.5), parts=parts), dict(shot='S5a')
    P = C.root(Hs.BED['x'] + .95, C.STAND_Y, Hs.Z1 - .9, np.pi)
    ck = [wt('few') + .2, wt('think') - .1]
    cough_k = max(np.exp(-((t - c0 - .15) / .2) ** 2) for c0 in ck)
    p = C.P_(C.TENSE, lean=.12 + .2 * cough_k, head=(0, -.1 + .25 * cough_k), eyes=1.0 - .5 * cough_k, mouth=.2 + .6 * cough_k, brow=1.0,
             )
    it = room_static(t, duvet_back=1.0) + C.person(P, p)
    H = C.W(P, (0, .72, .1)); fwd = P[:3, :3] @ np.array([0, 0, 1.0])
    parts = fx.cat(room_parts(t), *[fx.cough(t, c0, H, fwd) for c0 in ck])
    return scene(t, cam5(t), it, [moon_fill(), led_light(t), door_glow(t, 1.0), dict(pos=tuple(H + [0, .3, -.6]), col=(.15, .1, .07), radius=1.5)],
                 env=dict(fogDens=.06), parts=parts), dict(shot='S5b', hero=P)

# ================================================================== S6 the choice, then pick one now (13.3 - CD0), countdown freeze (CD0 - CD1)
T6 = line(4)['s'] - .25
STAND6 = np.array([Hs.DOOR_CX - .1, C.STAND_Y, Hs.Z0 + 1.05])
def cam6(t):
    tt = min(t, CD0) + (t - CD0) * .12 * (t > CD0)           # the camera barely creeps during the freeze
    u = ease_io(seg(tt, T6, CD0))
    c0 = cam((-.55, 1.55, -1.8), (.92, 1.72, -.97), fov=44)
    c1 = cam((-.35, 1.55, -1.85), (.93, 1.74, -.97), fov=38)
    c = mixc(c0, c1, u)
    if t > CD0:   # slow orbit + push during the 3-2-1
        v = ease_io(seg(t, CD0, CD1)); c = mixc(c, cam((.1, 1.55, -1.86), (.94, 1.78, -.97), fov=33), v)
    return hand(c, t, .5)
def s6(t):
    ts = t if t < CD0 else CD0 + (t - CD0) * .12          # slow motion during the freeze
    P = C.root(STAND6[0], STAND6[1] + .004 * np.sin(ts * 2.2), STAND6[2], np.pi + .05 * np.sin(ts * .7))
    p = C.P_(C.TENSE, head=(.15 * np.sin(ts * .9), -.02), eyes=1.2)
    it = room_static(ts, duvet_back=1.0) + C.person(P, C.blink(p, ts, 3.0))
    L = [moon_fill(), led_light(ts), door_glow(ts, 1.2)]
    post = None
    if t > CD0: post = dict(sat=.55, contrast=1.2, vig=.65)
    return scene(ts, cam6(t), it, L, post=post, parts=room_parts(ts, 1.2)), dict(shot='S6', hero=P, freeze=t > CD0)

# ================================================================== S7 A: open the door -> wall of heat and smoke (CD1 - 31.6)
T_GRAB = wt('And', 1) if False else line(6)['s'] + 1.15
T_OPEN = wt('door', 4) - .1
T_WALL = wt('wall') - .1
def door_ang7(t): return 1.25 * ease_out(seg(t, T_OPEN, T_OPEN + .55)) * (1 - .15 * smooth(seg(t, T_WALL + .3, T_WALL + 1.2)))
def cam7(t):
    if t < T_WALL - .35:
        u = ease_io(seg(t, CD1, T_WALL - .35))
        c0 = cam((1.72, 1.75, .12), (Hs.DOOR_CX, 1.0, Hs.Z0), fov=50)
        c1 = cam((1.7, 1.7, -.05), (Hs.DOOR_CX - .1, 1.0, Hs.Z0 - .3), fov=46)
        return hand(mixc(c0, c1, u), t, .6)
    u = ease_out(seg(t, T_WALL - .35, T_WALL + 1.5)); sh = np.exp(-max(0, t - T_WALL) * 1.5) * (t > T_WALL)
    c0 = cam((-1.0, 1.5, .6), (.95, 1.2, -.95), fov=50)
    c1 = cam((-1.2, 1.35, .9), (.9, 1.2, -.7), fov=54)
    return hand(mixc(c0, c1, u), t, 1 + 6 * sh)
def s7(t):
    ang = door_ang7(t)
    rec = smooth(seg(t, T_WALL, T_WALL + .35))
    x = STAND6[0] + .08 * rec; z = STAND6[2] + .25 * ease_out(seg(t, T_OPEN, T_OPEN + .4)) * 0 + .45 * rec
    reach = smooth(seg(t, T_GRAB, T_GRAB + .35)) * (1 - smooth(seg(t, T_OPEN + .3, T_OPEN + .6)))
    p = C.pose_mix(C.pose_mix(C.TENSE, C.REACH, reach), C.RECOIL, rec)
    P = C.root(x, C.STAND_Y - .03 * rec, z - .5 * reach * 0, np.pi + .2 * rec)
    it = room_static(t, door=ang, duvet_back=1.0) + C.person(P, C.blink(p, t, 3.0))
    fk = smooth(seg(t, T_OPEN + .1, T_WALL + .2))
    f = .75 + .25 * np.sin(t * 12) * np.sin(t * 7.7)
    L = [moon_fill(.7), led_light(t), dict(pos=(Hs.DOOR_CX, 1.3, Hs.Z0 - .4), col=(5 * fk * f, 1.8 * fk * f, .4 * fk * f), radius=4.0 + 1.5 * rec),
         dict(pos=(Hs.DOOR_CX, 2.1, Hs.Z0 + 1.2 * rec), col=(2.5 * rec * f, .8 * rec * f, .2 * rec * f), radius=3.5)]
    parts = fx.cat(room_parts(t, 1 - fk, DOOR_GLOWS), fx.burst(t, T_WALL - .15, k=.85),
                   fx.hall_layer(t, 1.6, HALL_GLOWS + [((Hs.DOOR_CX, 1.2, Hs.Z0 - .5), (1.5, .55, .13), 2.5)], k=1.4 * fk),
                   fx.flames(t, (Hs.DOOR_CX, 1.7, Hs.Z0 - .3), (1.0, .4), 1.0, k=fk, n=600, lean=(0, .3, 1.8 * rec)))
    env = dict(fogCol=(.09, .045, .02), fogDens=.04 + .25 * rec)
    return scene(t, cam7(t), it, L, env=env, post=dict(expo=1.6 - .7 * rec), parts=parts), dict(shot='S7', hero=P, rec=rec)

# ================================================================== S8 B: back of the hand on the door. It's hot. (31.6 - 36.7)
T8 = line(7)['s'] - .35
STAND8 = np.array([Hs.DOOR_CX + .05, C.STAND_Y, Hs.Z0 + .62])
def cam8(t):
    if t < wt('hot') - .3:
        u = ease_io(seg(t, T8, wt('hot') - .3)); hpos = Hs.door_face_point(.55, 1.35)
        c0 = cam(hpos + [.85, .1, .85], hpos + [0, -.05, 0], fov=36, ap=.05)
        c1 = cam(hpos + [.5, .05, .5], hpos + [0, -.05, 0], fov=32, ap=.05)
        return hand(mixc(c0, c1, u), t, .5)
    u = ease_io(seg(t, wt('hot') - .3, line(8)['s']))
    c0 = cam((1.85, 1.65, -.2), (Hs.DOOR_CX, 1.05, Hs.Z0), fov=50)
    c1 = cam((1.8, 1.7, .1), (Hs.DOOR_CX, 1.05, Hs.Z0), fov=50)
    return hand(mixc(c0, c1, u), t, .5)
def s8(t):
    touch = smooth(seg(t, wt('Back') - .15, wt('Back') + .3)) * (1 - smooth(seg(t, wt('stays') - .2, wt('stays') + .25)))
    p = C.pose_mix(C.TENSE, C.BACKHAND, touch)
    flinch = np.exp(-((t - wt('hot') - .15) / .18) ** 2)
    p = C.P_(p, eyes=1.2 + .2 * flinch, brow=.7 + .3 * flinch)
    P = C.root(STAND8[0], STAND8[1], STAND8[2] + .04 * flinch, np.pi)
    it = room_static(t, duvet_back=1.0) + C.person(P, C.blink(p, t, 3.0))
    hot = smooth(seg(t, wt('Back') + .2, wt('hot')))
    L = [moon_fill(), led_light(t), door_glow(t, 1.0 + .8 * hot)]
    parts = fx.cat(room_parts(t), fx.door_seep(t, .4 + .8 * hot))
    return scene(t, cam8(t), it, L, parts=parts), dict(shot='S8', hero=P, hand=C.W(P, p['handR']), hot=hot)

# ================================================================== S9 fire tests: closed room vs open room, from above (36.7 - 42.85)
T9 = line(8)['s'] - .3
def cam9(t):
    u = ease_io(seg(t, T9, line(9)['s']))
    mid = Hs.TEST_OFF / 2
    c0 = cam((mid, 7.6, -4.6), (mid, 0, .5), fov=60)
    c1 = cam((mid, 6.9, -3.6), (mid, 0, .45), fov=60)
    return hand(mixc(c0, c1, u), t, .3)
def s9(t):
    it = Hs.test_rooms(1.0)
    f = .8 + .2 * np.sin(t * 9) * np.sin(t * 6.3); o = Hs.TEST_OFF
    L = [dict(pos=(0, 2.2, .2), col=(.35, .45, .7), radius=4.5),
         dict(pos=(o, 1.8, 0), col=(4.5 * f, 1.5 * f, .35 * f), radius=4.8), dict(pos=(o + Hs.DOOR_CX, 1.0, Hs.Z0 - .8), col=(4 * f, 1.4 * f, .3 * f), radius=3.0)]
    og = [((o, 1.2, 0), (1.6, .55, .13), 3.5)]
    parts = fx.cat(fx.room_layer(t, 1.9, og, k=1.4, x_off=o), fx.flames(t, (o + .2, .1, -.2), (2.8, 2.6), 1.8, k=.75, n=900),
                   fx.flames(t, (o + Hs.DOOR_CX, .2, Hs.Z0 - .5), (1.0, .6), 2.0, k=.8, n=400), fx.embers(t, (o, .3, 0), (1.6, 1.6), 2.6),
                   fx.room_layer(t, .12, [], k=.25))
    return scene(t, cam9(t), it, L, env=dict(skyAmb=(.02, .025, .04), fogDens=.0), post=dict(expo=1.55, ao=.6), parts=parts), dict(shot='S9')

# ================================================================== S10 towel / window / phone light + 911 / wave (42.85 - 47.75)
T10 = line(9)['s'] - .25; T10b = wt('Get', 2) - .1; T10c = wt('Phone') - .1
KNEEL = np.array([Hs.DOOR_CX, C.KNEEL_Y, Hs.Z0 + .78])
WIN_STAND = np.array([Hs.X0 + .5, C.STAND_Y, Hs.WIN_Z + .1])
def walk10(t):
    u = ease_io(seg(t, T10b, T10c - .15)); a = np.array([Hs.DOOR_CX - .4, C.STAND_Y, Hs.Z0 + .9])
    return mix3(a, WIN_STAND, u), lerp(np.pi * .8, -np.pi / 2, u)
def cam10(t):
    if t < T10b:
        u = ease_io(seg(t, T10, T10b)); g = np.array([Hs.DOOR_CX, .1, Hs.Z0 + .1])
        return hand(mixc(cam(g + [-.9, .5, .7], g + [0, .08, 0], fov=42, ap=.05), cam(g + [-.75, .42, .55], g + [0, .05, 0], fov=40, ap=.05), u), t, .6)
    if t < T10c:
        u = ease_io(seg(t, T10b, T10c))
        pos, _ = walk10(t); tg = mix3(pos + [0, .45, 0], np.array([Hs.X0 + .3, 1.35, Hs.WIN_Z]), .35 + .4 * u)
        return hand(cam((1.15, 1.7, 1.95), tg, fov=50), t, .8)
    u = ease_io(seg(t, T10c, line(10)['s'])); x = Hs.EXT_X
    c0 = cam((x - 6.5, -1.4, Hs.WIN_Z - 2.8), (x, 1.4, Hs.WIN_Z), fov=40)
    c1 = cam((x - 5.6, -1.0, Hs.WIN_Z - 2.2), (x, 1.5, Hs.WIN_Z), fov=36)
    return hand(mixc(c0, c1, u), t, .5)
def s10(t):
    if t < T10b:
        push = ease_io(seg(t, T10, T10b - .1))
        P = C.root(KNEEL[0] + .25 * (1 - push) - .15, KNEEL[1], KNEEL[2], np.pi)
        p = C.P_(C.KNEEL_PUSH, handR=(.2 - .35 * push, -.72, .45), handL=(-.2 - .35 * push, -.72, .45))
        it = room_static(t, duvet_back=1.0, towel_chair=False) + C.person(P, p)
        tw = C.W(P, (0, -.95, .55)); it.append(('soft', chain(T(tw[0], .05, Hs.Z0 + .1), Rz(1.5708), S(.11, Hs.DOOR_W * (.4 + .6 * push), .12)), Hs.M['towel']))
        parts = fx.cat(fx.under_door(t, 1.0 - .9 * push, DOOR_GLOWS), fx.room_layer(t, smoke_depth(t), DOOR_GLOWS))
        return scene(t, cam10(t), it, [moon_fill(), led_light(t), door_glow(t, 1 - .7 * push)], parts=parts), dict(shot='S10a', hero=P)
    if t < T10c:
        pos, yaw = walk10(t); ph = (t - T10b) * 1.8
        p = C.P_(C.TENSE, handR=(.22, -.2 + .08 * np.sin(ph * 6.28), .15), handL=(-.22, -.2 - .08 * np.sin(ph * 6.28), .15))
        P = C.root(pos[0], pos[1] + .02 * abs(np.sin(ph * 6.28)), pos[2], yaw)
        it = room_static(t, duvet_back=1.0, towel_chair=False) + Hs.towel_on_floor() + C.person(P, p)
        return scene(t, cam10(t), it, [moon_fill(2.2), led_light(t), dict(pos=(Hs.X0 + .4, 1.3, Hs.WIN_Z), col=(.25, .32, .55), radius=2.5)], parts=fx.room_layer(t, smoke_depth(t), [])), dict(shot='S10b', hero=P)
    # outside: the window, the phone light waving, the fire below
    wv = smooth(seg(t, wt('wave') - .25, wt('wave') + .1))
    p = C.pose_mix(C.CALL, C.wave(t, 1.0), wv) if t > wt('call') - .1 else C.wave(t, .3)
    P = C.root(WIN_STAND[0] - .05, WIN_STAND[1], WIN_STAND[2], -np.pi / 2)
    ph_it, (lp, ld) = C.phone_items(P, p, light=True)
    it = Hs.exterior_items(1.0) + Hs.bedroom_shell() + Hs.bed_items(1.0) + C.person(P, p) + ph_it
    beam = norm(np.asarray(ld) * [1, .3, 1] + [-.4, 0, 0])
    L = ext_lights(t) + [dict(pos=tuple(lp), col=(5, 5, 4.6), radius=9, dir=tuple(beam), cone=24), dict(pos=tuple(lp + [.3, 0, 0]), col=(.5, .5, .45), radius=2.0)]
    parts = fx.cat(fx.exterior_smoke(t), fx.phone_beam(lp, beam, 1.0, rng=5, t=t), fx.flames(t, (Hs.EXT_X + .6, -2.1, -.5), (1.0, 1.0), 1.1, k=.6, n=500))
    return scene(t, cam10(t), it, L, env=dict(skyAmb=(.03, .04, .07), fogDens=.012, stars=1.0), post=dict(expo=1.6), parts=parts), dict(shot='S10c', hero=P, light=lp)

# ================================================================== S11 if the door's cool: crawl out under the smoke (47.75 - 51.3)
T11 = line(10)['s'] - .3
CRAWL_Z = -2.8
def crawl_x(t): return 1.4 - .55 * (t - T11)
def cam11(t):
    x = crawl_x(t); u = ease_io(seg(t, T11, line(11)['s']))
    c0 = cam((x - 1.5, .9, -2.3), (x + .1, .5, CRAWL_Z - .1), fov=55)
    c1 = cam((x - 1.3, .85, -2.3), (x + .15, .5, CRAWL_Z - .1), fov=52)
    return hand(mixc(c0, c1, u), t, .6)
def s11(t):
    x = crawl_x(t); ph = (t - T11) * .9
    P = C.root(x, C.CRAWL_Y + .015 * np.sin(ph * 12.56), CRAWL_Z, -np.pi / 2)
    it = Hs.bedroom_shell() + Hs.door_items(1.2) + Hs.hall_items() + C.person(P, C.crawl(ph))
    cool = [((Hs.STAIR_X, 2.0, -2.8), (.04, .05, .08), 3)]
    parts = fx.hall_layer(t, 1.15, cool, k=1.25)
    L = [dict(pos=(Hs.STAIR_X + .5, .6, -2.8), col=(.25, .32, .5), radius=5), dict(pos=(x - .8, .5, -2.9), col=(.12, .13, .16), radius=1.8)]
    return scene(t, cam11(t), it, L, env=dict(fogCol=(.03, .032, .04), fogDens=.05), post=dict(expo=1.9, sat=.7), parts=parts), dict(shot='S11', hero=P, x=x)

# ================================================================== S12 recap + share: outside, the truck arrives, crane up (51.3 - END)
T12 = line(11)['s'] - .1
def cam12(t):
    u = ease_io(seg(t, T12, END)); x = Hs.EXT_X
    c0 = cam((x - 8.5, -1.6, -4.5), (x, .4, .2), fov=44)
    c1 = cam((x - 12.5, 3.5, -8.5), (x, .2, -1.0), fov=46)
    return hand(mixc(c0, c1, u), t, .4)
def s12(t):
    tk = smooth(seg(t, T12, T12 + 1.2))
    P = C.root(WIN_STAND[0] - .05, WIN_STAND[1], WIN_STAND[2], -np.pi / 2)
    p = C.wave(t, .8); ph_it, (lp, ld) = C.phone_items(P, p, light=True)
    tx = lerp(-16.0, -6.0, ease_out(seg(t, T12 - .6, T12 + 2.2)))
    it = Hs.exterior_items(1.0, truck_x=tx) + Hs.bedroom_shell() + Hs.bed_items(1.0) + C.person(P, p) + ph_it
    beam = norm(np.asarray(ld) * [1, .3, 1] + [-.4, 0, 0])
    L = ext_lights(t, 1.0, truck=tk) + [dict(pos=tuple(lp), col=(5, 5, 4.6), radius=9, dir=tuple(beam), cone=24)]
    parts = fx.cat(fx.exterior_smoke(t), fx.phone_beam(lp, beam, 1.0, rng=5, t=t), fx.flames(t, (Hs.EXT_X + .6, -2.1, -.5), (1.0, 1.0), 1.1, k=.6, n=500))
    return scene(t, cam12(t), it, L, env=dict(skyAmb=(.03, .04, .07), fogDens=.01, stars=1.0), post=dict(expo=1.6), parts=parts), dict(shot='S12', hero=P)

# ------------------------------------------------------------------ timeline
TIMELINE = [(0.0, s1, cam1), (T1, s2, cam2), (T3, s3, cam3), (T4, s4, cam4), (T5, s5, cam5), (T6, s6, cam6), (CD1, s7, cam7),
            (T8, s8, cam8), (T9, s9, cam9), (T10, s10, cam10), (T11, s11, cam11), (T12, s12, cam12)]
CUTS = [x[0] for x in TIMELINE] + [T4b, T5b, T_WALL - .35, wt('hot') - .3, T10b, T10c]
def entry(t):
    e = TIMELINE[0]
    for x in TIMELINE:
        if t >= x[0]: e = x
    return e
def build(t): return entry(t)[1](t)
def cam_at(t): return entry(t)[2](t)
def same_shot(a, b): return not any(min(a, b) < c <= max(a, b) for c in CUTS)
def init_textures(R):
    md.register(R); md.register_tapers(R); Hs.register(R)
    import tex4 as TX
    CLOCKM[0] = Mat((1, 1, 1), .2, tex=R.texture('clock', TX.clock_face('3:07')), emis=(2.2, 2.2, 2.2), unlit=True, shadow=False)
    SCR['call'] = Mat((1, 1, 1), .2, tex=R.texture('ph_call', TX.phone_screen('call')), emis=(1.4, 1.4, 1.4), unlit=True, shadow=False)
