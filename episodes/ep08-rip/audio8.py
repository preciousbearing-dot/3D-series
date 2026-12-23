"""Ep08 'A rip current has you' sound preview (rule 10 gates b and c). Built from audio7.py (Ep07).
Cue times come straight from the narration's real word times (words_new.json), since the shots will be cut to the words.
Real recorded CC0 effects (Freesound, assets/sfx), every one 'verified' in assets/sfx/screen.json. Every effect has a
visible cause in the shot list (PLAN.md section 5), written beside it.
Stems: voice, sfx (things you see happen), place (the beach: surf, gulls, water lapping at his ears; muffled under water), bed.
Bed choice (rule 12): no storm here; the place is bright surf. The bed is a low drone while he drifts, a movie-trailer hit and
splashes for the MOVIE beat, near silence for REAL LIFE, a tension drone through the wrong answers, then a warm pad from 'Sideways'.
Output: OUT (default work/out_ep08): mix.wav (48 kHz stereo, -15 LUFS), mix_nobed.wav, mix_voice_sfx.wav, cues.json, report.json.
    python3 episodes/ep08-rip/audio8.py [--mp3]
Narrator voice is never processed (no pitch, breath layers or saturation): it is only placed and gained."""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
WORDS = json.load(open(os.path.join(HERE, 'words_new.json')))
SR = 48000; END = WORDS['dur'] + 1.2; N = int(END * SR) + SR
OUT = os.environ.get('OUT') or os.path.join(ROOT, 'work', 'out_ep08'); os.makedirs(OUT, exist_ok=True)
SFX = os.path.join(ROOT, 'assets', 'sfx')
SCREEN = json.load(open(os.path.join(SFX, 'screen.json')))['files']
OK_FILES = {os.path.basename(e.get('file', '')) for e in SCREEN.values() if e.get('status') in ('verified', 'cleared')}

def secs(x): return int(round(x * SR))
def lt(i): return WORDS['lines'][i - 1]['s']        # start of script line i (1-based)
def le(i): return WORDS['lines'][i - 1]['e']
def wt(word, line, n=1):
    """start of the n-th `word` in script line `line`."""
    k = 0
    for w in WORDS['words']:
        if w['line'] == f'L{line}' and w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError((word, line))
def we(word, line, n=1):
    k = 0
    for w in WORDS['words']:
        if w['line'] == f'L{line}' and w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['e']
    raise KeyError((word, line))

_cache = {}
def load(name):
    fn = name if name.endswith('.mp3') else name + '.mp3'
    assert fn in OK_FILES, f'{fn} is not verified in screen.json (rule 15)'
    if name not in _cache:
        x, sr = sf.read(os.path.join(SFX, fn), always_2d=True); x = x.mean(1)
        if sr != SR: g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
        env = np.convolve(np.abs(x), np.ones(240) / 240, 'same'); pk = env.max() + 1e-9
        on = int(np.argmax(env > pk * 10 ** (-30 / 20)))
        _cache[name] = (x / (np.abs(x).max() + 1e-9), on)
    return _cache[name]
def clip(name, dur=None, from_onset=True, fade_in=.005, fade_out=.25, skip=0.0):
    x, on = load(name); i0 = (on if from_onset else 0) + secs(skip)
    x = x[max(0, i0 - secs(.01)):]
    if dur: x = x[:secs(dur)]
    x = x.copy(); a = min(len(x), secs(fade_in)); b = min(len(x), secs(fade_out))
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)
    return x
def loop(name, dur, skip=0.0, fin=.6, fout=.6):
    x, _ = load(name); x = x[secs(skip):]; out = np.zeros(secs(dur)); i = 0; xf = secs(.5)
    while i < len(out):
        s_ = x[:len(out) - i].copy()
        if i: s_[:xf] *= np.linspace(0, 1, xf)[:len(s_[:xf])]
        out[i:i + len(s_)] += s_; i += max(len(x) - xf, 1)
    f = min(secs(fin), len(out)); out[:f] *= np.linspace(0, 1, f); g = min(secs(fout), len(out)); out[-g:] *= np.linspace(1, 0, g)
    return out
