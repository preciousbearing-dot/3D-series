"""python3 frames8.py OUTDIR t1 t2 ... [--size W H] [--raw] [--sheet]: render chosen moments of the Ep08 timeline
(animation time; shots.build + ui8.compose unless --raw) as f_<t>.png; --sheet adds sheet.jpg of them all."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, ROOT]
from PIL import Image
from engine3d.gl import Renderer
import shots
args = sys.argv[1:]; W, H = 540, 960
if '--size' in args: i = args.index('--size'); W, H = int(args[i + 1]), int(args[i + 2]); args = args[:i] + args[i + 3:]
raw = '--raw' in args; sheet = '--sheet' in args; args = [a for a in args if a not in ('--raw', '--sheet')]
out = args[0]; ts = [float(a) for a in args[1:]]
os.makedirs(out, exist_ok=True)
R = Renderer(W, H, shadow_res=2048); shots.init_textures(R)
U = None
if not raw:
    import ui8 as U; U.init(W, H)
ims = []
for t in ts:
    sc, info = shots.build(t); img = Image.fromarray(R.render(sc))
    if U: img = U.compose(img, t, sc, info).convert('RGB')
    img.save(f'{out}/f_{t:05.2f}.png'); ims.append(img); print(t, info['shot'], flush=True)
if sheet:
    n = len(ims); cols = min(n, 7); rows = (n + cols - 1) // cols; w, h = 300, int(300 * H / W)
    sh = Image.new('RGB', (cols * w, rows * h), (20, 20, 24))
    for i, im in enumerate(ims): sh.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    sh.save(f'{out}/sheet.jpg', quality=88)
