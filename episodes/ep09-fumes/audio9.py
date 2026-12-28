"""Ep09 'Generator fumes are filling your room' sound preview (rule 10 gates b and c). Built from audio8.py (Ep08).
Cue times come straight from the narration's real word times (words_new.json), since the shots will be cut to the words.
Real recorded CC0 effects (Freesound, assets/sfx), every one 'verified' in assets/sfx/screen.json. Every effect has a
visible cause in the shot list (PLAN.md section 5), written beside it.
Stems: voice, sfx (things you see happen), place (the generator and the room or the yard), bed.
The generator (Precious, 28 Dec): loud and clear when the camera is in the same space as it (S2 parlour, S9 yard where it
belongs), muffled and quieter when walls are between it and the camera (bedroom shots: low-passed, a door gap lets a little
more through), and heard through the house wall from the yard while it is still inside (S8, S10, S11). No verified CC0
recording of a generator is in the library, so the engine is a small petrol boat engine at idle (small-boat-engine-179362),
which has the same single-cylinder chug; noted in the report.
Bed choice (rule 12): a low drone at the start, a tension drone that thickens with the CO meter through the wrong answers and
thins as the picture fades in B, then a warm pad from 'Get out' when they reach the fresh air.
Output: OUT (default work/out_ep09): mix.wav (48 kHz stereo, -15 LUFS), mix_nobed.wav, mix_voice_sfx.wav, cues.json, report.json.
    python3 episodes/ep08-rip/audio8.py [--mp3]
Narrator voice is never processed (no pitch, breath layers or saturation): it is only placed and gained."""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
WORDS = json.load(open(os.path.join(HERE, 'words_new.json')))
SR = 48000; END = WORDS['dur'] + 1.2; N = int(END * SR) + SR
OUT = os.environ.get('OUT') or os.path.join(ROOT, 'work', 'out_ep09'); os.makedirs(OUT, exist_ok=True)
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

# shot zones in real time (the shots are cut to the words)
def zone(pairs, soft=.12):
    z = np.zeros(N)
    for a, b in pairs: z[secs(max(0, a)):secs(min(b, END + 1))] = 1
    return np.convolve(z, np.ones(secs(soft)) / secs(soft), 'same')
T_CALL = lt(9) - .05                                                # cut to the yard (S8)
T_IF = wt('if', 8) - .1                                             # S7b: on the way out, past the generator
T_OFF = wt('switch', 8) + .25                                       # he switches it off
PARLOUR = zone([(lt(2) - .05, lt(3) - .05), (T_IF, T_CALL)])       # S2 and S7b: same room as the generator
YARD_GEN = zone([(lt(10) - .05, lt(11) - .05)])                     # S9: the generator outside, where it belongs
OUTSIDE = zone([(T_CALL, END + 1)])                                 # S8-S11: in the yard
BEDROOM = np.clip(1 - PARLOUR - OUTSIDE, 0, 1)                      # every other shot: inside the bedroom
FADE_B = zone([(wt('asleep', 7) - .2, lt(8) - .05)], soft=.6)       # B: the picture fades as he drifts off

# ================================================================== PLACE: the generator, the room, the yard
d = END + .5
eng = loop('small-boat-engine-179362', d, fin=.3, fout=1.0)
eng = highpass(eng, 60)
eng_clear = eng                                                     # same space: full range
eng_wall = lowpass(eng, 320) * 1.6                                  # through the bedroom wall and the door gap
eng_house = lowpass(eng, 220) * 1.4                                 # from the yard, through the house front
n = len(eng); g = lambda z: z[:n]
RUN = np.ones(N); i_off = secs(T_OFF); RUN[i_off:i_off + secs(.45)] = np.linspace(1, 0, secs(.45)) ** 2; RUN[i_off + secs(.45):] = 0
RUN = np.maximum(RUN, YARD_GEN)                                     # off in the house from the switch; S9 shows the rule, running outside
genv = eng_clear * (g(PARLOUR) * 2.6 + g(YARD_GEN) * 2.3) + eng_wall * g(BEDROOM) * .55 * (1 - .4 * g(FADE_B)) \
       + eng_house * g(OUTSIDE) * (1 - g(YARD_GEN)) * .35
genv = genv * g(RUN)
put('place', 0.0, genv, -8, .15, 'generator engine (small-boat-engine-179362): full range in S2 and S9, low-passed through the wall in the bedroom, '
    'through the house front from the yard', 'the generator running in the next room; later the generator outside where it belongs (S9)')
