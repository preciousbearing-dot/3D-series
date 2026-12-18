"""Ep07 'Power line on your car': every shot as a function of time t (seconds of the final video; the voice take was
cut first, so there is no time warp: anim_time is the identity). Storm world, traffic and crowd come from storm7.py.
Shot names: T0 S1 S2 S3 S4 S5 S6 S7 S7D S8 S9 S10 S11 S12 (see PLAN.md section 5)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (HERE, ROOT):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, ease_out, ease_io, ease_in, clamp01, noise1
from engine3d.gl import Mat
import scene7 as SC
import storm7 as ST
import models as md

WORDS = json.load(open(os.path.join(HERE, 'words_new.json')))
END = WORDS['dur'] + 1.2          # audio7.py uses the same end
END_OUT = END
def anim_time(t_out): return float(t_out)

def wt(word, n=1):
    k = 0
    for w in WORDS['words']:
        if w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError(word)
def lt(i): return WORDS['lines'][i - 1]['s']
def le(i): return WORDS['lines'][i - 1]['e']
FREEZE = (le(4) + .15, lt(5) - .25)          # the 3-2-1 count
THUMB_T = 0.3
W = SC.W; cam = SC.cam; CONTACT = SC.CONTACT

def init_textures(R): SC.register(R)

def lerpcam(a, b, u):
    u = float(np.clip(u, 0, 1))
    return cam(lerp(a['eye'], b['eye'], u), lerp(a['target'], b['target'], u), fov=a['fov'] + (b['fov'] - a['fov']) * u,
               ap=a['aperture'] + (b['aperture'] - a['aperture']) * u)

def shake(c, t, k):
    if k <= 0: return c
    c = dict(c); o = np.array([noise1(t * 9), noise1(t * 9 + 3.1), noise1(t * 9 + 6.7)]) * .06 * k
    c['eye'] = c['eye'] + o; c['target'] = c['target'] + o * .5; return c

def handheld(c, t, k=1.0):
    c = dict(c); o = np.array([noise1(t * .7), noise1(t * .7 + 2.1), noise1(t * .7 + 4.3)]) * .025 * k
    c['eye'] = c['eye'] + o; return c

# ---------------------------------------------------------------- the world at time t
T_SNAP = wt('snapped'); T_DROP = wt('drops'); T_FIRE = wt('fire')
def pole_tilt(t): return SC.__dict__['_TILT_FINAL'] * ease_in(seg(t, T_SNAP + .05, T_SNAP + 1.1))
SC._TILT_FINAL = SC.POLE_TILT

def live_points(t):
    """the line: hidden before the pole goes over, then falls from the crossarm onto the car on 'drops'"""
    SC.POLE_TILT = pole_tilt(t)
    if t < T_SNAP + .5: return False
    fin = np.array(SC.live_line()); top = fin[0]
    u = ease_in(seg(t, T_DROP - .45, T_DROP + .02))
    hang = top + (fin - top) * .35 + np.array([0, 1.2, 0]) * (1 - np.linspace(0, 1, len(fin)))[:, None] * 0
    hang = np.array([top + (p - top) * np.array([.45, .25, .45]) for p in fin])
    pts = hang + (fin - hang) * u
    return [p for p in pts]

def line_live(t): return t >= T_DROP

def fire_k(t): return smooth(seg(t, T_FIRE - .2, T_FIRE + 1.6))

def world(t, c, P, dress=True, rain_k=1.0, hero=True, driver_pose=None, car_k=None, crowd=True, traffic=True):
    it = ST.wet_world(t, live=live_points(t), dress=dress)
    it += SC.car(P, **(car_k or {}))
    if hero and driver_pose is not None: it += SC.driver(P, **driver_pose)
    if traffic: it += ST.traffic(t) + ST.police(t)
    if crowd: it += ST.crowd(t)
    if line_live(t):
        k = 1.0 if t > T_DROP + .4 else 1.6
        it += SC.sparks(t, CONTACT + np.array([0, .03, 0]), n=34, seed=5, power=.8 * k)
        it += SC.sparks(t + .3, W(P, (.95, .93, 1.05)), n=22, seed=9, power=.6 * k)
    if fire_k(t) > 0: it += SC.fire(W(P, (0, .95, 1.6)), t, k=fire_k(t))
    it += ST.rain(c, t, k=rain_k)
    return it

def lights(t, P, extra=()):
    L = list(extra)
    if line_live(t): L += [SC.spark_light(CONTACT, 1.0 + .4 * abs(np.sin(t * 23))), SC.spark_light(W(P, (.95, .93, 1.05)), .7)]
    if fire_k(t) > 0: L.append(dict(pos=tuple(W(P, (0, 1.6, 1.6))), col=tuple(np.array((5, 2.2, .6)) * fire_k(t) * (1 + .15 * np.sin(t * 17))), radius=7.0))
    L += ST.police_lights(t)
    return L[:16]

def scene(t, c, items, L, post=None, env=None):
    return dict(time=t, cam=c, env=ST.env(t, env), post=ST.post(t, post), items=items, lights=L[:16], water=None)

def info_of(name, c, face=None, **k):
    d = dict(shot=name, cam=c); d.update(k)
    if face is not None: d['face'] = face
    return d

# ---------------------------------------------------------------- driver poses
WHEEL = dict(handR=(.13, .52, .5), handL=(-.13, .52, .5), elbowR=(.35, -.2, .25), elbowL=(-.35, -.2, .25))
REACH = dict(handR=(.5, .32, .3), elbowR=(.6, .1, -.2))
LAP = dict(handR=(.1, .2, .3), handL=(-.1, .2, .3), elbowR=(.3, -.1, 0), elbowL=(-.3, -.1, 0))
PHONE = dict(handR=(.1, .66, .34), elbowR=(.35, .15, .05), handL=(-.1, .2, .3), elbowL=(-.3, -.1, 0))
CROSS = dict(handR=(-.14, .46, .2), handL=(.14, .48, .2), elbowR=(.42, .25, .28), elbowL=(-.42, .25, .28))

def blend(a, b, u):
    out = dict(a)
    for k, v in b.items():
        if k in a and isinstance(v, tuple) and len(v) == len(a[k]) and all(isinstance(x, (int, float)) for x in v):
            out[k] = tuple(np.array(a[k]) + (np.array(v) - np.array(a[k])) * u)
        elif u >= .5 or k not in a: out[k] = v
    return out

# ---------------------------------------------------------------- shots
def sT0(t):
    sc, info = SC.T0(t + 4.5)
    sc['env'] = ST.env(5.0); sc['post'] = ST.post(5.0, dict(contrast=1.3)); sc['items'] += ST.rain(sc['cam'], t)
    info = dict(info); info['shot'] = 'T0'; return sc, info

def s1(t):
    """wide crane, pushing in: a car hisses past, lightning, the pole goes over, the line lands on the car"""
    P = SC.car_P()
    a = cam((-9.0, 7.4, 16.5), (3.4, 2.8, -1.8), fov=48); b = cam((-7.4, 6.2, 14.0), (3.2, 2.2, -1.2), fov=46)
    c = shake(lerpcam(a, b, ease_io(seg(t, THUMB_T, lt(2)))), t, smooth(seg(t, T_DROP - .05, T_DROP + .1)) * (1 - smooth(seg(t, T_DROP + .4, T_DROP + .9))))
    look = (.0, .1) if t < T_SNAP + .3 else (.55, .35)
    it = world(t, c, P, driver_pose=dict(WHEEL, eyes='wide' if t > T_SNAP else 'open', head=look, look=(.6, .6)))
    return scene(t, c, it, lights(t, P), post=dict(expo=1.5, contrast=1.45, sat=1.25)), info_of('S1', c)

def s2(t):
    """outside his open window: his hand goes to the door ... 'Stop.' ... the choice and the count"""
    P = SC.car_P(); f = SC.face_of(P)
    c0 = cam(f + np.array([1.9, .12, .95]), f + np.array([.15, -.2, .15]), fov=50, ap=.03)
    c1 = cam(f + np.array([1.45, .06, .7]), f + np.array([.12, -.12, .1]), fov=46, ap=.03)
    c = handheld(lerpcam(c0, c1, ease_io(seg(t, lt(2), lt(5)))), t, .6)
    u = ease_io(seg(t, wt('hand') - .05, wt('door') + .25)); back = ease_io(seg(t, wt('Stop') - .05, wt('Stop') + .35))
    pose = blend(WHEEL, REACH, u * (1 - .55 * back))
    pose.update(eyes='wide', brow=.6 + .2 * back, mouth=.45 if t < lt(3) else .25, head=(.25 + .35 * u, -.1), look=(.8 * u, -.3))
    it = world(t, c, P, driver_pose=pose, car_k=dict(window_drop=1.0), crowd=False, traffic=False)
    it += SC.sparks(t, W(P, (.95, .93, 1.05)), n=30, power=.7) + SC.sparks(t + .4, W(P, (1.02, .62, .75)), n=26, seed=4, power=.8)
    return scene(t, c, it, lights(t, P, [SC.spark_light(W(P, (1.02, .62, .75)), 1.1), dict(pos=tuple(f + np.array([.9, .4, .5])), col=(1.4, 1.3, 1.2), radius=2.6)]),
                 post=dict(contrast=1.5)), info_of('S2', c, face=f, frozen=float(FREEZE[0] <= t < FREEZE[1]))

def s2w(t):
    """the cards over the wide: behind the blue car that braked; its driver jumps out, people come running"""
    P = SC.car_P()
    a = cam((-1.6, 3.4, 9.8), (2.4, .5, -6.0), fov=50, ap=.02); b = cam((-1.3, 3.1, 8.6), (2.4, .4, -6.5), fov=48, ap=.02)  # ahead of our car, looking back: hood+line, pole, blue car and its people
    c = handheld(lerpcam(a, b, ease_io(seg(t, lt(3), lt(4)))), t, .8)
    it = world(t, c, P, driver_pose=dict(WHEEL, eyes='wide', head=(.5, -.1), look=(.8, -.3)))
    it += SC.sparks(t, W(P, (1.02, .62, .75)), n=26, seed=4, power=.8)
    return scene(t, c, it, lights(t, P, [SC.spark_light(W(P, (1.02, .62, .75)), 1.0)]), post=dict(sat=1.3, contrast=1.45)), info_of('S2W', c)

def s3(t):
    """A. jump out? low on the road: the ground around the car is live, rings spread from the line"""
    P = SC.car_P()
    c = cam(CONTACT + np.array([4.8, .5, -4.4]), CONTACT + np.array([-.6, .3, .9]), fov=50, ap=.04)
    c = lerpcam(c, cam(CONTACT + np.array([4.2, .45, -3.8]), CONTACT + np.array([-.6, .25, .9]), fov=48, ap=.04), ease_io(seg(t, lt(5), lt(6))))
    it = world(t, c, P, driver_pose=dict(WHEEL, eyes='wide', head=(.5, -.1), look=(.8, -.4)))
    it += SC.rings(CONTACT, t, k=smooth(seg(t, wt('ground') - .2, wt('live') + .2)))
    return scene(t, c, it, lights(t, P)), info_of('S3', c)

def s4(t):
    """C. push the wire? close on the line on his door; the arc flares on 'through'"""
    P = SC.car_P(); door = W(P, (1.02, .62, .75))
    c = cam(door + np.array([1.5, .35, -1.0]), door + np.array([-.1, -.05, .2]), fov=44, ap=.05)
    c = shake(lerpcam(c, cam(door + np.array([1.05, .3, -.7]), door + np.array([-.1, -.05, .2]), fov=42, ap=.05), ease_io(seg(t, lt(6), lt(7)))),
              t, smooth(seg(t, wt('through') - .05, wt('through') + .1)) * (1 - smooth(seg(t, wt('through') + .3, wt('through') + .7))))
    it = world(t, c, P, driver_pose=dict(WHEEL, eyes='wide', head=(.6, -.15), look=(.8, -.4)), crowd=False)
    zap = smooth(seg(t, wt('through') - .1, wt('through') + .05)) * (1 - smooth(seg(t, wt('through') + .3, wt('through') + .8)))
    if zap > 0: it += SC.sparks(t, door, n=int(30 + 50 * zap), seed=12, power=.6 + .9 * zap)
    L = lights(t, P, [SC.spark_light(door, .8 + 2.5 * zap)])
    return scene(t, c, it, L), info_of('S4', c)

def s5(t):
    """B. stay inside: back on him through the window, he settles, hands off the metal"""
    P = SC.car_P(); f = SC.face_of(P)
    c = cam(f + np.array([1.5, .1, .85]), f + np.array([.12, -.15, .1]), fov=46, ap=.03)
    c = handheld(lerpcam(c, cam(f + np.array([1.25, .05, .7]), f + np.array([.1, -.1, .1]), fov=44, ap=.03), ease_io(seg(t, lt(7), lt(8)))), t, .5)
    u = ease_io(seg(t, lt(7), lt(7) + .8))
    pose = blend(blend(WHEEL, REACH, .45), LAP, u); pose.update(eyes='wide' if t < wt('one') else 'open', brow=.55 - .3 * u, mouth=.2, head=(.45, -.05), look=(.6, -.1))
    it = world(t, c, P, driver_pose=pose, car_k=dict(window_drop=1.0), crowd=False, traffic=False)
    return scene(t, c, it, lights(t, P, [dict(pos=tuple(f + np.array([.9, .4, .5])), col=(1.3, 1.25, 1.2), radius=2.6)]), post=dict(contrast=1.5)), \
        info_of('S5', c, face=f)

def s6(t):
    """rings from above: electricity spreads through the ground in rings; one step bridges two of them"""
    P = SC.car_P()
    c = cam(CONTACT + np.array([2.5, 10.5, -6.5]), CONTACT + np.array([.6, 0, .6]), fov=48, ap=.0)
    c = lerpcam(c, cam(CONTACT + np.array([2.0, 8.6, -5.2]), CONTACT + np.array([.6, 0, .4]), fov=46), ease_io(seg(t, lt(8), lt(9))))
    it = world(t, c, P, driver_pose=dict(LAP, eyes='open', head=(.4, 0)), crowd=False)
    it += SC.rings(CONTACT, t, k=smooth(seg(t, wt('spreads') - .2, wt('rings') + .3)))
    step = smooth(seg(t, wt('step') - .1, wt('step') + .3))
    if step > 0:     # two shoe prints, one on each of two rings
        d = norm(np.array([1.0, 0, -.7])); q1 = CONTACT + d * 2.55; q2 = CONTACT + d * 3.45
        shoe = Mat((.95, .95, .95), .4, emis=(2.5, 2.5, 2.5), alpha=.95 * step, shadow=False, unlit=True)
        for q in (q1, q2): it.append(('sph', chain(T(q[0], .035, q[2]), Ry(np.arctan2(d[0], d[2])), S(.1, .01, .2)), shoe))
    return scene(t, c, it, lights(t, P)), info_of('S6', c, step=step)

def s7(t):
    """stay in, don't touch metal, call: through the window, phone up"""
    P = SC.car_P(); f = SC.face_of(P)
    c = handheld(cam(f + np.array([1.4, .12, .8]), f + np.array([.1, -.12, .1]), fov=46, ap=.03), t, .5)
    u = ease_io(seg(t, wt('Call') - .35, wt('Call') + .15))
    pose = blend(LAP, PHONE, u); pose.update(eyes='open', brow=.45, mouth=.35 * u * (1 + np.sin(t * 11)) / 2 + .1, head=(.35 - .2 * u, .05 * u), look=(.4, -.1))
    it = world(t, c, P, driver_pose=pose, car_k=dict(window_drop=1.0), crowd=False, traffic=False)
    if u > .2:
        Dr = md.driver_root(P); hp = W(Dr, pose['handR'])
        Mph = chain(T(*(hp + np.array([0, .05, .0]))), Ry(np.pi + .5), Rx(-.3), S(.8))
        it += md.phone_items(Mph, None)
        it.append(('quad', Mph @ chain(T(0, 0, .0075), S(.066, .138, 1)), Mat((.4, .8, .5), .3, emis=(1.2, 2.4, 1.4), unlit=True, shadow=False)))
    return scene(t, c, it, lights(t, P, [dict(pos=tuple(f + np.array([.9, .4, .5])), col=(1.3, 1.25, 1.2), radius=2.6)]), post=dict(contrast=1.5)), \
        info_of('S7', c, face=f)

