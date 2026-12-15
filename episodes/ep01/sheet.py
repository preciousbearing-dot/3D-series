import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys, time, numpy as np
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep01'))
from engine3d.gl import Renderer
from PIL import Image, ImageDraw
import models as md, shots
def main(out, times, W=360, H=640, cols=8, ui=False):
    R = Renderer(W, H, shadow_res=1536); md.register(R); shots.init_textures(R)
    if ui:
        import ui as U; U.init(W, H)
    ims = []; t0 = time.time()
    for t in times:
        sc, info = shots.build(t); img = R.render(sc)
        im = Image.fromarray(img)
        if ui: im = U.compose(im, t, sc, info)
        d = ImageDraw.Draw(im); d.text((6, 6), f'{t:.2f} {info["shot"]}', fill=(255, 255, 0))
        ims.append(im)
    print('avg', (time.time() - t0) / len(times))
    rows = (len(ims) + cols - 1) // cols
    s = Image.new('RGB', (cols * W, rows * H))
    for i, im in enumerate(ims): s.paste(im, ((i % cols) * W, (i // cols) * H))
    s.save(out)
if __name__ == '__main__':
    ts = [float(x) for x in sys.argv[2].split(',')]
    main(sys.argv[1], ts, ui=len(sys.argv) > 3)
