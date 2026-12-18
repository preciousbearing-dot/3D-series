"""Ep07 'A power line just fell on your car' (proposal stills): a country road the morning after a storm, the Ep01
red car stopped in its lane, a snapped wooden pole leaning over it and a live line draped across the hood and down
the driver's door to the ground, sparking. Danger rings show the live ground (step potential), which is the one thing
real footage can never show. Hero = Ep01 'You' (hero_rt) for continuity with the benchmark episode.

shot(name, t) -> (scene, info). Names: T0 cover, S1 wide, S2 reach, S3 rings, S4 shuffle, S5 safe."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(ROOT, 'episodes', 'ep05-forest'), os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, mix3, noise1
from engine3d.gl import Mat
import models as md
import hero_rt
import forest5 as FO
md.person = hero_rt.person
M = md.M

# ---------------------------------------------------------------- look: bright storm-cleared morning (rule 16)
SUN_TO = norm(np.array([-.5, .7, .5]))
ENV = dict(sunDir=tuple(-SUN_TO), sunCol=(2.9, 2.75, 2.5), skyAmb=(.5, .6, .8), groundAmb=(.42, .44, .4),
           fogCol=(.7, .76, .84), fogDens=.004, shadowRadius=14, envK=.8, skyHi=(.22, .38, .66), skyLo=(.78, .83, .9),
           skyGlow=(.25, .22, .18), glowK=.2, sunDisc=.6, horizFog=.5, clouds=.85, cloudCol=(.86, .88, .92),
           waterY=-50.0, stars=0.0)
POST = dict(tone='agx', punch=1.0, expo=1.12, bloomThr=1.5, bloomK=.3, vig=.26, grain=.02, ca=.0006, contrast=1.2, sat=1.15,
            gain=(1.0, 1.0, 1.0), lift=(0, 0, 0), ao=.6, aoR=.4, aoStr=1.1)

MAT = dict(
    grass=Mat((.2, .32, .09), .9, wrap=.3, pat=7, patP=(1.2, .6, 1, 1), pat2=(.13, .22, .06)),
    dirt=Mat((.26, .2, .13), .9, wrap=.25, pat=7, patP=(1.8, .5, 1, 1), pat2=(.18, .14, .09)),
    paint=Mat((.85, .85, .8), .6), paintY=Mat((.85, .62, .08), .6),
    wood=Mat((.24, .17, .11), .85, wrap=.2, pat=8, patP=(2.4, .5, 3.0, 1), pat2=(.14, .1, .06)),
    woodLt=Mat((.42, .31, .2), .8, wrap=.25),
    insul=Mat((.55, .6, .55), .2), wire=Mat((.02, .02, .022), .35), wireHot=Mat((.05, .03, .02), .3),
    spark=Mat((1, .8, .5), .2, emis=(30, 18, 7), shadow=False, unlit=True),
    sparkB=Mat((.7, .85, 1), .2, emis=(16, 22, 34), shadow=False, unlit=True),
    glow=Mat((1, .7, .4), 1, emis=(4, 2.4, 1.1), alpha=.1, shadow=False, unlit=True),
    smoke=Mat((.32, .32, .33), 1.0, alpha=.35, shadow=False, wrap=.6),
    flame=Mat((1, .5, .1), .5, emis=(14, 5, .8), alpha=.85, shadow=False, unlit=True),
    flameY=Mat((1, .85, .4), .5, emis=(18, 12, 3), alpha=.8, shadow=False, unlit=True),
    puddle=Mat((.045, .05, .055), .4, wrap=.1),
    sign=Mat((.9, .75, .05), .5), signDk=Mat((.05, .05, .05), .5), post=Mat((.5, .52, .55), .4),
    winGlass=Mat((.35, .45, .5), .04, alpha=.16, shadow=False),
)

def register(R):
    md.register(R); hero_rt.register(R); FO.register(R)
    from engine3d import geo
    R.mesh('ring7', lambda: geo.torus(1, .018, 120, 8))

# ---------------------------------------------------------------- layout (world: road along z, car faces +z)
CAR_AT = (1.6, 0.0, 0.0)
POLE_BASE = np.array([5.4, 0.0, -6.5]); POLE_TILT = .34; POLE_H = 9.2
CONTACT = np.array([2.95, 0.0, .55])       # where the live line lies on the ground, by the driver's door

def car_P(): return T(*CAR_AT)

def pole_M(): return chain(T(*POLE_BASE), Rz(POLE_TILT), Ry(.15))

def pole_pt(local):
    return (pole_M() @ np.r_[local, 1.0])[:3]

def _catenary(a, b, sag, n=18):
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * u - np.array([0, 1, 0]) * sag * 4 * u * (1 - u)

def _poly(pts, r, mat):
    it = []
    for p, q in zip(pts[:-1], pts[1:]): it += md.seg_cap(p, q, r, mat)
    return it

def live_line():
    """polyline of the fallen line: crossarm end > across the hood > down the driver's door > snake on the ground"""
    top = pole_pt((-1.15, 8.55, 0))
    P = car_P(); W = lambda p: (P @ np.r_[p, 1.0])[:3]
    hood_a = W((-.35, .98, 2.05)); hood_b = W((.95, .93, 1.05))
    door = W((1.02, .55, .75))
    span = _catenary(top, hood_a, .6, 22)
    ground = [CONTACT + np.array([.0, .025, .0]), CONTACT + np.array([.55, .025, -.9]), CONTACT + np.array([.4, .025, -2.2]),
              CONTACT + np.array([1.1, .025, -3.4]), CONTACT + np.array([2.4, .025, -3.9])]
    return list(span) + [hood_b, door] + ground

