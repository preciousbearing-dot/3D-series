"""Round-2 stills for Episode 1 in real Blender. Usage: python ep01_stills.py <shot> <out.png> [w h samples]"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bl, car, hero, river
from mathutils import Matrix, Vector as V, Euler
shot = sys.argv[1]; out = sys.argv[2]
W, H, S = (int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (540, 960, 128)

def T(loc, yaw=0, pitch=0, roll=0):
    return Matrix.Translation(loc) @ Euler((roll, pitch, yaw), 'XYZ').to_matrix().to_4x4()

SEAT = Matrix.Translation((-.3, .38, .45)) @ Matrix.Scale(.88, 4) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
def driver(root, pose):
    return hero.build('Hero', root.matrix_world @ SEAT, pose)

SCARED = dict(brow=.9, mouth=.35, lids=1.15)
def hide(l): l.visible_glossy = False; l.visible_transmission = False; l.visible_diffuse = True; return l
def cam_light(root, k=14):   # soft dash/phone fill so the face reads through the glass
    return hide(bl.light('AREA', root.matrix_world @ V((.25, .2, 1.2)), k, (.6, .8, 1.0), size=.5, target=root.matrix_world @ V((-.3, .38, 1.1))))

def foam(center, r0=1.6, r1=3.2, name='foam'):
    """broken white foam ring on the water around a floating object"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (.8, .82, .8, 1); b.inputs['Roughness'].default_value = .6
    g = N.new('ShaderNodeNewGeometry'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 22; nz.inputs['Detail'].default_value = 10
    L.new(g.outputs['Position'], nz.inputs['Vector'])
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'DISTANCE'; sub.inputs[1].default_value = (*center[:2], 0); L.new(g.outputs['Position'], sub.inputs[0])
    rmp = N.new('ShaderNodeMapRange'); rmp.inputs['From Min'].default_value = r0 * .6; rmp.inputs['From Max'].default_value = r1
    rmp.inputs['To Min'].default_value = .12; rmp.inputs['To Max'].default_value = -.3; L.new(sub.outputs['Value'], rmp.inputs['Value'])
    ad = N.new('ShaderNodeMath'); L.new(nz.outputs['Fac'], ad.inputs[0]); L.new(rmp.outputs['Result'], ad.inputs[1])
    cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = .62; cr.inputs['From Max'].default_value = .78; L.new(ad.outputs[0], cr.inputs['Value'])
    L.new(cr.outputs['Result'], b.inputs['Alpha'])
    bl.prim('plane', name, loc=(center[0], center[1], .012), scale=(r1, r1, 1), m=m)

def bubbles(n, box_lo, box_hi, rmin=.01, rmax=.05, seed=2):
    R = random.Random(seed); m = bl.mat('bubble', (1, 1, 1), .0, trans=1.0, ior=1.0 / 1.333)
    for i in range(n):
        p = [R.uniform(a, b) for a, b in zip(box_lo, box_hi)]; r = R.uniform(rmin, rmax) * (R.random() ** 2 * 2 + .3)
        bl.prim('ico', f'bub{i}', loc=p, scale=(r, r, r * .8), m=m, subdivisions=2)

def splash(center, n=70, seed=4, up=.9, rad=.8):
    R = random.Random(seed); m = bl.mat('drop', (.95, .97, 1), .05, trans=.15, ior=1.333)
    for i in range(n):
        a = R.uniform(0, 2 * math.pi); d = R.uniform(.2, rad); z = R.uniform(.02, up) * (1 - d / rad * .6)
        r = R.uniform(.003, .009); p = (center[0] + math.cos(a) * d, center[1] + math.sin(a) * d, center[2] + z)
        o = bl.prim('ico', f'drop{i}', loc=p, scale=(r, r, r * R.uniform(1, 2.2)), m=m, subdivisions=2)

def arrow(name, tail, head, r=.06, m=None):
    d = (V(head) - V(tail)); L_ = d.length; dn = d.normalized()
    body = bl.prim('cyl', name + 'b', loc=V(tail) + dn * (L_ - .22) / 2, scale=(r, r, (L_ - .22) / 2), m=m)
    body.rotation_euler = dn.to_track_quat('Z', 'Y').to_euler()
    tip = bl.prim('cone', name + 't', loc=V(head) - dn * .11, scale=(r * 2.4, r * 2.4, .11), m=m, vertices=32)
    tip.rotation_euler = dn.to_track_quat('Z', 'Y').to_euler()

if shot == 'bridge':           # the car tips off the torn railing, nose first
    cam = (17.0, -6.5, 1.3); tgt = (7.2, .4, 5.0)
    river.scene(S, W, H, hdr_rot=river.hdr_aim(cam, tgt, .58))
    root, M = car.build('Car', T((7.6, .4, 4.6), yaw=math.radians(8), pitch=math.radians(55), roll=math.radians(-10)))
    driver(root, hero.P(hero.SEATED, look=(0, .4), head=(0, math.radians(-12), 0), **SCARED))
    cam_light(root, 10)
    steel = bpy.data.materials['steel']
    R = random.Random(7)
    for i in range(5):   # rail fragments falling with the car
        p = V((R.uniform(5.5, 8.5), R.uniform(-2, 2), R.uniform(4.0, 7.5)))
        o = bl.tube(f'frag{i}', [p, p + V((R.uniform(-.4, .4), R.uniform(-.6, .6), R.uniform(-.3, .3)))], .04, steel)
    bl.camera(cam, tgt, lens=30)

elif shot == 'floating':        # it floats... for now
    cpos = (15.0, 4.0); cam = (21.5, 9.6, 1.0); tgt = (14.6, 3.4, 1.15)
    river.scene(S, W, H, ripple=cpos, hdr_rot=river.hdr_aim(cam, tgt))
    root, M = car.build('Car', T((cpos[0], cpos[1], -.42), yaw=math.radians(28), pitch=math.radians(5)))
    driver(root, hero.P(hero.SEATED, look=(.6, .1), head=(math.radians(25), 0, 0), **SCARED))
    cam_light(root); foam(cpos)
    bl.camera(cam, tgt, lens=30)

elif shot == 'phone':           # inside: water at the seats, he reaches for his phone (trap #1)
    cpos = (15.0, 4.0)
    root_mw = T((cpos[0], cpos[1], -.42), yaw=math.radians(28), pitch=math.radians(5))
    cam = root_mw @ V((.55, -.36, 1.16)); tgt = root_mw @ V((-.3, .4, 1.0))
    river.scene(S, W, H, ripple=cpos, hdr_rot=river.hdr_aim(cam, tgt))
    root, M = car.build('Car', root_mw)
    pose = hero.P(hero.SEATED, look=(-.3, -.5), head=(math.radians(-15), math.radians(-14), 0), brow=.7, mouth=.2, lids=1.1,
                  handR=(.08, .3, .58), elbowR=(.24, .18, .26), curlR=.5)
    h = driver(root, pose)
    hl_ = bl.prim('cube', 'headliner', scale=(.75, .64, .012), m=bl.mat('headliner', (.42, .4, .38), .9, sheen=.3)); hl_.matrix_world = root_mw @ Matrix.Translation((-.18, 0, 1.37)) @ Matrix.Diagonal((.75, .64, .012, 1))
    phone_mw = root.matrix_world @ SEAT @ T((.06, .33, .64), yaw=math.pi, roll=math.radians(-12))
    ph = bl.prim('cube', 'phone', scale=(.035, .004, .07), m=bl.mat('phoneB', (.02, .02, .025), .3)); ph.matrix_world = phone_mw @ Matrix.Diagonal((.035, .004, .07, 1))
    sc_ = bl.prim('cube', 'screen', scale=(.032, .001, .066), m=bl.mat('screen', (.1, .2, .3), .2, emit=(.55, .75, 1.0), emit_k=6))
    sc_.matrix_world = phone_mw @ Matrix.Translation((0, .0045, 0)) @ Matrix.Diagonal((.032, .001, .066, 1))
    hide(bl.light('AREA', phone_mw @ V((0, .05, 0)), 3, (.6, .78, 1.0), size=.12, target=root.matrix_world @ SEAT @ V((0, .1, .74))))
    hide(bl.light('AREA', root_mw @ V((.1, -.3, 1.35)), 8, (1, .8, .6), size=.4, target=root_mw @ V((-.3, .38, 1.1))))
    bl.camera(cam, tgt, lens=26, fstop=2.4)

elif shot == 'door':            # trap #2: the door. Water pressure pins it shut
    cpos = (15.0, 4.0)
    root_mw = T((cpos[0], cpos[1], -.8), yaw=math.radians(28), pitch=math.radians(5))
    cam = root_mw @ V((3.0, 4.2, 1.85)); tgt = root_mw @ V((-.2, .5, .7))
    river.scene(S, W, H, ripple=cpos, hdr_rot=river.hdr_aim(cam, tgt), density=.07, scatter=.02, moon_k=.25)
    root, M = car.build('Car', root_mw)
    driver(root, hero.P(hero.SEATED, look=(.8, 0), head=(math.radians(60), 0, 0), handL=(-.05, .55, .5), elbowL=(-.25, .3, .3), curlL=.2, **SCARED))
    cam_light(root, 10)
    red = bl.mat('pressure', (.85, .04, .03), .3, coat=.6, emit=(1, .08, .04), emit_k=.35)
    for i, (x, z) in enumerate([(.6, .9), (.05, .92), (-.5, .9), (.35, .55), (-.25, .55)]):
        p = root_mw @ V((x, 1.6, z)); q = root_mw @ V((x, .97, z)); arrow(f'pa{i}', p, q, .07, red)
    bl.camera(cam, tgt, lens=30)

elif shot == 'window':          # the way out: the side window, before the water reaches it
    cpos = (15.0, 4.0)
    root_mw = T((cpos[0], cpos[1], -.62), yaw=math.radians(28), pitch=math.radians(5))
    cam = root_mw @ V((.9, 2.6, 1.55)); tgt = root_mw @ V((-.25, .7, 1.12))
    river.scene(S, W, H, ripple=cpos, hdr_rot=river.hdr_aim(cam, tgt))
    root, M = car.build('Car', root_mw)
    driver(root, hero.P(hero.SEATED, look=(.7, .2), head=(math.radians(70), math.radians(8), 0), brow=.5, mouth=0, lids=1.0,
                        handL=(-.1, .62, .78), elbowL=(-.3, .35, .45), curlL=.15))
    cam_light(root, 10)
    mk = bl.mat('wayout', (.3, 1.0, .45), .3, emit=(.3, 1.0, .45), emit_k=2)
    fr = [root_mw @ V(p) for p in ((-.18, .85, .95), (.86, .85, .95), (.42, .72, 1.36), (-.17, .69, 1.39), (-.18, .85, .95))]
    fo = bl.tube('frame', fr, .014, mk); [setattr(p, 'handle_left_type', 'VECTOR') or setattr(p, 'handle_right_type', 'VECTOR') for p in fo.data.splines[0].bezier_points]
    arrow('out', root_mw @ V((.15, .95, 1.42)), root_mw @ V((.0, 1.2, 1.95)), .02, mk)
    bl.camera(cam, tgt, lens=30)

elif shot == 'underwater':      # below: headlights cut the murk, the cabin floods
    cam = (13.0, 10.2, -5.4); tgt = (15.6, 4.3, -3.4)
    river.scene(S, W, H, hdr_rot=river.hdr_aim(cam, tgt), density=.09, scatter=.12, moon_k=1.2); bpy.context.scene.view_settings.exposure = 1.0
    root_mw = T((15.0, 4.0, -3.6), yaw=math.radians(28), pitch=math.radians(32))
    root, M = car.build('Car', root_mw)
    driver(root, hero.P(hero.SEATED, look=(.4, .6), head=(math.radians(20), math.radians(15), 0), mouth=0, brow=.8, lids=1.15))
    for s in (-1, 1):
        bl.light('SPOT', root_mw @ V((2.3, s * .5, .66)), 6000, (1, .93, .8), size=.05, target=root_mw @ V((8, s * 1.0, .2)), spot=34, name=f'hb{s}')
    cam_light(root, 6)
    bubbles(220, (13.6, 3.0, -3.2), (16.4, 5.2, -.3))
    bl.camera(cam, tgt, lens=22)

elif shot == 'swim':            # out the window and swim. Head up, away from the car
    hp = (17.2, 7.2); cam = (18.55, 8.45, .8); tgt = (17.2, 7.15, .05)
    river.scene(S, W, H, ripple=hp, hdr_rot=river.hdr_aim(cam, tgt))
    root, M = car.build('Car', T((14.4, 3.6, -1.15), yaw=math.radians(28), pitch=math.radians(14)))
    heading = math.atan2(cam[1] - hp[1], cam[0] - hp[0]) + math.radians(22)
    swim = Matrix.Translation((hp[0], hp[1], -.2)) @ Matrix.Rotation(heading - math.pi / 2, 4, 'Z') @ Matrix.Rotation(-math.radians(78), 4, 'X')
    pose = hero.P(hero.STAND, head=(0, math.radians(88), 0), look=(.3, .2), brow=.6, mouth=.25, lids=1.1,
                  handR=(.2, -.2, .95), elbowR=(.3, -.3, .62), curlR=.1, handL=(-.22, .42, .72), elbowL=(-.28, .25, .45), curlL=.2,
                  footR=(.1, -.12, -.85), kneeR=(.1, -.02, -.45), footL=(-.1, .14, -.82), kneeL=(-.1, .1, -.44))
    hero.build('Hero', swim @ Matrix.Scale(.88, 4), pose)
    splash(swim @ V((.2, -.1, 1.0)), 14, up=.3, rad=.25)
    foam(hp, .4, 1.4, 'foamH'); foam((14.4, 3.6), 1.6, 2.6)
    bl.light('AREA', (hp[0] + 1.5, hp[1] + 2, 2.0), 30, (.7, .82, 1.0), size=2, target=(hp[0], hp[1], .4))
    bl.camera(cam, tgt, lens=30)
if out.endswith('.npz'):
    import export; export.export(out)
else:
    bl.render(out)
