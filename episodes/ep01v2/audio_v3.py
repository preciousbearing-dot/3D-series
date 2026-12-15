"""Ep01 remake sound, v3: real recorded CC0 effects (Freesound, assets/sfx, credits in assets/CREDITS.md),
the new Gemini narration (voice.wav, words_new.json) and the original restrained code-made score.
Every cue has a visible cause (written beside it). Times are authored on animation time and mapped to output time.
Output: work/out_ep01v2/mix.wav (48 kHz stereo, -15 LUFS) + cues.json.   python3 episodes/ep01v2/audio_v3.py [--stems]"""
import os, sys, json, subprocess
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import shots
from shots import wt, SPLASH, CLOCK_STOP, FREEZE
SR = 48000; END = shots.END_OUT; N = int(END * SR) + SR
OUT = os.path.join(ROOT, 'work', 'out_ep01v2'); os.makedirs(OUT, exist_ok=True)
SFX = os.path.join(ROOT, 'assets', 'sfx')
rng = np.random.default_rng(7)

def nt(ta):  # animation time -> output time
    return float(np.interp(ta, shots.WARP_O, shots.WARP_N))
def secs(x): return int(round(x * SR))
_cache = {}
def load(name):
    if name not in _cache:
        p = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', os.path.join(SFX, name), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True)
        x = np.frombuffer(p.stdout, 'f4').astype(float)
        env = np.convolve(np.abs(x), np.ones(240) / 240, 'same'); pk = env.max() + 1e-9
        on = int(np.argmax(env > pk * 10 ** (-30 / 20)))   # first moment within 30 dB of the peak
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
def loop(name, dur, skip=0.0):
    x, _ = load(name); x = x[secs(skip):]; out = np.zeros(secs(dur)); i = 0; xf = secs(.5)
    while i < len(out):
        seg_ = x[:len(out) - i].copy()
        if i: seg_[:xf] *= np.linspace(0, 1, min(xf, len(seg_)))[:len(seg_[:xf])]
        out[i:i + len(seg_)] += seg_; i += max(len(x) - xf, 1)
    f = secs(.6); out[:f] *= np.linspace(0, 1, f); out[-f:] *= np.linspace(1, 0, f)
    return out

sfx = np.zeros((N, 2)); amb = np.zeros((N, 2)); mus = np.zeros((N, 2)); CUES = []
def put(buf, ta, x, gain_db=0.0, pan=0.0, name=None, cause=None, out_time=False):
    t0 = ta if out_time else nt(ta)
    i = secs(t0); x = x * 10 ** (gain_db / 20)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], 1) * np.sqrt(2)
    if i < 0: x = x[-i:]; i = 0
    j = min(i + len(x), N); buf[i:j] += x[:j - i]
    if name: CUES.append(dict(t=round(t0, 2), sound=name, cause=cause))
def span(ta, tb): return nt(tb) - nt(ta)

# ---------------- cue sheet
tr = wt('Then'); tdrop = tr + 1.05
put(sfx, 0.0, clip('whoosh-soft-701104.mp3', SPLASH + .1, fade_out=.05), -14, 0, 'wind rush (whoosh-soft-701104)', 'car falling toward the river')
put(sfx, SPLASH - .02, clip('big-splash-water-442773.mp3'), -2, 0, 'big splash (big-splash-water-442773)', 'car hits the river')
put(sfx, SPLASH - .02, clip('big-splash-water-676380.mp3'), -8, .3, 'splash layer (big-splash-water-676380)', 'spray sheets up around the car')
put(sfx, SPLASH, clip('low-impact-boom-348243.mp3'), -8, 0, 'low impact (low-impact-boom-348243)', 'the car slams into the water')
put(sfx, SPLASH + .05, clip('car-impact-metal-crunch-726486.mp3', 1.2), -16, -.2, 'body crunch (car-impact-metal-crunch-726486)', 'the car body takes the hit')
# night river ambience while floating (and again after the underwater beat)
for a, b in ((SPLASH + .3, 31.85), (36.6, END + 1)):
    d = span(a, b) if b < 60 else END - nt(a)
    put(amb, a, loop('river-night-ambience-212145.mp3', d), -21, 0, 'river at night (river-night-ambience-212145)', 'car floating on the river')
    put(amb, a, loop('water-lapping-376796.mp3', d), -22, .2, 'water lapping (water-lapping-376796)', 'water slapping the car body')
    put(amb, a, loop('city-night-distant-traffic-513527.mp3', d), -31, -.3, 'distant city (city-night-distant-traffic-513527)', 'city skyline across the river')