TEN = 10.0
def s7d(t):
    """drone height: the whole scene. Cars stopped, doors open, the crowd; a man starts toward the car and is waved back
    behind the 10 m line"""
    P = SC.car_P(); ctr = CONTACT
    u = t - wt('wave')
    c = cam(ctr + np.array([-6.5 + .5 * u, 23.0 - .3 * u, -24.0 + .6 * u]), ctr + np.array([-1.0, 0, -3.0]), fov=50)
    it = world(t, c, P, driver_pose=dict(PHONE, eyes='open', head=(.2, .05)), rain_k=1.5)
    k = smooth(seg(t, wt('ten') - .5, wt('ten') + .2))
    if k > 0:
        ring = Mat((.3, 1, .5), .5, emis=(1.2, 4, 1.8), alpha=.85 * k, shadow=False, unlit=True)
        it.append(('ring7', chain(T(ctr[0], .03, ctr[2]), S(TEN, 4.0, TEN)), ring))
    return scene(t, c, it, lights(t, P), post=dict(contrast=1.55, sat=1.15)), info_of('S7D', c, ten=k)

def s8(t):
    """if the car catches fire: front three-quarter, flames from under the hood"""
    P = SC.car_P()
    c = cam(W(P, (-3.2, 1.5, 6.0)), W(P, (.3, .95, 1.0)), fov=44, ap=.03)
    c = lerpcam(c, cam(W(P, (-2.6, 1.35, 5.0)), W(P, (.3, .95, 1.0)), fov=42, ap=.03), ease_io(seg(t, lt(10), lt(11))))
    it = world(t, c, P, driver_pose=dict(LAP, eyes='wide', brow=.8, mouth=.7, head=(0, .05), look=(0, .2)))
    return scene(t, c, it, lights(t, P)), info_of('S8', c)

