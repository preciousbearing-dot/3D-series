"""Directed Kokoro narration. Each line is made of segments with their own speed, pitch and pause.
Pitch: synthesise at speed*pitch, then resample by 1/pitch (tempo back to speed, pitch moved).
Styles: hush (quieter, closer, breath layer), punch (louder, tighter), warm (softer top).
Word times: prefix method per segment, snapped to energy dips."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, re, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro(os.path.join(KOKORO, 'kokoro-v1.0.onnx'), os.path.join(KOKORO, 'voices-v1.0.bin')); SR = 24000
def vvec(spec):
    return sum(w * K.get_voice_style(n) for n, w in spec.items()) / sum(spec.values())
def trim(a, lead=120, tail=500):
    env = np.convolve(np.abs(a), np.ones(240) / 240, 'same'); on = np.where(env > .008)[0]
    return a[max(on[0] - lead, 0): on[-1] + tail] if len(on) else a
def synth(text, V, speed, pitch):
    a, _ = K.create(text, voice=V, speed=speed * pitch, lang='en-us'); a = np.asarray(a, 'f4')
    if abs(pitch - 1) > 1e-3:
        n = int(round(len(a) * pitch)); x = np.linspace(0, len(a) - 1, n)   # play slower -> lower pitch
        a = np.interp(x, np.arange(len(a)), a).astype('f4')
    return a
def fband(a, lo=None, hi=None):
    F = np.fft.rfft(a); f = np.fft.rfftfreq(len(a), 1 / SR); g = np.ones_like(f)
    if lo: g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: g *= 1 / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(F * g, len(a))
def style(a, st, seed):
    if st == 'hush':
        a = a * .62
        a = fband(a, lo=160)
        env = np.convolve(np.abs(a), np.ones(480) / 480, 'same')
        br = np.random.default_rng(seed).normal(0, 1, len(a)); br = fband(br, lo=2500, hi=7000)
        a = a + br * env * .35                                   # breath / air on the voice
    elif st == 'punch':
        a = np.tanh(a * 1.6) / np.tanh(1.6) * 1.0
    elif st == 'warm':
        a = fband(a, hi=6500) * .9
    return a.astype('f4')
def word_times(text, V, speed, pitch, a, t0):
    toks = re.findall(r"[\w'’]+[^\s]*", text); hop = 240
    e = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, 'same')); ends = []
    for i in range(1, len(toks)):
        p = trim(synth(' '.join(toks[:i]), V, speed, pitch), tail=0)
        env = np.convolve(np.abs(p), np.ones(240) / 240, 'same'); on = np.where(env > .008)[0]
        ends.append(on[-1] / SR)
    bnd = []
    for t in ends:
        lo, hi = max(int((t - .09) * SR), 0), min(int((t + .09) * SR), len(a))
        tt = lo / SR + np.argmin(e[lo:hi:hop]) * .01 if hi > lo else t
        tt = max(tt, (bnd[-1] if bnd else 0) + .06); bnd.append(tt)
    st = [0.0] + bnd; en = bnd + [len(a) / SR]; out = []
    for j, w in enumerate(toks):
        s0 = st[j]
        if j > 0:
            i0, i1 = int(s0 * SR), int(min(en[j], s0 + .4) * SR); seg = e[i0:i1:hop]; r = np.where(seg > .02)[0]
            if len(r): s0 += r[0] * .01
        out.append(dict(w=w, s=round(t0 + s0, 3), e=round(t0 + en[j], 3)))
    return out
def main(spec_path, out_dir):
    spec = json.load(open(spec_path)); t = .35; chunks = [np.zeros(int(SR * t), 'f4')]; words = []; lines = []
    for li, ln in enumerate(spec['lines']):
        V = vvec(ln.get('voice', spec['voice'])); ls = t
        for si, sg in enumerate(ln['segs']):
            sp = sg.get('speed', spec['speed']); pi = sg.get('pitch', 1.0)
            a = trim(synth(sg['t'], V, sp, pi))
            ws = word_times(sg['t'], V, sp, pi, a, t)
            a = style(a, ln.get('style'), li * 10 + si)
            for w in ws: w['line'] = ln['id']
            words += ws; chunks.append(a); t += len(a) / SR
            g = sg.get('after', 0.0)
            if si < len(ln['segs']) - 1: chunks.append(np.zeros(int(SR * g), 'f4')); t += g
        lines.append(dict(id=ln['id'], s=round(ls, 3), e=round(t, 3), text=' '.join(s['t'] for s in ln['segs']), style=ln.get('style', '')))
        g = ln.get('gap', .3); chunks.append(np.zeros(int(SR * g), 'f4')); t += g
    audio = np.concatenate(chunks); audio /= max(1e-6, np.abs(audio).max()) / .9
    sf.write(f'{out_dir}/voice.wav', audio, SR)
    json.dump(dict(words=words, lines=lines, dur=round(len(audio) / SR, 3)), open(f'{out_dir}/words.json', 'w'), indent=1)
    print('voice %.2f s, %d words' % (len(audio) / SR, len(words)))
    for L in lines: print(L['id'], L['s'], L['e'], L['style'])
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
