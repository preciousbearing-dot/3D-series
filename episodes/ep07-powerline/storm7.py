"""Ep07 storm world (Precious 18 Dec: "the atmosphere must be stormy ... a few cars passing ... people that see it want
to come and help ... cars parked around, doors open ... a drone-height view ... police siren ... realistic and immersive").
Everything here is a function of time t, so every shot of the episode agrees on where each car and person is.

  storm_env / storm_post   overcast storm light, lightning flashes (expo kick), wet road
  rain(c, t)               instanced streaks around the camera, slanted by the wind
  traffic(t)               the car that passes before the snap, the two that stop and park, doors open, hazards
  police(t)                arrives near the end, light bar flashing red/blue
  crowd(t)                 five bystanders: get out, gather ~12 m back, panic, one tries to come closer and is held back
"""
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, ease_out, ease_io, noise1
from engine3d.gl import Mat
import scene7 as SC
import models as md
import hero_rt

M = md.M; HM = hero_rt.HM

# ---------------------------------------------------------------- light
STORM_ENV = dict(SC.ENV)
STORM_ENV.update(sunDir=tuple(-norm(np.array([-.3, .85, .4]))), sunCol=(1.35, 1.4, 1.5), skyAmb=(.62, .66, .74), groundAmb=(.36, .37, .38),
                 fogCol=(.48, .51, .56), fogDens=.011, shadowRadius=40, skyHi=(.2, .23, .28), skyLo=(.5, .53, .58),
                 skyGlow=(.0, .0, .0), glowK=.0, sunDisc=.0, horizFog=.85, clouds=1.0, cloudCol=(.34, .36, .4))
STORM_POST = dict(SC.POST); STORM_POST.update(expo=1.32, contrast=1.36, sat=1.05, vig=.3, grain=.03, bloomK=.35)

# lightning: (time, strength). The first flash rides the snap; later ones fill quiet beats.
BOLTS = [(.84, 1.0), (9.6, .6), (25.0, .8), (33.9, .5), (40.85, .9), (53.6, .7)]
def flash(t):
    k = 0.0
    for t0, s in BOLTS:
        u = t - t0
        if 0 <= u < .45:
            k = max(k, s * (np.exp(-u * 14) + .55 * np.exp(-((u - .16) * 30) ** 2)))
    return k

def env(t, extra=None):
    e = dict(STORM_ENV); f = flash(t)
    if f > 0:
        e['skyAmb'] = tuple(np.array(e['skyAmb']) * (1 + 1.6 * f)); e['cloudCol'] = tuple(np.array(e['cloudCol']) * (1 + 2.2 * f))
        e['sunCol'] = tuple(np.array(e['sunCol']) * (1 + 1.2 * f))
    if extra: e.update(extra)
    return e

def post(t, extra=None):
    p = dict(STORM_POST); p['expo'] = p['expo'] * (1 + .35 * flash(t))
    if extra: p.update(extra)
    return p

# wet road: darker, glossier asphalt and dark mirror puddles
def wet_world(t, live=None, dress=True):
    it = SC.world(dress=dress, live=live)
    out = []
    for x in it:
        if x[2] is M.get('asphalt'): x = (x[0], x[1], x[2].but(rough=.32), *x[3:])
        out.append(x)
    out += sway_trees(t) if dress else []
    return out

def sway_trees(t):
    # the trees in SC.world are static; add a few close, wind-whipped ones along the verges near the car
    it = []
    for i, (x, z, k) in enumerate(((8.5, 9, 1), (-8.0, -11, 2), (9.5, -15, 3), (-8.5, 32, 0))):
        a = .06 * np.sin(t * 2.3 + i * 1.7) + .03 * np.sin(t * 5.1 + i)
        Mt = chain(T(x, -.03, z), Rz(a), Rx(.5 * a), Ry(i * 1.3), S(.9))
        it.append(('trunk%d' % k, Mt, SC.FO.M['bark'])); it.append(('leaves%d' % k, Mt, SC.FO.M['leafA'] if k % 2 else SC.FO.M['leafB']))
    return it

