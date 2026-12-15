"""Fallback narrator: Kokoro (Apache-2.0, CPU). Per-line synthesis, word times from phoneme
lengths refined by the line's own pauses. Output: voice.wav (24 kHz) + words.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, sys, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

def main(spec_path, out_dir, model_dir=None):
    model_dir = model_dir or KOKORO
    spec = json.load(open(spec_path))
    k = Kokoro(f'{model_dir}/kokoro-v1.0.onnx', f'{model_dir}/voices-v1.0.bin')
    sr = 24000; t = 0.35; chunks = [np.zeros(int(sr * t))]; words = []; lines = []
    for ln in spec['lines']:
        a, sr = k.create(ln['text'], voice=ln.get('voice', spec['voice']), speed=ln.get('speed', spec['speed']), lang='en-us')
        a = np.asarray(a, 'f4')
        env = np.convolve(np.abs(a), np.ones(240) / 240, 'same')
        on = np.where(env > 0.008)[0]
        a = a[max(on[0] - 120, 0): on[-1] + 600]
        env = np.convolve(np.abs(a), np.ones(240) / 240, 'same')
        dur = len(a) / sr
        toks = re.findall(r"[\w'’]+[^\s]*", ln['text'])
        # pauses inside the line
        quiet = env < 0.006
        gaps = []; i = 0; n = len(quiet)
        while i < n:
            if quiet[i]:
                j = i
                while j < n and quiet[j]: j += 1
                if (j - i) / sr > 0.11 and i > 0 and j < n: gaps.append((i / sr, j / sr))
                i = j
            else: i += 1
        brk = [wi for wi, w in enumerate(toks[:-1]) if re.search(r'[.,?!;:…]$', w)]
        # phoneme weight per word
        wts = []
        for w in toks:
            try: ph = k.tokenizer.phonemize(re.sub(r'[^\w\'’]', '', w), 'en-us')
            except Exception: ph = w
            wts.append(max(len(ph), 1) + 1.5)
        # segments between matched pauses
        if len(gaps) >= len(brk) and brk:
            gaps = sorted(gaps, key=lambda g: -(g[1] - g[0]))[:len(brk)]; gaps.sort()
        else:
            gaps = []; brk = []
        bounds = [0.0]; segw = [[]]; wi_seg = []
        starts = [0] + [b + 1 for b in brk]; ends = [b + 1 for b in brk] + [len(toks)]
        seg_t = [(0.0, gaps[0][0] if gaps else dur)]
        for gi in range(len(gaps)):
            seg_t.append((gaps[gi][1], gaps[gi + 1][0] if gi + 1 < len(gaps) else dur))
        for (s0, s1), (w0, w1) in zip(seg_t, zip(starts, ends)):
            W = np.array(wts[w0:w1], float); cum = np.concatenate([[0], np.cumsum(W)]) / W.sum()
            for j, wi in enumerate(range(w0, w1)):
                words.append(dict(w=toks[wi], s=round(t + s0 + (s1 - s0) * cum[j], 3), e=round(t + s0 + (s1 - s0) * cum[j + 1], 3), line=ln['id']))
        lines.append(dict(id=ln['id'], s=round(t, 3), e=round(t + dur, 3), text=ln['text']))
        chunks.append(a); t += dur
        g = ln.get('gap', .3); chunks.append(np.zeros(int(sr * g))); t += g
    audio = np.concatenate(chunks)
    sf.write(f'{out_dir}/voice.wav', audio, sr)
    json.dump(dict(words=words, lines=lines, dur=round(len(audio) / sr, 3)), open(f'{out_dir}/words.json', 'w'), indent=1)
    print('voice', round(len(audio) / sr, 2), 's', len(words), 'words')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
