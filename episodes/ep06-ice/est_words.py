"""Provisional word times for authoring the animation before the voice take is picked (words.json).
Later voice_build.py writes words_new.json from the real take and shots.py warps onto it word by word.
Pace ~153 wpm (both Algieba takes), sentence pause .32 s, ellipsis .65 s, line gap .45 s, 3.4 s countdown after line 4."""
import json, re, os
HERE = os.path.dirname(os.path.abspath(__file__))
spec = json.load(open(os.path.join(HERE, '../../voice-tests/ep06-ice/script.json')))
t = 0.35; words = []; lines = []
for i, ln in enumerate(spec['lines']):
    txt = re.sub(r'<[^>]+>', ' ', ln['text'])
    t0 = t
    for w in txt.split():
        core = re.sub(r"[^A-Za-z0-9']", '', w)
        if not core: continue
        dur = .07 + .042 * len(core)          # longer words take longer
        words.append(dict(w=w.strip('"'), s=round(t, 3), e=round(t + dur, 3), line=f'L{i + 1}'))
        t += dur + .03
        if w.endswith('...') or w.endswith('…'): t += .5
        elif w[-1] in '.?!': t += .2
        elif w[-1] == ',': t += .08
    lines.append(dict(line=f'L{i + 1}', s=round(t0, 3), e=round(t, 3)))
    t += .25
    if i == 3: t += 3.4
json.dump(dict(words=words, lines=lines, dur=round(t + 1.0, 3), aligned=False), open(os.path.join(HERE, 'words.json'), 'w'), indent=0)
print(len(words), 'words, dur %.2f' % (t + 1.0))
for l in lines: print(l)
