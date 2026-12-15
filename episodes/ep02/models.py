"""Episode 2 assets: 40th-floor office in a glass tower at sunset, city skyline, stairwell + lift lobby,
office props, and a more realistic person (shirt, hands with thumbs, face, hair, shoes)."""
import numpy as np
from engine3d import geo
from engine3d.gl import Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm
import head
HEADPTS = {'eye1': head.surf_point(.37, .1), 'eye-1': head.surf_point(-.37, .1), 'brow1': head.surf_point(.40, .31),
           'brow-1': head.surf_point(-.40, .31), 'mouth': head.surf_point(0, -.58)}

M = dict(
    carpet=Mat((.15, .17, .21), .95, wrap=.2, pat=6, patP=(1.0, .35, .6, 1), pat2=(0, 0, 0)),
    wall=Mat((.78, .76, .72), .85, wrap=.25, pat=3, patP=(.8, .07, 1, 1)),
    ceil=Mat((.80, .80, .78), .9, wrap=.3, pat=4, patP=(1, .4, .6, 1), pat2=(.62, .63, .64)),
    concrete=Mat((.52, .51, .49), .92, wrap=.2, pat=3, patP=(.7, .22, 1, 1)),
    wood=Mat((.56, .38, .22), .42, wrap=.2, pat=2, patP=(1.0, .55, 1, 1), pat2=(.36, .22, .12)),
    metal=Mat((.24, .25, .27), .32), alu=Mat((.62, .63, .65), .28), steel=Mat((.55, .56, .58), .22),
    black=Mat((.025, .025, .03), .35), plastic=Mat((.08, .085, .09), .55), mesh=Mat((.05, .05, .055), .8),
    screen=Mat((.02, .03, .05), .1, emis=(.25, .45, .8)), screenOff=Mat((.01, .012, .015), .08),
    glass=Mat((.10, .13, .16), .03, emis=(0, 0, 0), alpha=.12, shadow=False),
    glassP=Mat((.7, .8, .85), .05, alpha=.10, shadow=False),
    mullion=Mat((.12, .125, .13), .35),
    lightBar=Mat((1, .96, .9), .4, emis=(7.5, 7.0, 6.2), shadow=False), lightOff=Mat((.6, .6, .6), .4),
    lightBody=Mat((.16, .16, .17), .35), cable=Mat((.05, .05, .05), .5),
    exitG=Mat((.1, 1, .4), .4, emis=(.4, 3.2, 1.1), shadow=False), emerg=Mat((1, .1, .05), .4, emis=(9, .7, .3), shadow=False),
    mugW=Mat((.88, .87, .84), .25), mugR=Mat((.7, .1, .08), .3), mugY=Mat((.95, .72, .12), .3),
    plant=Mat((.10, .28, .09), .7, wrap=.5), pot=Mat((.85, .84, .8), .5), soil=Mat((.06, .04, .03), 1),
    paper=Mat((.92, .92, .9), .9, wrap=.4), book1=Mat((.12, .22, .45), .7), book2=Mat((.55, .12, .1), .7), book3=Mat((.85, .7, .25), .7),
    tower=Mat((.10, .13, .17), .1, pat=5, patP=(1, .18, 1.5, 3.8), pat2=(.09, .09, .1)),
    towerB=Mat((.20, .19, .18), .2, pat=5, patP=(1, .12, 1.8, 3.6), pat2=(.25, .24, .22)),
    towerC=Mat((.13, .16, .19), .1, pat=5, patP=(1, .22, 1.2, 3.4), pat2=(.05, .05, .06)),
    city=Mat((.05, .05, .055), .9, pat=3, patP=(.02, .3, 1, 1)), road=Mat((.03, .03, .03), .9),
    doorM=Mat((.48, .49, .5), .35), liftDoor=Mat((.6, .61, .63), .18), stairC=Mat((.46, .45, .43), .9, pat=3, patP=(1.4, .2, 1, 1)),
    rail=Mat((.85, .55, .1), .4), redX=Mat((1, .12, .1), .4, emis=(3, .25, .2), shadow=False),
    skin=Mat((.36, .21, .14), .5, wrap=.5), lip=Mat((.26, .13, .1), .45, wrap=.5), hair=Mat((.025, .02, .018), .65, wrap=.35),
    shirt=Mat((.42, .58, .84), .75, wrap=.45), trousers=Mat((.10, .11, .15), .8, wrap=.3), shoe=Mat((.16, .09, .05), .4),
    sole=Mat((.03, .03, .03), .7), belt=Mat((.05, .04, .035), .4), eyeW=Mat((.93, .92, .9), .2), iris=Mat((.06, .035, .02), .1),
    lanyard=Mat((.85, .2, .1), .6), badge=Mat((.95, .95, .95), .3),
)