# phone
put(sfx, 7.3, clip('phone-tap-screen-583554.mp3'), -16, .3, 'screen tap (phone-tap-screen-583554)', 'driver taps the phone')
put(sfx, 7.6, clip('phone-dial-tone-432313.mp3', span(7.6, wt("Don't")) + .1, fade_out=.05), -24, .3, 'ring tone (phone-dial-tone-432313)', 'phone screen shows 911 calling')
put(sfx, wt("Don't"), clip('sub-drop-361592.mp3', 1.6), -14, 0, 'sub drop (sub-drop-361592)', 'red X lands on the phone')
# UI: soft swishes and clicks (no synth pops)
for w in ('door', 'windshield', 'wait'):
    put(sfx, wt(w) - .04, clip('swish-swoosh-393811.mp3'), -20, 0, 'card swish (swish-swoosh-393811)', f'choice card for "{w}" slides in')
put(sfx, wt('Pick') - .05, clip('soft-click-ui-528561.mp3'), -18, 0, 'soft click (soft-click-ui-528561)', 'PICK ONE label appears')
for k in range(3):
    put(sfx, FREEZE[0] + k * (FREEZE[1] - FREEZE[0]) / 3, clip('subtle-tick-171697.mp3'), -12, 0, 'count tick (subtle-tick-171697)', f'countdown shows {3 - k}')
put(sfx, FREEZE[0], clip('heartbeat-493132.mp3', span(*FREEZE) + .2), -13, 0, 'heartbeat (heartbeat-493132)', 'everything freezes on the choice')
# A: the door
put(sfx, wt('Open', 2) - .1, clip('car-door-handle-50697.mp3'), -12, .3, 'door handle (car-door-handle-50697)', 'driver pulls the handle')
put(sfx, wt('Open', 2), clip('car-door-open-123020.mp3'), -10, .3, 'door opens (car-door-open-123020)', 'driver door swings open')
put(sfx, wt('Open', 2) + .25, clip('water-rushing-flooding-530167.mp3', span(wt('Open', 2) + .25, 22.45) + .3, from_onset=False, fade_in=.15), -12, .2, 'water rushing in (water-rushing-flooding-530167)', 'river pours through the open door')
put(sfx, 20.3, clip('underwater-bubbles-539823.mp3', 2.2, fade_in=.2), -16, 0, 'gurgle (underwater-bubbles-539823)', 'car tips and sinks fast')
put(sfx, wt('sink') - .03, clip('soft-click-ui-528561.mp3'), -22, 0, 'soft click', 'YOU SINK FASTER label')
put(sfx, 22.45, clip('muffled-underwater-159402.mp3'), -14, 0, 'muffled dip (muffled-underwater-159402)', 'camera drops under the waterline')
put(amb, 22.45, loop('underwater-ambience-482116.mp3', span(22.45, 26.15)), -20, 0, 'underwater bed (underwater-ambience-482116)', 'camera under water beside the door')
put(sfx, wt('pins'), clip('metal-groan-556714.mp3', 2.6, fade_out=.8), -15, 0, 'metal groan (metal-groan-556714)', 'pressure arrows press the door shut')
# B: the windshield
put(sfx, wt('crack') - .02, clip('glass-hammer-hit-540450.mp3'), -9, 0, 'fist hit (glass-hammer-hit-540450)', 'driver strikes the windshield')
put(sfx, wt('crack'), clip('windshield-crack-652438.mp3'), -8, 0, 'windshield crack (windshield-crack-652438)', 'cracks spread but the glass holds')
put(sfx, wt("won't"), clip('soft-click-ui-528561.mp3'), -22, 0, 'soft click', "WON'T BREAK THROUGH label")
# C: waiting, under water
put(sfx, 31.85 - .15, clip('muffled-underwater-159402.mp3'), -10, 0, 'plunge (muffled-underwater-159402)', 'cut to under water, car sinking')
put(amb, 31.85, loop('underwater-ambience-504641.mp3', span(31.85, 36.6)), -16, 0, 'underwater bed (underwater-ambience-504641)', 'deep under water')
put(amb, 32.0, clip('underwater-bubbles-539820.mp3', span(32.0, 36.6), fade_in=.3, fade_out=.6), -18, 0, 'bubbles (underwater-bubbles-539820)', 'bubbles stream from the car')
put(sfx, wt('dark'), clip('sub-drop-674303.mp3', 2.0), -15, 0, 'power dies (sub-drop-674303)', 'headlights go dark')
# all three are traps
for i, w in enumerate((wt('All'), wt('three') + .1, wt('traps'))):
    put(sfx, w, clip('swish-swoosh-321489.mp3'), -17, (i - 1) * .4, 'strike swish (swish-swoosh-321489)', f'red line crosses card {"ABC"[i]}')
