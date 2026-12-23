"""Studio-style hero (Kunle look) for the real-time engine, with the same pose interface as models.person:
root at pelvis, +z forward, +y up. Big head, big brown eyes with highlights, thick brows, ears, nose, blush, spiky hair,
mustard cardigan over a cream tee, blue jeans, cream sneakers, real hands. No glow anywhere."""
import numpy as np
from engine3d.mathx import *
from engine3d.gl import Mat
from engine3d import geo
from models import seg_cap, frame_of, ik

HM = dict(
    skin=Mat((.27, .095, .04), .5, wrap=.45, skin=True), skinDk=Mat((.2, .07, .03), .55, wrap=.4, skin=True),
    eyeW=Mat((.86, .84, .8), .15, wrap=.3), iris=Mat((.2, .07, .018), .12), pupil=Mat((.006, .004, .004), .08),
    hl=Mat((1, 1, 1), .2, emis=(1.6, 1.6, 1.6), shadow=False), lid=Mat((.035, .012, .006), .6),
    brow=Mat((.03, .012, .007), .85), hair=Mat((.022, .009, .006), .92), blush=Mat((.62, .18, .15), .6, wrap=.4),
    mouth=Mat((.05, .006, .006), .6), lip=Mat((.15, .04, .025), .5),
    tee=Mat((.82, .78, .64), .9, wrap=.4), cardi=Mat((.66, .34, .02), .85, wrap=.4), cardiDk=Mat((.42, .19, .01), .8, wrap=.35),
    button=Mat((.13, .05, .015), .35), jeans=Mat((.035, .075, .18), .85, wrap=.35), shoe=Mat((.84, .82, .74), .6, wrap=.3),
    sole=Mat((.55, .52, .45), .7))

def register(R):
    R.mesh('sphHi', lambda: geo.sphere(1, 48, 32))

def _sph(M, p, s, m, key='sphHi'):
    return (key, M @ chain(T(*p), S(*s)), m)

def head(H, pose):
    it = []; HMm = HM
    it.append(_sph(H, (0, .01, 0), (.2, .205, .19), HMm['skin']))
    it.append(_sph(H, (0, -.075, .035), (.165, .13, .15), HMm['skin']))          # jaw / cheeks
    for sx in (1, -1):
        it.append(_sph(H, (sx * .195, -.01, -.005), (.034, .052, .03), HMm['skin'], 'sph'))
        it.append(_sph(H, (sx * .19, -.01, .0), (.018, .03, .02), HMm['skinDk'], 'sph'))
    it.append(_sph(H, (0, -.035, .192), (.027, .023, .03), HMm['skin'], 'sph'))   # nose
    eyes = pose.get('eyes', 'open'); lx, ly = pose.get('look', (0, 0)); br = pose.get('brow', 0.0)
    wide = 1.12 if eyes == 'wide' else 1.0
    for sx in (1, -1):
        ex, ey = sx * .07, .025
        if eyes == 'shut':
            it += seg_cap(H @ np.r_[ex - .05, ey, .175, 1] if False else (H @ np.r_[ex - .048, ey - .004, .172, 1])[:3], (H @ np.r_[ex + .048, ey - .004, .172, 1])[:3], .007, HMm['lid'])
        else:
            it.append(_sph(H, (ex, ey, .158), (.052 * wide, .062 * wide, .036), HMm['eyeW']))
            ix, iy = ex + lx * .016, ey + ly * .016
            it.append(_sph(H, (ix, iy, .19), (.031, .035, .011), HMm['iris'], 'sph'))
            it.append(_sph(H, (ix, iy, .198), (.016, .018, .006), HMm['pupil'], 'sph'))
            it.append(_sph(H, (ix + .011, iy + .014, .203), (.0075, .0075, .004), HMm['hl'], 'sphLo'))
            # upper lid line
            lt = ey + .055 * wide
            pts = [(ex - .05 * wide, ey + .02, .172), (ex, lt, .186), (ex + .05 * wide, ey + .02, .172)]
            W_ = [(H @ np.r_[p, 1])[:3] for p in pts]
            it += seg_cap(W_[0], W_[1], .0065, HMm['lid']) + seg_cap(W_[1], W_[2], .0065, HMm['lid'])
        # thick brows: worried (+br) lifts the inner end
        inner = (ex - sx * .046, ey + .1 + .035 * br + (.012 if eyes == 'wide' else 0), .18)
        mid = (ex, ey + .112 + .012 * br + (.012 if eyes == 'wide' else 0), .188)
        outer = (ex + sx * .048, ey + .095 - .008 * br + (.008 if eyes == 'wide' else 0), .175)
        Wb = [(H @ np.r_[p, 1])[:3] for p in (inner, mid, outer)]
        it += seg_cap(Wb[0], Wb[1], .014, HMm['brow']) + seg_cap(Wb[1], Wb[2], .012, HMm['brow'])
        it.append(_sph(H, (sx * .118, -.045, .15), (.034, .016, .012), HMm['blush'], 'sph'))
    m = pose.get('mouth', 0.0)
    if m > .12:
        it.append(_sph(H, (0, -.112, .168), (.034, .01 + .03 * m, .016), HMm['mouth'], 'sph'))
    else:
        pts = [(-.032, -.104, .172), (0, -.112, .178), (.032, -.104, .172)]
        Wm = [(H @ np.r_[p, 1])[:3] for p in pts]
        it += seg_cap(Wm[0], Wm[1], .0055, HMm['lip']) + seg_cap(Wm[1], Wm[2], .0055, HMm['lip'])
    # hair: cap + spikes fanning up and back
    it.append(_sph(H, (0, .06, -.02), (.208, .175, .2), HMm['hair']))
    rng = np.random.default_rng(5)
    for i in range(24):
        a = rng.uniform(-np.pi, np.pi); el = rng.uniform(.3, 1.3)
        if np.cos(a) > .55 and el < .75: continue
        d = np.array([np.sin(a) * np.cos(el), np.sin(el), np.cos(a) * np.cos(el) * .85 - .12]); d /= np.linalg.norm(d)
        base = np.array([0, .06, -.02]) + d * np.array([.19, .16, .18]) * .9
        ln = rng.uniform(.07, .12)
        F = frame_of(d, up=(0, 0, 1) if abs(d[1]) > .9 else (0, 1, 0))
        Fm = np.eye(4); Fm[:3, :3] = _yalign(d); Fm[:3, 3] = base
        it.append(('cone', H @ Fm @ S(.042, ln, .042), HMm['hair']))
    return it