def register(R):
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1))
    R.mesh('rbox', lambda: geo.rounded_box(.5, .5, .5, .12, 4))
    R.mesh('head', head.head_mesh); R.mesh('hairM', head.hair_mesh); R.mesh('lid', head.lid_mesh)
    R.mesh('rbox2', lambda: geo.rounded_box(.5, .5, .5, .04, 3))
    R.mesh('sph', lambda: geo.sphere(1, 28, 18))
    R.mesh('sphLo', lambda: geo.sphere(1, 10, 7))
    R.mesh('cyl', lambda: geo.cylinder(1, 1, 24))
    R.mesh('cylLo', lambda: geo.cylinder(1, 1, 10))
    R.mesh('cone', lambda: geo.cylinder(1, 1, 16, r2=0.001))
    R.mesh('tube', lambda: geo.cylinder(1, 1, 20, caps=False))
    R.mesh('quad', lambda: geo.quad_xy(1, 1))
    R.mesh('ground', lambda: geo.plane(1, 1, 8, 8))
    R.mesh('mug', lambda: geo.cylinder(1, 1, 20, r2=1.08))
    def torso_shape(p):
        p = p.copy(); y = p[:, 1] + .5  # 0 bottom .. 1 top
        p[:, 0] *= .80 + .22 * np.clip(y * 1.4, 0, 1) - .06 * np.clip((y - .85) / .15, 0, 1)
        p[:, 2] *= .86 + .14 * np.sin(np.clip(y, 0, 1) * np.pi)
        p[:, 2] += np.where(p[:, 2] > 0, .04 * np.exp(-((y - .68) / .18) ** 2), 0)
        return p
    R.mesh('torso', lambda: geo.rounded_box(.5, .5, .5, .22, 7, shape=torso_shape))
    def shoe_shape(p):
        p = p.copy(); z = p[:, 2] + .5
        p[:, 1] *= np.where(p[:, 1] > 0, 1 - .55 * np.clip((z - .45) / .55, 0, 1), 1)
        p[:, 0] *= 1 - .25 * np.clip((z - .75) / .25, 0, 1) - .15 * np.clip((.2 - z) / .2, 0, 1)
        return p
    R.mesh('shoe', lambda: geo.rounded_box(.5, .5, .5, .2, 5, shape=shoe_shape))

# ---------------- helpers
def box(cx, cy, cz, sx, sy, sz, mat, P=None, key='box'):
    m = chain(T(cx, cy, cz), S(sx, sy, sz))
    return (key, m if P is None else P @ m, mat)

def seg_cap(a, b, r, mat, P=None, r2=None, key='cyl'):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = np.linalg.norm(d); y = d / max(L, 1e-6)
    x = norm(np.cross(y, (0, 0, 1) if abs(y[2]) < .9 else (1, 0, 0))); z = np.cross(x, y)
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = x, y, z
    r2 = r if r2 is None else r2
    out = [(key, chain(T(*a), R, S(max(r, r2), L, max(r, r2))), mat), ('sph', chain(T(*a), S(r)), mat), ('sph', chain(T(*b), S(r2)), mat)]
    if r2 != r:
        out[0] = ('taper%d' % int(round(r2 / r * 100)), chain(T(*a), R, S(r, L, r)), mat)
    if P is not None: out = [(k, P @ mm, mt) for k, mm, mt in out]
    return out

def frame_of(fwd, up=(0, 1, 0)):
    f = norm(np.asarray(fwd, float)); u0 = np.asarray(up, float)
    if abs(np.dot(f, norm(u0))) > .98: u0 = np.array([1., 0, 0]) if abs(f[0]) < .9 else np.array([0, 0, 1.])
    r = norm(np.cross(u0, f)); u = np.cross(f, r)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = r, u, f; return m