# jump path: from the door sill, over the line, landing clear on the road side, feet together
J0 = np.array([2.65, .0, .35]); J1 = np.array([4.0, .0, 1.7])
T_JUMP = wt('Jump', 3); T_LAND = wt('together') - .05
JUMP_POSE = dict(CROSS, footR=(.07, -.62, .18), footL=(-.07, -.62, .18), kneeR=(.12, -.25, .55), kneeL=(-.12, -.25, .55), eyes='wide', brow=.6, mouth=.4)
LAND_POSE = dict(CROSS, footR=(.07, -.84, .02), footL=(-.07, -.84, .02), kneeR=(.1, -.45, .45), kneeL=(-.1, -.45, .45), eyes='wide', brow=.6, mouth=.2, lean=.1)
def hero_out(t):
    """position, yaw and pose of the hero once he is out of the car (None while still inside)"""
    yaw = np.radians(110)
    if t < T_JUMP: return None
    if t < T_LAND:
        u = (t - T_JUMP) / (T_LAND - T_JUMP); p = J0 + (J1 - J0) * ease_io(u); y = SC.STAND_Y - .05 + .28 * np.sin(np.pi * u) + .12 * (1 - u)
        return p, y, yaw, JUMP_POSE
    if t < wt('shuffle'):
        sq = .08 * np.exp(-(t - T_LAND) * 6)
        return J1, SC.STAND_Y - .05 - sq, yaw, LAND_POSE
    # shuffle: tiny steps away from the line, feet touching
    u = clamp01((t - wt('shuffle')) / (le(12) + .6 - wt('shuffle')))
    away = norm(np.array([1.0, 0, .55])); n = 14; k = u * n; step = np.floor(k) + ease_io(k % 1.0)
    p = J1 + away * .16 * step
    ph = k % 1.0; lead = 1 if int(np.floor(k)) % 2 == 0 else -1
    pose = dict(CROSS, footR=(.07, -.84, .02 + .05 * lead * np.sin(np.pi * ph)), footL=(-.07, -.84, .02 - .05 * lead * np.sin(np.pi * ph)),
                kneeR=(.1, -.45, .45), kneeL=(-.1, -.45, .45), eyes='wide', brow=.5, mouth=.15, head=(0, .25), look=(0, -.4), lean=.12)
    return p, SC.STAND_Y - .05, yaw, pose