def _yalign(d):
    y = d / np.linalg.norm(d); x = np.cross(y, (0, 0, 1) if abs(y[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); z = np.cross(x, y)
    R = np.eye(3); R[:, 0], R[:, 1], R[:, 2] = x, y, z; return R

def hand(wr, d, inward, curl, it):
    """palm + 4 fingers + thumb at world wrist wr, forearm dir d, inward = palm normal direction (world)."""
    d = d / np.linalg.norm(d); n = inward - d * np.dot(inward, d); n /= max(np.linalg.norm(n), 1e-6); s = np.cross(d, n)
    Rm = np.eye(4); Rm[:3, 0], Rm[:3, 1], Rm[:3, 2] = s, d, n; Rm[:3, 3] = wr + d * .045
    it.append(('sph', Rm @ S(.045, .052, .022), HM['skin']))
    for k in range(4):
        off = (k - 1.5) * .022
        b = wr + d * .088 + s * off
        L1 = .036 - abs(k - 1.5) * .004
        m1 = b + d * L1 * (1 - .3 * curl) + n * L1 * curl * .8
        m2 = m1 + (d * (1 - curl) + n * curl) / np.linalg.norm(d * (1 - curl) + n * curl) * L1 * .85
        it += seg_cap(b, m1, .0105, HM['skin']) + seg_cap(m1, m2, .0098, HM['skin'])
    tb = wr + d * .03 + s * .04 + n * .012
    te = tb + d * .035 + s * .02 + n * .02 * (1 + curl)
    it += seg_cap(tb, te, .012, HM['skin'])

def taper(a, b, r1, mat, k=.78):
    """organic limb segment: radius r1 at a narrowing to k*r1 at b, rounded joints."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d)
    if L < 1e-6: return []
    R = np.eye(4); R[:3, :3] = _yalign(d / L)
    return [('cylT', chain(T(*a), R, S(r1, L, r1)), mat), ('sph', chain(T(*a), S(r1)), mat), ('sph', chain(T(*b), S(r1 * .8)), mat)]

def soft_reach(a, t, reach):
    """keep a limb slightly bent: never ask for more than 93% of its full length."""
    d = t - a; n = np.linalg.norm(d)
    return a + d * min(1.0, .93 * reach / max(n, 1e-6))

def person(P, pose):
    it = []
    lean, turn = pose.get('lean', 0.0), pose.get('turn', 0.0)
    B = P @ chain(Ry(turn), Rx(lean))
    sc = np.cbrt(abs(np.linalg.det(P[:3, :3])))
    it.append(_sph(B, (0, .25, .005), (.185, .29, .145), HM['tee']))
    for sx in (1, -1):
        it.append(('sphHi', B @ chain(T(sx * .078, .245, -.01), Rz(sx * .06), S(.125, .305, .143)), HM['cardi']))
    for k in range(4):
        it.append(_sph(B, (.04, .4 - .085 * k, .118 - .006 * k), (.011, .011, .006), HM['button'], 'sphLo'))
    it.append(_sph(B, (0, .03, 0), (.17, .12, .135), HM['jeans']))
    it.append(('cyl', B @ chain(T(0, .5, 0), S(.05, .12, .05)), HM['skin']))
    hy, hp = pose.get('head', (0, 0))
    H = B @ chain(T(0, .76, .01), Ry(hy), Rx(hp))
    it += head(H, pose)
    for side, key in ((1, 'R'), (-1, 'L')):
        sh = np.array([side * .2, .45, 0])
        tgt = pose.get('hand' + key, (side * .3, .05, .15)); hint = pose.get('elbow' + key, (side * .5, .1, -.2))
        Wsh = (B @ np.r_[sh, 1])[:3]; Wt = (P @ np.r_[tgt, 1])[:3]; Wh = (P @ np.r_[hint, 1])[:3]
        Wt = soft_reach(Wsh, Wt, .58 * sc)
        el, wr = ik(Wsh, Wt, .3 * sc, .28 * sc, Wh)
        it.append(('sph', chain(T(*Wsh), S(.058 * sc)), HM['cardi']))
        cd = (wr - el) / np.linalg.norm(wr - el)
        it += taper(Wsh, el, .052 * sc, HM['cardi'], .82) + taper(el, wr - cd * .03 * sc, .043 * sc, HM['cardi'], .8)
        it.append(('cylT', chain(T(*(wr - cd * .055 * sc)), np.r_[np.c_[_yalign(cd), np.zeros(3)], [[0, 0, 0, 1]]], S(.037 * sc, .03 * sc, .037 * sc)), HM['cardiDk']))
        it.append(('cyl', chain(T(*(wr - cd * .03 * sc)), np.r_[np.c_[_yalign(cd), np.zeros(3)], [[0, 0, 0, 1]]], S(.026 * sc, .035 * sc, .026 * sc)), HM['skin']))   # wrist
        body_c = (B @ np.r_[0, .2, 0, 1])[:3]
        inward = body_c - wr
        hand(wr, wr - el, inward, pose.get('curl' + key, .55), it)
    for side, key in ((1, 'R'), (-1, 'L')):
        hip = np.array([side * .09, -.02, 0])
        ft = pose.get('foot' + key, (side * .14, -.45, .45)); kn = pose.get('knee' + key, (side * .18, .1, .8))
        Whp = (P @ np.r_[hip, 1])[:3]; Wf = (P @ np.r_[ft, 1])[:3]; Wk = (P @ np.r_[kn, 1])[:3]
        Wf = soft_reach(Whp, Wf, .8 * sc)
        k, a = ik(Whp, Wf, .4 * sc, .4 * sc, Wk)
        it += taper(Whp, k, .074 * sc, HM['jeans'], .8) + taper(k, a, .06 * sc, HM['jeans'], .78)
        fdir = norm((P[:3, :3] @ np.array(pose.get('toe', (0, 0, 1)), float)))
        F = frame_of(fdir); F[:3, 3] = a + np.array([0, -.035, 0]) * sc + fdir * .06 * sc
        it.append(('sph', F @ S(.066 * sc, .055 * sc, .13 * sc), HM['shoe']))
        F2 = F.copy(); F2[:3, 3] = F[:3, 3] + F[:3, 1] * -.035 * sc
        it.append(('sph', F2 @ S(.068 * sc, .022 * sc, .132 * sc), HM['sole']))
    return it
