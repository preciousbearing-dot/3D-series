"""Ep05 hiker: the Ep01 hero (hero_rt head, hands and proportions, same pose interface) dressed for a night hike:
rust-orange rain shell with zip, collar and rolled hood, dark trail trousers, brown boots, grey daypack with
straps and an orange whistle on the chest strap, phone in the right hand with a working flashlight.
person(P, pose) -> (items, info). Root at the pelvis, +z forward, +y up."""
import os
import numpy as np
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm, smooth, lerp
from engine3d.gl import Mat
from engine3d import geo
import hero_rt as HR
from hero_rt import HM, head, hand, taper, soft_reach, _sph, _yalign
from models import seg_cap, frame_of, ik
from engine3d import limb as LB, hands as HD

OM = dict(
    shell=Mat((.52, .13, .035), .5, wrap=.42), shellDk=Mat((.3, .07, .02), .55, wrap=.35), shellHi=Mat((.6, .17, .05), .45, wrap=.42),
    zip=Mat((.03, .03, .035), .35), trou=Mat((.045, .05, .055), .85, wrap=.3), trouDk=Mat((.03, .033, .036), .9, wrap=.25),
    boot=Mat((.17, .1, .05), .6, wrap=.3), bootDk=Mat((.08, .05, .03), .65), sole=Mat((.035, .03, .028), .8), lace=Mat((.5, .4, .25), .7),
    pack=Mat((.16, .17, .18), .7, wrap=.35), packDk=Mat((.06, .065, .07), .7, wrap=.3), strap=Mat((.035, .035, .04), .6),
    buckle=Mat((.05, .05, .055), .4), whistle=Mat((.95, .45, .03), .35, wrap=.3), cord=Mat((.08, .08, .085), .6),
    phone=Mat((.015, .015, .02), .22), phoneEdge=Mat((.2, .21, .23), .3), lens=Mat((1, 1, 1), .2, emis=(60, 56, 50), shadow=False))

def register(R):
    R.mesh('sphHi', lambda: geo.sphere(1, 48, 32)); R.mesh('sph', lambda: geo.sphere(1, 28, 18)); R.mesh('sphLo', lambda: geo.sphere(1, 10, 7))
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1)); R.mesh('rbox', lambda: geo.rounded_box(.5, .5, .5, .12, 4))
    R.mesh('rbox2', lambda: geo.rounded_box(.5, .5, .5, .25, 5))
    R.mesh('cyl', lambda: geo.cylinder(1, 1, 28)); R.mesh('cylT', lambda: geo.cylinder(1, 1, 28, r2=.8))
    R.mesh('cone', lambda: geo.cylinder(1, 1, 16, r2=0.001)); R.mesh('quad', lambda: geo.quad_xy(1, 1))
    R.mesh('tor', lambda: geo.torus(1, .12, 40, 10)); R.mesh('torus', lambda: geo.torus(1, .25, 40, 12))
    LB.bind(R)

def W(M, p): return (M @ np.r_[p, 1.0])[:3]

def _hand_frame(wr, d, inward):
    d = d / np.linalg.norm(d); n = inward - d * np.dot(inward, d); n /= max(np.linalg.norm(n), 1e-6); s = np.cross(d, n)
    return s, d, n

GROUND = None          # callable (x, z) -> ground height; set by the episode so boots stand on the ground
LITTER = .012          # soles rest on the leaf litter, not under it
SOLE_DROP = .099       # ankle point to sole bottom (character scale 1)
PHONE_HALF = (.039, .079, .0055)
NAILS = Mat((.42, .2, .14), .35, wrap=.4)
WHISTLE_L, WHISTLE_R = .07, .0125

def _gnormal(x, z, e=.08):
    if GROUND is None: return np.array([0, 1.0, 0])
    n = np.array([GROUND(x - e, z) - GROUND(x + e, z), 2 * e, GROUND(x, z - e) - GROUND(x, z + e)]); return n / np.linalg.norm(n)

