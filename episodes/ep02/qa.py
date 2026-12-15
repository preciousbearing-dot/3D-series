"""QA on the final file: safe area + caption overlap from the box logs, caption onsets vs the voice, streams."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, sys, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02'))
from ui import SAFE
final = sys.argv[1]; boxes = []
for p in sys.argv[2:]: boxes += json.load(open(p))
W, H = 1080, 1920; fails = []; overl = {}; by_t = {}
for t, n, b in boxes: by_t.setdefault(round(t, 3), []).append((n, b))
for t, items in by_t.items():
    caps = [b for n, b in items if n == 'caption']
    for n, b in items:
        x0, y0, x1, y1 = b
        if x0 < SAFE[0] * W - 1 or y0 < SAFE[1] * H - 1 or x1 > SAFE[2] * W + 1 or y1 > SAFE[3] * H + 1: fails.append((t, n))
        if n != 'caption':
            for c in caps:
                if min(x1, c[2]) - max(x0, c[0]) > 4 and min(y1, c[3]) - max(y0, c[1]) > 4: overl.setdefault(n, []).append(t)
print('frames with overlays', len(by_t), '| safe-area fails', len(fails), fails[:5])
for n, ts in overl.items(): print('  overlaps caption:', n, len(ts), 'frames', min(ts), '-', max(ts))
# caption onsets: each word's start vs the voice energy onset near it
v, sr = sf.read(os.path.join(WORK, 'out2/voice48.wav')); w = int(.01 * sr)
e = np.sqrt(np.convolve(v ** 2, np.ones(w) / w, 'same')); thr = np.percentile(e, 70) * .3
words = json.load(open(os.path.join(ROOT, 'episodes/ep02/words.json')))['words']; errs = []
for i, wd in enumerate(words):
    if i and wd['s'] - words[i - 1]['e'] < .12: continue      # only words after a gap have a clear onset
    a = max(0, int((wd['s'] - .4) * sr)); seg = e[a:a + int(.8 * sr)]
    k = np.argmax(seg > thr); errs.append(round(a / sr + k / sr - wd['s'], 3))
errs = np.array(errs); print('caption onset error after gaps: n', len(errs), 'median', np.median(errs), 'max abs', np.abs(errs).max(), 'over 0.12 s:', int((np.abs(errs) > .12).sum()))
p = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries', 'stream=codec_type,codec_name,nb_read_frames,width,height,r_frame_rate,sample_rate,channels:format=duration,size', '-of', 'json', final], capture_output=True, text=True).stdout)
print(json.dumps(p))