def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], x))
def highpass(x, fc): return x - lowpass(x, fc)
def ramp(n, pts):
    t = np.arange(n) / SR; tt, dd = zip(*pts); return 10 ** (np.interp(t, tt, dd) / 20)
def pad(d, freqs, cutoff=1200):
    t = np.arange(secs(d)) / SR
    x = sum(np.sin(2 * np.pi * f * (1 + dt) * t + p) for f in freqs for dt, p in ((-.003, 0), (0, 1.3), (.004, 2.1)))
    x = lowpass(x, cutoff); return x / (np.abs(x).max() + 1e-9)

from scipy.signal import butter, sosfilt
def phone_band(x): return sosfilt(butter(4, 9000, 'lowpass', fs=SR, output='sos'), sosfilt(butter(4, 450, 'highpass', fs=SR, output='sos'), x))
def phone_loss(x):
    """dB a sound loses on a phone speaker (tools/phone_check.py compares it with the voice's loss)"""
    return 10 * np.log10((np.mean(x ** 2) + 1e-12) / (np.mean(phone_band(x) ** 2) + 1e-12))
def phone_layer(x, drive=4.0, mix=.9):
    """a higher copy of a low sound (lab 23 Dec): gentle saturation makes harmonics a phone can play, then only the band
    above 500 Hz is kept and added back. The low original stays for headphones."""
    h = np.tanh(drive * x / (np.abs(x).max() + 1e-9)); h = highpass(highpass(h, 500), 500)
    h *= (np.sqrt(np.mean(x ** 2)) / (np.sqrt(np.mean(h ** 2)) + 1e-12)) * mix
    return x + h
STEMS = {k: np.zeros((N, 2)) for k in ('sfx', 'place', 'bed')}; CUES = []
def put(stem, t0, x, gain_db=0.0, pan=0.0, name=None, cause=None):
    buf = STEMS[stem]; i = secs(t0); x = x * 10 ** (gain_db / 20)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], 1) * np.sqrt(2)
    if i < 0: x = x[-i:]; i = 0
    j = min(i + len(x), N)
    if j > i: buf[i:j] += x[:j - i]
    if name:
        m = x.mean(1) if x.ndim > 1 else x
        CUES.append(dict(t=round(t0, 2), stem=stem, sound=name, cause=cause, phone_loss_db=round(phone_loss(m), 1)))

# shot zones in real time (the shots are cut to the words): close = camera at the water, drone = high, under = S6
def zone(pairs):
    z = np.zeros(N)
    for a, b in pairs: z[secs(max(0, a)):secs(b)] = 1
    return np.convolve(z, np.ones(secs(.12)) / secs(.12), 'same')
UNDER = zone([(lt(7) - .05, lt(8) - .05)])
DRONE = zone([(lt(4) - .05, lt(5) - .1), (lt(8) - .05, lt(10) - .05), (wt('many', 10), lt(11) - .05), (lt(12) - .05, lt(13) - .05)])
REAL = zone([(lt(3) - .05, lt(4) - .05)])
MOVIE = zone([(lt(2) - .05, lt(3) - .1)])

# ================================================================== PLACE: the beach
d = END + .5
surf = loop('ocean-waves-north-coast-of-st-635966', d, fin=.2, fout=2.0) + .55 * loop('ocean-noise-surf-372181', d, fin=.2, fout=2.0)
lap = loop('water-lapping-on-lake-pukaki-south-528067', d, fin=.2, fout=2.0)
uw = loop('underwater-ambience-504641', d, fin=.1, fout=.5)
close = 1 - DRONE[:len(surf)] - UNDER[:len(surf)]
place = (highpass(surf, 80) * (1 - .45 * REAL[:len(surf)]) * (1 + .25 * DRONE[:len(surf)]) + lap * .9 * np.clip(close, 0, 1)) * (1 - UNDER[:len(surf)])
place = place * (1 - .3 * MOVIE[:len(surf)]) + (lowpass(surf, 350) * .9 + uw * 1.4) * UNDER[:len(surf)]
place *= ramp(len(place), [(0, 2), (2.0, 0), (END - 1.5, 0), (END, -4)])
put('place', 0.0, place, -9, 0, 'beach surf (ocean-waves-north-coast-of-st-635966, ocean-noise-surf-372181) + water lapping at his ears '
    '(water-lapping-on-lake-pukaki-south-528067); under water: muffled surf + underwater ambience (underwater-ambience-504641)',
    'breaking waves behind him, the beach ahead; close shots hear the water at his face, drones hear the surf, S6 is under water')