room = loop('room-tone-house-night-656629', d, fin=.5, fout=.5)
put('place', 0.0, room * g(1 - OUTSIDE), -18, 0, 'night room tone (room-tone-house-night-656629)', 'inside the house at night')
fan = loop('room-tone-with-computer-noise-192529', d, fin=.5, fout=.5)
put('place', 0.0, highpass(fan, 200) * g(BEDROOM) * (1 - .6 * g(FADE_B)), -24, -.3, 'pedestal fan whirr (room-tone-with-computer-noise-192529)', 'the fan by the wardrobe, powered by the generator')
cr = loop('night-crickets-734642', d, fin=.4, fout=1.5)
put('place', 0.0, cr * g(OUTSIDE) + lowpass(cr, 900) * g(BEDROOM) * .25, -16, 0, 'night crickets (night-crickets-734642)', 'outside: the yard at night; faint through the bedroom window')
put('place', T_CALL + 1.4, clip('distant-dog-bark-813116', 2.0, fade_out=.6), -24, -.5, 'distant dog (distant-dog-bark-813116)', 'a dog barks somewhere down the street (yard)')

# ================================================================== SFX: things you see happen
put('sfx', .05, phone_layer(clip('sound-design-elements-impact-sfx-ps-749465', 2.5, fade_out=1.2), mix=.6), -16, 0, 'low hit + phone layer (sound-design-elements-impact-sfx-ps-749465)', 'cover title slams in')
put('sfx', wt('wake', 3) - .1, clip('rustling-bed-sheets-644490', 1.6, fade_out=.5), -16, .1, 'bed sheets (rustling-bed-sheets-644490)', 'S3: he sits up in bed')
put('sfx', wt('wake', 3) + .2, clip('wood-creak-single-v1-502505', 1.0, fade_out=.3), -20, .1, 'bed creak (wood-creak-single-v1-502505)', 'S3: the bed takes his weight as he sits up')
put('sfx', T_OFF - .02, clip('mechanical-switch-latch-02-815493', .6, fade_out=.2), -12, .1, 'engine switch (mechanical-switch-latch-02-815493)', 'S7b: he flips the generator switch off; the engine dies')
for w in ('open', 'take', 'wake'):
    put('sfx', wt(w, 4) - .05, clip('soft-ui-button-click-528561'), -21, 0, 'soft click (soft-ui-button-click-528561)', f'choice card "{w}" appears')
put('sfx', wt('pick', 5) - .2, phone_layer(clip('heartbeat-1-164648', (lt(6) - wt('pick', 5)) + .1, fade_out=.4), drive=8.0, mix=1.0), -11, 0, 'heartbeat + phone layer (heartbeat-1-164648)', 'freeze on his face while the 3-2-1 counts down')
for i in range(3):
    put('sfx', le(5) + .45 + i * 1.0, clip('soft-ui-button-click-528561'), -19, 0, 'count click (soft-ui-button-click-528561)', f'countdown {3 - i}')
# A: the window
put('sfx', lt(6) + .1, clip('window-click-and-slide-open-and-669069', 1.6, fade_out=.4), -14, -.3, 'window latch and swing (window-click-and-slide-open-and-669069)', 'S5: he unlatches and opens the window')
# B: lies back down
put('sfx', lt(7) + .05, clip('rustling-bed-sheets-644490', 1.4, skip=1.0, fade_out=.5), -17, .1, 'bed sheets (rustling-bed-sheets-644490)', 'S6: he lies back down')
put('sfx', lt(7) + .4, clip('wood-creak-single-v3-502511', 1.0, fade_out=.3), -21, .1, 'bed creak (wood-creak-single-v3-502511)', 'S6: the bed creaks under him')
# C: the answer, wake the brother, out of the house
put('sfx', lt(8) - .1, clip('whoosh-stereo-light-transition-701104', 1.4, fade_out=.5), -15, 0, 'whoosh (whoosh-stereo-light-transition-701104)', 'the answer: GET OUT')
put('sfx', wt('wake', 8) - .05, clip('thump-cloth-389999', .8, fade_out=.2), -15, -.2, 'hands on his shoulder (thump-cloth-389999)', 'S7: he shakes his brother awake')
put('sfx', wt('wake', 8) + .35, clip('rustling-bed-sheets-644490', 1.2, skip=2.0, fade_out=.4), -18, -.2, 'sheets (rustling-bed-sheets-644490)', 'S7: the brother stirs on his mattress')
for k in range(4):
    put('sfx', T_IF - .9 + k * .26, clip('footsteps-wood-119871', .35, skip=.3 * k, fade_out=.1), -19 + k, (-.2, .2)[k % 2], 'bare feet hurrying to the front door (footsteps-wood-119871)' if k == 0 else None, 'they hurry out through the parlour (end of S7, before the cut outside)')
