"""Ep04 narration: the chosen Gemini take -> episodes/ep04/voice.wav + words.json (real word times).

  python3 episodes/ep04/voice_build.py [VOICE]   (default Charon)

Word starts come from the local CPU recogniser (studio/align.py) matched to the script; word ends from the
audio energy. A silent gap of COUNTDOWN seconds is inserted after "Pick one. Now." for the on-screen 3-2-1.
No pitch, breath or saturation processing: the take is only cut and padded.
"""
import os, sys, json, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'studio'))
import numpy as np, soundfile as sf
import align
from lib import norm_words, spoken_text

VOICE = sys.argv[1] if len(sys.argv) > 1 else 'Charon'
SPEC = json.load(open(os.path.join(ROOT, 'voice-tests/ep04-house-fire/script.json')))
SRC = os.path.join(ROOT, f'voice-tests/ep04-house-fire/takes/gemini-{VOICE}.wav')
EP = os.path.join(ROOT, 'episodes/ep04')
LEAD = 0.30          # silence before the first word
COUNTDOWN = 3.0      # extra silence after line 5 for the 3-2-1
GAP_LINE = 4         # index of "Pick one. Now."

a, sr = sf.read(SRC)
if a.ndim > 1: a = a.mean(1)
heard = align.word_starts(SRC)
lines = [re.sub(r'<[^>]+>', ' ', l['text']) for l in SPEC['lines']]
# script words with their line index, display form kept for captions
disp, owner = [], []
for i, ln in enumerate(lines):
    for w in spoken_text(ln).split():
        if norm_words(w): disp.append(w); owner.append(i)
keys = [norm_words(w)[0] if len(norm_words(w)) == 1 else ''.join(norm_words(w)) for w in disp]
hy = [(''.join(c for c in w.lower() if c.isalnum() or c == "'"), s) for w, s in heard]
import difflib
sm = difflib.SequenceMatcher(None, keys, [h[0] for h in hy], autojunk=False)
start = [None] * len(keys)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
        for d in range(i2 - i1): start[i1 + d] = hy[j1 + d][1]
    elif tag == 'replace':   # e.g. "nine one one" heard as "911": spread over the heard span
        t0, t1 = hy[j1][1], (hy[j2][1] if j2 < len(hy) else len(a) / sr)
        for d in range(i2 - i1): start[i1 + d] = t0 + (t1 - t0) * d / (i2 - i1)
matched = sum(s is not None for s in start)
known = [k for k, v in enumerate(start) if v is not None]
for k in range(len(start)):
    if start[k] is None:
        p = max((q for q in known if q < k), default=None); n = min((q for q in known if q > k), default=None)
        t0 = start[p] if p is not None else 0.0; t1 = start[n] if n is not None else len(a) / sr
        lo = p if p is not None else -1; hi = n if n is not None else len(start)
        start[k] = t0 + (t1 - t0) * (k - lo) / (hi - lo)
# energy envelope for word ends
hop = int(.01 * sr); env = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, 'same'))[::hop]; thr = 10 ** (-40 / 20)
def word_end(s, nxt):
    i0, i1 = int(s * 100), int(nxt * 100)
    seg = env[i0:i1]; v = np.where(seg > thr)[0]
    return (i0 + v[-1] + 1) / 100 if len(v) else min(nxt, s + .25)
total = len(a) / sr
ends = [word_end(start[k], start[k + 1] if k + 1 < len(start) else total) for k in range(len(start))]
# assemble: lead + take, with the countdown gap inserted after line GAP_LINE
last5 = max(k for k in range(len(start)) if owner[k] == GAP_LINE); first6 = last5 + 1
cut = (ends[last5] + start[first6]) / 2
ci = int(cut * sr)
out = np.concatenate([np.zeros(int(LEAD * sr)), a[:ci], np.zeros(int(COUNTDOWN * sr)), a[ci:], np.zeros(int(.6 * sr))])
def shift(t): return t + LEAD + (COUNTDOWN if t >= cut else 0.0)
sf.write(os.path.join(EP, 'voice.wav'), out, sr)
words = [dict(w=disp[k], s=round(shift(start[k]), 3), e=round(shift(ends[k]), 3), line=f'L{owner[k] + 1}') for k in range(len(disp))]
L = []
for i, l in enumerate(SPEC['lines']):
    ws = [w for w in words if w['line'] == f'L{i + 1}']
    L.append(dict(id=f'L{i + 1}', s=ws[0]['s'], e=ws[-1]['e'], text=spoken_text(lines[i]), style=l['style']))
json.dump(dict(words=words, lines=L, dur=round(len(out) / sr, 3), voice=f'gemini-3.8-flash-tts {VOICE}',
               countdown=dict(s=round(shift(cut) - COUNTDOWN, 3) + .05, e=round(shift(cut), 3))), open(os.path.join(EP, 'words.json'), 'w'), indent=1)
print(f'{VOICE}: matched {matched}/{len(keys)} words; voice {len(out) / sr:.2f} s; countdown {shift(cut) - COUNTDOWN:.2f}-{shift(cut):.2f}')
for l in L: print(f"{l['id']:4s} {l['s']:6.2f}-{l['e']:6.2f} {l['text']}")
