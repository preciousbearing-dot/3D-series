"""Cartoon-proportioned hands that hold things properly (shared by every episode).

A hand is built in its own frame Hm (4x4): origin at the wrist, ey = toward the fingers, ez = out of the palm
(the gripping side), ex = toward the thumb (so ex = side * cross(ey, ez); side +1 right hand, -1 left).

Fingers have three joints each and close onto objects the way a real grasp does: every finger curls until its
proximal bone touches, then the middle bone, then the tip (signed distance functions, so any shape works:
a phone slab, a whistle, a stick, a knee). Nothing passes through what the hand holds.

    from engine3d import hands as HD
    items, info = HD.hand(Hm, side, skin, sdf=HD.sdf_box(Fm, half), thumb_tip=pt)   # grip
    items, info = HD.hand(Hm, side, skin, curl=.4)                                  # relaxed

Grips that also place the hand: phone_grip(Fm, half, side) -> Hm, thumb target (object coords to world).
"""
import numpy as np
from engine3d import limb as LB

# (knuckle x toward thumb, y, z), (proximal, middle, distal) lengths, radius, spread (rad, toward thumb +)
FINGERS = [
    ((.030, .086, .004), (.030, .021, .018), .0102, .05),    # index
    ((.010, .091, .004), (.032, .023, .019), .0106, .0),     # middle
    ((-.011, .088, .004), (.030, .022, .018), .0102, -.05),  # ring
    ((-.030, .080, .003), (.024, .017, .016), .0090, -.12),  # pinky
]
THUMB_CMC = (.024, .022, .008)
THUMB_LEN = (.034, .027, .022)
THUMB_R = (.0145, .0122, .0112, .0102)
PALM_C = (0., .047, 0.)
PALM_HALF_T = .017            # palm half thickness: grip surface at local z = +.017
MAXANG = (1.55, 1.75, 1.25)   # MCP, PIP, DIP limits (rad)


def W(M, p): return (M @ np.r_[np.asarray(p, float), 1.0])[:3]


def frame(origin, ey, ez, side):
    ey = np.asarray(ey, float); ey = ey / np.linalg.norm(ey)
    ez = np.asarray(ez, float); ez = ez - ey * np.dot(ez, ey); ez /= np.linalg.norm(ez)
    ex = side * np.cross(ey, ez)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = ex, ey, ez, origin
    return M


# ------------------------------------------------------------------ signed distance helpers (world space)
def sdf_box(Fm, half, rr=.003):
    """rounded box with half extents `half` in frame Fm."""
    Fi = np.linalg.inv(Fm); h = np.asarray(half, float) - rr
    def f(P):
        q = np.abs((P @ Fi[:3, :3].T) + Fi[:3, 3]) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rr
    return f


def sdf_capsule(a, b, r):
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b - a; L2 = max(ab @ ab, 1e-12)
    def f(P):
        t = np.clip(((P - a) @ ab) / L2, 0, 1)
        return np.linalg.norm(P - (a + t[:, None] * ab), axis=1) - r
    return f


def sdf_sphere(c, r):
    c = np.asarray(c, float)
    return lambda P: np.linalg.norm(P - c, axis=1) - r


def sdf_union(*fs):
    fs = [f for f in fs if f is not None]
    return lambda P: np.min(np.stack([f(P) for f in fs]), 0)


# ------------------------------------------------------------------ finger kinematics (hand-local)
def _fdir(spread, ang):
    return np.array([np.sin(spread) * np.cos(ang), np.cos(spread) * np.cos(ang), np.sin(ang)])


def finger_pts(i, angs, scale=1.0):
    kn, ln, r, sp = FINGERS[i]
    p0 = np.array(kn) * scale; a = 0.0; pts = [p0]
    for j in range(3):
        a += angs[j]; pts.append(pts[-1] + _fdir(sp, a) * ln[j] * scale)
    return np.array(pts), np.array([r, r * .94, r * .88, r * .82]) * scale


def _hits(Hm, pts, rads, sdf, margin, seg):
    a, b = pts[seg], pts[seg + 1]; ra, rb = rads[seg], rads[seg + 1]
    t = np.linspace(0, 1, 7)[:, None]
    P = W_many(Hm, a + (b - a) * t); r = ra + (rb - ra) * t[:, 0]
    return bool(np.any(sdf(P) < r + margin))


def W_many(M, P): return P @ M[:3, :3].T + M[:3, 3]