def frame_y(ydir, zhint):
    y = norm(np.asarray(ydir, float)); z = np.asarray(zhint, float); z = z - y * np.dot(z, y)
    if np.linalg.norm(z) < 1e-4: z = np.cross(y, (1, 0, 0))
    z = norm(z); x = np.cross(y, z); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, y, z; return m

def ik(a, target, l1, l2, hint):
    a, target, hint = map(lambda v: np.asarray(v, float), (a, target, hint))
    d = target - a; D = np.linalg.norm(d); D = np.clip(D, abs(l1 - l2) + 1e-3, l1 + l2 - 1e-4)
    f = d / max(np.linalg.norm(d), 1e-6)
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = np.sqrt(max(l1 * l1 - x * x, 0))
    side = hint - a; side = side - f * np.dot(side, f); side = norm(side)
    return a + f * x + side * h, a + f * D

def W(P, p):
    return (P @ np.r_[np.asarray(p, float), 1.0])[:3]

# ---------------- person
L_UP, L_FORE, L_THIGH, L_SHIN = .29, .265, .44, .43
STAND = dict(lean=0.0, turn=0.0, side=0.0, head=(0, 0), handR=(.22, -.32, .06), handL=(-.22, -.32, .06), elbowR=(.5, .1, -.3), elbowL=(-.5, .1, -.3),
             footR=(.11, -.87, .02), footL=(-.11, -.87, .02), kneeR=(.12, -.4, .6), kneeL=(-.12, -.4, .6), toeR=(0, 0, 1), toeL=(0, 0, 1),
             palmR=(-1, 0, 0), palmL=(1, 0, 0), gripR=.25, gripL=.25, eyes=1.0, brow=0.0, mouth=0.0, look=(0, 0))

def pose_mix(a, b, u):
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k, b.get(k)), b.get(k, a.get(k))
        if isinstance(va, (tuple, list, np.ndarray)): out[k] = tuple(np.asarray(va, float) * (1 - u) + np.asarray(vb, float) * u)
        elif isinstance(va, (int, float)): out[k] = va * (1 - u) + vb * u
        else: out[k] = vb if u > .5 else va
    return out

def P_(base=None, **k):
    d = dict(STAND if base is None else base); d.update(k); return d

def hand_items(wr, fdir, palm, grip, side):
    Fm = frame_y(fdir, palm)  # y along forearm, z = palm normal
    Fm[:3, 3] = wr
    it = [('rbox', Fm @ chain(T(0, .045, 0), S(.082, .095, .032)), M['skin'])]
    gk = np.clip(grip, 0, 1)
    knuckle = Fm @ T(0, .092, 0)
    Fg = knuckle @ Rx(gk * 1.5)
    it.append(('rbox', Fg @ chain(T(0, .036, 0), S(.078, .075, .026)), M['skin']))
    Ft = Fm @ chain(T(-side * .036, .02, .012), Rz(side * (.75 - .25 * gk)), Rx(gk * .6))
    it.append(('cyl', Ft @ S(.013, .062, .013), M['skin'])); it.append(('sph', Ft @ chain(T(0, .062, 0), S(.014)), M['skin']))
    return it

