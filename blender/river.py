"""Night river set for Episode 1 (car off a bridge), all from code.
River runs along x. Bridge crosses along y at x=0, deck top z=DECK. City skyline (Poly Haven HDRI, CC0) downstream at -x.
Water is a box (top face z=0) with a glassy rippled surface and a murky green volume, so the same set works above and below."""
import bpy, math, os
from mathutils import Vector as V
import bl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A3 = ROOT + '/assets/3d/polyhaven/'
DECK = 8.0

def nodes(m):
    nt = m.node_tree; return nt, nt.nodes, nt.links

def hdri_world(name='shanghai_bund', res='4k', strength=1.0, rot=0.0, bg_strength=None):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; env = N.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(f'{A3}{name}/{name}_{res}.hdr')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot
    L.new(tc.outputs['Generated'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], env.inputs['Vector'])
    if bg_strength is None:
        L.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    else:   # lighting strength differs from what the camera sees
        lp = N.new('ShaderNodeLightPath'); bg2 = N.new('ShaderNodeBackground'); mix = N.new('ShaderNodeMixShader')
        L.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
        L.new(env.outputs['Color'], bg2.inputs['Color']); bg2.inputs['Strength'].default_value = bg_strength
        L.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac']); L.new(bg.outputs[0], mix.inputs[1]); L.new(bg2.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], N['World Output'].inputs['Surface'])
    return w