def close_finger(Hm, i, sdf, rest=(.12, .16, .1), maxang=MAXANG, step=.035, margin=.0012, limit=1.0, scale=1.0):
    """curl one finger onto the object: MCP until the proximal bone touches, then PIP, then DIP."""
    ang = list(rest); frozen = [False] * 3; mx = [m * limit for m in maxang]
    rate = (1.0, 1.15, .85)
    pts, rads = finger_pts(i, ang, scale)
    for s in range(3):                 # already touching at rest? freeze those joints
        if _hits(Hm, pts, rads, sdf, margin, s):
            for j in range(s + 1): frozen[j] = True
    for _ in range(120):
        prev = ang[:]; moved = False
        for j in range(3):
            if not frozen[j] and ang[j] < mx[j]:
                ang[j] = min(mx[j], ang[j] + step * rate[j]); moved = True
        if not moved: break
        pts, rads = finger_pts(i, ang, scale)
        hit = next((s for s in range(3) if _hits(Hm, pts, rads, sdf, margin, s)), None)
        if hit is not None:
            ang = prev
            for j in range(hit + 1): frozen[j] = True
        if all(frozen): break
    return ang


def thumb_pts(opp, flex, target=None, Hm=None, scale=1.0, side=1, lean=0.0):
    """thumb chain (local). opp 0 = beside the hand, 1 = across the palm. flex bends the last two bones.
    target (world) -> two-bone IK for the last two bones."""
    c = np.array(THUMB_CMC) * scale
    d0 = np.array([.78, .5, .38]) * (1 - opp) + np.array([.18, .62, .76]) * opp; d0 /= np.linalg.norm(d0)
    if lean: d0 = d0 + np.array([0, lean, 0]); d0 /= np.linalg.norm(d0)   # lean: lie the thumb along the index (relaxed hand)
    m = c + d0 * THUMB_LEN[0] * scale
    if target is not None:
        Hi = np.linalg.inv(Hm); tl = Hi[:3, :3] @ np.asarray(target, float) + Hi[:3, 3]
        l1, l2 = THUMB_LEN[1] * scale, THUMB_LEN[2] * scale
        d = tl - m; D = min(np.linalg.norm(d), l1 + l2 - 1e-4); f = d / max(np.linalg.norm(d), 1e-9)
        x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = np.sqrt(max(l1 * l1 - x * x, 0))
        hint = np.array([1.0, .2, -.5]); hint -= f * (hint @ f); hint /= max(np.linalg.norm(hint), 1e-9)
        j = m + f * x + hint * h
        return np.array([c, m, j, m + f * D])
    q = np.array([-.55, .1, .85]); q -= d0 * (q @ d0); q /= np.linalg.norm(q)
    pts = [c, m]; d = d0
    for k, L in ((0, THUMB_LEN[1]), (1, THUMB_LEN[2])):
        a = flex * (.55 if k == 0 else .7)
        d = d * np.cos(a) + q * np.sin(a); d /= np.linalg.norm(d)
        pts.append(pts[-1] + d * L * scale)
    return np.array(pts)


def close_thumb(Hm, sdf, opp=.55, margin=.0012, scale=1.0):
    flex = 0.0
    for _ in range(60):
        pts = thumb_pts(opp, flex + .04, scale=scale)
        rads = np.array(THUMB_R) * scale
        if any(_hits(Hm, pts, rads, sdf, margin, s) for s in (1, 2)): break
        flex += .04
        if flex > 1.6: break
    return thumb_pts(opp, flex, scale=scale)