def world(dress=True, live=None):
    """live: None = the fallen line as drawn by live_line(), False = no live line, or a list of points (the line mid-fall)"""
    it = []
    it.append(('ground', chain(T(-.5, 0, 20), S(8.4, 1, 260)), M['asphalt']))
    it.append(('ground', chain(T(36.7, -.03, 20), S(66, 1, 260)), MAT['grass']))
    it.append(('ground', chain(T(-37.7, -.03, 20), S(66, 1, 260)), MAT['grass']))
    it.append(('ground', chain(T(4.0, -.015, 20), S(1.0, 1, 260)), MAT['dirt']))
    it.append(('ground', chain(T(-5.0, -.015, 20), S(1.0, 1, 260)), MAT['dirt']))
    # markings: dashed yellow centre, white edges
    dash = [(-.5, .006, z, 1, 1, 1, 1, 1) for z in np.arange(-90, 140, 9.0)]
    it.append(('box', S(.12, .01, 3.0), MAT['paintY'], np.array(dash, 'f4')))
    for x in (3.45, -4.45): it.append(('box', chain(T(x, .006, 20), S(.12, .01, 260)), MAT['paint']))
    # puddles after the rain
    for x, z, sx, sz in ((-1.8, -6, 1.6, 2.6), (2.2, -11, 1.0, 1.8)):
        it.append(('sph', chain(T(x, .0, z), S(sx, .012, sz)), MAT['puddle']))
    # standing poles and the two good wires along the verge
    for z in (-46.5, 33.5):
        Mp = chain(T(POLE_BASE[0], 0, z), Ry(.15))
        it.append(('cyl', chain(Mp, S(.15, POLE_H, .15)), MAT['wood']))
        it.append(('box', chain(Mp, T(0, 8.55, 0), S(2.6, .14, .12)), MAT['wood']))
        for x in (-1.15, 0, 1.15): it.append(('cyl', chain(Mp, T(x, 8.62, 0), S(.06, .18, .06)), MAT['insul']))
    # the snapped pole: stump + leaning upper part
    it.append(('cyl', chain(T(*POLE_BASE), Ry(.15), S(.16, 1.3, .16)), MAT['wood']))
    it.append(('cone', chain(T(*(POLE_BASE + [0, 1.3, 0])), Ry(.7), S(.16, .22, .16)), MAT['woodLt']))     # splintered top
    Mp = pole_M()
    it.append(('cyl', chain(Mp, T(.08, 1.1, 0), S(.15, POLE_H - 1.1, .15)), MAT['wood']))
    it.append(('cone', chain(Mp, T(.08, 1.1, 0), Rx(np.pi), S(.15, .25, .15)), MAT['woodLt']))
    it.append(('box', chain(Mp, T(0, 8.55, 0), Rz(-.12), S(2.6, .14, .12)), MAT['wood']))
    for x in (-1.15, 0, 1.15): it.append(('cyl', chain(Mp, T(x, 8.62 - .14 * x, 0), S(.06, .18, .06)), MAT['insul']))
    # the two lines still hanging from the broken pole to the next poles
    for x in (0.0, 1.15):
        a = pole_pt((x, 8.75 - .14 * x, 0))
        for zz in (-46.5, 33.5):
            b = (chain(T(POLE_BASE[0], 0, zz), Ry(.15)) @ np.r_[x, 8.75, 0, 1])[:3]
            it += _poly(_catenary(a, b, 1.4, 14), .022, MAT['wire'])
    # the live line
    if live is not False: it += _poly(live_line() if live is None else live, .028, MAT['wireHot'])
    if dress:
        it += trees()
        # yellow diamond warning sign up the road
        it.append(('cyl', chain(T(-5.6, 0, 26), S(.04, 2.2, .04)), MAT['post']))
        it.append(('box', chain(T(-5.6, 2.45, 26), Rz(np.pi / 4), S(.7, .7, .03)), MAT['sign']))
    return it