def _legs_plan(P, pose, sc):
    """foot targets in world; with GROUND set, planted boots sit on the litter and lifted ones clear it.
    Returns (targets, knees, drop): drop lowers the whole body when the ground falls away under a foot."""
    out = {}; drop = 0.0
    for side, key in ((1, 'R'), (-1, 'L')):
        hip = np.array([side * .09, -.02, 0])
        ft = pose.get('foot' + key, (side * .13, -.8, .02)); kn = pose.get('knee' + key, (side * .16, -.4, .6))
        Whp = W(P, hip); Wf = W(P, ft); Wk = W(P, kn)
        if GROUND is not None and not pose.get('freeFeet'):
            Wf[1] = GROUND(Wf[0], Wf[2]) + LITTER + SOLE_DROP * sc + pose.get('lift' + key, 0.0)
            need = np.linalg.norm(Wf - Whp) - .93 * .8 * sc
            if need > 0:      # can't reach: the pelvis has to come down (vertical part only)
                dy = Whp[1] - Wf[1]; dxz = np.hypot(Wf[0] - Whp[0], Wf[2] - Whp[2]); L = .93 * .8 * sc
                if L > dxz: drop = max(drop, dy - np.sqrt(L * L - dxz * dxz))
        out[key] = (Whp, Wf, Wk)
    return out, drop

