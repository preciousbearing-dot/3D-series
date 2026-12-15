"""python3 stills.py OUTDIR t1 t2 ... [--size w h]: composed stills for checking."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine3d.gl import Renderer
from PIL import Image
import models as md, shots, ui as U
args = sys.argv[1:]; W, H = 540, 960
if '--size' in args: i = args.index('--size'); W, H = int(args[i + 1]), int(args[i + 2]); args = args[:i] + args[i + 3:]
out = args[0]; os.makedirs(out, exist_ok=True)
R = Renderer(W, H, shadow_res=2048); md.register(R); shots.init_textures(R); U.init(W, H)
for ts in args[1:]:
    t = float(ts); sc, info = shots.build(t)   # animation time
    U.compose(Image.fromarray(R.render(sc)), t, sc, info).save(f'{out}/t{t:05.2f}.png')
    print(t, info['shot'], flush=True)
