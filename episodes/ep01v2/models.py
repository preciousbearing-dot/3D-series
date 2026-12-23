"""Episode 1 remake (v2) assets: bridge, car (with interior + movable side window), 'You' character, props."""
import numpy as np
from engine3d import geo
from engine3d.gl import Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm

# ---------- palette (night river, sodium lamps, signal orange hero)
CAR_RED = (.52, .05, .04)
M = dict(
    car=Mat(CAR_RED, .16, wrap=.15), carDark=Mat((.02, .02, .025), .5), chrome=Mat((.6, .62, .66), .15),
    tyre=Mat((.025, .025, .028), .85), rim=Mat((.16, .17, .19), .35),
    glass=Mat((.03, .045, .055), .03, alpha=.5, shadow=False), glassTint=Mat((.06, .1, .12), .05, alpha=.5, shadow=False),
    head=Mat((1, .95, .85), .2, emis=(9, 8.2, 6.5)), tail=Mat((.4, .02, .02), .3, emis=(5, .25, .15)),
    seat=Mat((.06, .06, .07), .8), dash=Mat((.05, .05, .06), .7), dashGlow=Mat((.1, .4, .6), .4, emis=(.2, .8, 1.3)),
    concrete=Mat((.30, .30, .31), .9, wrap=.2), asphalt=Mat((.08, .08, .085), .95), rail=Mat((.55, .56, .58), .35),
    lamp=Mat((1, .7, .35), .3, emis=(18, 9, 3.2), shadow=False), pole=Mat((.12, .12, .13), .5),
    bank=Mat((.02, .022, .022), 1.0), facade=Mat((.035, .04, .05), .3, pat=13, patP=(1.3, .3, 1.5, 3.1), pat2=(.015, .015, .02)), tree=Mat((.015, .03, .022), 1.0),
    skin=Mat((.42, .25, .16), .55, wrap=.45, skin=True), hair=Mat((.03, .025, .025), .7), hoodie=Mat((.95, .38, .06), .75, wrap=.4),
    jeans=Mat((.16, .28, .52), .8, wrap=.3), shoe=Mat((.9, .9, .88), .6), eyeW=Mat((.95, .95, .95), .3), eyeB=Mat((.01, .01, .01), .2),
    belt=Mat((.3, .3, .33), .55), trim=Mat((.16, .14, .13), .75), carpet=Mat((.035, .035, .04), .95), metalDk=Mat((.25, .26, .28), .35),
    cabinSurf=Mat((.25, .4, .42), .02, emis=(.02, .05, .055), alpha=.35, shadow=False),
    cabinWater=Mat((.03, .09, .1), .04, emis=(.006, .02, .022), alpha=.5, shadow=False), buckle=Mat((.7, .72, .75), .2),
    phone=Mat((.02, .02, .025), .3), arrow=Mat((1, .45, .08), .4, emis=(4, 1.3, .15), shadow=False),
    tool=Mat((.95, .3, .05), .4), splash=Mat((.6, .74, .8), .04, emis=(.015, .022, .026), alpha=.5, shadow=False), bubble=Mat((.7, .88, .92), .03, emis=(.03, .06, .07), alpha=.32, shadow=False),
    ray=Mat((.3, .6, .6), 1, emis=(.16, .34, .32), alpha=.1, unlit=True, shadow=False),
    shard=Mat((.55, .7, .78), .02, emis=(.06, .08, .09), alpha=.6, shadow=False),
    city=Mat((1, .75, .4), 1, emis=(3.2, 2.0, .9), unlit=True, shadow=False),
    cityB=Mat((.6, .8, 1), 1, emis=(2.5, 3.2, 4.5), unlit=True, shadow=False),
)

def _tex(R, key, path, k=1.0):
    import os
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB'), 'f4') / 255.0
    a = np.clip(a ** 2.2 * k * 255, 0, 255).astype('u1')
    return R.texture(key, np.concatenate([a, np.full(a.shape[:2] + (1,), 255, 'u1')], 2))