def person(P, pose, screen=None, torch=False, pack='back', whistle='strap'):
    """pose keys as hero_rt plus: palmR/palmL (P-local direction the palm faces), phone ('R' to hold it),
    blow (whistle at the mouth), restR/restL='knee' (hand on that knee), liftR/liftL (boot off the ground).
    screen: Mat for the phone screen. pack: 'back', 'under' (sat on), None.
    Hands are engine3d.hands: fingers close onto what they hold (phone, whistle, knee), nothing passes through."""
    it = []; info = {}
    sc = np.cbrt(abs(np.linalg.det(P[:3, :3])))
    legs, drop = _legs_plan(P, pose, sc)
    if drop > 1e-4:
        P = chain(T(0, -drop, 0), P); legs, _ = _legs_plan(P, pose, sc)
    info['P'] = P
    lean, turn = pose.get('lean', 0.0), pose.get('turn', 0.0)
    B = P @ chain(Ry(turn), Rx(lean)); info['B'] = B
    O = OM
    # ---- torso: shell body, two front panels meeting at the zip, hem band, collar, rolled hood
    it.append(_sph(B, (0, .25, .005), (.19, .295, .15), O['shell']))
    for sx in (1, -1):
        it.append(('sphHi', B @ chain(T(sx * .08, .25, -.005), Rz(sx * .05), S(.128, .3, .148)), O['shell']))
        it.append(('rbox2', B @ chain(T(sx * .085, .34, .128), Rx(-.18), Ry(sx * .25), S(.09, .07, .014)), O['shellDk']))   # chest pocket flap
    it.append(('box', B @ chain(T(0, .26, .152), Rx(-.02), S(.012, .5, .006)), O['zip']))
    it.append(_sph(B, (0, -.015, 0), (.196, .062, .156), O['shellDk']))                                    # hem band (soft, no hard cap edge)
    it.append(('cyl', B @ chain(T(0, .5, -.005), Rx(-.08), S(.082, .085, .088)), O['shell']))            # stand-up collar
    it.append(('torus', B @ chain(T(0, .53, -.075), Rx(.5), S(.12, .17, .1)), O['shellDk']))             # hood rolled at the back
    it.append(_sph(B, (0, .03, 0), (.172, .12, .137), O['trou']))
    hy, hp = pose.get('head', (0, 0))
    H = B @ chain(T(0, .76, .01), Ry(hy), Rx(hp)); info['H'] = H
    it += head(H, pose)
    # ---- pack and straps
    if pack == 'back':
        it.append(('rbox', B @ chain(T(0, .28, -.27), Rx(.04), S(.34, .46, .22)), O['pack']))
        it.append(('rbox', B @ chain(T(0, .17, -.39), S(.25, .2, .07)), O['packDk']))
        it.append(('rbox2', B @ chain(T(0, .52, -.27), S(.3, .08, .2)), O['packDk']))
        for sx in (1, -1):
            a = W(B, (sx * .1, .5, .1)); b = W(B, (sx * .11, .16, .155)); top = W(B, (sx * .11, .55, -.08))
            it += LB.chain_limb([top, a, b], [.026 * sc] * 3, O['strap'])
        it.append(('box', B @ chain(T(0, .36, .17), S(.2, .022, .01)), O['strap']))                      # sternum strap
        it.append(('box', B @ chain(T(0, .36, .176), S(.035, .03, .012)), O['buckle']))
    elif pack == 'under':
        it.append(('rbox', P @ chain(T(0, -.2, -.02), Rx(1.45), S(.36, .48, .22)), O['pack']))
    # ---- legs and boots (first, so hands can rest on the knees)
    knees = {}
    for side, key in ((1, 'R'), (-1, 'L')):
        Whp, Wf, Wk = legs[key]
        Wf = soft_reach(Whp, Wf, .8 * sc) if GROUND is None or pose.get('freeFeet') else Wf
        k, a = ik(Whp, Wf, .4 * sc, .4 * sc, Wk)
        knees[key] = (Whp, k, a)
        it += LB.limb(Whp, k, .078 * sc, .066 * sc, O['trou']) + LB.limb(k, a, .0635 * sc, .05 * sc, O['trou'])
        fdir = norm((P[:3, :3] @ np.array(pose.get('toe' + key, pose.get('toe', (0, 0, 1))), float)))
        up = np.array([0, 1.0, 0])
        if GROUND is not None and not pose.get('freeFeet') and pose.get('lift' + key, 0.0) < .02:
            up = _gnormal(a[0], a[2])
        fdir = norm(fdir - up * (fdir @ up)) if abs(fdir @ up) < .95 else fdir
        F = frame_of(fdir, up); F[:3, 3] = a - up * .035 * sc + fdir * .055 * sc
        it.append(('cyl', chain(T(*(a + np.array([0, -.05, 0]) * sc)), S(.062 * sc, .1 * sc, .062 * sc)), O['boot']))   # ankle cuff
        it.append(('sph', F @ S(.07 * sc, .06 * sc, .135 * sc), O['boot']))
        it.append(('sph', F @ chain(T(0, .03, .05), S(.045 * sc, .03 * sc, .07 * sc)), O['lace']))
        F2 = F.copy(); F2[:3, 3] = F[:3, 3] + F[:3, 1] * -.04 * sc
        it.append(('sph', F2 @ S(.074 * sc, .024 * sc, .14 * sc), O['sole']))
        info['foot' + key] = F2[:3, 3]; info['sole' + key] = F2[:3, 3] - F2[:3, 1] * .024 * sc
    # ---- whistle frame (in the mouth) before the arms, so a hand can hold it
    mth = W(H, (0, -.112, .2)); fw = H[:3, 2] / np.linalg.norm(H[:3, 2])
    if pose.get('blow'):
        wa = mth - fw * .03; wb = mth + fw * (WHISTLE_L - .012)        # mouthpiece sits inside the pursed lips
        info['whistle'] = (wa, wb); info['mouth'] = mth
    # ---- arms and hands
    for side, key in ((1, 'R'), (-1, 'L')):
        sh = np.array([side * .2, .45, 0])
        tgt = pose.get('hand' + key, (side * .27, -.03, .06)); hint = pose.get('elbow' + key, (side * .5, .15, -.25))
        Wsh = W(B, sh); Wt = W(P, tgt); Wh = W(P, hint)
        Wt = soft_reach(Wsh, Wt, .58 * sc)
        el, wr = ik(Wsh, Wt, .3 * sc, .28 * sc, Wh)
        pal = pose.get('palm' + key)
        inward = (P[:3, :3] @ np.asarray(pal, float)) if pal is not None else (W(B, (0, .2, 0)) - wr)
        Hm = None; hkw = dict(curl=pose.get('curl' + key, .45))
        if pose.get('phone') == key:
            # the phone keeps the place the shots framed; the hand now wraps it and the arm reaches the new wrist
            s_, d_, n_ = _hand_frame(wr, wr - el, inward)
            Fm = np.eye(4); Fm[:3, 0], Fm[:3, 1], Fm[:3, 2] = s_, d_, n_; Fm[:3, 3] = wr + d_ * .075 + n_ * .03
            info['phone'] = Fm
            it.append(('rbox2', Fm @ S(2 * PHONE_HALF[0], 2 * PHONE_HALF[1], 2 * PHONE_HALF[2]), O['phone']))
            if screen is not None: it.append(('quad', Fm @ chain(T(0, 0, .0058), S(.07, .148, 1)), screen))
            if torch: it.append(('sph', Fm @ chain(T(-.022, .06, -.0065), S(.007, .007, .002)), O['lens']))
            Hm, thumb, sdf = HD.phone_grip(Fm, PHONE_HALF, side)
            if pose.get('type' + key) is not None: thumb = W(Fm, pose['type' + key])
            hkw = dict(sdf=sdf, thumb_tip=thumb)
        elif pose.get('blow') and key == pose.get('whistleHand', 'R'):
            wa, wb = info['whistle']
            ax = norm(wa - wb)                                  # along the whistle, into the mouth
            # palm side faces across his face (medially), so the curled fingers wrapped round the whistle face the
            # camera on that side; wrist under the whistle, forearm up from outside
            md = -side * B[:3, 0]; ez = norm(md - ax * (md @ ax))
            for th in (ax, -ax):
                ey = side * np.cross(ez, th)
                if ey @ B[:3, 1] > 0: break
            ey = norm(ey - ez * .3)
            ez = norm(ez - ey * (ez @ ey))
            c = wb - ax * .032
            org = c - ey * .075 - ez * (HD.PALM_HALF_T + WHISTLE_R + .004)
            Hm = HD.frame(org, ey, ez, side)
            hkw = dict(sdf=HD.sdf_capsule(wa, wb, WHISTLE_R), thumb_opp=.45, thumb_wrap=True)
        elif pose.get('rest' + key) == 'knee':
            Whp, kp, ap = knees[key]
            thigh = norm(kp - Whp); upv = np.array([0, 1.0, 0])
            ey = norm(thigh * .55 + norm(ap - kp) * .45 + np.array([side * -.15, 0, 0]))
            ez = -norm(upv - ey * (upv @ ey))
            pc = kp + np.array([0, .066 * sc + HD.PALM_HALF_T + .002, 0]) - thigh * .02
            Hm = HD.frame(pc - ey * HD.PALM_C[1], ey, ez, side)
            knee_sdf = HD.sdf_union(HD.sdf_capsule(Whp, kp, .072 * sc), HD.sdf_capsule(kp, ap, .062 * sc))
            Hm = HD.rest_on(Hm, knee_sdf)
            hkw = dict(sdf=knee_sdf, thumb_opp=.2, thumb_flex=.25)
        if Hm is not None:   # the arm reaches the wrist the grip asks for
            Wt2 = soft_reach(Wsh, Hm[:3, 3], .58 * sc)
            if np.linalg.norm(Wt2 - Hm[:3, 3]) > 1e-4: Hm = Hm.copy(); Hm[:3, 3] = Wt2   # out of reach: keep the grip shape
            el, wr = ik(Wsh, Hm[:3, 3], .3 * sc, .28 * sc, Wh)
        it.append(('sph', chain(T(*Wsh), S(.06 * sc)), O['shell']))
        cd = (wr - el) / np.linalg.norm(wr - el)
        it += LB.limb(Wsh, el, .056 * sc, .049 * sc, O['shell']) + LB.limb(el, wr - cd * .075 * sc, .047 * sc, .04 * sc, O['shell'])
        Rc = np.r_[np.c_[_yalign(cd), np.zeros(3)], [[0, 0, 0, 1]]]
        it.append(('cylT', chain(T(*(wr - cd * .07 * sc)), Rc, S(.045 * sc, .036 * sc, .045 * sc)), O['shellDk']))   # cuff: open sleeve end, wrist comes out of it
        it += LB.limb(wr - cd * .05 * sc, wr, .026 * sc, .021 * sc, HM['skin'])
        if Hm is None:
            s_, d_, n_ = _hand_frame(wr, wr - el, inward)
            Hm = HD.frame(wr, d_, n_, side)
        h_it, h_info = HD.hand(Hm, side, HM['skin'], nails=NAILS, scale=sc, **hkw)
        it += h_it; info['hand' + key] = h_info
    # ---- whistle: on the right strap, or at the mouth
    if whistle == 'strap' and not pose.get('blow') and pack == 'back':
        it.append(('cyl', B @ chain(T(.11, .3, .165), Rz(.2), S(.012, .055, .012)), O['whistle']))
        it.append(('sph', B @ chain(T(.105, .36, .165), S(.008)), O['cord']))
    if pose.get('blow'):
        wa, wb = info['whistle']
        it += LB.limb(wa, wb, WHISTLE_R, WHISTLE_R * .92, O['whistle'])
        it += LB.ball(W(H, (0, -.112, .176)), .02, HR.HM['lip'], 1.15, .95, .7, H[:3, :3])   # pursed lips round the mouthpiece
        it += LB.ball(wb + fw * .002, WHISTLE_R * .5, O['cord'])                                   # the ring for the cord
        it += LB.limb(wb, W(B, (.05, .5, .12)), .003, .003, O['cord'])                              # cord back to the collar
    info['mouthPos'] = W(H, (0, -.11, .2)); info['face'] = W(H, (0, .0, .22)); info['eyes'] = W(H, (0, .03, .2))
    return it, info