# ---------------------------------------------------------------- rain
RAIN_MAT = Mat((.75, .78, .85), .2, emis=(.55, .58, .65), alpha=.32, shadow=False, unlit=True)
_rng = np.random.default_rng(11)
RAIN_N = 2600
_R0 = _rng.uniform(0, 1, (RAIN_N, 3))
def rain(c, t, n=RAIN_N, k=1.0):
    """streaks in a box in front of the camera; they fall 9 m/s and lean with the wind (+x)"""
    eye = np.asarray(c['eye'], float); fwd = norm(np.asarray(c['target'], float) - eye)
    ctr = eye + fwd * 6.0
    size = np.array([16.0, 10.0, 16.0])
    p = _R0[:n].copy()
    p[:, 1] = (p[:, 1] - t * 9.0 / size[1]) % 1.0
    p[:, 0] = (p[:, 0] + t * 1.6 / size[0]) % 1.0
    pos = ctr + (p - .5) * size
    inst = np.zeros((n, 8), 'f4'); inst[:, :3] = pos; inst[:, 3] = 1.0; inst[:, 4:7] = 1.0; inst[:, 7] = 1.0
    return [('box', chain(Rz(-.16), S(.006 * k, .42, .006 * k)), RAIN_MAT, inst)]

# ---------------------------------------------------------------- cars around
def recolor(items, mp):
    out = []
    for x in items:
        m = mp.get(id(x[2]))
        out.append((x[0], x[1], m, *x[3:]) if m is not None else x)
    return out

PAINTS = dict(blue=Mat((.06, .16, .42), .2, wrap=.15), silver=Mat((.55, .57, .6), .18, wrap=.15), white=Mat((.85, .86, .87), .2, wrap=.15),
              green=Mat((.08, .25, .14), .2, wrap=.15))
def other_car(Pm, paint, door_open=0.0, lights=1.0, hazard=0.0, t=0.0, interior=False):
    it = md.car_items(Pm, lights_on=lights, door_open=door_open, interior=interior)
    it = recolor(it, {id(M['car']): PAINTS[paint]})
    if hazard > 0 and (t * 1.6) % 1.0 < .5:      # orange hazard blink, front and back corners
        hz = Mat((1, .55, .1), .3, emis=(9, 4.2, .6), shadow=False, unlit=True)
        for sx in (1, -1):
            for z in (2.14, -2.14):
                it.append(('sph', Pm @ chain(T(sx * .72, .78, z), S(.07)), hz))
    return it

LANE_R, LANE_L = 1.6, -2.6      # our lane (to +z) and the far lane (to -z)
def _drive(z0, z1, t0, t1, t):
    """position along z: drives at constant speed from z0 (t0) and brakes smoothly to stop at z1 (t1)"""
    u = np.clip((t - t0) / (t1 - t0), 0, 1)
    return z0 + (z1 - z0) * (1 - (1 - u) ** 2)

def traffic(t):
    it = []
    # 1) passes in the far lane just before the pole goes; gone by 3 s
    if t < 3.4:
        z = 40 - 26 * t
        it += other_car(chain(T(LANE_L, 0, z), Ry(np.pi)), 'silver', lights=1.0)
    # 2) behind us in our lane: brakes hard at the snap, parks 10 m back, hazards, driver's door opens at ~9 s
    z = _drive(-45, -10.5, 1.2, 5.2, t)
    it += other_car(T(LANE_R, 0, z), 'blue', door_open=smooth(seg(t, 8.6, 9.4)), lights=1.0, hazard=float(t > 5.2), t=t)
    # 3) oncoming, far lane: stops well short at ~11 s, doors open
    z = _drive(60, 13.5, 6.0, 11.0, t)
    it += other_car(chain(T(LANE_L, 0, z), Ry(np.pi)), 'white', door_open=smooth(seg(t, 12.0, 12.8)), lights=1.0, hazard=float(t > 11.0), t=t + .3)
    return it

