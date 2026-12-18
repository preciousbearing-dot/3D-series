"""python3 frames7.py OUTDIR t1 t2 ... [--size W H] [--raw]: render chosen moments of the real Ep07 timeline
(shots.build + ui7.compose unless --raw) as f_<t>.png, so stills match the video exactly."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, ROOT]
from PIL import Image
from engine3d.gl import Renderer
import shots
args = sys.argv[1:]; W, H = 540, 960
if '--size' in args: i = args.index('--size'); W, H = int(args[i + 1]), int(args[i + 2]); args = args[:i] + args[i + 3:]
raw = '--raw' in args; args = [a for a in args if a != '--raw']
out = args[0]; ts = [float(a) for a in args[1:]]
os.makedirs(out, exist_ok=True)
R = Renderer(W, H, shadow_res=2048); shots.init_textures(R)
U = None
if not raw:
    import ui7 as U; U.init(W, H)
for t in ts:
    sc, info = shots.build(t); img = Image.fromarray(R.render(sc))
    if U: img = U.compose(img, t, sc, info).convert('RGB')
    img.save(f'{out}/f_{t:05.2f}.png'); print(t, info['shot'], flush=True)