def person(P, pose, shirt=None, trousers=None, hair=None, skin=None):
    """P: root at pelvis (+z forward, +y up). pose: see STAND."""
    ms = M['shirt'] if shirt is None else shirt; mt = M['trousers'] if trousers is None else trousers
    mh = M['hair'] if hair is None else hair; mk = M['skin'] if skin is None else skin
    p = dict(STAND); p.update(pose)
    it = []
    B = P @ chain(Ry(p['turn']), Rz(p['side']), Rx(p['lean']))
    # pelvis / abdomen / chest
    it.append(('rbox', P @ chain(T(0, -.02, 0), S(.34, .2, .23)), mt))
    it.append(('rbox', B @ chain(T(0, .03, 0), S(.33, .08, .22)), M['belt']))
    it.append(('torso', B @ chain(T(0, .29, 0), S(.4, .5, .25)), ms))
    # lanyard + badge
    it.append(('box', B @ chain(T(0, .43, .125), Rx(.25), S(.09, .006, .004)), M['lanyard']))
    it.append(('rbox2', B @ chain(T(0, .27, .13), Rx(-.05), S(.06, .085, .008)), M['badge']))
    # neck + head
    it.append(('cyl', B @ chain(T(0, .48, -.005), S(.052, .14, .052)), mk))
    it.append(('rbox', B @ chain(T(0, .515, .0), S(.17, .05, .13)), ms))  # collar
    hy, hp = p['head']
    H = B @ chain(T(0, .6, .005), Ry(hy), Rx(hp), T(0, .112, .012))
    it.append(('head', H, mk))
    it.append(('hairM', H, mh))
    op = float(np.clip(p['eyes'], 0, 1.35)); lx, ly = p['look']; br = p['brow']
    for sx in (1, -1):
        sp = HEADPTS['eye%d' % sx]; E = H @ T(sp[0], sp[1], sp[2] - .0085)
        it.append(('sph', E @ S(.0135), M['eyeW']))
        it.append(('sph', E @ chain(Ry(lx * .35), Rx(-ly * .3), T(0, 0, .0105), S(.0068, .0072, .0035)), M['iris']))
        a = -0.22 + (1.0 - op) * 1.75 if op <= 1 else -0.22 - (op - 1) * 1.4
        it.append(('lid', E @ chain(Rx(a), S(.0125)), mk))
        it.append(('lid', E @ chain(Rx(np.pi - .35 - .15 * max(op - 1, 0)), S(.0122)), mk))  # lower lid
        bp = HEADPTS['brow%d' % sx]
        it.append(('rbox2', H @ chain(T(bp[0], bp[1] + .004 * br, bp[2] + .004), Rz(sx * (.16 * br - .06)), S(.03, .0055, .01)), mh))
        ep = (sx * .083, .002, -.012)
        it.append(('sph', H @ chain(T(*ep), Ry(sx * .2), S(.012, .026, .017)), mk))
    mo = p['mouth']; mp = HEADPTS['mouth']
    it.append(('sph', H @ chain(T(mp[0], mp[1] - .002 * mo, mp[2] - .006), S(.017 + .003 * mo, .0018 + .011 * mo, .008)), M['black']))
    # arms
    for side, k in ((1, 'R'), (-1, 'L')):
        sh = W(B, (side * .2, .455, -.01))
        it.append(('sph', chain(T(*sh), S(.068, .062, .07)), ms))
        tgt = W(P, p['hand' + k]); hint = W(P, p['elbow' + k])
        el, wr = ik(sh, tgt, L_UP, L_FORE, hint)
        it += seg_cap(sh, el, .053, ms, r2=.047)
        mid = el + (wr - el) * .38
        it += seg_cap(el, mid, .05, ms)
        it += seg_cap(mid, wr, .039, mk, r2=.032)
        palm = P[:3, :3] @ np.asarray(p['palm' + k], float)
        it += hand_items(wr, wr - el, palm, p['grip' + k], side)
    # legs
    for side, k in ((1, 'R'), (-1, 'L')):
        hip = W(P, (side * .095, -.05, 0)); ft = W(P, p['foot' + k]); kh = W(P, p['knee' + k])
        kn, an = ik(hip, ft, L_THIGH, L_SHIN, kh)
        it += seg_cap(hip, kn, .078, mt, r2=.062)
        it += seg_cap(kn, an, .06, mt, r2=.048)
        toe = norm(P[:3, :3] @ np.asarray(p['toe' + k], float))
        shin_dir = norm(kn - an)
        F = frame_of(toe, up=shin_dir); F[:3, 3] = an
        it.append(('shoe', F @ chain(T(0, -.045, .05), S(.1, .085, .27)), M['shoe']))
        it.append(('rbox2', F @ chain(T(0, -.083, .05), S(.104, .018, .274)), M['sole']))
    return it

def register_tapers(R, ratios=(89, 84, 80, 82, 79, 81)):
    for q in ratios:
        R.mesh('taper%d' % q, (lambda q=q: geo.cylinder(1, 1, 20, r2=q / 100)))