POLICE_T0, POLICE_T1 = 49.0, 54.0
def police(t):
    if t < POLICE_T0: return []
    z = _drive(-70, -16.5, POLICE_T0, POLICE_T1, t)
    Pm = T(LANE_L + .4, 0, z)
    it = other_car(Pm, 'white', lights=1.0)
    it.append(('box', Pm @ chain(T(0, .66, 0), S(1.74, .2, 3.2)), Mat((.03, .03, .05), .5)))     # dark band along the sides
    ph = (t * 3.0) % 1.0
    red = Mat((1, .1, .1), .3, emis=(30, 2, 2) if ph < .5 else (3, .2, .2), shadow=False, unlit=True)
    blu = Mat((.1, .3, 1), .3, emis=(3, 7, 34) if ph >= .5 else (.3, .7, 3), shadow=False, unlit=True)
    it.append(('box', Pm @ chain(T(-.32, 1.6, -.3), S(.56, .12, .22)), red))
    it.append(('box', Pm @ chain(T(.32, 1.6, -.3), S(.56, .12, .22)), blu))
    return it

def police_lights(t):
    if t < POLICE_T0: return []
    z = _drive(-70, -16.5, POLICE_T0, POLICE_T1, t); ph = (t * 3.0) % 1.0
    col = (6, .6, .6) if ph < .5 else (.6, 1.4, 7)
    return [dict(pos=(LANE_L + .4, 2.2, z), col=col, radius=9.0)]

# ---------------------------------------------------------------- bystanders
CLOTHES = [dict(tee=(.15, .15, .17), cardi=(.08, .2, .45), jeans=(.1, .1, .12), skin=(.3, .12, .06)),
           dict(tee=(.8, .8, .8), cardi=(.55, .08, .08), jeans=(.04, .07, .16), skin=(.2, .08, .04)),
           dict(tee=(.9, .75, .2), cardi=(.12, .3, .15), jeans=(.25, .2, .15), skin=(.36, .16, .08)),
           dict(tee=(.3, .3, .32), cardi=(.4, .4, .42), jeans=(.05, .05, .07), skin=(.16, .06, .03)),
           dict(tee=(.85, .5, .6), cardi=(.75, .45, .1), jeans=(.06, .09, .2), skin=(.28, .11, .05))]
_maps = []
for c in CLOTHES:
    mp = {}
    for k, col in c.items():
        mp[id(HM[k])] = HM[k].but(base=col)
        if k == 'cardi': mp[id(HM['cardiDk'])] = HM['cardiDk'].but(base=tuple(np.array(col) * .6))
    _maps.append(mp)

STAND = dict(footR=(.13, -.84, .03), footL=(-.13, -.84, -.02), kneeR=(.16, -.4, .6), kneeL=(-.16, -.4, .6))
def P_(**k): d = dict(STAND); d.update(k); return d
POSES = dict(
    panic=P_(handR=(.13, .98, .1), handL=(-.13, .98, .1), elbowR=(.55, .75, .05), elbowL=(-.55, .75, .05), eyes='wide', brow=.8, mouth=.9, head=(0, .05)),
    point=P_(handR=(.25, .62, .62), elbowR=(.5, .4, .2), handL=(-.2, .1, .1), eyes='wide', brow=.6, mouth=.7),
    film=P_(handR=(.07, .66, .34), handL=(-.07, .66, .34), elbowR=(.4, .3, .1), elbowL=(-.4, .3, .1), eyes='open', brow=.4, mouth=.3, head=(0, .12)),
    stop=P_(handR=(.25, .62, .55), elbowR=(.45, .45, .1), handL=(-.3, .45, .45), elbowL=(-.5, .2, .1), eyes='wide', brow=.6, mouth=.8),
    mouth=P_(handR=(.06, .84, .22), handL=(-.06, .84, .22), elbowR=(.45, .55, .1), elbowL=(-.45, .55, .1), eyes='wide', brow=.7, mouth=.6),
    run=P_(handR=(.2, .35, .35), handL=(-.2, .2, -.2), elbowR=(.4, .1, -.2), elbowL=(-.4, .1, .1), footR=(.13, -.7, .35), footL=(-.13, -.84, -.25),
           kneeR=(.16, -.25, .7), kneeL=(-.16, -.45, .4), lean=.2, eyes='wide', brow=.6, mouth=.5),
)

