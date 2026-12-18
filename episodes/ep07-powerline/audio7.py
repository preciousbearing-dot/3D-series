"""Ep07 'A power line just fell on your car' sound preview (rule 10 gate b and c), built before any animation exists.
Cue times come straight from the narration's real word times (words_new.json), since the shots will be cut to the words.
Real recorded CC0 effects (Freesound, assets/sfx), every one 'verified' in assets/sfx/screen.json. Every effect has a
visible cause in the shot list (PLAN.md section 5), written beside it.
Stems: voice, sfx (things you see happen), place (storm outside, or rain on the roof inside the car), bed (suspense layer).
Bed choice (rule 12): storm wind + rain is the place; the bed is a low electrical drone that drops out at the reveal,
then a calm pad, then tension again for the fire, and a warm pad as he gets clear.
Output: OUT (default work/out_ep07): mix.wav (48 kHz stereo, -15 LUFS), mix_nobed.wav, mix_voice_sfx.wav, cues.json, report.json.
    python3 episodes/ep07-powerline/audio7.py [--mp3]
Narrator voice is never processed (no pitch, breath layers or saturation): it is only placed and gained."""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
WORDS = json.load(open(os.path.join(HERE, 'words_new.json')))
SR = 48000; END = WORDS['dur'] + 1.2; N = int(END * SR) + SR
OUT = os.environ.get('OUT') or os.path.join(ROOT, 'work', 'out_ep07'); os.makedirs(OUT, exist_ok=True)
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

STEMS = {k: np.zeros((N, 2)) for k in ('sfx', 'place', 'bed')}; CUES = []
def put(stem, t0, x, gain_db=0.0, pan=0.0, name=None, cause=None):
    buf = STEMS[stem]; i = secs(t0); x = x * 10 ** (gain_db / 20)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], 1) * np.sqrt(2)
    if i < 0: x = x[-i:]; i = 0
    j = min(i + len(x), N)
    if j > i: buf[i:j] += x[:j - i]
    if name: CUES.append(dict(t=round(t0, 2), stem=stem, sound=name, cause=cause))

# which shots are inside the car (PLAN.md shot list): hand to the door + choices (L2-L4), the reveal (L7), the call (L9)
INSIDE = [(lt(2) - .1, lt(3)), (lt(4) - .05, lt(5)), (lt(7) - .1, le(7) + .3), (lt(9) - .1, wt('wave', 9) - .2)]   # S2W (L3) and the drone are outside
inside = np.zeros(N)
for a, b in INSIDE: inside[secs(a):secs(b)] = 1
inside = np.convolve(inside, np.ones(secs(.15)) / secs(.15), 'same')

# ================================================================== PLACE: the storm outside, rain on the roof inside
d = END + .5
wind = loop('storm-henk-windows-open-718317', d, fin=.3, fout=2.0)
gust = loop('windstorm-262243', d, skip=2.0, fin=1.0, fout=2.0)
rain = loop('forest-light-rain-523391', d, fin=.3, fout=2.0) * .6 + loop('heavy-rain-outside-window-587000', d, fin=.3, fout=2.0)   # heavy rain (Precious 18 Dec)
tt = np.arange(len(wind)) / SR
swell = 10 ** ((3.0 * np.sin(2 * np.pi * .08 * tt + .5) + 2.0 * np.sin(2 * np.pi * .19 * tt + 1.7)) / 20)
out_ = (highpass(wind, 60) * .8 + highpass(gust, 120) * .45 * swell + rain * .5)
in_ = lowpass(out_, 700) * .55
roof = loop('int-rainy-ambience-rain-heard-from-216134', d, fin=.3, fout=2.0)
k = inside[:len(out_)]
place = out_ * (1 - k) + (in_ + roof * .6) * k
place *= ramp(len(place), [(0, 2), (2.5, 0), (le(12), 0), (le(12) + 1.5, -5), (END, -6)])
put('place', 0.0, place, -8, 0, 'storm wind + rain (storm-henk-windows-open-718317, windstorm-262243, forest-light-rain-523391); '
    'inside the car: rain on the roof (int-rainy-ambience-rain-heard-from-216134) with the wind muffled', 'storm just passed; inside shots hear it through the glass')