def register(R):
    import os
    PH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets/3d/polyhaven/')
    M['concrete'] = Mat((1, 1, 1), .85, wrap=.15, tex=_tex(R, 'conc', PH + 'concrete_wall_008/concrete_wall_008_diff_1k.jpg'), pat=12, patP=(.25, .75, 1, 1))
    M['asphalt'] = Mat((1, 1, 1), .8, tex=_tex(R, 'asph', PH + 'asphalt_02/asphalt_02_diff_1k.jpg'), pat=12, patP=(.3, .45, 1, 1))
    R.mesh('sphHi', lambda: geo.sphere(1, 48, 32))
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1))
    R.mesh('rbox', lambda: geo.rounded_box(.5, .5, .5, .12, 4))
    R.mesh('sph', lambda: geo.sphere(1, 28, 18))
    R.mesh('sphLo', lambda: geo.sphere(1, 10, 7))
    R.mesh('cyl', lambda: geo.cylinder(1, 1, 28))
    R.mesh('cylT', lambda: geo.cylinder(1, 1, 28, r2=.8))    # tapered limb segment (top radius 80%)
    R.mesh('cone', lambda: geo.cylinder(1, 1, 16, r2=0.001))
    R.mesh('cap', lambda: geo.capsule(1, 1, 18, 12))
    R.mesh('tor', lambda: geo.torus(1, .12, 40, 10))
    R.mesh('quad', lambda: geo.quad_xy(1, 1))
    R.mesh('arrow', lambda: geo.arrow(1, .07, .3, .17))
    R.mesh('ground', lambda: geo.plane(1, 1, 8, 8))
    # car body: lower body with sloped hood/trunk via shape fn
    def body_shape(p):
        p = p.copy(); z, y = p[:, 2], p[:, 1]
        top = y > 0
        hood = np.clip((z - 0.95) / 1.2, 0, 1)    # front slope
        trunk = np.clip((-z - 1.55) / .6, 0, 1)
        p[:, 1] = np.where(top, y - hood * .17 - trunk * .07, y)
        p[:, 0] *= 1 - 0.06 * np.clip((np.abs(z) - 1.6) / .55, 0, 1)
        return p
    R.mesh('carBody', lambda: geo.rounded_box(.9, .3, 2.15, .16, 7, shape=body_shape))
    R.mesh('wheel', lambda: geo.transform(geo.cylinder(.33, .24, 28), chain(Rz(np.pi / 2), T(0, -.12, 0))))

# ---------- small helpers
def box(cx, cy, cz, sx, sy, sz, mat, P=None, key='rbox'):
    m = chain(T(cx, cy, cz), S(sx, sy, sz))
    return (key, m if P is None else P @ m, mat)

