"""Small helpers for building Blender scenes from code (bpy as a Python module, Blender 5.x). Z is up."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def col(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c

def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob); return ob

def lin(c): return tuple((x / 12.92) if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def mat(name, color=(.8, .8, .8), rough=.5, metal=0.0, emit=None, emit_k=0.0, trans=0.0, ior=1.45, alpha=1.0, coat=0.0, sss=0.0, sheen=0.0, spec=.5):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['Alpha'].default_value = alpha
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Specular IOR Level'].default_value = spec
    if sss: b.inputs['Subsurface Radius'].default_value = (1.0, .35, .2); b.inputs['Subsurface Scale'].default_value = .03
    if emit is not None: b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = emit_k
    return m

def setmat(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m); return ob

def smooth(ob, angle=None):
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def mesh_from(name, verts, faces, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    return link(bpy.data.objects.new(name, me), coll)

def prim(kind, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), m=None, coll=None, sub=0, **kw):
    fn = dict(sphere=bpy.ops.mesh.primitive_uv_sphere_add, ico=bpy.ops.mesh.primitive_ico_sphere_add, cube=bpy.ops.mesh.primitive_cube_add,
              cyl=bpy.ops.mesh.primitive_cylinder_add, cone=bpy.ops.mesh.primitive_cone_add, torus=bpy.ops.mesh.primitive_torus_add,
              plane=bpy.ops.mesh.primitive_plane_add)[kind]
    if kind == 'sphere': kw.setdefault('segments', 48); kw.setdefault('ring_count', 24)
    if kind == 'cyl': kw.setdefault('vertices', 40)
    fn(location=loc, rotation=rot, **kw); ob = bpy.context.object; ob.name = name; ob.scale = scale
    if coll:
        for c in ob.users_collection: c.objects.unlink(ob)
        coll.objects.link(ob)
    if m: setmat(ob, m)
    if kind not in ('cube', 'plane'): smooth(ob)
    if sub: subsurf(ob, sub)
    return ob

def subsurf(ob, lv=2):
    md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = lv; md.render_levels = lv; return md

def bevel(ob, w=.03, seg=3):
    md = ob.modifiers.new('bev', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'; return md

def tube(name, pts, radius, m=None, coll=None, taper=None, res=12):
    """smooth tube along points (bezier), constant or tapered radius"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = res // 3
    cu.use_fill_caps = True; cu.resolution_u = 16
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    if taper:
        for bp, r in zip(sp.bezier_points, taper): bp.radius = r
    ob = link(bpy.data.objects.new(name, cu), coll)
    if m: cu.materials.append(m)
    return ob

def parent(child, par, keep=True):
    mw = child.matrix_world.copy(); child.parent = par
    if keep: child.matrix_world = mw
    return child

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), coll=None):
    e = bpy.data.objects.new(name, None); e.location = loc; e.rotation_euler = rot; return link(e, coll)

def look_at(ob, target, roll=0.0):
    d = Vector(target) - ob.location; q = d.to_track_quat('-Z', 'Y'); ob.rotation_euler = q.to_euler()
    if roll: ob.rotation_euler.rotate_axis('Z', roll)

def camera(loc, target, lens=35, fstop=None, focus=None, roll=0.0, name='Cam'):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36
    ob = link(bpy.data.objects.new(name, cd)); ob.location = loc; look_at(ob, target, roll)
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = ob; return ob

def light(kind, loc, energy, color=(1, 1, 1), size=1.0, target=None, spot=None, name=None):
    ld = bpy.data.lights.new(name or kind, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA': ld.size = size
    elif kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot); ld.spot_blend = .4
    ob = link(bpy.data.objects.new(name or kind, ld)); ob.location = loc; ob.visible_camera = False
    if target is not None: look_at(ob, target)
    return ob

def render_setup(w=540, h=960, samples=96, exposure=0.0, look='AgX - Punchy', clamp=8.0):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
    sc.cycles.max_bounces = 8; sc.cycles.glossy_bounces = 4; sc.cycles.transmission_bounces = 8; sc.cycles.volume_bounces = 1
    sc.cycles.sample_clamp_indirect = clamp; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = look
    except Exception: pass
    sc.view_settings.exposure = exposure
    sc.render.film_transparent = False
    return sc

def world(color=(.01, .012, .02), strength=1.0, vol=None):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength
    return w

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
