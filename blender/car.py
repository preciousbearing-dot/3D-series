"""Stylised compact sedan built from lofted superellipse sections (no clicking in Blender).
Local frame: +x forward, +y left, z up, ground at z=0. build(name, mw, opts) returns the root empty."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix
import bl

L2 = 2.2           # half length
WB = 1.38          # wheel centre x
WR = .33           # wheel radius
def mats(paint=(.78, .05, .04)):
    return dict(paint=bl.mat('paint', paint, .32, coat=1.0), glass=bl.mat('glass', (.75, .82, .85), .02, trans=1.0, ior=1.5),
                trim=bl.mat('trim', (.03, .03, .035), .45), chrome=bl.mat('chrome', (.9, .9, .92), .12, metal=1.0),
                tyre=bl.mat('tyre', (.035, .035, .038), .75), rim=bl.mat('rim', (.62, .63, .66), .25, metal=1.0),
                head=bl.mat('headL', (1, .97, .9), .1, emit=(1, .95, .85), emit_k=25.0), tail=bl.mat('tailL', (.6, .02, .02), .2, emit=(1, .05, .03), emit_k=8.0),
                interior=bl.mat('interior', (.06, .06, .065), .7), seat=bl.mat('seatM', (.1, .09, .09), .8, sheen=.4),
                dials=bl.mat('dials', (.2, .5, .8), .3, emit=(.3, .7, 1.0), emit_k=3.0), plate=bl.mat('plate', (.9, .88, .8), .4))

def zt(x):   # top of the lower body (hood, belt, trunk)
    if x > 1.0: return .86 - .12 * ((x - 1.0) / 1.2) ** 1.6
    if x < -1.45: return .93 - .1 * ((-1.45 - x) / .75) ** 1.4
    return .9 + .03 * (1.0 - x) / 2.45
def zb(x): return .26 + .08 * max(0.0, abs(x) - 1.85) / .35
def hw(x): return .88 * max(.05, (1 - (abs(x) / (L2 + .04)) ** 10)) ** .5

def se(a, n=4.0):  # superellipse unit point
    c, s = math.cos(a), math.sin(a)
    return math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(s) ** (2 / n), s)

def loft_body(name, coll):
    NX, NA = 64, 48; verts = []; faces = []
    xs = [-L2 + 2 * L2 * (i / (NX - 1)) for i in range(NX)]
    for x in xs:
        w = hw(x); t, b = zt(x), zb(x); mid = (t + b) / 2; h = (t - b) / 2
        endk = max(0.0, (abs(x) - (L2 - .25)) / .25)              # round the nose and tail
        h2 = h * (1 - .35 * endk ** 2)
        for j in range(NA):
            cy, cz = se(2 * math.pi * j / NA, 3.2 if endk < .5 else 2.6)
            verts.append((x, w * cy, mid + h2 * cz + (h - h2) * .3))
    for i in range(NX - 1):
        for j in range(NA):
            a = i * NA + j; b_ = i * NA + (j + 1) % NA; faces.append((a, b_, b_ + NA, a + NA))
    c0 = len(verts); verts.append((xs[0] - .01, 0, (zt(xs[0]) + zb(xs[0])) / 2)); c1 = len(verts); verts.append((xs[-1] + .01, 0, (zt(xs[-1]) + zb(xs[-1])) / 2))
    for j in range(NA):
        faces.append((c0, (j + 1) % NA, j)); faces.append((c1, (NX - 1) * NA + j, (NX - 1) * NA + (j + 1) % NA))
    ob = bl.mesh_from(name, verts, faces, coll); bl.smooth(ob); return ob

def greenhouse(name, coll, M):
    """glass cabin: rings from the belt up to the roof; side faces glass, top faces paint."""
    NL, NA = 10, 56; verts = []; faces = []
    def ring(k):
        u = k / (NL - 1); u2 = math.sin(u * math.pi / 2)
        x0 = -1.32 + (-.78 + 1.32) * u2; x1 = 1.0 + (.42 - 1.0) * u; w = .82 - .17 * u ** 1.3; z = .9 + (1.38 - .9) * u
        cx, hx = (x0 + x1) / 2, (x1 - x0) / 2
        return [(cx + hx * se(2 * math.pi * j / NA, 7)[0], w * se(2 * math.pi * j / NA, 7)[1], z) for j in range(NA)]
    rings = [ring(k) for k in range(NL)]
    top = rings[-1]; tx = [p[0] for p in top]; cx0 = (max(tx) + min(tx)) / 2
    for f_, dz in ((.985, .025), (.93, .045), (.8, .058)):   # roof crown, painted
        rings.append([(cx0 + (p[0] - cx0) * f_, p[1] * f_, p[2] + dz) for p in top])
    for r in rings: verts += r
    nr = len(rings); mi = []
    for k in range(nr - 1):
        for j in range(NA):
            a = k * NA + j; b_ = k * NA + (j + 1) % NA; faces.append((a, b_, b_ + NA, a + NA)); mi.append(0 if k < NL - 1 else 1)
    c = len(verts); verts.append((cx0, 0, top[0][2] + .062))
    for j in range(NA):
        a = (nr - 1) * NA + j; faces.append((a, (nr - 1) * NA + (j + 1) % NA, c)); mi.append(1)
    ob = bl.mesh_from(name, verts, faces, coll); bl.smooth(ob)
    ob.data.materials.clear(); ob.data.materials.append(M['glass']); ob.data.materials.append(M['paint'])
    for p_, m_ in zip(ob.data.polygons, mi): p_.material_index = m_
    roof = ob
    pil = []
    for s_ in (-1, 1):
        for a0 in (math.pi / 4, 3 * math.pi / 4):
            ang = a0 if s_ > 0 else -a0
            j = int(round(ang / (2 * math.pi) * NA)) % NA
            pts = [V(ring(k)[j]) for k in (0, NL // 3, 2 * NL // 3, NL - 1)]
            pil.append(bl.tube(name + f'_pil{s_}{j}', pts, .04, M['paint'], coll))
        pil.append(bl.tube(name + f'_B{s_}', [V((-.22, s_ * .815, .92)), V((-.21, s_ * .74, 1.15)), V((-.2, s_ * .66, 1.37))], .032, M['trim'], coll))
    return [ob] + pil

def wheel(name, c, coll, M, steer=0.0):
    t = bl.prim('torus', name + '_tyre', loc=c, rot=(math.pi / 2, 0, steer), m=M['tyre'], coll=coll, major_radius=WR - .07, minor_radius=.085, major_segments=48, minor_segments=16)
    t.scale = (1, 1, 1.25)
    r = bl.prim('cyl', name + '_rim', loc=c, rot=(math.pi / 2, 0, steer), scale=(WR - .11, WR - .11, .09), m=M['rim'], coll=coll)
    hub = bl.prim('cyl', name + '_hub', loc=c, rot=(math.pi / 2, 0, steer), scale=(.06, .06, .1), m=M['chrome'], coll=coll)
    return [t, r, hub]

def build(name, mw, paint=(.78, .05, .04), lights_on=True, coll=None):
    M = mats(paint); root = bl.empty(name, coll=coll); parts = []
    body = loft_body(name + '_body', coll); bl.setmat(body, M['paint'])
    # wheel arches: boolean-cut, then open the cabin floor so we can see inside
    for x in (WB, -WB):
        cut = bl.prim('cyl', name + '_cut', loc=(x, 0, WR), rot=(math.pi / 2, 0, 0), scale=(WR + .07, WR + .07, 1.2), coll=coll)
        md = body.modifiers.new('arch', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
        bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier=md.name); bpy.data.objects.remove(cut)
    bm = bmesh.new(); bm.from_mesh(body.data)
    kill = [f for f in bm.faces if -1.25 < f.calc_center_median().x < .98 and f.normal.z > .55 and abs(f.calc_center_median().y) < .76]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(body.data); bm.free()
    sd = body.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = .03; sd.offset = -1
    parts.append(body)
    parts += greenhouse(name + '_gh', coll, M)
    for x in (WB, -WB):
        for s in (-1, 1): parts += wheel(name + f'_w{x>0}{s}', (x, s * .79, WR), coll, M)
    # wheel-well liners (dark) so arches read
    for x in (WB, -WB):
        lin = bl.prim('cyl', name + '_well', loc=(x, 0, WR), rot=(math.pi / 2, 0, 0), scale=(WR + .065, WR + .065, .78), m=M['trim'], coll=coll)
        parts.append(lin)
    # lamps, grille, bumpers, plate, mirrors, handles, door gaps
    for s in (-1, 1):
        parts.append(bl.prim('sphere', name + f'_hl{s}', loc=(2.06, s * .5, .68), scale=(.07, .15, .06), m=M['head'] if lights_on else M['chrome'], coll=coll))
        parts.append(bl.prim('sphere', name + f'_tl{s}', loc=(-2.07, s * .5, .76), scale=(.06, .15, .055), m=M['tail'], coll=coll))
        mir = bl.prim('sphere', name + f'_mir{s}', loc=(.84, s * .93, .99), scale=(.07, .09, .06), m=M['paint'], coll=coll); parts.append(mir)
        parts.append(bl.tube(name + f'_mst{s}', [V((.88, s * .8, .93)), V((.85, s * .88, .97))], .015, M['trim'], coll))
        for x in (.45, -.65):
            parts.append(bl.prim('cube', name + f'_hdl{s}{x}', loc=(x, s * hw(x) * .985, .8), scale=(.07, .012, .014), m=M['chrome'], coll=coll))
        for x in (1.0, -.2, -1.3):
            parts.append(bl.tube(name + f'_gap{s}{x}', [V((x, s * hw(x) * 1.0, .33)), V((x + .02, s * hw(x) * 1.003, .6)), V((x + .03, s * hw(x) * .985, zt(x) - .04))], .004, M['trim'], coll))
    parts.append(bl.prim('sphere', name + '_grille', loc=(2.13, 0, .52), scale=(.04, .3, .07), m=M['trim'], coll=coll))
    for k in range(3): parts.append(bl.tube(name + f'_gb{k}', [V((2.155, -.26, .48 + .04 * k)), V((2.168, 0, .48 + .04 * k)), V((2.155, .26, .48 + .04 * k))], .006, M['chrome'], coll))
    for sx, nm in ((1, 'F'), (-1, 'R')):
        xb = sx * 2.16
        parts.append(bl.tube(name + '_bump' + nm, [V((xb - sx * .35, -.86, .34)), V((xb - sx * .04, -.62, .34)), V((xb, 0, .34)), V((xb - sx * .04, .62, .34)), V((xb - sx * .35, .86, .34))], .065, M['trim'], coll))
    parts.append(bl.prim('cube', name + '_plate', loc=(-2.2, 0, .55), scale=(.012, .19, .05), m=M['plate'], coll=coll))
    # interior
    for s in (-1, 1):
        parts.append(bl.prim('cube', name + f'_seat{s}', loc=(-.35, s * .38, .55), scale=(.26, .24, .1), m=M['seat'], coll=coll))
        bk = bl.prim('cube', name + f'_back{s}', loc=(-.6, s * .38, .9), rot=(0, -.2, 0), scale=(.08, .23, .34), m=M['seat'], coll=coll); parts.append(bk)
        parts.append(bl.prim('cube', name + f'_rest{s}', loc=(-.66, s * .38, 1.3), rot=(0, -.2, 0), scale=(.06, .13, .08), m=M['seat'], coll=coll))
    parts.append(bl.prim('cube', name + '_rearseat', loc=(-1.05, 0, .6), scale=(.25, .7, .14), m=M['seat'], coll=coll))
    dash = bl.prim('cube', name + '_dash', loc=(.72, 0, .86), scale=(.2, .76, .09), m=M['interior'], coll=coll); parts.append(dash)
    parts.append(bl.prim('cube', name + '_dials', loc=(.53, .38, .9), rot=(0, .9, 0), scale=(.005, .12, .04), m=M['dials'], coll=coll))
    parts.append(bl.prim('cube', name + '_floor', loc=(-.2, 0, .22), scale=(1.15, .78, .02), m=M['interior'], coll=coll))
    sw = bl.prim('torus', name + '_wheel', loc=(.45, .38, 1.0), rot=(0, math.radians(-62), 0), m=M['interior'], coll=coll, major_radius=.17, minor_radius=.018)
    parts.append(sw); parts.append(bl.tube(name + '_column', [V((.48, .38, .98)), V((.62, .38, .9))], .025, M['interior'], coll))
    for p in parts:
        if p.parent is None: p.parent = root
    root.matrix_world = mw
    return root, M