TREE_SPOTS = [(9, -40, 2), (12, -22, 0), (10.5, -8, 4), (13, 4, 1), (11, 18, 3), (14, 30, 0), (10, 44, 2), (13, 62, 4),
              (-10, -34, 1), (-12.5, -16, 3), (-9.5, -2, 0), (-13, 12, 2), (-10.5, 24, 4), (-12, 40, 1), (-10, 58, 3),
              (22, -10, 3), (26, 20, 0), (-24, 6, 2), (-27, 34, 4), (30, 50, 2)]
def trees():
    it = []
    for x, z, k in TREE_SPOTS:
        Mt = chain(T(x, -.03, z), Ry((x * 7.1 + z * 3.3) % 6.283), S(.85))
        it.append(('trunk%d' % k, Mt, FO.M['bark'])); it.append(('leaves%d' % k, Mt, FO.M['leafA'] if k % 2 else FO.M['leafB']))
    return it

# ---------------------------------------------------------------- effects
def sparks(t, at, n=46, seed=3, power=1.0):
    rng = np.random.default_rng(seed + int(t * 12)); it = []
    for i in range(n):
        d = norm(rng.normal(size=3) * [1, .2, 1] + [0, 1.2, 0]); s = rng.uniform(.1, .55) * power
        p = at + d * s - np.array([0, 1, 0]) * s * s * .8
        L = rng.uniform(.04, .14)
        it += md.seg_cap(p, p + d * L, .009, MAT['spark'] if i % 5 else MAT['sparkB'])
    it.append(('sph', chain(T(*at), S(.16 * power)), MAT['spark'].but(emis=(40, 30, 18))))
    it.append(('sph', chain(T(*at), S(.28 * power)), MAT['glow']))
    return it

def spark_light(at, k=1.0):
    return dict(pos=tuple(np.asarray(at) + np.array([0, .25, 0])), col=(4.5 * k, 3.4 * k, 2.4 * k), radius=5.0)

def rings(center, t, n=7, step=1.25, k=1.0):
    """the live ground: rings of voltage spreading out from the line, hottest (red) near it, fading out"""
    it = []
    for i in range(n):
        r = step * (i + 1) + .35 * ((t * .8) % 1.0) * step
        u = i / max(n - 1, 1)
        col = np.array([1.0, .15 + .75 * u, .05 + .1 * u])
        a = (.9 - .55 * u) * k
        m = Mat(tuple(col), .5, emis=tuple(col * (6 - 3.5 * u)), alpha=a, shadow=False, unlit=True)
        it.append(('ring7', chain(T(center[0], .02, center[2]), S(r, .5, r)), m))
    return it