def water_mat(ripple=None, ripple_k=.35, murk=(.18, .42, .38), density=.32, scatter=.035, rough=.06):
    m = bpy.data.materials.new('water'); m.use_nodes = True; nt, N, L = nodes(m)
    b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (1, 1, 1, 1)
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.333; b.inputs['Roughness'].default_value = rough
    tc = N.new('ShaderNodeNewGeometry')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .9; n1.inputs['Detail'].default_value = 6; n1.inputs['Roughness'].default_value = .55
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 7.0; n2.inputs['Detail'].default_value = 3
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 2.5, 1)       # stretched along the current
    L.new(tc.outputs['Position'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], n1.inputs['Vector']); L.new(mp.outputs['Vector'], n2.inputs['Vector'])
    add = N.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = .25
    L.new(n2.outputs['Fac'], add.inputs[0]); L.new(n1.outputs['Fac'], add.inputs[2])
    h = add.outputs[0]
    if ripple:
        cx, cy = ripple
        sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (cx, cy, 0)
        L.new(tc.outputs['Position'], sub.inputs[0])
        ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(sub.outputs[0], ln.inputs[0])
        sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 5.5
        L.new(ln.outputs['Value'], mul.inputs[0]); L.new(mul.outputs[0], sn.inputs[0])
        fall = N.new('ShaderNodeMath'); fall.operation = 'POWER'; fall.inputs[0].default_value = .8; L.new(ln.outputs['Value'], fall.inputs[1])
        rr = N.new('ShaderNodeMath'); rr.operation = 'MULTIPLY'; L.new(sn.outputs[0], rr.inputs[0]); L.new(fall.outputs[0], rr.inputs[1])
        rk = N.new('ShaderNodeMath'); rk.operation = 'MULTIPLY_ADD'; rk.inputs[1].default_value = ripple_k
        L.new(rr.outputs[0], rk.inputs[0]); L.new(h, rk.inputs[2]); h = rk.outputs[0]
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .55; bump.inputs['Distance'].default_value = .06
    L.new(h, bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    lp = N.new('ShaderNodeLightPath'); tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Shadow Ray'], mx.inputs['Fac']); L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    # murky river volume
    ab = N.new('ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value = (*bl.lin(murk), 1); ab.inputs['Density'].default_value = density
    sc = N.new('ShaderNodeVolumeScatter'); sc.inputs['Color'].default_value = (*bl.lin((.55, .75, .68)), 1); sc.inputs['Density'].default_value = scatter
    sc.inputs['Anisotropy'].default_value = .65
    va = N.new('ShaderNodeAddShader'); L.new(ab.outputs[0], va.inputs[0]); L.new(sc.outputs[0], va.inputs[1])
    L.new(va.outputs[0], N['Material Output'].inputs['Volume'])
    return m

def tex_mat(name, asset, res='1k', scale=.25, tint=(1, 1, 1), rough_k=1.0):
    """Poly Haven PBR texture, box-projected in object space."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, N, L = nodes(m); b = N['Principled BSDF']
    tc = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Position'], mp.inputs['Vector'])
    def img(kind, colour):
        im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(f'{A3}{asset}/{asset}_{kind}_{res}.jpg')
        if not colour: im.image.colorspace_settings.name = 'Non-Color'
        im.projection = 'BOX'; im.projection_blend = .25; L.new(mp.outputs['Vector'], im.inputs['Vector']); return im
    d = img('diff', True); mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    L.new(d.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*bl.lin(tint), 1); L.new(mix.outputs['Result'], b.inputs['Base Color'])
    r = img('rough', False); rm = N.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_k
    L.new(r.outputs['Color'], rm.inputs[0]); L.new(rm.outputs[0], b.inputs['Roughness'])
    n = img('nor_gl', False); nm = N.new('ShaderNodeNormalMap'); L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def window_mat(name='windows', lit=(1.0, .72, .42), k=1.6, facade=(.05, .055, .07), cols=2.6, rows=3.4):
    """Facade with a grid of randomly lit windows (brick texture on world x+y, z)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, N, L = nodes(m); b = N['Principled BSDF']
    tc = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Position'], sep.inputs[0])
    ad = N.new('ShaderNodeMath'); L.new(sep.outputs['X'], ad.inputs[0]); L.new(sep.outputs['Y'], ad.inputs[1])
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(ad.outputs[0], cmb.inputs['X']); L.new(sep.outputs['Z'], cmb.inputs['Y'])
    oi = N.new('ShaderNodeObjectInfo'); off = N.new('ShaderNodeVectorMath'); off.operation = 'MULTIPLY_ADD'
    rv = N.new('ShaderNodeVectorMath'); rv.operation = 'SCALE'; rv.inputs[0].default_value = (37.3, 11.9, 0); L.new(oi.outputs['Random'], rv.inputs['Scale'])
    L.new(cmb.outputs[0], off.inputs[0]); off.inputs[1].default_value = (1, 1, 1); L.new(rv.outputs[0], off.inputs[2])
    br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = cols; br.inputs['Row Height'].default_value = rows
    br.inputs['Mortar Size'].default_value = .75; br.inputs['Bias'].default_value = -.62
    br.inputs['Color1'].default_value = (*bl.lin(lit), 1); br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    L.new(off.outputs[0], br.inputs['Vector'])
    hue = N.new('ShaderNodeHueSaturation'); L.new(br.outputs['Color'], hue.inputs['Color'])
    hm = N.new('ShaderNodeMath'); hm.operation = 'MULTIPLY_ADD'; hm.inputs[1].default_value = .12; hm.inputs[2].default_value = .44
    L.new(oi.outputs['Random'], hm.inputs[0]); L.new(hm.outputs[0], hue.inputs['Hue'])
    L.new(hue.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = k
    b.inputs['Base Color'].default_value = (*bl.lin(facade), 1); b.inputs['Roughness'].default_value = .35
    return m

def city(seed=3):
    import random; R = random.Random(seed); roofm = bl.mat('roofdk', (.03, .03, .04), .7)
    Ws = [window_mat('winWarm', (1.0, .72, .42), 1.5, (.05, .05, .06), 2.6, 3.4), window_mat('winCool', (.75, .85, 1.0), 1.4, (.04, .05, .07), 1.8, 3.6),
          window_mat('winOffice', (.95, .95, .88), 1.2, (.06, .06, .07), 1.4, 3.8)]
    Ws[1].node_tree.nodes['Brick Texture'].inputs['Bias'].default_value = -.45
    c = bl.col('city')
    # buildings along both banks, from the bridge downstream (-x) into the distance
    for side in (-1, 1):
        x = -30.0
        while x > -320:
            w = R.uniform(10, 22); d = R.uniform(10, 18); h = R.uniform(14, 60) * (1.4 if x < -80 else 1.0)
            y = side * (62 + d / 2 + R.uniform(0, 40))
            W = R.choice(Ws)
            bl.prim('cube', f'b{side}_{int(x)}', loc=(x - w / 2, y, h / 2 - 1), scale=(w / 2, d / 2, h / 2), m=W, coll=c)
            if R.random() < .4:   # setback crown
                h2 = R.uniform(6, 20); bl.prim('cube', f'bt{side}_{int(x)}', loc=(x - w / 2, y, h + h2 / 2 - 1), scale=(w / 3, d / 3, h2 / 2), m=W, coll=c); h += h2
            bl.prim('cube', f'r{side}_{int(x)}', loc=(x - w / 2, y, h - .7), scale=(w / 2 + .3, d / 2 + .3, .4), m=roofm, coll=c)
            if h > 45:   # aviation light
                bl.prim('sphere', f'av{side}_{int(x)}', loc=(x - w / 2, y, h + .2), scale=(.25, .25, .25), m=bl.mat('avl', (1, .1, .05), .3, emit=(1, .1, .05), emit_k=60), coll=c)
            x -= w + R.uniform(1, 6)
    # embankments
    con = tex_mat('embank', 'concrete_wall_008', scale=.2, tint=(.6, .6, .62))
    for side in (-1, 1):
        bl.prim('cube', f'bank{side}', loc=(-100, side * 47, 0), scale=(220, 3, 3.2), m=con, coll=c)
        for k in range(26):  # promenade lamps on the banks, reflected in the river
            x = 25 - k * 11; z = 4.4
            bl.prim('cyl', f'bp{side}{k}', loc=(x, side * 45.5, 3.2 + .6), scale=(.06, .06, .6), m=bl.mat('pole', (.1, .1, .11), .4, metal=.6), coll=c)
            bl.prim('sphere', f'bl{side}{k}', loc=(x, side * 45.5, z + .05), scale=(.18, .18, .18), m=bl.mat('bulbW', (1, .8, .55), .2, emit=(1, .78, .5), emit_k=40), coll=c)
            if k < 6: bl.light('POINT', (x, side * 45.5, z + .05), 300, (1, .75, .48), size=.2)

def bridge(gap=(-3.0, 3.0), lamp_k=900):
    c = bl.col('bridge'); con = tex_mat('bconc', 'concrete_wall_008', scale=.25, tint=(.72, .7, .68))
    asph = tex_mat('basph', 'asphalt_02', scale=.3, tint=(.55, .55, .56))
    steel = bl.mat('steel', (.32, .34, .36), .35, metal=.8)
    bl.prim('cube', 'deck', loc=(0, 0, DECK - .45), scale=(5.2, 60, .45), m=con, coll=c)
    bl.prim('cube', 'road', loc=(0, 0, DECK + .01), scale=(4.2, 60, .02), m=asph, coll=c)
    for s in (-1, 1):
        bl.prim('cube', f'kerb{s}', loc=(s * 4.6, 0, DECK + .15), scale=(.45, 60, .15), m=con, coll=c)
    # girder under the deck and piers into the river
    bl.prim('cube', 'girder', loc=(0, 0, DECK - 1.6), scale=(3.8, 60, .7), m=con, coll=c)
    for y in (-22, 22):
        bl.prim('cube', f'pier{y}', loc=(0, y, (DECK - 2) / 2 - 7), scale=(3.2, 1.8, (DECK - 2) / 2 + 7), m=con, coll=c)
        bl.prim('cube', f'cap{y}', loc=(0, y, DECK - 2.4), scale=(4.6, 2.2, .35), m=con, coll=c)
    # railings: posts + two rails, with a torn gap where the car went through (+x side)
    for s in (-1, 1):
        ys = [y * 1.5 for y in range(-38, 39)]
        segs = [[]]
        for y in ys:
            if s > 0 and gap[0] < y < gap[1]:
                if segs[-1]: segs.append([])
                continue
            segs[-1].append(y)
            bl.prim('cube', f'post{s}{y}', loc=(s * 4.85, y, DECK + .8), scale=(.05, .05, .5), m=steel, coll=c)
        for sg in segs:
            if len(sg) < 2: continue
            for zr in (1.25, .8):
                bl.tube(f'rail{s}{sg[0]}{zr}', [V((s * 4.85, sg[0], DECK + zr)), V((s * 4.85, sg[-1], DECK + zr))], .045, steel, c)
        if s > 0:   # bent stubs where the rail tore
            for y0, d in ((gap[0], 1), (gap[1], -1)):
                for zr, bend in ((1.25, 1.1), (.8, .8)):
                    bl.tube(f'torn{y0}{zr}', [V((4.85, y0, DECK + zr)), V((5.2, y0 + d * .5, DECK + zr - .1)), V((5.2 + bend, y0 + d * .9, DECK + zr - .5))], .045, steel, c)
        # street lamps
        for k, y in enumerate(range(-50, 51, 12)):
            px = s * 4.9
            bl.tube(f'lp{s}{y}', [V((px, y, DECK + .2)), V((px, y, DECK + 6.4)), V((px - s * .5, y, DECK + 6.9)), V((px - s * 1.3, y, DECK + 6.8))], .09, steel, c)
            bl.prim('cube', f'lh{s}{y}', loc=(px - s * 1.4, y, DECK + 6.75), scale=(.35, .18, .08), m=steel, coll=c)
            bl.prim('cube', f'lb{s}{y}', loc=(px - s * 1.4, y, DECK + 6.66), scale=(.3, .14, .02), m=bl.mat('lampB', (1, .85, .6), .2, emit=(1, .78, .5), emit_k=80), coll=c)
            if abs(y) < 40: bl.light('SPOT', (px - s * 1.4, y, DECK + 6.6), lamp_k, (1, .72, .45), size=.3, target=(px - s * 1.6, y, 0), spot=140, name=f'L{s}{y}')
    return c

def water(ripple=None, size=600, depth=16, **kw):
    m = water_mat(ripple, **kw)
    wb = bl.prim('cube', 'water', loc=(-100, 0, -depth / 2), scale=(size / 2, 46, depth / 2), m=m)
    mud = bl.mat('mud', (.12, .11, .08), .9)
    bl.prim('plane', 'bed', loc=(-100, 0, -depth + .3), scale=(size / 2, 46, 1), m=mud)
    return wb

def hdr_aim(cam, target, u=.6):
    d = V(target) - V(cam); a = math.atan2(d.y, d.x); want = -2 * math.pi * (u - .5)
    return want - a

def scene(samples=128, w=540, h=960, hdr_rot=math.radians(205), ripple=None, moon_k=.08, **wk):
    sc = bl.reset(); bl.render_setup(w, h, samples=samples, exposure=0.0, clamp=6.0)
    sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 256
    hdri_world(strength=.55, rot=hdr_rot, bg_strength=.9)
    water(ripple, **wk); bridge(); city()
    moon = bl.light('SUN', (0, 0, 50), moon_k, (.62, .72, 1.0), name='moon'); moon.rotation_euler = (math.radians(55), 0, math.radians(-30))
    moon.data.angle = math.radians(1.5)
    return sc