def hero_items(t):
    h = hero_out(t)
    if h is None: return []
    p, y, yaw, pose = h
    return SC.stander(p[0], p[2], yaw, pose, y=y)

def s9(t):
    """cross your arms, door opens, jump clear, land feet together"""
    P = SC.car_P()
    c = cam(np.array([8.6, 1.5, 5.6]), np.array([2.9, .85, .7]), fov=42, ap=.03)
    c = lerpcam(c, cam(np.array([8.0, 1.3, 5.0]), np.array([3.2, .75, .9]), fov=40, ap=.03), ease_io(seg(t, lt(11), lt(12))))
    door = smooth(seg(t, T_JUMP - .45, T_JUMP - .05))
    inside = t < T_JUMP
    dp = dict(blend(LAP, CROSS, ease_io(seg(t, wt('Cross') - .1, wt('arms') + .2))), eyes='wide', brow=.6, mouth=.3, head=(.5, -.1), look=(.8, -.3))
    it = world(t, c, P, driver_pose=dp if inside else None, car_k=dict(door_open=door), crowd=True)
    it += hero_items(t)
    it += SC.rings(CONTACT, t, k=.7)
    return scene(t, c, it, lights(t, P)), info_of('S9', c, face=None)

def s10(t):
    """shuffle away: feet touching, tiny steps, never go back. The camera walks backwards in front of him."""
    P = SC.car_P(); p, y, yaw, pose = hero_out(t)
    c = cam(p + np.array([3.0, .9, 3.1]), p + np.array([-.4, .55, -.3]), fov=44, ap=.05)
    it = world(t, c, P, driver_pose=None, car_k=dict(door_open=1.0)) + hero_items(t)
    it += SC.rings(CONTACT, t, k=.85)
    face = np.array([p[0], y + .82, p[2]])
    return scene(t, c, it, lights(t, P)), info_of('S10', c, face=face)

