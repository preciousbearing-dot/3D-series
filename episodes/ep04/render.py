"""python3 render.py OUT.mp4 [a b | --chunk i N]: 1080x1920 @30 with overlays, piped to ffmpeg (crf 15). Writes OUT.boxes.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys, time, json, subprocess
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02')); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep04'))
from engine3d.gl import Renderer
from PIL import Image
import shots, ui4 as U
W, H, FPS = 1080, 1920, 30
out = sys.argv[1]; n = int(round(shots.END * FPS))
if len(sys.argv) > 4 and sys.argv[2] == '--chunk':
    i, k = int(sys.argv[3]), int(sys.argv[4]); a, b = n * i // k, n * (i + 1) // k
else:
    a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, n)
R = Renderer(W, H, shadow_res=2048); shots.init_textures(R); U.init(W, H)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
t0 = time.time()
for f in range(a, b):
    t = f / FPS
    sc, info = shots.build(t)
    if shots.same_shot(t - 1 / FPS, t): sc['prevVP'] = R.viewproj(shots.cam_at(t - 1 / FPS))
    im = U.compose(Image.fromarray(R.render(sc)), t, sc, info)
    ff.stdin.write(im.tobytes())
    if f % 60 == 0: print(f'frame {f}/{b} {(time.time() - t0) / max(f - a + 1, 1):.2f}s/f', flush=True)
ff.stdin.close(); ff.wait()
json.dump(U.BOXES, open(out + '.boxes.json', 'w'))
print('done', out, f'{(time.time() - t0) / 60:.1f} min', flush=True)
