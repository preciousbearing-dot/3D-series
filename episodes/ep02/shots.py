"""Ep02 shot list: earthquake, 40 floors up. build(t) -> (scene, info). cam_at(t) gives the camera alone (for motion blur)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, seg, lerp, mix3, noise1, ease_out, ease_io, ease_in
from engine3d.gl import Mat
import models as md, world as wd, physics as ph, fx, anim as A
M = md.M
WORDS = json.load(open(os.path.join(ROOT, 'episodes/ep02/words.json')))
def wt(word, n=1):
    k = 0
    for w in WORDS['words']:
        if w['w'].strip('.,?!').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError(word)
END = 47.9
# ------------------------------------------------------------------ looks
ENV0 = dict(sunDir=norm(np.array([.45, -.15, .88])), sunCol=(4.2, 2.3, 1.05), skyAmb=(.48, .48, .58), groundAmb=(.2, .15, .13),
            fogCol=(.62, .38, .30), fogDens=.0005, skyHi=(.10, .16, .42), skyLo=(1.0, .48, .28), horizFog=.35, skyGlow=(1.4, .55, .2), glowK=.9, sunGlow=1.2,
            sunDisc=12.0, clouds=.8, cloudCol=(.95, .55, .45), stars=0.0, shadowRadius=9.5, envK=.35)
POST0 = dict(bloomThr=1.0, bloomK=.6, vig=.3, grain=.025, contrast=1.06, sat=1.08, gain=(1.03, 1.0, .96), lift=(.01, .008, .015),
             ao=.85, aoR=.4, aoStr=1.8, rays=.5, raysLen=.9, mblur=.6)
def env_for(q, extra=None):
    e = dict(ENV0); d = min(1.0, max(0.0, q) / 22.0)
    e['dust'] = .28 * d; e['dustCol'] = (.55, .52, .47)
    e['fogDens'] = .0005 + .0025 * d                    # hazier inside as dust fills the air
    if extra: e.update(extra)
    return e
GRADE = {   # mood per beat
    'calm': dict(sat=1.1, gain=(1.04, 1.0, .95), contrast=1.05),
    'dust': dict(sat=.86, gain=(1.0, .98, .95), contrast=1.1, lift=(.02, .018, .016)),
    'red': dict(sat=.92, gain=(1.03, .95, .95), contrast=1.12, vig=.45),
    'cool': dict(sat=.9, gain=(.92, .98, 1.08), contrast=1.1, vig=.42, lift=(.006, .01, .02)),
}
def post_for(mood, extra=None):
    p = dict(POST0); p.update(GRADE[mood])
    if extra: p.update(extra)
    return p
SHIRT_B = Mat((.55, .14, .12), .75, wrap=.45); SKIN_B = Mat((.6, .41, .3), .5, wrap=.5); HAIR_B = Mat((.18, .1, .05), .65, wrap=.35)
SPRINK_HEAD = [('cyl', chain(T(x, md.ROOM['h'] - .03, z), S(.025, .05, .025)), M['steel']) for x, z in fx.SPRINK]
_static = None
def static_out(q, ext=False):
    """outside world (moves opposite to the building sway)."""
    d = ph.floor_disp(q) if q > 0 else np.zeros(3)
    Off = T(-d[0], -d[1], -d[2])
    it = []
    for k, m, mat in md.skyline():
        it.append((k, Off @ m, mat))
    return it
_SKY = md.skyline()
def outside(q, amp=1.0):
    d = ph.floor_disp(q) * amp if q > 0 else np.zeros(3)
    Off = T(-d[0], -d[1], -d[2])
    return [(k, Off @ m, mat) for k, m, mat in _SKY]
def hand_cam(c, q, k=1.0, sway=.3):
    """handheld camera in a shaking building."""
    I = ph.intensity(q) if q > 0 else 0.0
    c = dict(c); e = np.asarray(c['eye'], float); g = np.asarray(c['target'], float)
    a = k * (.004 + .05 * I)
    n = np.array([noise1(q * 7.3, 1), noise1(q * 6.1, 2) * .7, noise1(q * 6.7, 3)]) + .6 * np.array([noise1(q * 1.9, 4), 0, noise1(q * 2.2, 5)])
    d = ph.floor_disp(q) * sway if q > 0 else np.zeros(3)
    c['eye'] = e + n * a - d; c['target'] = g + n * a * .4 - d
    c['roll'] = c.get('roll', 0) + noise1(q * 4.1, 6) * .03 * I * k
    return c
def cam(eye, target, fov=38, ap=.0, focus=None, roll=0.0):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    return dict(eye=eye, target=target, fov=fov, roll=roll, aperture=ap, focus=float(np.linalg.norm(target - eye)) if focus is None else focus, far=2500.)
def loc(Root, p): return (np.linalg.inv(Root) @ np.r_[p, 1.0])[:3]
def lighting(q, k=1.0, flick=None, extra=()):
    return (wd.pendant_lights(q, k * 1.5, flick=flick) + list(extra))[:16]
def office(q, shift=None, flick=None, lights_on=1.0, monitors=True, win_broken=()):
    return md.room_items(win_broken) + md.tower_items() + SPRINK_HEAD + wd.office_items(q, monitors_on=monitors, lights_on=lights_on, shift=shift, light_flick=flick)
def coworker(q, t, mode='seated'):
    x, z, a = md.DESKS[1]
    if mode == 'seated':
        p = A.P_(A.ALARM if q > .3 else A.SEATED, head=(.5 * noise1(t * .7, 9), -.1)); R = A.root(x, A.SEAT_Y, z + .78, np.pi)
    else:
        sp, yw = wd.track().slider(1, q); R = A.root(sp[0] + .1, A.TURTLE_Y, sp[1] + .5, np.pi)
        p = A.P_(A.TURTLE, handR=tuple(loc(R, md.desk_leg_world(wd.desk_frame(1, sp, yw), -1, 1))))
    return md.person(R, A.blink(p, t, 2.7, 1.1), shirt=SHIRT_B, skin=SKIN_B, hair=HAIR_B)
def scene(t, q, c, items, lights, mood, env=None, post=None, parts=None):
    sc = dict(time=t, cam=c, env=env_for(q, env), post=post_for(mood, post), items=items, lights=lights[:16])
    if parts is not None and len(parts):
        alpha = parts[parts[:, 11] != 0] if False else parts
        add = parts[(parts[:, 11] == 0) | (parts[:, 11] == 2)]; al = parts[(parts[:, 11] == 1) | (parts[:, 11] == 3)]
        sc['particles'] = [(al, 'alpha'), (add, 'add')]; sc['partSoft'] = .25
    return sc
HERO_SEAT = A.root(-1.4, A.SEAT_Y, 1.33, np.pi)
# ================================================================== S1 exterior cover + first jolt (0 - 3.3)
def q1(t): return t - 1.9
def cam1(t):
    u = ease_io(seg(t, 0, 3.3))
    a = cam((-.85, 1.55, 3.5), (-1.7, .8, -6.0), fov=44)
    b = cam((-1.05, 1.4, 2.55), (-1.65, .9, -6.0), fov=40)
    c = dict(a); c['eye'] = mix3(a['eye'], b['eye'], u); c['target'] = mix3(a['target'], b['target'], u); c['fov'] = lerp(a['fov'], b['fov'], u)
    c['focus'] = float(np.linalg.norm(c['target'] - c['eye']))
    return hand_cam(c, q1(t), k=.8)
def s1(t):
    q = q1(t); p = A.SEATED if q < .45 else A.pose_mix(A.SEATED, A.ALARM, seg(q, .45, .8))
    p = A.P_(p, head=(.15 * np.sin(t * .8), .05)) if q < .45 else A.P_(p, head=(-.5 * seg(q, .5, 1.2), -.1))
    it = office(q) + outside(q) + md.person(HERO_SEAT, A.blink(p, t)) + coworker(q, t)
    parts = fx.cat(fx.ceiling_dust(q) if q > 0 else None)
    return scene(t, q, cam1(t), it, lighting(q), 'calm', parts=parts), dict(shot='S1', q=q)
# ================================================================== S2 alarm, he bolts (3.3 - 6.75)
T_UP = wt('run') - .1
def hero_run_path(t):
    """from the seat: stand, turn to +x, run along z=2.0 then curve towards the door."""
    u = t - T_UP
    if u < 0: return HERO_SEAT, None
    if u < .45:
        k = ease_io(u / .45)
        R = A.root(-1.4 + .1 * k, lerp(A.SEAT_Y, A.STAND_Y, k), lerp(1.33, 1.75, k), np.pi - k * np.pi / 2)
        return R, ('stand', k)
    s = (u - .45); dist = 2.2 * s + .5 * s * s / (1 + s)       # accelerating
    x = -1.3 + dist; z = 1.75 + .25 * min(dist, 1)
    return A.root(x, A.run_y(s * 1.6), z, np.pi / 2 - .1 * min(dist, 1), pitch=0), ('run', s * 1.6)
def hero_run_pose(st, t):
    if st is None: return A.ALARM
    if st[0] == 'stand': return A.pose_mix(A.ALARM, A.run(0, .4), st[1])
    return A.run(st[1], min(1, .4 + st[1]))
def q2(t): return t - 1.9
T_STUM = 5.95
def cam2(t):
    q = q2(t)
    R, st = hero_run_path(min(t, T_STUM + .3))
    h = R[:3, 3]
    if t < T_UP + .3: c = cam((.3, 1.3, -.2), (-1.4, 1.12, 1.3), fov=36)
    else:
        u = smooth(seg(t, T_UP + .3, 6.75))
        c = cam((lerp(5.0, 4.8, u), lerp(1.3, 1.05, u), lerp(3.6, 3.9, u)), (h[0], lerp(1.2, .75, u), h[2]), fov=lerp(46, 42, u))
    return hand_cam(c, q, k=1.0)
def s2(t):
    q = q2(t)
    if t < T_STUM:
        R, st = hero_run_path(t); p = hero_run_pose(st, t)
    else:   # thrown off his feet by the next lurch
        R0, st = hero_run_path(T_STUM); k = ease_out(seg(t, T_STUM, T_STUM + .5))
        x, z = R0[0, 3], R0[2, 3]
        R = A.root(x + .5 * k, lerp(R0[1, 3], A.ALL4_Y + .05, k), z + .15 * k, np.pi / 2 - .1 + .5 * k, roll=.0)
        p = A.pose_mix(hero_run_pose(st, t), A.ALL4, k)
    it = office(q) + outside(q) + md.person(R, A.blink(p, t)) + coworker(q, t)
    parts = fx.cat(fx.ceiling_dust(q), fx.motes(q, t, .6))
    return scene(t, q, cam2(t), it, lighting(q), 'calm', parts=parts), dict(shot='S2', q=q, hero=R)
# ================================================================== S3 slow-motion choice (6.75 - 10.95)
def q3(t): return 4.9 + (t - 6.75) * .15
def hero3():
    R0, st = hero_run_path(T_STUM)
    R = A.root(R0[0, 3] + .2, R0[1, 3] - .12, R0[2, 3] + .05, np.pi / 2 + .15, roll=-.18, pitch=.1)
    return R, A.P_(A.pose_mix(A.run(st[1], 1.0), A.ALL4, .3), handR=(.35, .15, .4), handL=(-.3, -.1, .55), head=(-.4, -.25))
def cam3(t):
    R0, _ = hero3(); h = R0[:3, 3]
    a = .05 + .45 * seg(t, 6.75, 10.95)
    e = h + np.array([np.sin(a) * 3.3, .15, np.cos(a) * 3.3])
    c = cam(e, h + np.array([0, -.15, 0]), fov=46, ap=.3)
    return hand_cam(c, q3(t), k=.35, sway=0)
def s3(t):
    q = q3(t); R0, p = hero3()
    p = A.P_(p, eyes=1.3, brow=1.0, mouth=.6)
    it = office(q) + outside(q) + md.person(R0, p) + coworker(q, t)
    parts = fx.cat(fx.ceiling_dust(q), fx.motes(q, t * .15, 1.0))
    return scene(t, q, cam3(t), it, lighting(q), 'dust', post=dict(mblur=0.)), dict(shot='S3', q=q)
# ================================================================== S4 A: the stairs (10.95 - 16.4)
def q4(t): return 6.0 + (t - 10.95)
T_THROW = wt('floor')
def hero4(t):
    s = t - 10.95
    head = np.array([3.4, 0, 4.9]) - np.array([.4, 0, 2.2]); hd = norm(head); yaw = np.arctan2(hd[0], hd[2])
    if t < T_THROW:
        d = 1.4 * s; pos = np.array([.4, 0, 2.2]) + hd * d + np.array([.25 * np.sin(s * 3.1), 0, 0])
        ph_ = s * 1.7
        return A.root(pos[0], A.run_y(ph_), pos[2], yaw + .15 * np.sin(s * 2.7), roll=.08 * np.sin(s * 5)), A.run(ph_, 1.0)
    d0 = 1.4 * (T_THROW - 10.95); pos = np.array([.4, 0, 2.2]) + hd * d0
    k = ease_out(seg(t, T_THROW, T_THROW + .45)); side = np.array([hd[2], 0, -hd[0]])
    p2 = pos + side * .7 * k + hd * .3 * k
    w = seg(t, T_THROW + .6, 16.4)
    p = A.pose_mix(A.run((T_THROW - 10.95) * 1.7), A.ALL4, k)
    if w > 0: p = A.P_(p, handR=(.21, -.55, .58 + .12 * np.sin(t * 5)), handL=(-.21, -.55, .58 - .12 * np.sin(t * 5)))
    return A.root(p2[0], lerp(A.run_y(0), A.ALL4_Y, k), p2[2] + .08 * w * np.sin(t * 2.5), yaw + .6 * k, roll=-.25 * k * (1 - k) * 4), p
PANES = [(5, wt('glass') - .02), (6, wt('glass') + .2), (4, wt('raining') + .1)]
def cam4(t):
    R, _ = hero4(min(t, 14.45)); h = R[:3, 3]
    if t < 14.45:   # follow from behind and low
        hd = norm(np.array([3.0, 0, 2.7]))
        e = h - hd * 2.9 + np.array([.5, .55, 0]); c = cam(e, h + hd * 1.5 + np.array([0, -.1, 0]), fov=48)
    else:           # reverse: crawl towards us, the window wall bursting behind him
        u = seg(t, 14.45, 16.4)
        c = cam((5.6 - .3 * u, .75 - .1 * u, 5.4), (3.2, .5, 3.4), fov=50)
    return hand_cam(c, q4(t), k=1.1)
def s4(t):
    q = q4(t); R, p = hero4(t)
    broken = [i for i, t0 in PANES if t >= t0]
    it = office(q, win_broken=broken) + outside(q) + md.person(R, A.blink(p, t)) + coworker(q, t, 'cover')
    parts = [fx.ceiling_dust(q), fx.motes(q, t)]
    for j, (i, t0) in enumerate(PANES): parts.append(fx.shards(t, t0, md.pane_center(i) + [0, 0, .05], seed=3 + j))
    return scene(t, q, cam4(t), it, lighting(q), 'dust', parts=fx.cat(*parts)), dict(shot='S4', q=q, hero=R)
# ================================================================== S5 B: the doorway (16.4 - 21.45)
def q5(t): return 12.4 + (t - 16.4)
DOOR_R = A.root(md.DOOR['x'], A.BRACE_Y, md.ROOM['z1'] + .02, np.pi)
TILE_IDS = [3, 4, 9]
def cam5(t):
    u = smooth(seg(t, 16.4, 21.45))
    c = cam((lerp(2.5, 2.8, u), lerp(.95, .8, u), lerp(1.9, 2.4, u)), (4.1, 1.2, 5.6), fov=lerp(46, 42, u))
    return hand_cam(c, q5(t), k=1.0)
def s5(t):
    q = q5(t); I = ph.intensity(q)
    flinch = max(seg(t, 19.15, 19.4) * (1 - seg(t, 19.9, 20.3)), seg(t, 20.35, 20.6))
    p = A.P_(A.BRACE, head=(.25 * noise1(t * 1.3, 2), -.18 + .5 * flinch), eyes=1.3 - 1.1 * flinch)
    j = A.jitter(t, I, .05)
    R = DOOR_R @ T(*j) @ Rz(.05 * noise1(t * 3, 7) * I)
    it = office(q) + md.person(R, A.blink(p, t)) + coworker(q, t, 'cover')
    parts = [fx.ceiling_dust(q, 1.5, near=(4.2, 0, 4.8), rad=3.5), fx.motes(q, t)]
    tr = wd.track()
    for k in TILE_IDS:
        bi = [b['name'] for b in wd.BODIES].index(f'tile{k}')
        y = tr.o['pos'][:, bi, 1]; ib = int(np.argmax(y < .05)); tl = ib / 30.0
        if y.min() < .05: parts.append(fx.puff(q, tl, tr.o['pos'][ib, bi] + [0, .05, 0], seed=k, size=.3))
    return scene(t, q, cam5(t), it, lighting(q), 'dust', parts=fx.cat(*parts)), dict(shot='S5', q=q, hero=R)
# ================================================================== S6-S9 the right way, under the hero desk
def q6(t): return t - .4
CHAIR_AWAY = {len(md.DESKS): T(1.1, 0, 1.0)}
def desk0(q, extra=0.0):
    sp, yw = wd.track().slider(0, q); D = wd.desk_frame(0, sp, yw)
    return T(extra, 0, 0) @ D, T(extra, 0, 0)
T_SLIDE = wt('slide') - .2
def slide_amt(t):
    return .5 * ease_io(seg(t, T_SLIDE, T_SLIDE + 1.1)) + .04 * np.sin(t * 9) * seg(t, T_SLIDE, T_SLIDE + .4) * (1 - seg(t, T_SLIDE + .6, T_SLIDE + 1.2))
def cover_root(D, lag=0.0):
    leg = md.desk_leg_world(D, -1, 1)
    return A.root(leg[0] + .38, A.TURTLE_Y, leg[2] + .2, np.pi), leg
def cover_pose(R, leg, t, grab=1.0, neck=1.0, I=0.0):
    hand = loc(R, leg + np.array([0, -.05, 0]))
    p = A.P_(A.TURTLE, handR=tuple(np.array(A.TURTLE['handR']) * (1 - grab) + hand * grab), gripR=.2 + .75 * grab)
    p = A.P_(p, handL=tuple(np.array(A.KNEEL['handL']) * (1 - neck) + np.array(A.TURTLE['handL']) * neck))
    return p
# S6: (21.45 - 24.45) under the desk but NOT holding on; the desk walks away
def s6_shift(t): return .55 * ease_io(seg(t, 23.0, 24.2))
def cam6(t):
    u = smooth(seg(t, 21.45, 24.45))
    c = cam((lerp(.9, .7, u), .55, lerp(1.9, 1.6, u)), (-1.2, .4, .6), fov=44, ap=.15)
    return hand_cam(c, q6(t), k=.9)
def s6(t):
    q = q6(t); Dh, Sh = desk0(q, s6_shift(t))
    R = A.root(-1.4, A.HUG_Y, .45, 0.0) @ T(*A.jitter(t, ph.intensity(q), .04))
    p = A.P_(A.HUG, head=(.6 * seg(t, 23.2, 23.8), .3 - .4 * seg(t, 23.2, 23.8)), eyes=1.3 * seg(t, 23.2, 23.5) + .9)
    it = office(q, shift={0: Sh, **CHAIR_AWAY}) + md.person(R, A.blink(p, t)) + coworker(q, t, 'cover')
    parts = fx.cat(fx.ceiling_dust(q), fx.motes(q, t))
    return scene(t, q, cam6(t), it, lighting(q), 'dust', parts=parts), dict(shot='S6', q=q, hero=R, desk=Dh)
# S7: (24.45 - 28.9) drop, crawl under, cover
T_DROP, T_CRAWL, T_COVER = wt('Drop'), wt('Crawl'), wt('Cover')
def hero7(t, q):
    Dh, Sh = desk0(q); Rc, leg = cover_root(Dh)
    start = A.root(-1.75, A.STAND_Y, 1.75, np.pi)
    if t < T_DROP + .05: return start, A.P_(A.STAND, eyes=1.25, brow=.9, head=(0, -.1), handR=(.24, -.25, .15), handL=(-.24, -.25, .15)), Dh, Sh
    k = ease_out(seg(t, T_DROP, T_DROP + .55))
    if t < T_CRAWL:
        R = A.root(-1.75, lerp(A.STAND_Y, A.KNEEL_Y, k), 1.75, np.pi); return R, A.pose_mix(A.STAND, A.KNEEL, k), Dh, Sh
    u = seg(t, T_CRAWL, T_COVER + .1); cyc = (t - T_CRAWL) * 1.6
    pos = mix3(np.array([-1.75, 0, 1.75]), Rc[:3, 3], ease_io(u))
    if t < T_COVER:
        k2 = smooth(seg(t, T_CRAWL, T_CRAWL + .35))
        p = A.pose_mix(A.KNEEL, A.ALL4, k2)
        p = A.P_(p, handR=(.21, -.55, .58 + .15 * np.sin(cyc * 6.28)), handL=(-.21, -.55, .58 - .15 * np.sin(cyc * 6.28)))
        return A.root(pos[0], lerp(A.KNEEL_Y, A.ALL4_Y, k2), pos[2], np.pi), p, Dh, Sh
    k3 = smooth(seg(t, T_COVER, T_COVER + .7))
    R = A.root(pos[0], lerp(A.ALL4_Y, A.TURTLE_Y, k3), pos[2], np.pi)
    p = A.pose_mix(A.ALL4, cover_pose(R, leg, t, grab=0.0, neck=1.0), k3)
    return R, p, Dh, Sh
def cam7(t):
    u = smooth(seg(t, 24.45, 28.9))
    c = cam((lerp(-3.9, -3.5, u), lerp(1.4, .75, u), lerp(2.9, 2.3, u)), (-1.7, lerp(.6, .35, u), lerp(1.3, .95, u)), fov=lerp(48, 42, u), ap=.1)
    return hand_cam(c, q6(t), k=.9)
def s7(t):
    q = q6(t); R, p, Dh, Sh = hero7(t, q)
    it = office(q, shift=CHAIR_AWAY) + md.person(R, A.blink(p, t)) + coworker(q, t, 'cover')
    parts = fx.cat(fx.ceiling_dust(q), fx.motes(q, t))
    return scene(t, q, cam7(t), it, lighting(q), 'dust', parts=parts), dict(shot='S7', q=q, hero=R)
# S8: (28.9 - 34.6) grab the leg, hold on, go with the desk
T_GRAB, T_HOLD = wt('grab'), wt('hold')
def hero8(t, q):
    ex = slide_amt(t); Dh, Sh = desk0(q, ex)
    lagx = .5 * ease_io(seg(t, T_SLIDE + .12, T_SLIDE + 1.35))
    Rc, leg = cover_root(desk0(q, lagx)[0])
    leg = md.desk_leg_world(Dh, -1, 1)
    R = Rc @ T(*A.jitter(t, ph.intensity(q), .025))
    g = smooth(seg(t, T_GRAB - .1, T_GRAB + .35))
    return R, cover_pose(R, leg, t, grab=g, neck=1.0), Dh, Sh, leg
def cam8(t):
    q = q6(t)
    if t < 31.1:   # floor-level close-up: hand finds the leg
        u = smooth(seg(t, 28.9, 31.1))
        c = cam((lerp(-4.4, -4.15, u), lerp(.62, .5, u), lerp(1.3, 1.2, u)), (-1.8, .33, .85), fov=44, ap=.2)
    else:          # side view, the desk slides and he goes with it
        u = smooth(seg(t, 31.1, 34.6))
        c = cam((lerp(.9, 1.1, u), .62, lerp(2.15, 2.3, u)), (lerp(-1.6, -1.15, u), .4, .7), fov=46, ap=.12)
    return hand_cam(c, q, k=.9)
def s8(t):
    q = q6(t); R, p, Dh, Sh, leg = hero8(t, q)
    it = office(q, shift={0: Sh, **CHAIR_AWAY}) + md.person(R, A.blink(p, t)) + coworker(q, t, 'cover')
    parts = [fx.ceiling_dust(q), fx.motes(q, t)]
    tr = wd.track()
    for nm in ('mon5', 'mug6', 'mon1'):
        bi = [b['name'] for b in wd.BODIES].index(nm); y = tr.o['pos'][:, bi, 1]
        if y.min() < .5: ib = int(np.argmax(y < .12)); parts.append(fx.puff(q, ib / 30, tr.o['pos'][ib, bi], seed=bi, size=.25, alpha=.2))
    return scene(t, q, cam8(t), it, lighting(q), 'dust', parts=fx.cat(*parts)), dict(shot='S8', q=q, hero=R, leg=leg)
# S9: (34.6 - 39.25) lights out, alarm, sprinklers: all normal. Stay put.
T_LOUT, T_ALARM, T_SPR, T_STOP = wt('Lights'), wt('Alarms'), wt('Sprinklers'), wt('stops')
def flick9(t):
    out = []
    for j in range(len(md.LIGHTS)):
        a = t - T_LOUT - .04 * j
        out.append(1.0 if a < 0 else (0.0 if a > .35 else float((np.sin(a * 90 + j) > .2))))
    return out
def strobe(t):
    if t < T_ALARM: return 0.0
    return 1.0 if ((t - T_ALARM) % .9) < .09 else 0.0
def cam9(t):
    u = smooth(seg(t, 34.6, 39.25))
    c = cam((lerp(1.6, 2.4, u), lerp(.6, .9, u), lerp(2.5, 3.0, u)), (lerp(-1.1, -.6, u), lerp(.55, .75, u), lerp(.2, -.6, u)), fov=lerp(48, 54, u), ap=.08)
    return hand_cam(c, q6(t), k=.8)
EMERG_P = np.array([md.DOOR['x'], md.DOOR['h'] + .3, md.ROOM['z1'] - .15])
def s9(t):
    q = q6(t); R, p, Dh, Sh, leg = hero8(t, q)
    if t > T_STOP + .4: p = A.P_(p, head=(0, .55 - .4 * seg(t, T_STOP + .4, T_STOP + .9)), eyes=.9 * seg(t, T_STOP + .4, T_STOP + .7) + .1)
    fl = flick9(t); dark = 1 - seg(t, T_LOUT, T_LOUT + .4)
    st = strobe(t); red = .5 + .5 * np.sin(t * 6.0)
    L = lighting(q, flick=fl) + [dict(pos=tuple(EMERG_P), col=(2.2 * red * (1 - dark), .2 * (1 - dark), .1 * (1 - dark)), radius=6.0),
                                  dict(pos=(-6.8, 2.3, 0.5), col=(6 * st, 6 * st, 7 * st), radius=7.0),
                                  dict(pos=(-1.2, 2.5, 3.0), col=(1.0 * red * (1 - dark), .1, .08), radius=5.5), dict(pos=(.5, 1.8, 2.5), col=(.35, .4, .55), radius=4.0)]
    it = office(q, shift={0: Sh, **CHAIR_AWAY}, flick=fl, monitors=t < T_LOUT + .2) + md.person(R, A.blink(p, t)) + coworker(q, t, 'cover')
    it += [('rbox2', chain(T(-7.38, 2.3, .5), S(.08, .14, .14)), M['emerg'] if st > 0 else M['plastic'])]
    a = t - T_SPR
    parts = fx.cat(fx.ceiling_dust(q, .6), fx.sprinklers(a), fx.mist(a))
    sun = .5 + .5 * dark
    env = dict(sunCol=tuple(np.array(ENV0['sunCol']) * sun), skyAmb=tuple(np.array(ENV0['skyAmb']) * (.5 + .5 * dark)))
    return scene(t, q, cam9(t), it, L, 'red' if dark < .5 else 'dust', env=env, parts=parts), dict(shot='S9', q=q, hero=R, strobe=st)
# ================================================================== S10 lift lobby + stairwell (39.25 - 43.75)
T_LIFT = wt('elevator'); T_STEP = wt('glass', 2)
LOBBY_ENV = dict(sunCol=(0, 0, 0), skyAmb=(.03, .035, .05), groundAmb=(.01, .01, .015), fogDens=.02, fogCol=(.05, .05, .06), dust=.15, shadowRadius=5)
def walker(t, t0, start, end, speed=1.1):
    d = np.asarray(end, float) - np.asarray(start, float); L = np.linalg.norm(d); s = min((t - t0) * speed, L)
    pos = np.asarray(start) + d / L * s; ph_ = (t - t0) * 1.0
    return A.root(pos[0], A.run_y(ph_, .45) + .02, pos[2], np.arctan2(d[0], d[2])), A.P_(A.run(ph_, .45, .6), lean=.08)
W10A, W10B = (.35, 0, 2.3), (.9, 0, -2.3)
def walk10(t):
    d = np.subtract(W10B, W10A); L = np.linalg.norm(d); s = min((t - 39.25) * 1.15, L)
    return np.add(W10A, d / L * s)
def cam10(t):
    if t < 41.75:
        h = walk10(t)
        c = cam((h[0] + .75, 1.55, h[2] + 2.4), (h[0] - 1.1, 1.05, h[2] - 3.2), fov=50)
    else:
        u = smooth(seg(t, 41.75, 43.75))
        a = t - 41.75; pos = np.array([-.65, -.17 * (a * 2.2) - .05 + A.STAND_Y, .3 - .28 * a * 2.2])
        c = cam(pos + np.array([.25, 1.0, 1.9]), pos + np.array([-.05, -.7, -1.6]), fov=52, ap=.1)
    return hand_cam(c, 50, k=.3)
def s10(t):
    if t < 41.75:
        R, p = walker(t, 39.25, W10A, W10B, 1.15)
        p = A.P_(p, head=(.8 * seg(t, T_LIFT - .4, T_LIFT) * (1 - seg(t, T_LIFT + .8, T_LIFT + 1.2)), 0))
        it = md.lobby_items() + md.person(R, p)
        L = [dict(pos=(1.2, 2.3, -2.4), col=(.08, .9, .3), radius=2.5), dict(pos=(-2.0, 2.7, -.5), col=(.9, .07, .05), radius=4),
             dict(pos=(0, 2.75, .8), col=(1.1, 1.15, 1.3), radius=5), dict(pos=(.5, 2.75, -1.8), col=(.7, .75, .85), radius=4)]
        parts = fx.cat(fx.motes(0, t, .4, (.7, .8, 1.0)))
        sc = scene(t, 0, cam10(t), it, L, 'cool', env=LOBBY_ENV, parts=parts); sc['env']['dust'] = .1
        return sc, dict(shot='S10a', q=0)
    a = t - 41.75
    pos = np.array([-.65, -.17 * (a * 2.2) - .05 + A.STAND_Y, .3 - .28 * a * 2.2 / 1.0])
    ph_ = a * 1.1
    R = A.root(pos[0], pos[1] + .03 * abs(np.cos(ph_ * 6.28)), pos[2], np.pi)
    p = A.P_(A.run(ph_, .35, .3), lean=.15, head=(0, .45), handR=(.25, .1, .45), handL=(-.3, -.1, .1), palmR=(0, -1, .3), gripR=.9)
    it = md.stairs_items() + md.person(R, p)
    torch = W4(R, (.25, .15, .55))
    L = [dict(pos=tuple(torch), col=(4.0, 3.8, 3.4), radius=5.0), dict(pos=(-.7, -1.6, -2.8), col=(.9, .07, .05), radius=3.5)]
    r = np.random.default_rng(4); n = 140
    gp = np.c_[r.uniform(-1.2, -.1, n), np.zeros(n), r.uniform(-2.6, -1.2, n)]
    st = np.clip(np.floor(-gp[:, 2] / .28 + .5), 0, 11); gp[:, 1] = -.17 * (st + 1) + .055; gp[:, 2] = -.28 * st - .14 + r.uniform(-.12, .12, n)
    g = fx._pack(gp, r.uniform(.01, .03, n), (1, 1, 1), .9, np.zeros((n, 3)), 2); g[:, 4:7] = np.array([1.3, 1.45, 1.6]) * (.6 + .4 * np.sin(t * 25 + np.arange(n))[:, None] ** 2)
    sc = scene(t, 0, cam10(t), it, L, 'cool', env=dict(LOBBY_ENV, fogDens=.05), parts=g); sc['env']['dust'] = .12
    return sc, dict(shot='S10b', q=0, glass=gp.mean(0))
def W4(Rm, p): return (Rm @ np.r_[p, 1.0])[:3]
# ================================================================== S11 recap (43.75 - 45.2)
def cam11(t):
    u = smooth(seg(t, 43.75, 45.2))
    c = cam((lerp(-3.3, -3.1, u), lerp(.55, .48, u), lerp(.0, .2, u)), (-1.5, .35, .85), fov=44, ap=.15)
    return c
def s11(t):
    q = 39.0; Dh, Sh = desk0(q, .5); Rc, leg = cover_root(Dh)
    p = cover_pose(Rc, leg, t, 1.0, 1.0)
    it = office(q, shift={0: Sh, **CHAIR_AWAY}, lights_on=0.0, monitors=False) + md.person(Rc, p) + coworker(q, t, 'cover')
    env = dict(sunCol=tuple(np.array(ENV0['sunCol']) * .45), skyAmb=(.15, .15, .22))
    L = [dict(pos=(-1.2, 2.5, 3.0), col=(.7, .08, .05), radius=5.5), dict(pos=(-2.6, 1.2, .3), col=(.8, .85, 1.0), radius=3.0)]
    return scene(t, q, cam11(t), it, L, 'cool', env=env, parts=fx.motes(q, t, .5, (.8, .85, 1.0))), dict(shot='S11', q=q)
# ================================================================== S12 the tower at dusk, calm (45.2 - 47.9)
DUSK = dict(sunDir=norm(np.array([.45, -.04, .88])), sunCol=(1.6, .6, .3), skyHi=(.04, .06, .18), skyLo=(.8, .3, .2), skyGlow=(.9, .3, .12),
            skyAmb=(.12, .13, .2), fogCol=(.3, .22, .25), clouds=.6, cloudCol=(.6, .3, .35), sunDisc=6)
def cam12(t):
    u = ease_io(seg(t, 45.2, 47.9))
    return cam(mix3((-3.4, 1.5, 3.6), (-2.4, 1.35, 1.0), u), mix3((-.8, .9, -6.0), (-.6, .7, -6.0), u), fov=lerp(46, 40, u))
def s12(t):
    q = 39.0; Dh, Sh = desk0(q, .5)
    it = office(q, shift={0: Sh, **CHAIR_AWAY}, lights_on=0.0, monitors=False) + outside(q)
    L = [dict(pos=tuple(EMERG_P), col=(2.0, .1, .06), radius=6.0), dict(pos=(-1.5, 2.5, 2.5), col=(.5, .5, .65), radius=4.0)]
    return scene(t, q, cam12(t), it, L, 'calm', env=dict(DUSK, dust=.25)), dict(shot='S12', q=q)
# ------------------------------------------------------------------ timeline
TIMELINE = [(0.0, s1, cam1), (3.3, s2, cam2), (6.75, s3, cam3), (10.95, s4, cam4), (16.4, s5, cam5), (21.45, s6, cam6),
            (24.45, s7, cam7), (28.9, s8, cam8), (34.6, s9, cam9), (39.25, s10, cam10), (43.75, s11, cam11), (45.2, s12, cam12)]
CUTS = [x[0] for x in TIMELINE] + [14.45, 31.1, 41.75]
def entry(t):
    e = TIMELINE[0]
    for x in TIMELINE:
        if t >= x[0]: e = x
    return e
def build(t): return entry(t)[1](t)
def cam_at(t): return entry(t)[2](t)
def same_shot(a, b):
    return not any(min(a, b) < c <= max(a, b) for c in CUTS)
def init_textures(R):
    import tex
    wd.SCREENS[:] = [Mat((.02, .02, .025), .12, emis=(3.6, 3.6, 3.6), tex=R.texture(f'scr{k}', tex.screen(k, seed=k))) for k in range(3)]