# ------------------------------------------------------------------ lights that belong to him
def torch_light(info, power=1.0, cone=28, rng=11.0):
    """phone flashlight: from the lens on the back of the phone, away from the screen."""
    Fm = info['phone']; pos = W(Fm, (-.022, .06, -.03)); d = -Fm[:3, 2]
    return dict(pos=tuple(pos), col=(3.4 * power, 3.2 * power, 2.85 * power), radius=rng, dir=tuple(d), cone=cone), pos, d

def screen_light(info, power=1.0, col=(.55, .7, 1.0)):
    """the screen's glow on the face (only reads when the screen faces him)."""
    Fm = info['phone']; pos = W(Fm, (0, 0, .09))
    return dict(pos=tuple(pos), col=tuple(c * power for c in col), radius=.75)

def rim_light(info, cam_eye, power=1.0, col=(.45, .6, 1.0), dist=1.4, up=.9):
    """cool moon rim from behind him, placed opposite the camera."""
    B = info['B']; c = B[:3, 3]; v = c - np.asarray(cam_eye, float); v[1] = 0; v = v / max(np.linalg.norm(v), 1e-6)
    pos = c + v * dist + np.array([0, up, 0])
    return dict(pos=tuple(pos), col=tuple(x * power for x in col), radius=3.2)