# ------------------------------------------------------------------ build
def hand(Hm, side, skin, sdf=None, curl=.45, thumb_tip=None, thumb_opp=None, thumb_flex=None, nails=None,
         finger_limit=(1, 1, 1, 1), free=(), scale=1.0, knuckle_mat=None, thumb_wrap=False):
    """Hm: hand frame (see module doc; ex must already point to the thumb). Returns (items, info).
    sdf: object to close the fingers on (None = relaxed curl). free: finger indices left relaxed."""
    it = []
    # palm: a rounded pad, thicker at the heel, plus the thumb's fleshy base
    pc = np.array(PALM_C) * scale
    R3 = Hm[:3, :3]
    Mp = np.eye(4); Mp[:3, :3] = R3 @ np.diag([.088 * scale, .094 * scale, 2 * PALM_HALF_T * scale]); Mp[:3, 3] = W(Hm, pc)
    it.append(('limbPad', Mp, skin))                                                                          # palm
    it += LB.ball(W(Hm, np.array((.021, .028, .004)) * scale), 1.0, skin, .019 * scale, .026 * scale, .014 * scale, R3)  # thumb base
    it += LB.ball(W(Hm, (0, .006 * scale, 0)), .02 * scale, skin)                                           # wrist joint
    info = dict(tips=[], frame=Hm); finger_caps = []
    for i in range(4):
        if sdf is not None and i not in free:
            angs = close_finger(Hm, i, sdf, limit=finger_limit[i], scale=scale)
        else:
            c = curl * (1 + .12 * i)
            angs = (MAXANG[0] * c * .55, MAXANG[1] * c * .7, MAXANG[2] * c * .6)
        pts, rads = finger_pts(i, angs, scale)
        if i == 0: idx_angs = angs
        Pw = W_many(Hm, pts)
        # knuckle blend into the palm
        it += LB.limb(W(Hm, pts[0] - np.array([0, .022 * scale, .002 * scale])), Pw[0], rads[0] * 1.05, rads[0] * 1.03, skin)
        it += LB.chain_limb(Pw, rads, skin)
        if nails is not None:
            dn = Pw[3] - Pw[2]; dn /= np.linalg.norm(dn)
            back = -R3[:, 2]; back = back - dn * (back @ dn)
            if np.linalg.norm(back) > 1e-6:
                back /= np.linalg.norm(back)
                it += LB.ball(Pw[3] - dn * rads[3] * .6 + back * rads[3] * .62, 1.0, nails, rads[3] * .62, rads[3] * .25, rads[3] * .8,
                              np.c_[np.cross(dn, back), back, dn])
        info['tips'].append(Pw[3])
        if i < 2: finger_caps += [sdf_capsule(Pw[s], Pw[s + 1], rads[s]) for s in range(3)]
    # thumb
    if thumb_wrap and sdf is not None:
        # power grip: the thumb pad presses on the outside of the curled index finger's middle bone
        pi, _ = finger_pts(0, idx_angs, scale); Pi = W_many(Hm, pi)
        mid = (Pi[1] * .3 + Pi[2] * .7); e = 1e-3
        g = np.array([(sdf(np.array([mid + d])) - sdf(np.array([mid - d])))[0] for d in np.eye(3) * e]); g /= max(np.linalg.norm(g), 1e-9)
        thumb_tip = mid + g * (FINGERS[0][2] * scale + THUMB_R[3] * scale * .9) + Hm[:3, 0] * .004 * scale
    if thumb_tip is not None:
        tp = thumb_pts(thumb_opp if thumb_opp is not None else .4, 0, target=thumb_tip, Hm=Hm, scale=scale)
    elif sdf is not None and thumb_flex is None:
        # the thumb closes onto the object or onto the curled index and middle fingers, whichever it meets first
        fing = [HD_seg for HD_seg in finger_caps]
        tp = close_thumb(Hm, sdf_union(sdf, *fing), opp=thumb_opp if thumb_opp is not None else .55, scale=scale)
    else:
        relaxed = thumb_opp is None and thumb_flex is None
        tp = thumb_pts(thumb_opp if thumb_opp is not None else .45, thumb_flex if thumb_flex is not None else .3 + curl * .4,
                       scale=scale, lean=1.1 if relaxed else 0.0)
    Tw = W_many(Hm, tp)
    it += LB.chain_limb(Tw, np.array(THUMB_R) * scale, skin)
    info['thumb'] = Tw[-1]
    return it, info


# ------------------------------------------------------------------ grips that place the hand on an object
def phone_grip(Fm, half, side, low=0.0):
    """one-hand portrait phone grip. Fm: phone frame (x right, y up, z out of the screen), half extents.
    Palm on the back, fingers across to the far edge and round it, thumb on the near edge.
    Returns (Hm, thumb_tip_world, sdf)."""
    hx, hy, hz = half
    ey = Fm[:3, :3] @ np.array([-.62 * side, 1.0, 0.0])
    ez = Fm[:3, :3] @ np.array([0, 0, 1.0])
    palm_c = np.array([.002 * side, -.032 - low, -hz - PALM_HALF_T - .0016])
    eyl = np.array([-.62 * side, 1.0, 0]); eyl /= np.linalg.norm(eyl)
    wrist = palm_c - eyl * PALM_C[1]
    Hm = frame(W(Fm, wrist), ey, ez, side)
    thumb = W(Fm, (side * (hx - .009), -.006 - low, hz + .0105))
    return Hm, thumb, sdf_box(Fm, half)


def rest_on(Hm, sdf, push=.0016, iters=40):
    """slide a hand along -ez (palm side out) until the palm just clears the surface."""
    Hm = Hm.copy()
    probe = np.array([[x, y, PALM_HALF_T] for x in (-.03, 0, .03) for y in (.02, .05, .08)])
    for _ in range(iters):
        d = sdf(W_many(Hm, probe)).min()
        if d >= push: break
        Hm[:3, 3] -= Hm[:3, 2] * (push - d + 1e-4)
    return Hm