for t0, nm, g, pan, why in ((1.7, 'seagull-2-166707', -20, -.5, 'gulls over the beach (S1, beach behind him)'),
                            (wt('angle', 9), 'seagull-single-call-263786', -18, .4, 'a gull crosses the drone shot'),
                            (wt('many', 10) + .4, 'sea-gulls-166703', -24, -.3, 'gulls over the surf (S9 drone)'),
                            (lt(13) + .2, 'seagull-single-call-263786', -17, .3, 'gull over the shallows (S12)')):
    put('place', t0, clip(nm, 3.0, fade_out=.8), g, pan, f'gulls ({nm})', why)

# ================================================================== SFX: things you see happen
put('sfx', .02, clip('splash-398032', 1.0, fade_out=.3), -12, .2, 'water slaps his face (splash-398032)', 'S1: a wave chop hits him as the video opens')
put('sfx', .05, phone_layer(clip('sound-design-elements-impact-sfx-ps-749465', 2.5, fade_out=1.2), mix=.6), -16, 0, 'low hit + phone layer (sound-design-elements-impact-sfx-ps-749465)', 'cover title slams in')
# MOVIE: Hollywood version, big and loud
put('sfx', lt(2) - .08, clip('riser-hit-sfx-024-511876', 2.0, skip=1.6, fade_out=.8), -14, 0, 'trailer hit (riser-hit-sfx-024-511876)', 'S2: letterbox and MOVIE tag snap in')
thr = clip('splashes-in-a-bathtub-382649', lt(3) - lt(2) - .1, fade_out=.15)
put('sfx', lt(2), highpass(thr, 150), -9, .1, 'thrashing splashes (splashes-in-a-bathtub-382649)', 'S2: he thrashes, arms slapping the water')
for w, nm, g, pan in (('thrash', 'big-water-splash-442773', -8, -.2), ('scream', 'watersplash-469608', -10, .3), ('wave', 'splash-488507', -10, -.1)):
    put('sfx', wt(w, 2) - .05, clip(nm, 1.4, fade_out=.4), g, pan, f'splash ({nm})', f'S2: big splash on "{w}"')
# REAL LIFE: almost nothing. A small gulp of water as his mouth slips under
put('sfx', wt('slipping', 3) - .05, clip('footsteps-03-672200', .6, fade_out=.2), -20, 0, 'small gulp of water (footsteps-03-672200)', 'S3: his mouth dips under the surface')
put('sfx', wt('mouth', 3) - .3, clip('gasp-inhale-169931', 1.2, fade_out=.4), -26, 0, 'tiny gasp (gasp-inhale-169931)', 'S3: his mouth comes up for a quick breath, no shout')
# the choices
for w in ('swim', 'dive', 'sideways'):
    put('sfx', wt(w, 4) - .05, clip('soft-ui-button-click-528561'), -21, 0, 'soft click (soft-ui-button-click-528561)', f'choice card "{w}" appears')
put('sfx', wt('pick', 5) - .2, phone_layer(clip('heartbeat-1-164648', (lt(6) - wt('pick', 5)) + .1, fade_out=.4), drive=8.0, mix=1.0), -11, 0, 'heartbeat + phone layer (heartbeat-1-164648)', 'freeze on his face while the 3-2-1 counts down')
for i in range(3):
    put('sfx', le(5) + .45 + i * 1.0, clip('soft-ui-button-click-528561'), -19, 0, 'count click (soft-ui-button-click-528561)', f'countdown {3 - i}')