put(sfx, wt('traps'), clip('low-impact-boom-348243.mp3'), -13, 0, 'low hit', 'ALL 3 ARE TRAPS lands')
# the way out
put(sfx, wt('window', 1) - 1.6, clip('riser-tension-648614.mp3', 2.0, fade_out=.3), -22, 0, 'soft riser (riser-tension-648614)', 'camera finds the side window')
tb, td, tnp, thit = wt('Seatbelt'), wt('Window', 2), wt('No', 2), wt('glass', 2)
put(sfx, tb + .3, clip('seatbelt-unbuckle-384406.mp3', 1.0), -9, .1, 'belt release (seatbelt-unbuckle-384406)', 'seatbelt unbuckled')
put(sfx, td + .2, clip('power-window-369057.mp3', span(td + .2, tnp), fade_out=.05), -16, .4, 'window motor (power-window-369057)', 'window glass lowering')
put(sfx, tnp, clip('sub-drop-361592.mp3', 1.2), -18, 0, 'power cut (sub-drop-361592)', 'dash lights die, window stops')
put(sfx, thit - .03, clip('glass-hammer-hit-784151.mp3'), -8, .4, 'breaker strike (glass-hammer-hit-784151)', 'breaker hits the side glass')
put(sfx, thit + .01, clip('glass-crack-418194.mp3'), -9, .4, 'glass cracks (glass-crack-418194)', 'crack lines spread from the strike point')
tsh = wt('breaker') + .1
put(sfx, tsh - .03, clip('glass-hammer-hit-862565.mp3', 1.0), -10, .4, 'second strike (glass-hammer-hit-862565)', 'crazed glass gives way')
put(sfx, tsh, clip('glass-window-shatter-221528.mp3'), -5, .4, 'side window shatters (glass-window-shatter-221528)', 'glass bursts into shards')
put(sfx, tr + .2, clip('water-rushing-flooding-530168.mp3', 1.0, from_onset=False, fade_in=.1), -17, .3, 'water slosh (water-rushing-flooding-530168)', 'driver climbs out through the window')
put(sfx, tdrop - .05, clip('body-splash-water-482953.mp3'), -7, .3, 'body splash (body-splash-water-482953)', 'driver drops into the river')
put(sfx, tdrop + .7, clip('gasp-surfacing-water-169931.mp3', 1.5), -14, .2, 'surfacing gasp (gasp-surfacing-water-169931)', 'driver surfaces')
put(sfx, tdrop + 1.4, clip('swimming-530150.mp3', END - nt(tdrop + 1.4), fade_in=.3, fade_out=1.5), -13, .2, 'swimming (swimming-530150)', 'driver swims away from the car')
put(sfx, 55.0, clip('underwater-bubbles-539822.mp3', 4.5, fade_in=.5, fade_out=1.5), -19, -.3, 'car sinking (underwater-bubbles-539822)', 'car goes under behind the swimmer')
put(sfx, 55.5, clip('metal-creak-stress-508281.mp3', 3.0, fade_out=1.0), -21, -.3, 'metal creak (metal-creak-stress-508281)', 'car body groans as it sinks')
for w in (wt('Seatbelt', 2), wt('Window', 3), wt('Out')):
    put(sfx, w - .03, clip('swish-swoosh-422495.mp3'), -18, 0, 'recap swish (swish-swoosh-422495)', 'recap word lands')