# ================================================================== SFX: things you see happen
T_SNAP = wt('snapped', 1)
put('sfx', T_SNAP - .05, clip('crack-of-branch-3-164472', 1.6, fade_out=.4), -6, -.4, 'pole snaps (crack-of-branch-3-164472)', 'S1: the pole breaks and leans')
put('sfx', wt('drops', 1) + .15, clip('impact-on-metal-726486', 1.2, fade_out=.4), -12, .2, 'line hits the roof (impact-on-metal-726486)', 'S1: the line lands on the car')
put('sfx', wt('sparks', 1) - .08, clip('flashover-discharge-280kv-367454', 1.4, fade_out=.5), -5, .3, 'arc flash (flashover-discharge-280kv-367454)', 'sparks burst at the hood and door')
# the live line keeps crackling the whole time it is on screen; quieter inside, louder outside
hum = loop('electricity-249596', END - wt('sparks', 1), fin=.4, fout=1.5)
hk = inside[secs(wt('sparks', 1)):secs(wt('sparks', 1)) + len(hum)]
hum *= (1 - .7 * hk) * ramp(len(hum), [(0, 0), (END - wt('sparks', 1), -4)])
put('sfx', wt('sparks', 1) + .3, highpass(hum, 150), -24, .2, 'live line crackle (electricity-249596)', 'sparks keep jumping where the line touches the car and the road')
put('sfx', wt('door', 2) - .05, clip('door-handle-335748', .8, fade_out=.2), -10, .4, 'hand on the door handle (door-handle-335748)', 'S2: his hand reaches the handle')
# choices: a soft click as each card appears, heartbeat under the 3-2-1
for w in ('jump', 'stay', 'push'):
    try: t = wt(w, 3)
    except KeyError: continue
    put('sfx', t - .05, clip('soft-ui-button-click-528561'), -21, 0, 'soft click (soft-ui-button-click-528561)', f'choice card "{w}" appears')
T_PICK = le(4)
put('sfx', wt('pick', 4) - .2, clip('heartbeat-1-164648', (lt(5) - wt('pick', 4)) + .2, fade_out=.4), -14, 0, 'heartbeat (heartbeat-1-164648)', 'freeze on his face while the 3-2-1 counts down')
for i in range(3):
    put('sfx', T_PICK + .45 + i * 1.0, clip('soft-ui-button-click-528561'), -19, 0, 'count click (soft-ui-button-click-528561)', f'countdown {3 - i}')
put('sfx', wt('live', 5) - .1, clip('glitch-noise-1-electrical-transmission-perturbation-369145', 1.0, fade_out=.3), -14, -.2,
    'ground buzz (glitch-noise-1-electrical-transmission-perturbation-369145)', 'choice A plays out: the ground lights up red under his feet')
put('sfx', wt('through', 6) - .1, clip('flashover-discharge-280kv-367454', .9, skip=.3, fade_out=.4), -9, .1, 'arc (flashover-discharge-280kv-367454)', 'choice C plays out: the wire arcs at his hand')
for i, w in enumerate(('rings', 'step')):
    try: t = wt(w, 8)
    except KeyError: continue
    put('sfx', t - .1, clip('whoosh-stereo-light-transition-701104', 1.2, fade_out=.5), -20, (-.3, .3)[i], 'ring pulse (whoosh-stereo-light-transition-701104)', 'S3: a ring of voltage pulses out across the road')
put('sfx', wt('call', 9) - .15, clip('iphone-unlock-and-lock-544371', .6, fade_out=.1), -16, .1, 'phone unlocks (iphone-unlock-and-lock-544371)', 'inside: he picks up his phone to call for help')
T_FIRE = wt('fire', 10)
fire = loop('fire-crackling-676385', le(12) + .8 - (T_FIRE - .3), fin=.8, fout=1.2)
put('sfx', T_FIRE - .3, fire, -13, .3, 'fire crackling (fire-crackling-676385)', 'flames at the hood')
put('sfx', lt(11) - .45, clip('car-door-open-from-inside-with-629322', 1.0, fade_out=.3), -11, .3, 'door opens (car-door-open-from-inside-with-629322)', 'he opens the door')
put('sfx', wt('together', 11, 1) - .05, clip('human-jumping-down-to-gravel-w-819656', 1.0, fade_out=.3), -9, 0, 'jump landing (human-jumping-down-to-gravel-w-819656)', 'he lands clear, feet together')
for w in ('shuffle', 'feet', 'tiny', 'steps'):
    try: t = wt(w, 12)
    except KeyError: continue
    put('sfx', t + .05, clip('gravel-536760', .35, skip=.2, fade_out=.15), -18, -.1, 'shuffle on gravel (gravel-536760)', 'small shuffling steps, feet touching')
# ================================================================== STORM + PEOPLE (Precious, 18 Dec: a real storm, cars on the road, people who stop, police)
# thunder follows each lightning flash in storm7.BOLTS by a beat
for tb, name, g, pan in ((.84, 'thunder3-475094', -5, -.2), (9.6, 'distant-thunder-3-581124', -9, .3), (25.0, 'thunder3-475094', -11, -.3),
                         (33.9, 'distant-thunder-3-581124', -11, .2), (40.85, 'th-loud-2689', -9, -.1), (53.6, 'distant-thunder-3-581124', -11, .3)):
    put('sfx', tb + .12, clip(name, 4.5, fade_out=1.5), g, pan, f'thunder ({name})', f'lightning flash at {tb} s')