def s11(t):
    """recap, drone height again: he is out, behind the crowd's line; police arriving, lights flashing"""
    P = SC.car_P(); ctr = CONTACT
    u = t - lt(13)
    c = cam(ctr + np.array([-5.0 + .4 * u, 22.0, -26.0 + .5 * u]), ctr + np.array([-1.0, 0, -5.0]), fov=50)
    if t > lt(14): c = lerpcam(c, cam(c['eye'] + np.array([0, 5, -4]), c['target'], fov=50), ease_io(seg(t, lt(14), END)))
    it = world(t, c, P, driver_pose=None, car_k=dict(door_open=1.0), rain_k=1.5) + hero_items(min(t, le(12) + .6))
    return scene(t, c, it, lights(t, P), post=dict(contrast=1.55, sat=1.15)), info_of('S11' if t < lt(14) else 'S12', c)

def build(t):
    if t < THUMB_T: return sT0(t)
    if t < lt(2): return s1(t)
    if t < lt(3): return s2(t)
    if t < lt(4): return s2w(t)
    if t < lt(5): return s2(t)
    if t < lt(6): return s3(t)
    if t < lt(7): return s4(t)
    if t < lt(8): return s5(t)
    if t < lt(9): return s6(t)
    if t < wt('wave') - .2: return s7(t)
    if t < lt(10): return s7d(t)
    if t < lt(11): return s8(t)
    if t < lt(12): return s9(t)
    if t < lt(13): return s10(t)
    return s11(t)