# ---------------- score: the original restrained pads (code-made), lower than before; no pulse under narration
def tone(d, f): t = np.arange(secs(d)) / SR; return np.sin(2 * np.pi * f * t)
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = ((f >= lo) & (f <= hi)).astype(float)
    m = np.convolve(m, np.hanning(31) / np.hanning(31).sum(), 'same'); return np.fft.irfft(X * m, len(x))
def pad(d, freqs, cutoff=900):
    x = sum(band(sum(np.sin(2 * np.pi * np.cumsum(np.full(secs(d), f * (1 + dt))) / SR) for dt in (-.003, 0, .004)), 30, cutoff) for f in freqs)
    return x / (np.abs(x).max() + 1e-9)
def fade(x, a, b):
    n = len(x); e = np.ones(n); A = secs(a); B = secs(b); e[:A] = np.linspace(0, 1, A); e[n - B:] *= np.linspace(1, 0, B); return x * e
put(mus, SPLASH, fade(pad(span(SPLASH, FREEZE[0]), (110, 130.8, 164.8)), 1.5, .3), -23)
put(mus, 18.6, fade(pad(span(18.6, 31.85), (110, 130.8, 174.6)), .4, .4), -23)
put(mus, 31.85, fade(pad(span(31.85, 38.15), (82.4, 110, 123.5), 350), .3, .5), -22)
put(mus, 38.15, fade(pad(span(38.15, CLOCK_STOP), (110, 146.8, 164.8)), .6, .2), -21)
put(mus, CLOCK_STOP, fade(pad(END - nt(CLOCK_STOP), (110, 138.6, 164.8, 220), 1400), .05, 2.2), -18)

# ---------------- voice, duck, mix
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(HERE, 'voice.wav'), '-ar', str(SR), '-ac', '1', f'{OUT}/voice48.wav'], check=True)
v, _ = sf.read(f'{OUT}/voice48.wav'); vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = np.convolve((ve > .01).astype(float), np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
duck_m = 10 ** (-8 * on / 20); duck_s = 10 ** (-5 * on / 20)
voice = np.stack([vv, vv], 1) * 10 ** (2 / 20)
mix = (voice + mus * duck_m[:, None] + (amb + sfx) * duck_s[:, None])[:secs(END)]
sf.write(f'{OUT}/mix_raw.wav', mix / (np.abs(mix).max() + 1e-9) * .9, SR)
spk = on[:secs(END)] > .9
def db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-12)
rest = (mus * duck_m[:, None] + (amb + sfx) * duck_s[:, None])[:secs(END)]
print('voice over everything else while speaking: %.1f dB' % (db(voice[:secs(END)][spk]) - db(rest[spk])))
r = subprocess.run(['ffmpeg', '-i', f'{OUT}/mix_raw.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = f"loudnorm=I=-15:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/mix_raw.wav', '-af', af, '-ar', str(SR), f'{OUT}/mix.wav'], check=True)
json.dump(CUES, open(f'{OUT}/cues.json', 'w'), indent=1)
print('cues', len(CUES), 'mix ->', f'{OUT}/mix.wav', '%.2f s' % END)
if '--stems' in sys.argv:
    for nm, x in (('sfx', sfx * duck_s[:, None]), ('amb', amb * duck_s[:, None]), ('mus', mus * duck_m[:, None])):
        x = x[:secs(END)]; print(nm, 'below voice while speaking: %.1f dB' % (db(voice[:secs(END)][spk]) - db(x[spk])))
