"""python3 stills.py OUTDIR t1 t2 ... [--size w h]: composed stills for checking (t = animation time)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT]
from engine3d.gl import Renderer
from PIL import Image
import shots, ui as U
args = sys.argv[1:]; W, H = 540, 960
if '--size' in args: i = args.index('--size'); W, H = int(args[i + 1]), int(args[i + 2]); args = args[:i] + args[i + 3:]
out = args[0]; os.makedirs(out, exist_ok=True)
R = Renderer(W, H, shadow_res=2048); shots.init_textures(R); U.init(W, H)
for ts in args[1:]:
    t = float(ts); sc, info = shots.build(t)
    U.compose(Image.fromarray(R.render(sc)), t, sc, info).save(f'{out}/t{t:05.2f}.png')
    print(t, info['shot'], flush=True)