put('sfx', .2, clip('passing-car-wet-road-462862', 3.6, fade_out=1.0), -10, .5, 'car passing on the wet road (passing-car-wet-road-462862)', 'S1: the silver car hisses past in the far lane')
put('sfx', 1.35, clip('braking-car-348318', 4.0, fade_out=.8), -13, -.4, 'car brakes hard (braking-car-348318)', 'the blue car behind brakes and stops 10 m back')
put('sfx', 8.6, clip('car-door-opening-and-closing-002-242815', 1.6, fade_out=.4), -15, -.4, 'car door (car-door-opening-and-closing-002-242815)', 'S2W: the blue car driver jumps out')
put('sfx', 12.0, clip('car-door-opening-and-closing-002-242815', 1.6, fade_out=.4), -20, .5, 'car door, further (car-door-opening-and-closing-002-242815)', 'the white car ahead: doors open')
crowd = loop('s41-32-medium-distance-panic-crowd-675052', 36.0, fin=1.5, fout=3.0)
crowd *= ramp(len(crowd), [(0, -3), (5, 0), (14, -4), (26, -9), (36, -12)])
put('sfx', 9.6, highpass(crowd, 200), -21, .1, 'people panicking at a distance (s41-32-medium-distance-panic-crowd-675052)', 'the people from the stopped cars, held back')
put('sfx', 9.9, clip('men-shouting-hey-57204', 1.3, fade_out=.3), -17, -.3, 'shout "hey!" (men-shouting-hey-57204)', 'S2W: the blue car driver shouts as he runs out')
put('sfx', wt('wave', 9) - .05, clip('hey-men-shouting-together-jewish-wedding-527740', .6, fade_out=.15), -15, .3, 'shout "hey!" (hey-men-shouting-together-jewish-wedding-527740)', 'drone: the crowd waves the helper back')
put('sfx', le(9) + .02, clip('men-shouting-hey-57204', 1.0, fade_out=.3), -16, .3, 'shout "hey!" (men-shouting-hey-57204)', 'drone: he stops and backs off')
sir = clip('sirens-658724', END - 44.0, fade_in=2.0, fade_out=1.5)
sir *= ramp(len(sir), [(0, -18), (10.0, 0), (END - 44.0, -1)])
put('sfx', 44.0, lowpass(sir, 3500), -12, -.4, 'police siren getting closer (sirens-658724)', 'the police car arrives behind (49-54 s), light bar flashing')

# ================================================================== BED: suspense layer
x = loop('postapocalyptic-drone-452999', le(6) + .2 - (wt('sparks', 1)), fin=.8, fout=.05)
x *= ramp(len(x), [(0, -4), (lt(3) - wt('sparks', 1), 0), (lt(5) - wt('sparks', 1), 2), (le(6) - wt('sparks', 1), 3)])
put('bed', wt('sparks', 1), lowpass(x, 1200), -27, 0, 'drone (postapocalyptic-drone-452999)', 'the danger, the choice, the wrong answers')
put('bed', lt(7) - 1.7, clip('cinematic-woosh-sfx-009-648614', 1.8, fade_out=.05), -22, 0, 'riser (cinematic-woosh-sfx-009-648614)', 'push in on him before the answer')
d = lt(10) - lt(7); x = pad(d, (110, 164.8, 220), 900)
x *= ramp(len(x), [(0, -40), (1.2, -8), (d - .8, -4), (d, -40)])
put('bed', lt(7), x, -30, 0, 'low pad (code-made)', 'the answer: stay in the car')
d = le(12) + .4 - (lt(10) - .2); x = loop('drone-15-12-2015-332246', d, fin=.6, fout=.6)
put('bed', lt(10) - .2, lowpass(x, 1000), -29, 0, 'tension drone (drone-15-12-2015-332246)', 'fire: he has to get out')
d = END - (lt(13) - .3); x = pad(d, (110, 164.8, 220, 277.2), 1400)
x *= ramp(len(x), [(0, -40), (1.6, -3), (d - 2.5, 0), (d, -40)])
put('bed', lt(13) - .3, x, -27, 0, 'warm pad (code-made)', 'he is clear; the recap')

# ================================================================== voice, duck, mix
v, vsr = sf.read(os.path.join(HERE, 'voice.wav'), always_2d=True); v = v.mean(1)
if vsr != SR: g = np.gcd(vsr, SR); v = resample_poly(v, SR // g, vsr // g)
vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = np.convolve((ve > .01).astype(float), np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
duck = {'sfx': 10 ** (-4 * on / 20), 'place': 10 ** (-6 * on / 20), 'bed': 10 ** (-6 * on / 20)}
L = secs(END)
voice = (np.stack([vv, vv], 1) * 10 ** (2 / 20))[:L]
STEM_DB = {'sfx': 3.0, 'place': 0.0, 'bed': 15.0}   # pass B: storm and bed were 31 and 28 dB under the voice, far too quiet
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