# ------------------------------------------------------------------ poses (P-local, pelvis root)
def P_(base=None, **k):
    p = dict(base or {}); p.update(k); return p

STAND_Y = .86
STAND = dict(footR=(.13, -.8, .03), footL=(-.13, -.8, -.02), kneeR=(.16, -.4, .6), kneeL=(-.16, -.4, .6), toeR=(.15, 0, 1), toeL=(-.15, 0, 1),
             handL=(-.27, -.03, .06), elbowL=(-.5, .2, -.3), curlL=.6, eyes='open', brow=.5)
LOOK_PHONE = P_(STAND, phone='R', handR=(.05, .36, .36), elbowR=(.45, .05, .05), palmR=(-.15, .7, -.7), curlR=.75, head=(0, .32), look=(0, -.6))
TORCH_FWD = P_(STAND, phone='R', handR=(.17, .2, .42), elbowR=(.5, -.05, -.1), palmR=(0, .85, -.55), curlR=.75, head=(0, .12))

def walk(ph, k=.55, look=(0, .15), torch=True):
    a = 2 * np.pi * ph; s, c = np.sin(a), np.cos(a)
    p = dict(STAND)
    for sg, key in ((1, 'R'), (-1, 'L')):
        sw = s * sg
        p['foot' + key] = (sg * .12, -.79 + .13 * max(0, c * sg) * k, .34 * sw * k)
        p['lift' + key] = .13 * max(0, c * sg) * k
        p['knee' + key] = (sg * .14, -.38, .7)
        p['toe' + key] = (sg * .12, -.25 * max(0, -c * sg), 1)
    p.update(lean=.1, head=look, handL=(-.25, -.05, -.2 * s * k + .04), elbowL=(-.5, .1, -.35), eyes='open', brow=.6)
    if torch: p.update(phone='R', handR=(.17, .2 + .015 * s, .42), elbowR=(.5, -.05, -.1), palmR=(0, .85, -.55), curlR=.75)
    return p

