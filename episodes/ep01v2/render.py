"""Episode 1 remake full render: python3 render.py OUT.mp4 [--chunk i N | start end]. 1080x1920 @30."""
import os, sys, time, json, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from engine3d.gl import Renderer
from PIL import Image
import models as md, shots, ui as U
W, H, FPS = 1080, 1920, 30
out = sys.argv[1]; n = int(round(shots.END * FPS))
if '--chunk' in sys.argv:
    i, N = int(sys.argv[sys.argv.index('--chunk') + 1]), int(sys.argv[sys.argv.index('--chunk') + 2])
    a, b = n * i // N, n * (i + 1) // N
else:
    a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, n)
R = Renderer(W, H, shadow_res=2048); md.register(R); shots.init_textures(R); U.init(W, H)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
t0 = time.time()
for f in range(a, b):
    t = shots.anim_time(f / FPS)
    sc, info = shots.build(t); img = R.render(sc)
    im = U.compose(Image.fromarray(img), t, sc, info).convert('RGB')
    ff.stdin.write(im.tobytes())
    if f % 30 == 0: print(f'frame {f}/{b} {(time.time() - t0) / max(f - a + 1, 1):.2f}s/f', flush=True)
ff.stdin.close(); ff.wait()
json.dump(U.BOXES, open(out + '.boxes.json', 'w'))
print('done', out, f'{(time.time() - t0) / 60:.1f} min', flush=True)