def fire(at, t, k=1.0):
    it = []; rng = np.random.default_rng(7)
    for i in range(9):
        ph = rng.uniform(0, 6.28); x, z = rng.uniform(-.5, .5), rng.uniform(-.25, .25)
        h = (.45 + .35 * np.sin(t * 9 + ph)) * k
        it.append(('cone', chain(T(at[0] + x, at[1], at[2] + z), S(.14 * k, h, .14 * k)), MAT['flame'] if i % 3 else MAT['flameY']))
    for i in range(10):
        u = ((t * .35) + i / 10) % 1.0
        p = at + np.array([.6 * u * np.sin(i * 2.1) - .5 * u, .4 + 3.2 * u, .3 * np.cos(i * 1.7) - .8 * u])
        r = (.25 + .9 * u) * k
        it.append(('sph', chain(T(*p), S(r)), MAT['smoke'].but(alpha=.42 * (1 - u))))
    return it

# ---------------------------------------------------------------- people
SEAT = dict(md.SEATED)
def driver(P, **k):
    p = dict(SEAT); p.update(k); return md.person(md.driver_root(P), p)

STAND_Y = .84
SHUFFLE = dict(footR=(.07, -.8, .06), footL=(-.07, -.8, -.04), kneeR=(.14, -.4, .7), kneeL=(-.14, -.4, .7),
               handR=(.05, .36, .26), handL=(-.06, .34, .25), elbowR=(.35, .12, -.05), elbowL=(-.35, .12, -.05),
               lean=.12, head=(0, .22), look=(0, -.4), eyes='wide', brow=.5, mouth=.2)

def stander(x, z, yaw, pose, y=STAND_Y):
    return md.person(chain(T(x, y, z), Ry(yaw)), pose)

def cam(eye, target, fov=40, ap=.05, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, far=600.,
                focus=float(np.linalg.norm(target - eye)) if focus is None else focus)

def scene(t, c, items, lights, env=None, post=None):
    e = dict(ENV); e.update(env or {}); e['shadowCenter'] = tuple(c['target'])
    p = dict(POST); p.update(post or {})
    return dict(time=t, cam=c, env=e, post=p, items=items, lights=lights[:16], water=None)

def W(P, p): return (P @ np.r_[p, 1.0])[:3]

# ---------------------------------------------------------------- shots
def face_of(P):
    return W(md.driver_root(P), (0, .78, .05))

def car(P, **k):
    return md.car_items(P, wind_crack=MAT['winGlass'], lights_on=.0, **k)

def T0(t=.3):
    """cover: outside the open driver's window. His face, eyes wide, the live line hanging down the door below him,
    sparking; the snapped pole leaning in behind. Title space above, hook chip below."""
    P = car_P(); f = face_of(P)
    door = W(P, (1.02, .62, .75)); hood = W(P, (.95, .93, 1.05))
    c = cam(f + np.array([1.45, .28, 1.25]), f + np.array([.15, -.4, .3]), fov=52, ap=.02)
    it = world() + car(P, window_drop=1.0) + driver(P, eyes='wide', brow=.65, mouth=.8, head=(.75, -.18), look=(.9, -.5),
                                                     handR=(.2, .7, .42), handL=(-.06, .72, .44), elbowR=(.45, .05, .05), elbowL=(-.35, .05, .1))
    it += sparks(t, door, n=50, power=1.0) + sparks(t + .5, hood, n=30, seed=9, power=.7)
    L = [spark_light(door, 1.2), spark_light(hood, .7), dict(pos=tuple(f + np.array([.9, .4, .7])), col=(1.4, 1.3, 1.2), radius=2.6)]
    return scene(t, c, it, L), dict(shot='T0', face=f, cam=c)

