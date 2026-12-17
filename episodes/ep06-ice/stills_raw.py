"""quick 3D-only stills at given times (no overlay): python3 stills_raw.py t1 t2 ... [--size W H]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.abspath(os.path.join(HERE, '..', '..'))]
from PIL import Image
from engine3d.gl import Renderer
import shots
a = sys.argv[1:]; W, H = 540, 960
if '--size' in a: i = a.index('--size'); W, H = int(a[i + 1]), int(a[i + 2]); a = a[:i] + a[i + 3:]
R = Renderer(W, H, shadow_res=2048); shots.init_textures(R); os.makedirs(os.path.join(HERE, 'work'), exist_ok=True)
for s in a:
    t = float(s); sc, info = shots.build(t)
    Image.fromarray(R.render(sc)).save(os.path.join(HERE, 'work', f'raw_{t:05.2f}.png')); print(t, info['shot'])