# A: swims hard straight at the beach and still goes out; strokes slow down on "Your arms quit first"
STR = ['footsteps-05-672205', 'footsteps-06-672204', 'footsteps-03-672200']
t, i, t_end, t_slow = lt(6) + .05, 0, lt(7) - .15, wt('quit', 6) - .3
while t < t_end:
    put('sfx', t, clip(STR[i % 3], .6, fade_out=.15), -15 - (4 if t > t_slow else 0), (-.25, .25)[i % 2], f'stroke ({STR[i % 3]})' if i < 2 else None, 'S5: each arm stroke hits the water')
    t += .52 if t < t_slow else .85; i += 1
br = loop('male-breath-scared-frozen-loop-stereo-554906', lt(7) - lt(6), fin=.3, fout=.4)
put('sfx', lt(6), br, -25, 0, 'his hard breathing (male-breath-scared-frozen-loop-stereo-554906)', 'S5: he is gasping as he swims')
# B: under water
put('sfx', lt(7) + .05, clip('bubbles-001-539823', 2.2, fade_out=.6), -15, .2, 'bubbles (bubbles-001-539823)', 'S6: bubbles stream from him under water')
put('sfx', wt('out', 7) - .1, clip('bubbles-002-539822', 1.6, fade_out=.5), -19, -.2, 'bubbles (bubbles-002-539822)', 'S6: the current carries him out')
# C: the answer
put('sfx', lt(8) - .1, clip('whoosh-stereo-light-transition-701104', 1.4, fade_out=.5), -15, 0, 'whoosh (whoosh-stereo-light-transition-701104)', 'cut up to the top-down drone: the answer')
t, i = lt(9) + .05, 0
while t < le(9):
    put('sfx', t, clip(STR[i % 3], .6, fade_out=.15), -20, (-.2, .2)[i % 2], f'calm stroke ({STR[i % 3]})' if i < 1 else None, 'S8: he swims sideways, steady strokes')
    t += .8; i += 1
put('sfx', wt('flip', 10) - .05, clip('splash-488507', 1.0, fade_out=.3), -18, 0, 'he rolls onto his back (splash-488507)', 'S9: flips over to float')
put('sfx', we('shout', 11) - .05, clip('men-shouting-hey-57204', 1.1, fade_out=.3), -15, .1, 'his shout "hey!" (men-shouting-hey-57204)', 'S10: arm up, mouth open, shouting to the beach')
t, i = lt(13) + .1, 0
while t < END - .8:
    put('sfx', t, clip(STR[i % 3], .5, fade_out=.12), -21, (-.15, .15)[i % 2], f'step in the shallows ({STR[i % 3]})' if i < 1 else None, 'S12: he wades out through ankle-deep water')
    t += .6; i += 1

# ================================================================== BED
x = loop('postapocalyptic-drone-452999', lt(2) + .3, fin=.3, fout=.3)
put('bed', 0.0, lowpass(x, 1200), -27, 0, 'drone (postapocalyptic-drone-452999)', 'he is being pulled away')
d = lt(3) - lt(2); x = pad(d, (146.8, 220, 293.7, 370), 2400)
x *= ramp(len(x), [(0, -6), (.3, 0), (d - .12, 0), (d, -60)])
put('bed', lt(2), x, -24, 0, 'trailer pad (code-made)', 'MOVIE beat: big Hollywood sound, cut dead at REAL LIFE')
d = lt(8) - .1 - (wt('mouth', 3) - .2); x = loop('drone-15-12-2015-332246', d, fin=1.2, fout=.1)
x *= ramp(len(x), [(0, -6), (lt(4) - wt('mouth', 3), 0), (lt(7) - wt('mouth', 3), 2), (d, 3)])
put('bed', wt('mouth', 3) - .2, lowpass(x, 1000), -28, 0, 'tension drone (drone-15-12-2015-332246)', 'the danger, the choice, the wrong answers')
d = END - (lt(8) - .1); x = pad(d, (110, 164.8, 220, 277.2), 1400)
x *= ramp(len(x), [(0, -40), (1.2, -4), (lt(12) - lt(8), 0), (d - 2.0, 0), (d, -40)])
put('bed', lt(8) - .1, x, -27, 0, 'warm pad (code-made)', "the answer: 'Sideways'. He gets out")

