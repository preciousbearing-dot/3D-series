"""Load a scene exported by blender/export.py into the real-time engine (materials mapped to engine Mats)."""
import json, os, numpy as np
from PIL import Image
from .gl import Mat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = ROOT + '/assets/3d/polyhaven/'

def _img(R, key, path, k=1.0):
    a = np.asarray(Image.open(path).convert('RGB'), 'f4') / 255.0
    a = np.clip(a ** 2.2 * k * 255, 0, 255).astype('u1')            # sRGB -> linear so it multiplies like a colour
    return R.texture(key, np.concatenate([a, np.full(a.shape[:2] + (1,), 255, 'u1')], 2))

def mat_for(R, d):
    n = d['name']; base = tuple(d['base']); rough = float(d['rough']); emis = np.asarray(d['emis'], float)
    if n in ('bconc', 'embank'):
        t = _img(R, 'tex_conc', PH + 'concrete_wall_008/concrete_wall_008_diff_1k.jpg')
        return Mat((1, 1, 1), .85, wrap=.15, tex=t, pat=12, patP=(.22, .85 if n == 'bconc' else .6, 1, 1))
    if n == 'basph':
        t = _img(R, 'tex_asph', PH + 'asphalt_02/asphalt_02_diff_1k.jpg')
        return Mat((1, 1, 1), .8, tex=t, pat=12, patP=(.3, .6, 1, 1))
    if n.startswith('win'):
        lit = {'winWarm': (1.0, .72, .42), 'winCool': (.75, .85, 1.0), 'winOffice': (.95, .95, .88)}.get(n, (1, .8, .5))
        return Mat((.04, .045, .055), .3, pat=13, patP=(1.6, .3 if n != 'winOffice' else .22, 2.4, 3.4), pat2=(.02, .02, .025))
    if emis.max() > 0:
        return Mat(base, rough, emis=tuple(emis * .25), shadow=False)
    if d.get('trans', 0) > .5:
        if n in ('bubble', 'drop'): return Mat((.7, .85, .9), .05, emis=(.05, .07, .08), alpha=.5, shadow=False)
        return Mat((.03, .04, .05), .03, alpha=.42, shadow=False)
    if d.get('metal', 0) > .5:
        return Mat(tuple(c * .55 for c in base), max(rough, .2), wrap=.05)
    m = Mat(base, rough, wrap=.35 if n in ('skin', 'tee', 'cardi', 'jeans') else .2)
    if n == 'paint': m.rough = .18
    return m

def load(R, path, light_scale=1.0, max_lights=16, near=None):
    z = np.load(path); meta = json.loads(str(z['meta'])); items = []
    tag = os.path.basename(path)
    for d in meta['mats']:
        key = f"{tag}:{d['key']}"; arr = z[d['key']]
        R.mesh(key, lambda a=arr: a)
        items.append((key, np.eye(4), mat_for(R, d)))
    L = []
    for l in meta['lights']:
        if l['name'] == 'moon' or l['kind'] == 'SUN': continue
        e = l['energy'] * light_scale; col = tuple(c * e for c in l['col'])
        if l['kind'] == 'POINT': L.append(dict(pos=l['pos'], col=tuple(c / 90 for c in col), radius=2.5))
        elif l['kind'] == 'SPOT': L.append(dict(pos=l['pos'], col=tuple(c / 140 for c in col), radius=4.5, dir=l['dir'], cone=l['cone']))
        elif l['kind'] == 'AREA': L.append(dict(pos=l['pos'], col=tuple(c / 7 for c in col), radius=1.3))
    if near is not None:
        L.sort(key=lambda l: np.linalg.norm(np.asarray(l['pos']) - np.asarray(near)))
    return items, L[:max_lights], meta.get('cam')
