"""Episode 1 sound: every cue has a visible cause at that moment (written beside it).
Synthesised with numpy only. Output: out/mix.wav (48 kHz stereo, loudnorm -15 LUFS) + out/cues.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, subprocess, numpy as np, soundfile as sf, sys
sys.path.insert(0, os.path.join(ROOT, 'episodes/ep01')); sys.path.insert(0, ROOT)
from shots import wt, SPLASH, CLOCK_STOP, END

SR = 48000; N = int(END * SR) + SR
rng = np.random.default_rng(7)
OUT = os.path.join(WORK, 'out')

def secs(x): return int(x * SR)
def noise(d): return rng.standard_normal(secs(d))
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = ((f >= lo) & (f <= hi)).astype(float)
    m = np.convolve(m, np.hanning(31) / np.hanning(31).sum(), 'same')
    return np.fft.irfft(X * m, len(x))
def env_ad(d, a, dec, curve=4.0):
    t = np.arange(secs(d)) / SR
    return np.where(t < a, t / max(a, 1e-4), np.exp(-curve * (t - a) / max(dec, 1e-4)))
def tone(d, f, ph=0):
    t = np.arange(secs(d)) / SR
    f = np.broadcast_to(f, t.shape) if np.ndim(f) else f
    return np.sin(2 * np.pi * np.cumsum(np.full(t.shape, 1.0) * f) / SR + ph)
def norm(x, peak=1.0): return x / (np.abs(x).max() + 1e-9) * peak

sfx = np.zeros((N, 2)); amb = np.zeros((N, 2)); mus = np.zeros((N, 2))
CUES = []
def put(buf, t0, x, gain_db=0.0, pan=0.0, name=None, cause=None):
    i = secs(t0); x = x * 10 ** (gain_db / 20)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], 1) * np.sqrt(2)
    j = min(i + len(x), N); buf[i:j] += x[:j - i]
    if name: CUES.append(dict(t=round(t0, 2), sound=name, cause=cause))

# ---------- sound makers
def whoosh(d):
    n = noise(d); x = band(n, 200, 2500) * np.linspace(.2, 1, len(n)) ** 2
    return norm(x)
def splash(big=1.0):
    d = 2.4; boom = tone(d, 48) * env_ad(d, .01, .5) * 1.2
    body = band(noise(d), 300, 6000) * env_ad(d, .02, .9 * big, 3)
    drops = band(noise(d), 1500, 9000) * env_ad(d, .3, 1.6, 3) * (rng.random(secs(d)) > .996) * 6
    return norm(boom * big + body + band(drops, 1500, 9000))
def lapping(d):
    n = band(noise(d), 120, 1400)
    t = np.arange(len(n)) / SR
    lfo = .5 + .5 * np.sin(2 * np.pi * .23 * t) * np.sin(2 * np.pi * .61 * t + 1)
    return norm(n * (.35 + .65 * lfo))
def beep(f=440, d=.32):
    return norm((tone(d, f) + .5 * tone(d, f * 1.5)) * env_ad(d, .01, d, 1.5) * (np.arange(secs(d)) < secs(d) * .9))
def thud(d=.5, f=70):
    return norm(tone(d, f * np.exp(-np.arange(secs(d)) / SR * 4)) * env_ad(d, .005, .25) + .3 * band(noise(d), 80, 900) * env_ad(d, .002, .06))
def pop(f=900):
    d = .12; return norm(tone(d, f * (1 + 2 * np.exp(-np.arange(secs(d)) / SR * 60))) * env_ad(d, .003, .07))
def tick():
    d = .05; return norm(band(noise(d), 2500, 9000) * env_ad(d, .001, .015) + .4 * tone(d, 3200) * env_ad(d, .001, .01))
def heartbeat():
    return norm(np.r_[thud(.25, 55), np.zeros(secs(.12)), .7 * thud(.3, 50)])
def clunk():
    d = .5; return norm(thud(d, 90) + .6 * band(noise(d), 400, 3000) * env_ad(d, .002, .05) + .3 * tone(d, 610) * env_ad(d, .002, .2))
def gush(d):
    n = band(noise(d), 150, 3500); e = np.clip(np.arange(len(n)) / secs(.25), 0, 1) * np.clip((len(n) - np.arange(len(n))) / secs(.6), 0, 1)
    return norm(n * e)
def gurgle(d, rate=9):
    out = np.zeros(secs(d))
    for k in range(int(d * rate)):
        t0 = rng.uniform(0, d - .2); f = rng.uniform(250, 700); b = .09
        g = tone(b, f * (1 + 1.2 * np.arange(secs(b)) / secs(b))) * env_ad(b, .005, .07)
        i = secs(t0); out[i:i + len(g)] += g * rng.uniform(.3, 1)
    return norm(out)
def groan(d=1.6):
    t = np.arange(secs(d)) / SR; f = 70 + 15 * np.sin(2 * np.pi * 1.3 * t)
    x = tone(d, f) + .5 * tone(d, f * 2.01) + .3 * band(noise(d), 60, 400)
    return norm(x * np.sin(np.pi * t / d) ** 1.5)
def crack():
    d = .9; out = np.zeros(secs(d))
    for k in range(14):
        i = secs(rng.uniform(0, .35) ** 1.6); b = band(noise(.05), 1500, 12000) * env_ad(.05, .001, .02)
        out[i:i + len(b)] += b * rng.uniform(.4, 1)
    return norm(out + .4 * band(noise(d), 300, 3000) * env_ad(d, .001, .15))
def shatter():
    d = 1.6; out = crack() if False else np.zeros(secs(d))
    hit = band(noise(d), 800, 14000) * env_ad(d, .002, .25)
    tink = np.zeros(secs(d))
    for k in range(40):
        i = secs(rng.uniform(.05, 1.2)); f = rng.uniform(3000, 8000); b = .06
        g = tone(b, f) * env_ad(b, .001, .04); tink[i:i + len(g)] += g * rng.uniform(.1, .5)
    return norm(hit + tink + .5 * thud(d, 120))
def rumble(d):
    n = band(noise(d), 30, 260); t = np.arange(len(n)) / SR
    return norm(n * (.7 + .3 * np.sin(2 * np.pi * .4 * t)))
def buzz(d):
    t = np.arange(secs(d)) / SR
    x = np.sign(np.sin(2 * np.pi * 100 * t)) * .3 + tone(d, 200) * .3
    gate = (np.sin(2 * np.pi * 9 * t + 3 * np.sin(2 * np.pi * 2.3 * t)) > 0)
    return norm(band(x, 90, 3000) * gate)
def shimmer(d=1.2):
    t = np.arange(secs(d)) / SR; x = sum(tone(d, f) * .3 for f in (1320, 1660, 1980, 2640))
    return norm(x * np.sin(np.pi * t / d) ** 2 * (.6 + .4 * np.sin(2 * np.pi * 12 * t)))
def click():
    d = .08; return norm(band(noise(d), 1500, 7000) * env_ad(d, .001, .01) + tone(d, 1800) * env_ad(d, .001, .015))
def whirr(d, f0=180, f1=260, stop=False):
    t = np.arange(secs(d)) / SR; f = f0 + (f1 - f0) * t / d
    x = tone(d, f) * .5 + .5 * np.sign(tone(d, f * 2)) * .3 + .3 * band(noise(d), 500, 2500)
    e = np.clip(t / .05, 0, 1) * (1 if stop else np.clip((d - t) / .08, 0, 1))
    return norm(band(x, 100, 4000) * e)
def blip_down():
    d = .35; return norm(tone(d, 900 * np.exp(-np.arange(secs(d)) / SR * 8)) * env_ad(d, .003, .3))
def stroke():
    d = .5; return norm(band(noise(d), 300, 3000) * env_ad(d, .08, .3, 3))
def chime():
    d = 2.2; x = sum(tone(d, f) * a for f, a in ((784, 1), (988, .8), (1175, .7), (1568, .4)))
    return norm(x * env_ad(d, .005, 1.6, 3))
def hit():
    d = .6; return norm(thud(d, 60) + .5 * band(noise(d), 1000, 8000) * env_ad(d, .002, .05))
def bubble_bed(d, rate=6):
    return gurgle(d, rate)

# ---------- cue sheet (time, sound, level, visible cause)
tr = wt('Then'); tout_splash = tr + 1.0
put(sfx, 0.0, whoosh(SPLASH + .05), -12, 0, 'wind rush rising', 'car falling toward the water')
put(sfx, SPLASH, splash(1.0), -3, 0, 'big splash', 'car hits the river')
for a, b in ((SPLASH + .6, 31.85), (38.15, 59.6)):
    put(amb, a, lapping(b - a), -24, 0, 'water lapping', 'car floating, water around it')
for i in range(4):
    put(sfx, 7.15 + i * .3 * (i % 2 == 0) + (i // 2) * .6 + (i % 2) * .3, beep(425, .22), -20, .2, 'call tone', 'phone screen shows 911 calling')
put(sfx, wt("Don't"), thud(.6, 60), -9, 0, 'stamp thud', 'red X lands on the phone')
put(sfx, wt('No'), pop(700), -20, 0, 'soft pop', 'NO ONE ARRIVES pill appears')
for w in ('door', 'windshield', 'wait'):
    put(sfx, wt(w), pop(1000), -17, 0, 'card pop', f'choice card for "{w}" appears')
put(sfx, wt('Pick') - .05, pop(600), -17, 0, 'pop', 'PICK ONE pill appears')
for k in range(3):
    put(sfx, 16.0 + k, tick(), -16, 0, 'clock tick', 'countdown clock frozen, seconds pulse')
    put(sfx, 16.0 + k + .45, heartbeat(), -17, 0, 'heartbeat', 'freeze on the choice, driver still')
put(sfx, wt('Open', 2), clunk(), -9, .3, 'door clunk', 'driver door swings open')
put(sfx, wt('Open', 2) + .3, gush(22.4 - wt('Open', 2) - .3), -20, .2, 'water gush', 'water pours through the open door')
put(sfx, 20.3, gurgle(2.1, 12), -18, 0, 'sinking gurgle', 'car tips and sinks fast')
put(sfx, wt('sink'), pop(800), -19, 0, 'pop', 'SINKS FASTER pill')
put(sfx, wt('pins'), groan(1.8), -20, 0, 'pressure groan', 'pressure arrows push on the door')
put(sfx, wt('weight'), pop(700), -19, 0, 'pop', '1 TONNE pill')
put(sfx, wt('crack'), crack(), -9, 0, 'glass crack', 'crack spreads across the windshield')
put(sfx, wt("won't"), thud(.6, 60), -9, 0, 'stamp thud', 'red X over the windshield')
put(amb, 31.85, rumble(36.6 - 31.85), -20, 0, 'underwater rumble', 'camera underwater beside the car')
put(amb, 31.95, bubble_bed(36.6 - 31.95, 7), -23, 0, 'bubbles', 'bubbles rise from the car')
put(sfx, wt('two'), pop(600), -19, 0, 'pop', 'UP TO 2 MIN pill')
put(sfx, wt('dark') - .25, buzz(.3), -20, 0, 'light flicker buzz', 'headlights flicker')
put(sfx, wt('dark'), thud(.4, 45), -14, 0, 'power off thunk', 'headlights go dark')
for i, w in enumerate((wt('All'), wt('three') + .1, wt('traps'))):
    put(sfx, w, hit(), -15, (i - 1) * .4, 'strike', f'red line crosses card {"ABC"[i]}')
put(sfx, wt('window', 1), shimmer(1.3), -22, .3, 'glow shimmer', 'driver window lights up')
tb, td, tnp, thit = wt('Seatbelt'), wt('Window', 2), wt('No', 2), wt('glass', 2)
put(sfx, tb + .35, click(), -13, .1, 'belt click', 'seatbelt released')
put(sfx, tb + .42, whirr(.3, 600, 900), -18, 0, 'belt retract', 'belt slides back')
put(sfx, td + .2, whirr(tnp - td - .2, 170, 230, stop=True), -26, .4, 'window motor', 'window glass lowering')
put(sfx, tnp, blip_down(), -14, 0, 'power-down', 'dash lights cut out, window stops')
put(sfx, thit, shatter(), -5, .4, 'glass shatter', 'breaker hits the side window')
put(sfx, tr + .3, gush(.7), -20, .3, 'water slosh', 'driver climbs out through the window')
put(sfx, tout_splash, splash(.35), -10, .3, 'small splash', 'driver drops into the water')
put(sfx, CLOCK_STOP, chime(), -12, 0, 'success chime', 'clock turns green: YOU MADE IT OUT')
t = tout_splash + .7
while t < 58.6:
    put(sfx, t, stroke(), -21, .2, 'swim stroke' if t < tout_splash + 1 else None, 'swimmer arms moving'); t += .62
for w in (wt('Seatbelt', 2), wt('Window', 3), wt('Out')):
    put(sfx, w, hit(), -13, 0, 'recap hit', 'recap word lands')

# ---------- music: original drone + pulse in A minor, resolves to A major at the escape
def pad(d, freqs, cutoff=900):
    x = sum(band(sum(np.sin(2 * np.pi * np.cumsum(np.full(secs(d), f * (1 + dt))) / SR) for dt in (-.003, 0, .004)), 30, cutoff) for f in freqs)
    return norm(x)
def pulse(d, f, bpm=96):
    out = np.zeros(secs(d)); step = 60 / bpm
    for k in range(int(d / step)):
        g = thud(.35, f) * (1 if k % 2 == 0 else .55); i = secs(k * step); out[i:i + len(g)] += g[:max(0, len(out) - i)]
    return norm(out)
def fade(x, a, b):
    n = len(x); e = np.ones(n); A = secs(a); B = secs(b)
    e[:A] = np.linspace(0, 1, A); e[n - B:] *= np.linspace(1, 0, B); return x * e
put(mus, SPLASH, fade(pad(16.0 - SPLASH, (110, 130.8, 164.8)), 1.5, .3), -20)
put(mus, SPLASH + 1.0, fade(pulse(16.0 - SPLASH - 1.0, 55), .5, .3), -22)
put(mus, 18.6, fade(pad(31.85 - 18.6, (110, 130.8, 174.6)), .4, .4), -20)
put(mus, 18.6, fade(pulse(31.85 - 18.6, 55, 112), .2, .3), -21)
put(mus, 31.85, fade(pad(38.15 - 31.85, (82.4, 110, 123.5), 350), .3, .5), -21)
put(mus, 38.15, fade(pad(CLOCK_STOP - 38.15, (110, 146.8, 164.8)), .6, .2), -19)
put(mus, 43.7, fade(pulse(CLOCK_STOP - 43.7, 55, 128), .3, .2), -20)
put(mus, CLOCK_STOP, fade(pad(END - CLOCK_STOP, (110, 138.6, 164.8, 220), 1400), .05, 2.2), -16)

# ---------- voice, duck, mix
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(ROOT, 'episodes/ep01/voice.wav'), '-ar', str(SR), '-ac', '1', f'{OUT}/voice48.wav'], check=True)
v, _ = sf.read(f'{OUT}/voice48.wav'); vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = (ve > .01).astype(float)
on = np.convolve(on, np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)   # smooth attack/release
duck = 10 ** (-8 * on / 20)
voice = np.stack([vv, vv], 1)
mix = voice * 1.0 + (mus * duck[:, None]) + amb * (10 ** (-4 * on / 20))[:, None] + sfx * (10 ** (-4 * on / 20))[:, None]
mix = mix[:secs(END)]
sf.write(f'{OUT}/mix_raw.wav', mix / (np.abs(mix).max() + 1e-9) * .9, SR)
# level check: voice vs everything else, while speaking
spk = on[:secs(END)] > .9
rest = (mus * duck[:, None] + (amb + sfx) * (10 ** (-4 * on / 20))[:, None])[:secs(END)]
def db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-12)
print('voice over rest while speaking: %.1f dB' % (db(voice[:secs(END)][spk]) - db(rest[spk])))
print('music under voice while speaking: %.1f dB' % (db(voice[:secs(END)][spk]) - db((mus * duck[:, None])[:secs(END)][spk])))
r = subprocess.run(['ffmpeg', '-i', f'{OUT}/mix_raw.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = f"loudnorm=I=-15:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/mix_raw.wav', '-af', af, '-ar', str(SR), f'{OUT}/mix.wav'], check=True)
json.dump(CUES, open(f'{OUT}/cues.json', 'w'), indent=1)
print('cues', len(CUES), 'mix ->', f'{OUT}/mix.wav')
if '--stems' in sys.argv:
    for nm, x in (('sfx', sfx * (10 ** (-4 * on / 20))[:, None]), ('amb', amb * (10 ** (-4 * on / 20))[:, None]), ('mus', mus * duck[:, None])):
        x = x[:secs(END)]
        print(nm, 'gap to voice while speaking %.1f dB' % (db(voice[:secs(END)][spk]) - db(x[spk])))
        # worst 0.5 s windows
        w = secs(.5); e = np.array([db(x[i:i + w][spk[i:i + w]]) - db(voice[:secs(END)][i:i + w][spk[i:i + w]]) if spk[i:i + w].sum() > w * .5 else -99 for i in range(0, len(x) - w, w)])
        top = np.argsort(-e)[:5]; print('   loudest vs voice:', [(round(i * .5, 1), round(e[i], 1)) for i in top])
