"""python3 sheet.py out.png t1 t2 ... [--ui] [--half]: contact sheet of frames."""
import os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
for p in ('episodes/ep02', 'episodes/ep04', ''): sys.path.insert(0, os.path.join(ROOT, p))
import numpy as np; from PIL import Image, ImageDraw
from engine3d.gl import Renderer
import shots
ui = '--ui' in sys.argv; half = '--half' in sys.argv; args = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (540, 960) if half else (1080, 1920)
R = Renderer(W, H, shadow_res=2048); shots.init_textures(R)
if ui:
    import ui4 as U; U.init(W, H)
ts = [float(x) for x in args[1:]]; ims = []
for t in ts:
    t0 = time.time(); sc, info = shots.build(t)
    if shots.same_shot(t - 1 / 30, t): sc['prevVP'] = R.viewproj(shots.cam_at(t - 1 / 30))
    im = Image.fromarray(R.render(sc))
    if ui: im = U.compose(im, t, sc, info)
    im = im.resize((360, 640)); d = ImageDraw.Draw(im); d.text((8, 8), f'{t:.2f} {info["shot"]}', fill=(255, 255, 0)); ims.append(im)
    print(t, info['shot'], round(time.time() - t0, 2), flush=True)
cols = min(6, len(ims)); rows = (len(ims) + cols - 1) // cols
s = Image.new('RGB', (360 * cols, 640 * rows))
for i, im in enumerate(ims): s.paste(im, (360 * (i % cols), 640 * (i // cols)))
s.save(args[0])