def walk_y(ph, k=.55): return STAND_Y - .015 + .03 * k * abs(np.cos(2 * np.pi * ph))

SIT_Y = .36   # pelvis above the ground when sat on the pack
SIT = dict(lean=-.28, footR=(.17, -.32, .62), footL=(-.17, -.32, .58), kneeR=(.2, .5, .55), kneeL=(-.2, .5, .55), toeR=(.1, 0, 1), toeL=(-.1, 0, 1),
           handR=(.16, .1, .42), handL=(-.16, .08, .4), elbowR=(.45, -.1, .1), elbowL=(-.45, -.1, .1), palmR=(-.5, -.7, 0), palmL=(.5, -.7, 0),
           curlR=.5, curlL=.5, restR='knee', restL='knee', head=(0, .05), eyes='open', brow=.4)
SIT_PHONE = P_(SIT, restR=None, phone='R', handR=(.04, .42, .34), elbowR=(.4, .1, .1), palmR=(-.1, .65, -.75), curlR=.75,
               head=(0, .38), look=(0, -.6))
SIT_WHISTLE = P_(SIT, lean=-.15, restR=None, handR=(.1, .6, .3), elbowR=(.3, -.45, .5), blow=True, head=(0, -.08), eyes='wide', brow=.2)
WAVE = P_(STAND, handR=(.32, 1.25, .12), elbowR=(.6, .6, -.1), palmR=(0, 0, 1), curlR=.1, handL=(-.27, -.03, .1), head=(0, -.1), mouth=.35, eyes='open', brow=.1)
STUMBLE = dict(freeFeet=True, lean=.75, footR=(.12, -.62, .55), footL=(-.12, -.75, -.3), kneeR=(.15, -.2, .8), kneeL=(-.15, -.5, .4), toeR=(.1, -.5, 1), toeL=(-.1, .3, 1),
               handR=(.32, -.1, .6), handL=(-.32, -.05, .55), elbowR=(.55, .2, .2), elbowL=(-.55, .2, .2), palmR=(0, -1, .3), palmL=(0, -1, .3),
               curlR=.15, curlL=.15, head=(0, -.25), eyes='wide', brow=.9, mouth=.5)

def blink(p, t, period=3.4, off=0.0):
    if (t + off) % period < .11 and p.get('eyes', 'open') == 'open': p = dict(p); p['eyes'] = 'shut'
    return p

def pose_mix(a, b, u):
    out = dict(a)
    for k, v in b.items():
        if k in a and isinstance(v, tuple) and isinstance(a[k], tuple) and len(v) == len(a[k]):
            out[k] = tuple(lerp(x, y, u) for x, y in zip(a[k], v))
        elif k in a and isinstance(v, (int, float)) and isinstance(a[k], (int, float)) and not isinstance(v, bool):
            out[k] = lerp(a[k], v, u)
        elif u >= .5 or k not in a:
            out[k] = v
    return out

def root(x, y, z, yaw=0.0): return chain(T(x, y, z), Ry(yaw))