put('sfx', T_CALL - .45, clip('opening-the-front-door-440919', 1.6, fade_out=.4), -14, 0, 'front door opens (opening-the-front-door-440919)', 'cut to the yard: they come out of the front door')
put('sfx', we('shout', 9) - .05, clip('men-shouting-hey-57204', 1.1, fade_out=.3), -16, -.3, 'his shout "hey!" (men-shouting-hey-57204)', 'S8: hand at his mouth, he shouts for the neighbours')
put('sfx', wt('call', 9) + .05, clip('dialing-numbers-432313', 1.2, fade_out=.3), -21, .25, 'phone keypad (dialing-numbers-432313)', 'S8: or he calls for help')
for w, ln in (('wake', 11), ('get', 11), ('breathe', 11)):
    put('sfx', wt(w, ln) - .03, clip('soft-ui-button-click-528561'), -20, 0, 'click (soft-ui-button-click-528561)', f'recap word "{w}" lands')

# ================================================================== BED
x = loop('postapocalyptic-drone-452999', lt(3) + .3, fin=.3, fout=.3)
put('bed', 0.0, lowpass(x, 1200), -27, 0, 'drone (postapocalyptic-drone-452999)', 'the room filling while he sleeps')
d = lt(8) - .1 - (lt(3) - .2); x = loop('drone-15-12-2015-332246', d, fin=1.2, fout=.1)
x *= ramp(len(x), [(0, -6), (lt(4) - lt(3), 0), (lt(7) - lt(3), 2), (wt('asleep', 7) - lt(3), -2), (d, -6)])
put('bed', lt(3) - .2, lowpass(x, 1000), -28, 0, 'tension drone (drone-15-12-2015-332246)', 'the symptoms, the choice, the wrong answers; it thins as he drifts off in B')
d = END - (lt(8) - .1); x = pad(d, (110, 164.8, 220, 277.2), 1400)
x *= ramp(len(x), [(0, -40), (1.2, -4), (lt(11) - lt(8), 0), (d - 2.0, 0), (d, -40)])
put('bed', lt(8) - .1, x, -27, 0, 'warm pad (code-made)', "the answer: 'Get out'. They reach the fresh air")

# ================================================================== voice, duck, mix
v, vsr = sf.read(os.path.join(HERE, 'voice.wav'), always_2d=True); v = v.mean(1)
if vsr != SR: g = np.gcd(vsr, SR); v = resample_poly(v, SR // g, vsr // g)
vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = np.convolve((ve > .01).astype(float), np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
duck = {'sfx': 10 ** (-4 * on / 20), 'place': 10 ** (-6 * on / 20), 'bed': 10 ** (-6 * on / 20)}
L = secs(END)
voice = (np.stack([vv, vv], 1) * 10 ** (2 / 20))[:L]
STEM_DB = {'sfx': 1.0, 'place': 0.0, 'bed': 12.0}    # aim: voice about 15-18 dB over everything else together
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
for zn, z in (('bedroom', BEDROOM), ('parlour_S2', PARLOUR), ('yard_S9', YARD_GEN), ('yard_house_wall', OUTSIDE * (1 - YARD_GEN))):
    m = (z[:L] > .9) & spk
    if m.any(): REPORT[f'voice_over_generator_{zn}_db'] = round(db(voice[m]) - db(stems['place'][m]), 1)
REPORT['dur'] = round(END, 2); REPORT['cues'] = len(CUES)
print(json.dumps(REPORT, indent=1))
json.dump(REPORT, open(f'{OUT}/report.json', 'w'), indent=1)
json.dump(sorted(CUES, key=lambda c: c['t']), open(f'{OUT}/cues.json', 'w'), indent=1)
# gate (c) gets only the cues that are in its file: given the full list, Gemini 'heard' surf and pads that were not there (Ep08, 23 Dec)
json.dump(sorted([c for c in CUES if c['stem'] == 'sfx'], key=lambda c: c['t']), open(f'{OUT}/cues_voice_sfx.json', 'w'), indent=1)