def S1(t=2.0):
    """wide crane: the whole story in one frame"""
    P = car_P()
    c = cam((-7.5, 6.8, 15.5), (2.0, 1.6, 2.5), fov=46, ap=.0)
    it = world() + car(P) + driver(P, eyes='wide', head=(.3, .2), look=(.5, .5))
    it += sparks(t, W(P, (.95, .93, 1.05)), power=.9) + sparks(t, CONTACT + np.array([0, .03, 0]), n=36, seed=5)
    return scene(t, c, it, [spark_light(CONTACT), spark_light(W(P, (.95, .93, 1.05)))]), dict(shot='S1', cam=c)

def S2(t=6.0):
    """outside his open window, low: he turns to the door, hand on the handle. The choice."""
    P = car_P(); f = face_of(P)
    c = cam(f + np.array([1.6, .08, .75]), f + np.array([.15, -.18, .1]), fov=48, ap=.03)
    it = world() + car(P, window_drop=1.0) + driver(P, eyes='wide', brow=.6, mouth=.45, head=(.6, -.1), look=(.85, -.35),
                                                     handL=(.4, .44, .25), elbowL=(.0, .0, .1), handR=(.2, .62, .5))
    it += sparks(t, W(P, (.95, .93, 1.05)), n=30, power=.7) + sparks(t + .4, W(P, (1.02, .62, .75)), n=26, seed=4, power=.8)
    L = [spark_light(W(P, (1.02, .62, .75)), 1.1), dict(pos=tuple(f + np.array([.9, .4, .5])), col=(1.4, 1.3, 1.2), radius=2.6)]
    return scene(t, c, it, L, post=dict(contrast=1.42)), dict(shot="S2", face=f, cam=c)

def S3(t=20.0):
    """low on the road: the ground itself is live, in rings, and the car sits inside them"""
    P = car_P()
    c = cam(CONTACT + np.array([4.6, .55, -4.2]), CONTACT + np.array([-.6, .25, .9]), fov=50, ap=.05)
    it = world() + car(P) + driver(P, eyes='wide', head=(.5, -.1), look=(.8, -.4))
    it += rings(CONTACT, t) + sparks(t, CONTACT + np.array([0, .03, 0]), n=36, seed=5)
    return scene(t, c, it, [spark_light(CONTACT, 1.2)]), dict(shot='S3', cam=c)

def S4(t=44.0):
    """the fire case: he has jumped clear and shuffles away, feet together, through the rings"""
    P = car_P()
    hx, hz = CONTACT[0] + 2.0, CONTACT[2] - 1.0
    c = cam((hx + 3.3, 1.05, hz - 3.6), (hx - .3, .62, hz + .3), fov=46, ap=.06)
    it = world() + car(P, door_open=1.0) + fire(W(P, (0, .95, 1.6)), t)
    it += stander(hx, hz, np.radians(115), SHUFFLE, y=.79)
    it += rings(CONTACT, t, k=.85) + sparks(t, CONTACT + np.array([0, .03, 0]), n=26, seed=5, power=.7)
    L = [spark_light(CONTACT), dict(pos=tuple(W(P, (0, 1.6, 1.6))), col=(5, 2.2, .6), radius=6.0)]
    return scene(t, c, it, L), dict(shot='S4', cam=c)

def S5(t=56.0):
    """safe, well back; he waves a car to stop; the line still sparks by the door"""
    P = car_P()
    c = cam((12.5, 1.7, -14.0), (4.0, 1.2, -1.5), fov=40, ap=.04)
    wave = dict(handR=(.3, 1.2, .15), elbowR=(.6, .6, -.1), handL=(-.2, .05, .1), head=(0, .05), eyes='open', brow=.2, mouth=.4,
                footR=(.13, -.84, .03), footL=(-.13, -.84, -.02), kneeR=(.16, -.4, .6), kneeL=(-.16, -.4, .6))
    it = world() + car(P) + stander(9.0, -9.0, np.radians(150), wave)
    it += sparks(t, CONTACT + np.array([0, .03, 0]), n=30, seed=5, power=.8) + rings(CONTACT, t, n=6, k=.5)
    return scene(t, c, it, [spark_light(CONTACT)]), dict(shot='S5', cam=c)

SHOTS = dict(T0=T0, S1=S1, S2=S2, S3=S3, S4=S4)
