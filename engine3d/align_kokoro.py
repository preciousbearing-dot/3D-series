"""Word alignment for a Kokoro voice without a recogniser.
For each line, synthesise every word prefix with the same voice and speed; the trimmed
prefix length estimates that word's end inside the full line. Each boundary is then snapped
to the quietest 10 ms point within +-90 ms in the real line audio. Rewrites words.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, sys, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

def trim_start(a):
    env = np.convolve(np.abs(a), np.ones(240) / 240, 'same')
    on = np.where(env > 0.008)[0]
    return a[max(on[0] - 120, 0):], env

def speech_end(a, sr):
    env = np.convolve(np.abs(a), np.ones(240) / 240, 'same')
    on = np.where(env > 0.008)[0]
    return on[-1] / sr

def main(spec_path, ep_dir, model_dir=None):
    model_dir = model_dir or KOKORO
    spec = json.load(open(spec_path)); W = json.load(open(f'{ep_dir}/words.json'))
    k = Kokoro(f'{model_dir}/kokoro-v1.0.onnx', f'{model_dir}/voices-v1.0.bin')
    voice, sr = sf.read(f'{ep_dir}/voice.wav')
    hop = int(sr * .01)
    e = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same'))
    out = []; report = []
    for ln, L in zip(spec['lines'], W['lines']):
        toks = re.findall(r"[\w'’]+[^\s]*", ln['text'])
        ws = [w for w in W['words'] if w['line'] == ln['id']]
        assert len(ws) == len(toks), ln['id']
        v, s = ln.get('voice', spec['voice']), ln.get('speed', spec['speed'])
        ends = []
        for i in range(1, len(toks)):
            a, _ = k.create(' '.join(toks[:i]), voice=v, speed=s, lang='en-us')
            a, _ = trim_start(np.asarray(a, 'f4'))
            ends.append(L['s'] + speech_end(a, sr))
        bounds = []
        for i, t in enumerate(ends):
            lo = max(int((t - .09) * sr), int(L['s'] * sr)); hi = min(int((t + .09) * sr), int(L['e'] * sr))
            seg = e[lo:hi:hop]
            tt = lo / sr + np.argmin(seg) * .01 if len(seg) else t
            # keep order and a minimum word length
            prev = bounds[-1] if bounds else L['s']
            tt = max(tt, prev + .06)
            bounds.append(tt)
        st = [L['s']] + bounds; en = bounds + [L['e']]
        # the speech onset of the next word after a pause: first point after the boundary that rises
        for j, w in enumerate(ws):
            s0 = st[j]
            if j > 0:
                i0 = int(s0 * sr); i1 = int(min(en[j], s0 + .4) * sr)
                seg = e[i0:i1:hop]
                rise = np.where(seg > .02)[0]
                if len(rise): s0 = s0 + rise[0] * .01
            report.append((w['w'], w['s'], round(s0, 3)))
            out.append(dict(w=w['w'], s=round(s0, 3), e=round(en[j], 3), line=w['line'], s_est=w['s']))
    W['words'] = out; W['aligned'] = 'kokoro-prefix+energy'
    json.dump(W, open(f'{ep_dir}/words.json', 'w'), indent=1)
    d = np.array([abs(a - b) for _, a, b in report])
    print('words', len(out), 'shift mean %.3f max %.3f' % (d.mean(), d.max()))
    for w, a, b in report:
        if abs(a - b) > .15: print('  moved', w, a, '->', b)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