# ================================================================== voice, duck, mix
v, vsr = sf.read(os.path.join(HERE, 'voice.wav'), always_2d=True); v = v.mean(1)
if vsr != SR: g = np.gcd(vsr, SR); v = resample_poly(v, SR // g, vsr // g)
vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = np.convolve((ve > .01).astype(float), np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
duck = {'sfx': 10 ** (-4 * on / 20), 'place': 10 ** (-6 * on / 20), 'bed': 10 ** (-6 * on / 20)}
L = secs(END)
voice = (np.stack([vv, vv], 1) * 10 ** (2 / 20))[:L]
STEM_DB = {'sfx': 1.0, 'place': -2.0, 'bed': 12.0}   # Ep08: voice about 15 dB over everything else together
stems = {k: (STEMS[k] * duck[k][:, None] * 10 ** (STEM_DB[k] / 20))[:L] for k in STEMS}

def lufs(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621]
    y = lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)
    blk, hop = secs(.4), secs(.1); z = np.array([np.mean(np.sum(y[i:i + blk] ** 2, 1)) for i in range(0, len(y) - blk, hop)])
    lk = -0.691 + 10 * np.log10(z + 1e-12); z = z[lk > -70]
    rel = -0.691 + 10 * np.log10(z.mean()) - 10; lk = -0.691 + 10 * np.log10(z + 1e-12)
    return -0.691 + 10 * np.log10(z[lk > rel].mean())
def limit(x, ceil_db=-1.5):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    c = 10 ** (ceil_db / 20); g = np.minimum(1, c / (np.abs(x).max(1) + 1e-12)); w = secs(.005)
    g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return x * g[:, None]
def db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-12)

spk = on[:L] > .9
full = voice + stems['sfx'] + stems['place'] + stems['bed']
nobed = voice + stems['sfx'] + stems['place']
vsfx = voice + stems['sfx']                       # preview gate (c): voice + sound effects only
gain = 10 ** ((-15 - lufs(full)) / 20)
REPORT = {}
for nm, x in (('mix', full), ('mix_nobed', nobed), ('mix_voice_sfx', vsfx)):
    y = limit(x * gain); sf.write(f'{OUT}/{nm}.wav', y.astype(np.float32), SR, subtype='PCM_16')
    REPORT[nm] = dict(lufs=round(lufs(y), 1), peak_db=round(20 * np.log10(np.abs(y).max()), 1))
    if '--mp3' in sys.argv:
        try: sf.write(f'{OUT}/{nm}.mp3', y.astype(np.float32), SR, format='MP3')
        except Exception as e: print('mp3 write failed:', e)
rest = stems['sfx'] + stems['place'] + stems['bed']
REPORT['voice_over_rest_db'] = round(db(voice[spk]) - db(rest[spk]), 1)
for k in stems: REPORT[f'voice_over_{k}_db'] = round(db(voice[spk]) - db(stems[k][spk]), 1)
REPORT['dur'] = round(END, 2); REPORT['cues'] = len(CUES)
print(json.dumps(REPORT, indent=1))
json.dump(REPORT, open(f'{OUT}/report.json', 'w'), indent=1)
json.dump(sorted(CUES, key=lambda c: c['t']), open(f'{OUT}/cues.json', 'w'), indent=1)
# gate (c) gets only the cues that are in its file: given the full list, Gemini 'heard' surf and pads that were not there (Ep08, 23 Dec)
json.dump(sorted([c for c in CUES if c['stem'] == 'sfx'], key=lambda c: c['t']), open(f'{OUT}/cues_voice_sfx.json', 'w'), indent=1)