# ---------------- office
ROOM = dict(x0=-7.5, x1=7.5, z0=-6.0, z1=6.0, h=2.85)
DESKS = [(-1.4, .55, 0.0), (1.6, .55, 0.0), (-4.4, .55, 0.0), (4.6, .55, 0.0),
         (-1.4, -2.6, np.pi), (1.6, -2.6, np.pi), (-4.4, -2.6, np.pi), (4.6, -2.6, np.pi)]
HERO = 0  # desk index
DESK_W, DESK_D, DESK_H = 1.5, .75, .74
COLS = [(-3.0, -1.0), (3.0, -1.0), (-6.2, 3.2), (6.2, 3.2)]
LIGHTS = [(-3.0, -2.5), (0.1, -2.5), (3.2, -2.5), (-3.0, 1.3), (0.1, 1.3), (3.2, 1.3), (-1.5, 4.4), (2.0, 4.4)]
DOOR = dict(x=4.2, w=1.0, h=2.15)

def desk_items(D, mats=None, legs=True):
    """D: desk frame (origin at floor under the desk centre, +z = sitting side)."""
    it = [('rbox2', D @ chain(T(0, DESK_H - .02, 0), S(DESK_W, .04, DESK_D)), M['wood'])]
    if legs:
        for sx in (1, -1):
            for sz in (1, -1):
                it.append(('cyl', D @ chain(T(sx * (DESK_W / 2 - .07), 0, sz * (DESK_D / 2 - .07)), S(.025, DESK_H - .04, .025)), M['metal']))
        it.append(('box', D @ chain(T(0, .45, -DESK_D / 2 + .05), S(DESK_W - .2, .42, .015)), M['metal']))
    return it

def desk_leg_world(D, sx=-1, sz=1):
    return W(D, (sx * (DESK_W / 2 - .07), .3, sz * (DESK_D / 2 - .07)))

def chair_items(C, back=.0):
    it = [('rbox', C @ chain(T(0, .47, 0), S(.5, .08, .48)), M['mesh']),
          ('rbox', C @ chain(T(0, .85, .24), Rx(back - .12), S(.46, .55, .06)), M['mesh']),
          ('cyl', C @ chain(T(0, .1, 0), S(.03, .35, .03)), M['steel'])]
    for i in range(5):
        a = i * 2 * np.pi / 5
        e = np.array([np.sin(a) * .3, .07, np.cos(a) * .3])
        it.append(('box', C @ chain(T(*(e / 2 + [0, .035, 0])), Ry(a), S(.04, .03, .3)), M['black']))
        it.append(('sph', C @ chain(T(*(e - [0, .035, 0])), S(.035)), M['black']))
    return it

def monitor_items(Mo, on=True, mat=None):
    """Mo: monitor body frame (origin at screen centre, +z towards the viewer)."""
    return [('rbox2', Mo @ S(.62, .38, .03), M['black']),
            ('quad', Mo @ chain(T(0, .01, .0155), S(.59, .335, 1)), (mat or M['screen']) if on else M['screenOff'])]

def monitor_stand(D, x=0, z=-.18):
    return [('box', D @ chain(T(x, DESK_H + .005, z), S(.22, .012, .16)), M['black']), ('box', D @ chain(T(x, DESK_H + .2, z - .04), S(.05, .38, .025)), M['black'])]

def mug_items(Mm, mat):
    return [('mug', Mm @ S(.042, .1, .042), mat), ('tube', Mm @ chain(T(.05, .05, 0), Rx(np.pi / 2), S(.025, .01, .025)), mat),
            ('cyl', Mm @ chain(T(0, .085, 0), S(.038, .005, .038)), M['soil'])]

def plant_items(Mp):
    it = [('mug', Mp @ S(.07, .14, .07), M['pot'])]
    rng = np.random.default_rng(3)
    for i in range(9):
        a = i * 2.4; tilt = .5 + .3 * rng.random()
        it.append(('sph', Mp @ chain(T(0, .14, 0), Ry(a), Rx(tilt), T(0, .12, 0), S(.035, .12, .012)), M['plant']))
    return it