def _face_yaw(p, at): d = np.asarray(at, float) - np.asarray(p, float); return float(np.arctan2(d[0], d[2]))

def bystanders(t):
    """list of (x, z, yaw, pose, clothes). Out of the cars from ~9.5 s; gather ~12 m from the live line; one man starts
    toward the car at ~34.5 s and the woman by the blue car pulls him back by 'wave people back' (37.5 s)."""
    if t < 9.4: return []
    C = SC.CONTACT
    ppl = []
    def walk(a, b, t0, t1):
        u = ease_io(np.clip((t - t0) / (t1 - t0), 0, 1)); return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * u, u
    # from the blue car (behind us, z -10.5): driver and passenger
    p, u = walk((2.6, -10.0), (3.9, -11.4), 9.4, 11.0)
    pose = 'run' if 0 < u < 1 else ('mouth' if (t // 2.3) % 2 else 'panic')
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), POSES[pose], 0))
    p, u = walk((.4, -10.0), (-.4, -12.6), 9.8, 11.4)
    pose = 'film'
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), POSES[pose], 1))
    # from the white car (ahead, far lane z 13.5)
    p, u = walk((-1.6, 12.6), (-1.0, 11.6), 12.6, 13.8)
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), POSES['point' if t < 30 else 'panic'], 2))
    p, u = walk((-3.6, 12.8), (-4.2, 11.2), 13.0, 14.6)
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), POSES['mouth' if (t // 1.9) % 2 else 'panic'], 4))
    # the helper: walks toward the car at 34.5 s, stops on 'wave people back', is waved back to the others
    base = np.array([5.6, -9.6])
    if t < 34.5: p = base; pose = POSES['panic']
    elif t < 37.6:
        p, u = walk(base, (5.0, -6.6), 34.5, 37.6); pose = POSES['run']
    else:
        p, u = walk((5.0, -6.6), (5.8, -10.2), 38.3, 40.2); pose = POSES['stop'] if u < .05 else (POSES['run'] if u < 1 else POSES['panic'])
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), pose, 3))
    # two neighbours run out from the verge on the far side
    p, u = walk((-9.0, 4.0), (-5.6, 7.6), 10.2, 12.4)
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), POSES['run'] if 0 < u < 1 else POSES['point' if (t // 2.7) % 2 else 'panic'], 2))
    p, u = walk((-9.4, 2.6), (-6.4, 6.4), 10.6, 12.8)
    ppl.append((p[0], p[1], _face_yaw((p[0], 0, p[1]), C), POSES['run'] if 0 < u < 1 else POSES['mouth'], 0))
    return ppl

def crowd(t):
    it = []
    for i, (x, z, yaw, pose, ci) in enumerate(bystanders(t)):
        pz = dict(pose)
        pz['head'] = (pz.get('head', (0, 0))[0] + .15 * np.sin(t * 1.3 + i), pz.get('head', (0, 0))[1])   # they look around
        y = SC.STAND_Y - .05 + (.02 * abs(np.sin(t * 9 + i)) if pose is POSES['run'] else 0)
        it += recolor(SC.stander(x, z, yaw, pz, y=y), _maps[ci])
    return it

def crowd_faces(t):
    return [np.array([x, SC.STAND_Y + .82, z]) for x, z, *_ in bystanders(t)]
