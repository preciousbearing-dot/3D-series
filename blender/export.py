"""Export the current bpy scene to the real-time engine: triangles grouped by material (engine frame: y up),
material params, camera and lights. Blender is used here only as a modelling library, never to render."""
import bpy, json, math, numpy as np
from mathutils import Vector as V

def _mat_info(m):
    d = dict(name=m.name if m else 'none', base=(.8, .8, .8), rough=.5, metal=0.0, emis=(0, 0, 0), trans=0.0)
    if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
        b = m.node_tree.nodes['Principled BSDF']
        d['base'] = tuple(b.inputs['Base Color'].default_value[:3]); d['rough'] = b.inputs['Roughness'].default_value
        d['metal'] = b.inputs['Metallic'].default_value; d['trans'] = b.inputs['Transmission Weight'].default_value
        k = b.inputs['Emission Strength'].default_value; d['emis'] = tuple(c * k for c in b.inputs['Emission Color'].default_value[:3])
        d['coat'] = b.inputs['Coat Weight'].default_value
    return d

def export(path, skip=('water', 'bed', 'foam')):
    dg = bpy.context.evaluated_depsgraph_get(); groups = {}; infos = {}
    for ob in bpy.context.scene.objects:
        if ob.type not in ('MESH', 'CURVE') or any(ob.name.startswith(s) for s in skip): continue
        if ob.hide_render: continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh()
        if me is None or len(me.polygons) == 0: ev.to_mesh_clear(); continue
        me.calc_loop_triangles(); mw = ob.matrix_world; nm = mw.to_3x3().inverted().transposed()
        nl = len(me.loops); ln = np.empty(nl * 3, 'f4'); me.corner_normals.foreach_get('vector', ln) if hasattr(me, 'corner_normals') else None; ln = ln.reshape(-1, 3)
        co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        nt = len(me.loop_triangles); tl = np.empty(nt * 3, 'i4'); me.loop_triangles.foreach_get('loops', tl)
        tv = np.empty(nt * 3, 'i4'); me.loop_triangles.foreach_get('vertices', tv); tm = np.empty(nt, 'i4'); me.loop_triangles.foreach_get('material_index', tm)
        M = np.array(mw); N = np.array(nm)
        P = co[tv] @ M[:3, :3].T + M[:3, 3]; Nn = ln[tl] @ N.T; Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-8)
        mats = [s.material for s in ob.material_slots] or [None]
        for mi in np.unique(tm):
            m = mats[min(mi, len(mats) - 1)]; key = m.name if m else 'none'
            sel = np.repeat(tm == mi, 3)
            p = P[sel]; n = Nn[sel]
            e = np.zeros((len(p), 8), 'f4'); e[:, 0] = p[:, 0]; e[:, 1] = p[:, 2]; e[:, 2] = -p[:, 1]
            e[:, 3] = n[:, 0]; e[:, 4] = n[:, 2]; e[:, 5] = -n[:, 1]
            groups.setdefault(key, []).append(e); infos[key] = _mat_info(m)
        ev.to_mesh_clear()
    arrs = {f'g{i}': np.concatenate(v) for i, (k, v) in enumerate(groups.items())}
    meta = dict(mats=[dict(infos[k], key=f'g{i}') for i, k in enumerate(groups)])
    cam = bpy.context.scene.camera
    if cam:
        eye = cam.matrix_world.translation; fwd = cam.matrix_world.to_3x3() @ V((0, 0, -1)); tgt = eye + fwd * 5
        fov = 2 * math.degrees(math.atan(18 / cam.data.lens)) * 1.0   # sensor 36 mm along the long (vertical) side
        meta['cam'] = dict(eye=(eye.x, eye.z, -eye.y), target=(tgt.x, tgt.z, -tgt.y), fov=fov)
    L = []
    for ob in bpy.context.scene.objects:
        if ob.type != 'LIGHT': continue
        p = ob.matrix_world.translation; d = ob.matrix_world.to_3x3() @ V((0, 0, -1))
        L.append(dict(kind=ob.data.type, pos=(p.x, p.z, -p.y), dir=(d.x, d.z, -d.y), col=tuple(ob.data.color), energy=ob.data.energy,
                      cone=math.degrees(ob.data.spot_size) / 2 if ob.data.type == 'SPOT' else None, name=ob.name))
    meta['lights'] = L
    np.savez_compressed(path, meta=json.dumps(meta), **arrs)
    print('exported', path, sum(len(a) for a in arrs.values()) // 3, 'tris,', len(arrs), 'materials')