def keyboard_items(K):
    return [('rbox2', K @ S(.44, .02, .14), M['plastic']), ('rbox2', K @ chain(T(.32, 0, .01), S(.06, .025, .1)), M['plastic'])]

def ceiling_items(broken=()):
    r = ROOM; it = []
    it.append(('box', chain(T(0, r['h'] + .02, 0), S(r['x1'] - r['x0'], .04, r['z1'] - r['z0'])), M['ceil']))
    return it

def room_items(win_broken=(), exterior_wall=True):
    r = ROOM; it = []
    it.append(('box', chain(T(0, -.05, 0), S(r['x1'] - r['x0'] + .4, .1, r['z1'] - r['z0'] + .4)), M['carpet']))
    it += ceiling_items()
    # side walls
    for x in (r['x0'] - .1, r['x1'] + .1):
        it.append(('box', chain(T(x, r['h'] / 2, 0), S(.2, r['h'] + .1, r['z1'] - r['z0'])), M['wall']))
    # back wall (z1) with door opening
    d = DOOR; zb = r['z1'] + .1
    it.append(('box', chain(T((r['x0'] + d['x'] - d['w'] / 2) / 2, r['h'] / 2, zb), S(d['x'] - d['w'] / 2 - r['x0'], r['h'], .2)), M['wall']))
    it.append(('box', chain(T((r['x1'] + d['x'] + d['w'] / 2) / 2, r['h'] / 2, zb), S(r['x1'] - d['x'] - d['w'] / 2, r['h'], .2)), M['wall']))
    it.append(('box', chain(T(d['x'], (r['h'] + d['h']) / 2, zb), S(d['w'], r['h'] - d['h'], .2)), M['wall']))
    for sx in (-1, 1):
        it.append(('box', chain(T(d['x'] + sx * (d['w'] / 2 + .03), d['h'] / 2, zb), S(.06, d['h'], .24)), M['doorM']))
    it.append(('box', chain(T(d['x'], d['h'] + .03, zb), S(d['w'] + .12, .06, .24)), M['doorM']))
    it.append(('rbox2', chain(T(d['x'], d['h'] + .22, zb - .11), S(.38, .14, .03)), M['exitG']))
    # corridor beyond the door
    it.append(('box', chain(T(d['x'], r['h'] / 2, zb + 2.4), S(3.0, r['h'], .2)), M['wall']))
    it.append(('box', chain(T(d['x'], -.05, zb + 1.2), S(3.0, .1, 2.4)), M['concrete']))
    it.append(('box', chain(T(d['x'], r['h'] + .02, zb + 1.2), S(3.0, .04, 2.4)), M['ceil']))
    # columns
    for cx, cz in COLS:
        it.append(('rbox2', chain(T(cx, r['h'] / 2, cz), S(.55, r['h'], .55)), M['concrete']))
    # window wall (z0): sill, mullions, glass panes
    z = r['z0']
    it.append(('box', chain(T(0, .05, z), S(r['x1'] - r['x0'], .1, .12)), M['mullion']))
    it.append(('box', chain(T(0, r['h'] - .12, z), S(r['x1'] - r['x0'], .24, .14)), M['mullion']))
    xs = np.arange(r['x0'], r['x1'] + .01, 1.5)
    for x in xs:
        it.append(('box', chain(T(x, r['h'] / 2, z), S(.07, r['h'], .16)), M['mullion']))
    for i, x in enumerate(xs[:-1]):
        if i in win_broken: continue
        it.append(('quad', chain(T(x + .75, r['h'] / 2, z), Ry(np.pi), S(1.43, r['h'] - .3, 1)), M['glass']))
    return it

def pane_center(i):
    r = ROOM; return np.array([r['x0'] + 1.5 * i + .75, r['h'] / 2, r['z0']])

