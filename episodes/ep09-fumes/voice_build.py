"""Ep09 generator fumes narration: Algieba take C (voice-tests/ep09-fumes-c; Precious's escape steps, 28 Dec; take A had 'your' at 1.76 s, rule 22) -> episodes/ep09-fumes/voice.wav + words_new.json (real word times). Copied from ep08.

  python3 episodes/ep06-ice/voice_build.py [VOICE]   (default Algieba)

Word starts come from the local CPU recogniser (studio/align.py) matched to the script; word ends from the
audio energy. Pauses longer than MAXGAP are shortened (cut out of the middle of the silence, never inside a word);
a COUNTDOWN-second gap follows "Pick one. Right now." for the on-screen 3-2-1.
No pitch, breath or saturation processing: the take is only cut and padded.
"""
import os, sys, json, re, difflib
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'studio'))
import numpy as np, soundfile as sf
import align
from lib import norm_words, spoken_text

VOICE = sys.argv[1] if len(sys.argv) > 1 else 'Algieba'
TEST = next(d for d in ('ep09-fumes-c', 'ep09-fumes-b', 'ep09-fumes-a')
            if os.path.exists(os.path.join(ROOT, f'voice-tests/{d}/takes/gemini-{VOICE}.wav')))
SPEC = json.load(open(os.path.join(ROOT, f'voice-tests/{TEST}/script.json')))
SRC = os.path.join(ROOT, f'voice-tests/{TEST}/takes/gemini-{VOICE}.wav')
EP = os.path.join(ROOT, 'episodes/ep09-fumes')
LEAD, TAIL = 0.25, 1.4
COUNTDOWN = 3.4       # silence after "Pick one. Right now." (3-2-1 on screen)
GAP_LINE = 4          # "Pick one. Right now."
MAXGAP = 0.55         # longest pause kept inside the narration
KEEP_LONG = {7: 0.7, 10: 0.75, 11: 0.6}  # pause kept BEFORE (0-based line): the reveal ("Get out."), the recap, the send line

a, sr = sf.read(SRC)
if a.ndim > 1: a = a.mean(1)
heard = align.word_starts(SRC)
lines = [re.sub(r'<[^>]+>', ' ', l['text']) for l in SPEC['lines']]
disp, owner = [], []
for i, ln in enumerate(lines):
    for w in spoken_text(ln).split():
        if norm_words(w): disp.append(w); owner.append(i)
keys = [''.join(norm_words(w)) for w in disp]
hy = [(''.join(c for c in w.lower() if c.isalnum() or c == "'"), s) for w, s in heard]
sm = difflib.SequenceMatcher(None, keys, [h[0] for h in hy], autojunk=False)
start = [None] * len(keys)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
        for d in range(i2 - i1): start[i1 + d] = hy[j1 + d][1]
    elif tag == 'replace':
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
hop = int(.01 * sr); env = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, 'same'))[::hop]; thr = 10 ** (-40 / 20)
def word_end(s, nxt):
    i0, i1 = int(s * 100), int(nxt * 100)
    v = np.where(env[i0:i1] > thr)[0]
    return (i0 + v[-1] + 1) / 100 if len(v) else min(nxt, s + .25)
total = len(a) / sr
ends = [word_end(start[k], start[k + 1] if k + 1 < len(start) else total) for k in range(len(start))]
# the recogniser's start can sit a little late; use the energy onset inside the previous gap as the true start
def onset(k):
    lo = ends[k - 1] if k else 0.0; i0, i1 = int(lo * 100), int(start[k] * 100) + 1
    v = np.where(env[i0:i1] > thr)[0]
    return (i0 + v[0]) / 100 if len(v) else start[k]
on = [onset(k) for k in range(len(start))]
# assemble: keep each word span, shrink the pauses
pieces, newt = [np.zeros(int(LEAD * sr))], []
cur = LEAD; pos = 0.0
first = on[0]
pieces.append(a[int(max(0, first - .05) * sr):int(first * sr)]); cur += min(.05, first)
for k in range(len(start)):
    s0 = on[k]; e0 = ends[k]
    if k:
        gap = s0 - ends[k - 1]
        if owner[k] != owner[k - 1] and owner[k - 1] == GAP_LINE: keep = COUNTDOWN
        else: keep = KEEP_LONG.get(owner[k], MAXGAP) if owner[k] != owner[k - 1] else MAXGAP
        if gap > keep and owner[k - 1] != GAP_LINE:
            h = keep / 2   # keep the edges of the gap (breath tails), drop the middle
            pieces.append(a[int(ends[k - 1] * sr):int((ends[k - 1] + h) * sr)]); pieces.append(a[int((s0 - h) * sr):int(s0 * sr)]); cur += 2 * h
        elif owner[k - 1] == GAP_LINE and owner[k] != GAP_LINE:
            pieces.append(np.zeros(int(COUNTDOWN * sr))); pieces.append(a[int((s0 - .2) * sr):int(s0 * sr)]); cur += COUNTDOWN + .2
        else:
            pieces.append(a[int(ends[k - 1] * sr):int(s0 * sr)]); cur += s0 - ends[k - 1]
    newt.append((cur, cur + (e0 - s0)))
    pieces.append(a[int(s0 * sr):int(e0 * sr)]); cur += e0 - s0
pieces.append(a[int(ends[-1] * sr):int(min(total, ends[-1] + .4) * sr)]); pieces.append(np.zeros(int(TAIL * sr)))
out = np.concatenate(pieces)
sf.write(os.path.join(EP, 'voice.wav'), out, sr)
words = [dict(w=disp[k], s=round(newt[k][0], 3), e=round(newt[k][1], 3), line=f'L{owner[k] + 1}') for k in range(len(disp))]
L = []
for i, l in enumerate(SPEC['lines']):
    ws = [w for w in words if w['line'] == f'L{i + 1}']
    L.append(dict(id=f'L{i + 1}', s=ws[0]['s'], e=ws[-1]['e'], text=spoken_text(lines[i])))
json.dump(dict(words=words, lines=L, dur=round(len(out) / sr, 3), voice=f'gemini-3.8-flash-tts {VOICE}'), open(os.path.join(EP, 'words_new.json'), 'w'), indent=1)
print(f'{VOICE}: matched {matched}/{len(keys)} words; voice {len(out) / sr:.2f} s (take {total:.2f} s)')
for l in L: print(f"{l['id']:4s} {l['s']:6.2f}-{l['e']:6.2f} {l['text']}")