def seg_cap(a, b, r, mat, P=None):
    """capsule from point a to point b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = np.linalg.norm(d)
    y = d / max(L, 1e-6)
    x = norm(np.cross(y, (0, 0, 1) if abs(y[2]) < .9 else (1, 0, 0))); z = np.cross(x, y)
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = x, y, z
    m = chain(T(*a), R, S(r, 1, r), S(1, 1, 1))
    # capsule mesh: sphere radius 1 with top hemisphere offset by 1 (h=1); scale y to L but keep caps round:
    # build via two spheres + cylinder instead for exact radius
    out = [('cyl', chain(T(*a), R, S(r, L, r)), mat), ('sph', chain(T(*a), S(r)), mat), ('sph', chain(T(*b), S(r)), mat)]
    if P is not None: out = [(k, P @ mm, mt) for k, mm, mt in out]
    return out

def seg_box(a, b, w, d, mat, P=None, up=(0, 0, 1)):
    a, b = np.asarray(a, float), np.asarray(b, float)
    y = b - a; L = np.linalg.norm(y); y = y / max(L, 1e-6)
    x = norm(np.cross(y, np.asarray(up, float))); 
    if not np.isfinite(x).all() or np.linalg.norm(x) < .5: x = norm(np.cross(y, (1, 0, 0)))
    z = np.cross(x, y)
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = x, y, z
    m = chain(T(*((a + b) / 2)), R, S(w, L, d))
    return ('rbox', m if P is None else P @ m, mat)

def frame_of(fwd, up=(0, 1, 0)):
    f = norm(np.asarray(fwd, float)); r = norm(np.cross(np.asarray(up, float), f)); u = np.cross(f, r)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = r, u, f; return m

# ---------- bridge + world
def world(t, lamps=True, bridge=True, broken=True):
    it = []; L = []
    # far banks and city
    it.append(('ground', chain(T(0, .4, -70), S(600, 1, 60)), M['bank']))
    it.append(('ground', chain(T(0, .25, 75), S(600, 1, 50)), M['bank']))
    rng = np.random.default_rng(3)
    for i in range(46):
        x = rng.uniform(-160, 160); z = rng.uniform(-125, -66)
        w = rng.uniform(8, 18); d = rng.uniform(8, 14); h = rng.uniform(8, 24) * (1 + 1.2 * (abs(x) < 60) * rng.random())
        it.append(('box', chain(T(x, h / 2 + .4, z), S(w, h, d)), M['facade']))
    # dark tree line on near bank
    trees = []
    for i in range(70):
        x = rng.uniform(-120, 120); z = rng.uniform(26, 40)
        trees.append((x, .3, z, rng.uniform(2.5, 5.5), 1, 1, 1, 1))
    if bridge:
        it += bridge_items(broken)
        if lamps:
            for x in (-18, -6, 6, 18):
                it.append(('cyl', chain(T(x, 8.4, -7.6), S(.06, 4.6, .06)), M['pole']))
                it.append(('box', chain(T(x + .35, 13.0, -7.6), S(.8, .08, .12)), M['pole']))
                it.append(('sph', chain(T(x + .7, 12.9, -7.6), S(.16, .09, .14)), M['lamp']))
                L.append(dict(pos=(x + .7, 12.6, -7.6), col=(5.5, 2.9, 1.1), radius=7))
    return it, L

def bridge_items(broken=True):
    it = []
    it.append(('box', chain(T(0, 7.7, -9), S(220, .7, 3.4)), M['concrete']))      # deck
    it.append(('box', chain(T(0, 8.07, -9), S(220, .06, 3.2)), M['asphalt']))
    it.append(('box', chain(T(0, 7.15, -9), S(220, .5, 2.6)), M['concrete']))     # girder
    for x in (-44, -20, 20, 44):
        it.append(('box', chain(T(x, 3.6, -9), S(2.2, 7.4, 2.6)), M['concrete']))
    # guardrail on the river-facing (+z) edge with a broken gap near x=0
    posts = []
    for x in np.arange(-60, 60.1, 2.0):
        if broken and abs(x) < 2.5: continue
        posts.append((x, 8.55, -7.45, 1, 1, 1, 1, 1))
    it.append(('box', S(.12, .9, .12), M['rail'], np.array(posts, 'f4')))
    for sgn in (-1, 1):
        it.append(('box', chain(T(sgn * 31.5, 8.95, -7.45), S(57, .12, .08)), M['rail']))
    if broken:  # bent rail ends hanging toward the river
        it.append(('box', chain(T(1.9, 8.75, -7.1), Ry(.6), Rz(-.35), S(1.4, .1, .07)), M['rail']))
        it.append(('box', chain(T(-1.8, 8.6, -6.9), Ry(-.8), Rz(.5), S(1.6, .1, .07)), M['rail']))
    else:
        it.append(('box', chain(T(0, 8.95, -7.45), S(6, .12, .08)), M['rail']))
    return it

# ---------- car
CAR = dict(sill=1.02, waterline=.82)

def car_items(P, window_drop=0.0, wind_crack=None, interior=True, lights_on=1.0, headlight_under=False, belt=1.0, door_open=0.0, cut_left=False, door_cut=False, glass_hi=False, cabin_water=None, side_glass=None):
    """P = car root matrix (local: forward +z, up +y, wheels touch y=0). Driver sits at +x."""
    it = []
    # lower tub: solid nose and tail, hollow cabin (floor at y .36) so the seated driver's legs fit
    it.append(box(0, .5, 1.555, 1.8, .36, 1.19, M['car'], P))
    it.append(box(0, .5, -1.885, 1.8, .36, .53, M['car'], P))
    it.append(box(0, .34, -.33, 1.8, .05, 2.58, M['car'], P, 'box'))
    it.append(('rbox', P @ chain(T(0, .76, 1.56), Rx(np.radians(4)), S(1.78, .3, 1.24)), M['car']))  # hood
    it.append(box(0, .79, -1.9, 1.76, .26, .62, M['car'], P))                 # trunk
    for sx in (1, -1):
        if (sx < 0 and cut_left): continue
        if sx > 0 and door_cut:
            it.append(box(.86, .66, -.87, .12, .72, 1.5, M['car'], P)); continue   # rear door stays shut; only the front door opens
        it.append(box(sx * .86, .66, -.33, .12, .72, 2.58, M['car'], P))      # door walls, sill to beltline
    it.append(box(0, .375, -.33, 1.6, .02, 2.5, M['carpet'], P, 'box'))       # cabin carpet
    # bumpers / dark lower trim
    it.append(box(0, .38, 2.12, 1.72, .2, .2, M['carDark'], P))
    it.append(box(0, .38, -2.12, 1.72, .2, .2, M['carDark'], P))
    # wheels
    for x in (.86, -.86):
        for z in (1.35, -1.35):
            it.append(('wheel', P @ T(x, .33, z), M['tyre']))
            it.append(('cyl', P @ chain(T(x + np.sign(x) * .005, .33, z), Rz(np.pi / 2), S(.2, .25, .2), T(0, -.5, 0)), M['rim']))
    # cabin frame
    roofY = 1.5
    it.append(box(0, roofY, -.3, 1.56, .08, 1.5, M['car'], P))
    for x in (.79, -.79):
        sx = np.sign(x)
        if cut_left and x < 0: continue
        # A pillar: from (x, 1.02, .95) to (x*.96, roofY, .42)
        it.append(seg_box((x, .98, 1.0), (x * .95, roofY - .02, .4), .07, .07, M['car'], P))   # A
        it.append(seg_box((x, .98, -.12), (x * .95, roofY - .02, -.12), .07, .09, M['car'], P))  # B
        it.append(seg_box((x, .98, -1.62), (x * .95, roofY - .02, -1.0), .07, .2, M['car'], P))  # C
        it.append(box(x * .995, .99, -.3, .06, .05, 2.6, M['carDark'], P))  # beltline trim
        # door seams + handles
        if not (door_cut and x > 0): it.append(box(x * 1.002 + sx * .006, .66, .93, .012, .62, .012, M['carDark'], P, 'box'))
        it.append(box(x * 1.002 + sx * .006, .66, -.14, .012, .62, .012, M['carDark'], P, 'box'))
        it.append(box(x * 1.002 + sx * .006, .66, -1.2, .012, .55, .012, M['carDark'], P, 'box'))
        if not (door_cut and x > 0): it.append(box(x + sx * .14, .86, .1, .03, .035, .2, M['chrome'], P))
        it.append(box(x + sx * .14, .86, -.95, .03, .035, .2, M['chrome'], P))
        # mirrors
        it.append(box(x + sx * .18, 1.08, .88, .14, .1, .1, M['car'], P))
    # lights
    hl = M['head'].but(emis=tuple(np.array(M['head'].emis) * lights_on))
    for x in (.6, -.6):
        it.append(box(x, .66, 2.14, .34, .1, .06, hl, P))
        it.append(box(x, .74, -2.14, .3, .08, .05, M['tail'], P))
    # glass
    g = M['glass']
    it.append(('quad', P @ chain(T(0, 1.24, .7), Rx(-np.radians(54)), S(1.52, .64, 1)), wind_crack if wind_crack is not None else g, None, .5))
    it.append(('quad', P @ chain(T(0, 1.24, -1.31), Rx(np.radians(48)), S(1.46, .62, 1)), g, None, .5))
    for x in (.8, -.8):
        if cut_left and x < 0: continue
        if door_cut and x > 0:
            it.append(('quad', P @ chain(T(x * .985, 1.235, -.65), Ry(np.pi / 2), S(.95, .46, 1)), g, None, .3)); continue
        drop = window_drop if x > 0 else 0.0
        # front side window (slides down into the door); side_glass = cracked material, or False once shattered
        gg = side_glass if (x > 0 and side_glass is not None and side_glass is not False) else g
        if x > 0 and side_glass is False: drop = 1.5
        it.append(('quad', P @ chain(T(x * .985, 1.235 - drop * .46, .38), Ry(np.pi / 2 * np.sign(x)), S(1.0, .46, 1)), gg, None, .3))
        it.append(('quad', P @ chain(T(x * .985, 1.235, -.65), Ry(np.pi / 2 * np.sign(x)), S(.95, .46, 1)), g, None, .3))
    if interior:
        it += interior_items(P, belt, cut_left, door_cut)
    if cabin_water is not None and cabin_water > .38:
        h = min(cabin_water, 1.48) - .36
        it.append(box(0, .36 + h / 2, -.33, 1.58, h, 2.5, M['cabinWater'], P, 'box'))
        it.append(box(0, .36 + h - .004, -.33, 1.57, .008, 2.49, M['cabinSurf'], P, 'box'))   # bright surface sheet
    return it

def interior_items(P, belt=1.0, cut_left=False, door_cut=False):
    it = []
    for x in (.42, -.42):
        if x < 0 and cut_left: continue                                       # cutaway: passenger seat removed
        it.append(box(x, .48, -.25, .52, .16, .55, M['seat'], P))             # cushion
        it.append(box(x, .405, -.25, .4, .06, .42, M['carDark'], P, 'box'))     # seat base to the floor
        it.append(box(x, .93, -.56, .5, .8, .14, M['seat'], P))               # back
        it.append(box(x, 1.38, -.55, .26, .14, .1, M['seat'], P))             # headrest
        it.append(box(x, 1.29, -.55, .03, .06, .02, M['chrome'], P, 'box'))
    it.append(box(0, .52, -1.3, 1.5, .32, .55, M['seat'], P))                 # rear bench
    it.append(box(0, .92, -1.52, 1.5, .62, .14, M['seat'], P))
    it.append(box(0, .94, .78, 1.56, .22, .44, M['dash'], P))                 # dashboard
    it.append(box(0, .78, .86, 1.5, .2, .3, M['dash'], P))                    # lower dash over the footwell
    it.append(box(.42, 1.0, .64, .3, .06, .02, M['dashGlow'], P, 'box'))       # instrument cluster
    it.append(box(-.05, .98, .66, .22, .12, .02, M['dashGlow'].but(emis=(.6, .9, 1.3)), P, 'box'))  # centre screen
    for x in (-.55, -.2, .2, .62):
        it.append(box(x, 1.02, .57, .12, .04, .02, M['carDark'], P, 'box'))  # air vents
    it.append(box(-.42, .86, .58, .4, .1, .02, M['trim'], P, 'box'))          # glovebox
    # centre console, gear lever, handbrake
    it.append(box(0, .5, .3, .24, .26, .9, M['trim'], P))
    it += seg_cap((0, .64, .42), (0, .8, .46), .012, M['chrome'], P)
    it.append(('sph', P @ chain(T(0, .82, .46), S(.035)), M['carDark']))
    it.append(seg_box((.0, .64, -.02), (0, .7, .16), .04, .03, M['carDark'], P))
    # pedals
    for x, w in ((.5, .07), (.36, .11)):
        it.append(('box', P @ chain(T(x, .48, .86), Rx(np.radians(-25)), S(w, .1, .02)), M['metalDk']))
    # door inner trim with armrest and handle
    for sx in (1, -1):
        if sx < 0 and cut_left: continue
        if sx > 0 and door_cut:   # front door is open: its trim swings with it (door_panel); rear trim stays
            it.append(box(sx * .795, .72, -.85, .02, .52, 1.36, M['trim'], P, 'box')); continue
        it.append(box(sx * .795, .72, -.33, .02, .52, 2.4, M['trim'], P, 'box'))
        it.append(box(sx * .77, .82, .1, .05, .04, .5, M['trim'], P))
        it.append(box(sx * .785, .92, .32, .02, .03, .1, M['chrome'], P, 'box'))
    # rear-view mirror and sun visors
    it.append(box(0, 1.38, .42, .24, .07, .03, M['carDark'], P))
    # steering wheel (driver at +x)
    it.append(('tor', P @ chain(T(.42, 1.06, .36), Rx(np.radians(62)), S(.18)), M['dash']))
    it.append(seg_box((.42, 1.06, .36), (.42, .96, .62), .05, .05, M['dash'], P))
    it.append(('cyl', P @ chain(T(.42, 1.06, .36), Rx(np.radians(62 - 90)), S(.05, .02, .05)), M['chrome']))
    return it

def belt_items(P, chest_a, chest_b, lap, belt=1.0):
    """belt=1 buckled, 0 retracted to the pillar."""
    it = []
    anchor = np.array([.72, 1.28, -.18]); buck = np.array([.16, .62, -.1])
    if belt > 0:
        a = anchor
        c = buck * belt + anchor * (1 - belt)
        it += seg_cap(a, np.asarray(chest_a) * belt + anchor * (1 - belt), .025, M['belt'], P)
        it += seg_cap(np.asarray(chest_a) * belt + anchor * (1 - belt), c, .025, M['belt'], P)
        it += seg_cap(c, np.asarray(lap) * belt + anchor * (1 - belt), .025, M['belt'], P)
        it.append(box(*c, .06, .04, .09, M['buckle'], P))
    else:
        it += seg_cap(anchor, anchor + np.array([0, -.25, 0]), .025, M['belt'], P)
    it.append(box(*buck, .05, .1, .06, M['seat'], P))
    return it

# ---------- the 'You' character (2-bone IK limbs)
def ik(a, target, l1, l2, hint):
    a, target, hint = map(lambda v: np.asarray(v, float), (a, target, hint))
    d = target - a; D = np.linalg.norm(d); D = min(D, l1 + l2 - 1e-4)
    f = d / max(np.linalg.norm(d), 1e-6)
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = np.sqrt(max(l1 * l1 - x * x, 0))
    side = hint - a; side = side - f * np.dot(side, f); side = norm(side)
    return a + f * x + side * h, a + f * D

def person(P, pose):
    """pose: dict with keys in body-local coords (meters). Root at pelvis center, +z forward, +y up.
    keys: lean (rad), turn, head (yaw,pitch), hands L/R targets, elbows hints, knees/feet targets, eyes ('open','wide','shut'), look (x,y)."""
    it = []
    lean, turn = pose.get('lean', 0.0), pose.get('turn', 0.0)
    B = P @ chain(Ry(turn), Rx(lean))
    # torso (hoodie) as tapered rounded box
    it.append(('rbox', B @ chain(T(0, .27, 0), S(.42, .56, .26)), M['hoodie']))
    it.append(('sph', B @ chain(T(0, .5, -.09), S(.17, .1, .09)), M['hoodie']))  # hood bunch
    it.append(('cyl', B @ chain(T(0, .53, 0), S(.06, .1, .06)), M['skin']))
    # head
    hy, hp = pose.get('head', (0, 0))
    H = B @ chain(T(0, .74, .01), Ry(hy), Rx(hp))
    it.append(('sph', H @ S(.17, .185, .17), M['skin']))
    it.append(('sph', H @ chain(T(0, .045, -.02), S(.178, .16, .175)), M['hair']))
    it.append(('sph', H @ chain(T(.165, -.01, 0), S(.03, .045, .03)), M['skin']))
    it.append(('sph', H @ chain(T(-.165, -.01, 0), S(.03, .045, .03)), M['skin']))
    eyes = pose.get('eyes', 'open'); lx, ly = pose.get('look', (0, 0))
    for sx in (1, -1):
        ex = sx * .062
        if eyes == 'shut':
            it.append(('box', H @ chain(T(ex, .0, .158), Rx(-.15), S(.05, .008, .01)), M['eyeB']))
        else:
            sc = 1.25 if eyes == 'wide' else 1.0
            it.append(('sph', H @ chain(T(ex, .0, .145), S(.036 * sc, .046 * sc, .03)), M['eyeW']))
            it.append(('sph', H @ chain(T(ex + lx * .012, ly * .012, .17), S(.019, .025, .012)), M['eyeB']))
        br = pose.get('brow', 0.0)  # + worried (inner up)
        it.append(('box', H @ chain(T(ex, .075 + (.01 if eyes == 'wide' else 0), .158), Rz(-sx * br), S(.055, .012, .012)), M['hair']))
    mouth = pose.get('mouth', 0.0)
    it.append(('sph', H @ chain(T(0, -.085, .152), S(.035, .008 + .03 * mouth, .015)), M['eyeB']))
    # arms
    for side, key in ((1, 'R'), (-1, 'L')):
        sh = np.array([side * .25, .45, 0])
        tgt = pose.get('hand' + key, (side * .3, .05, .15))
        hint = pose.get('elbow' + key, (side * .5, .1, -.2))
        Wsh = (B @ np.r_[sh, 1])[:3]
        Wt = (P @ np.r_[tgt, 1])[:3]; Wh = (P @ np.r_[hint, 1])[:3]
        el, wr = ik(Wsh, Wt, .3, .29, Wh)
        it += seg_cap(Wsh, el, .062, M['hoodie'])
        it += seg_cap(el, wr, .055, M['hoodie'])
        it.append(('sph', chain(T(*wr), S(.065, .06, .065)), M['skin']))
    # legs
    for side, key in ((1, 'R'), (-1, 'L')):
        hip = np.array([side * .11, -.02, 0])
        ft = pose.get('foot' + key, (side * .14, -.45, .45))
        kn = pose.get('knee' + key, (side * .18, .1, .8))
        Wh = (P @ np.r_[hip, 1])[:3]; Wf = (P @ np.r_[ft, 1])[:3]; Wk = (P @ np.r_[kn, 1])[:3]
        k, a = ik(Wh, Wf, .4, .4, Wk)
        it += seg_cap(Wh, k, .085, M['jeans'])
        it += seg_cap(k, a, .07, M['jeans'])
        fdir = norm((P[:3, :3] @ np.array(pose.get('toe', (0, 0, 1)), float)))
        F = frame_of(fdir); F[:3, 3] = a + np.array([0, -.04, 0]) + fdir * .06
        it.append(('rbox', F @ S(.13, .1, .26), M['shoe']))
    it.append(('rbox', B @ chain(T(0, -.02, 0), S(.36, .2, .26)), M['jeans']))
    return it

SEATED = dict(lean=-.1, handR=(.13, .52, .5), handL=(-.13, .52, .5), elbowR=(.35, -.2, .25), elbowL=(-.35, -.2, .25),
              footR=(.15, -.21, .6), footL=(-.15, -.21, .6), kneeR=(.17, .5, .6), kneeL=(-.17, .5, .6))

def phone_items(Mph, screen_tex, glow=1.0):
    it = [('rbox', Mph @ S(.075, .15, .012), M['phone'])]
    if screen_tex is not None:
        it.append(('quad', Mph @ chain(T(0, 0, .0075), S(.066, .138, 1)), Mat((1, 1, 1), .3, emis=(glow * 1.6,) * 3, tex=screen_tex, unlit=True, shadow=False)))
    return it

def window_breaker(Mt):
    it = [('rbox', Mt @ S(.08, .26, .08), M['tool'].but(emis=(.5, .12, .0))), ('cone', Mt @ chain(T(0, .13, 0), S(.035, .07, .035)), M['chrome'])]
    return it

DRIVER = (.42, .58, -.12)
def driver_root(P):
    return P @ chain(T(*DRIVER), S(.8))