# ---------------- outside: tower facade around our floor, skyline, ground
FLOOR_Y = 160.0
def tower_items():
    r = ROOM; it = []; z = r['z0'] - .12
    mt = M['tower']
    it.append(('box', chain(T(0, -FLOOR_Y / 2 - .3, z - 1), S(44, FLOOR_Y - .6, 2)), mt))   # below our floor
    it.append(('box', chain(T(0, 3.25 + 24, z - 1), S(44, 48, 2)), mt))                    # above
    for sx in (-1, 1):
        it.append(('box', chain(T(sx * (22 - (22 - 7.6) / 2), 1.5, z - 1), S(22 - 7.6, 3.6, 2)), mt))
    it.append(('box', chain(T(0, 51.3, z + 15), S(44, .6, 34)), M['concrete']))  # roof
    for sx in (-1, 1):   # side faces, full height, so the tower reads as a solid block from any angle
        it.append(('box', chain(T(sx * 22, -54.5, z + 15), S(1.0, 211, 34)), mt))
    it.append(('box', chain(T(0, -54.5, z + 32), S(44, 211, 1.0)), mt))
    return it

def skyline(seed=11):
    rng = np.random.default_rng(seed); it = []
    mats = [M['tower'], M['towerB'], M['towerC']]
    for i in range(130):
        a = rng.uniform(-1.35, 1.35); d = rng.uniform(150, 1600)
        x, zz = np.sin(a) * d, -abs(np.cos(a)) * d - 30
        r = rng.random()
        h = rng.uniform(25, 110) if r < .6 else rng.uniform(120, 200) if r < .85 else rng.uniform(210, 330)
        if d < 230: h = min(h, 130)
        w, dp = rng.uniform(20, 50), rng.uniform(20, 50)
        it.append(('box', chain(T(x, -FLOOR_Y + h / 2, zz), Ry(rng.uniform(-.3, .3)), S(w, h, dp)), mats[i % 3]))
        if h > 200 and rng.random() < .6:   # crown / spire on the tall ones
            it.append(('box', chain(T(x, -FLOOR_Y + h + 6, zz), S(w * .6, 12, dp * .6)), mats[(i + 1) % 3]))
            it.append(('cyl', chain(T(x, -FLOOR_Y + h + 12 + 15, zz), S(.6, 30, .6)), M['steel']))
    it.append(('ground', chain(T(0, -FLOOR_Y, -600), S(3000, 1, 2000)), M['city']))
    return it

# ---------------- stairwell + lift lobby (separate set, origin at the lobby floor)
def lobby_items():
    it = []
    it.append(('box', chain(T(0, -.05, 0), S(6, .1, 6)), M['concrete']))
    it.append(('box', chain(T(0, 2.9, 0), S(6, .1, 6)), M['concrete']))
    it.append(('box', chain(T(-3, 1.45, 0), S(.2, 2.9, 6)), M['wall']))
    it.append(('box', chain(T(0, 1.45, -3), S(6, 2.9, .2)), M['wall']))
    # lift doors on the left wall
    for zc in (-1.4, .4):
        it.append(('box', chain(T(-2.88, 1.1, zc), S(.06, 2.2, 1.3)), M['steel']))
        it.append(('box', chain(T(-2.84, 1.1, zc), S(.02, 2.2, .01)), M['black']))
        it.append(('box', chain(T(-2.86, 2.32, zc), S(.06, .12, 1.42)), M['doorM']))
    # stair door + stairs going down on the far wall
    it.append(('box', chain(T(1.2, 1.1, -2.86), S(1.1, 2.2, .06)), M['black']))
    it.append(('rbox2', chain(T(1.2, 2.45, -2.88), S(.4, .15, .03)), M['exitG']))
    return it

def stairs_items():
    """Flight going down along -z from the landing at y=0, z=0."""
    it = [('box', chain(T(0, -.1, .8), S(2.6, .2, 1.6)), M['stairC'])]
    for i in range(12):
        it.append(('box', chain(T(-.65, -.17 * (i + 1) - .05, -.28 * i - .14), S(1.25, .2, .3)), M['stairC']))
    it.append(('box', chain(T(.1, -1.0, -1.6), S(.2, 4, 4.5)), M['concrete']))
    it.append(('box', chain(T(-1.35, 0, -1.2), S(.2, 6, 6)), M['wall']))
    for i in range(0, 13, 2):
        y = -.17 * i + .85; z = -.28 * i
        it.append(('cyl', chain(T(-.05, y - .85, z), S(.015, .85, .015)), M['rail']))
    it += seg_cap((-.05, .86, .2), (-.05, .86 - .17 * 12, -.28 * 12), .025, M['rail'])
    return it
