"""Episode 4 sound (house fire, 3 A.M.). Real Freesound recordings (CC0) + Kevin MacLeod music (CC BY 4.0), voice on top.
Every cue names its visible cause. Output: out4/mix.wav (48 kHz stereo, -15 LUFS) + out4/cues.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, subprocess, sys, os, numpy as np, soundfile as sf
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02')); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep04'))
import shots as S
from shots import wt

SR = 48000; END = S.END; N = int(END * SR) + SR
LIB = os.path.join(ROOT, 'assets'); OUT = os.path.join(WORK, 'out4'); os.makedirs(OUT, exist_ok=True)
IDX = {x['id']: x for x in json.load(open(f'{LIB}/sfx/index.json'))}
_c = {}
def secs(x): return int(round(x * SR))
def mavg(x, w):
    c = np.cumsum(np.r_[np.zeros(w // 2 + 1), x, np.zeros(w)]); return (c[w:w + len(x)] - c[:len(x)]) / w
def load(path):
    if path not in _c:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
        if not raw: raise FileNotFoundError(path)
        x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
        w = secs(.05); r = np.sqrt(np.maximum(mavg((x ** 2).mean(1), w), 0))
        lvl = np.percentile(r[r > 1e-5], 95) if (r > 1e-5).any() else 1.0
        _c[path] = x / (lvl + 1e-9) * 10 ** (-20 / 20)      # loud part at -20 dBFS RMS
    return _c[path]
def clip(fid): return load(f"{LIB}/../{IDX[fid]['file']}")
def fade(x, a=.02, b=.08):
    x = x.copy(); A = min(secs(a), len(x)); B = min(secs(b), len(x))
    if A: x[:A] *= np.linspace(0, 1, A)[:, None]
    if B: x[-B:] *= np.linspace(1, 0, B)[:, None]
    return x
def lowpass(x, fc):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); X *= (1 / (1 + (f / fc) ** 4))[:, None]
    return np.fft.irfft(X, len(x), axis=0)

sfx = np.zeros((N, 2)); amb = np.zeros((N, 2)); mus = np.zeros((N, 2)); CUES = []
def put(buf, t0, fid, gain_db, cause, off=0.0, dur=None, fi=.02, fo=.08, pan=0.0, env=None, lp=None, rate=1.0):
    x = clip(fid) if isinstance(fid, int) else load(fid)
    x = x[secs(off):]
    if rate != 1.0:   # slow down + lower pitch (slow-motion)
        idx = np.arange(0, len(x) - 1, rate); i0 = idx.astype(int); fr = (idx - i0)[:, None]; x = x[i0] * (1 - fr) + x[i0 + 1] * fr
    if dur is not None: x = x[:secs(dur)]
    if lp: x = lowpass(x, lp)
    x = fade(x, fi, fo) * 10 ** (gain_db / 20)
    if pan: x = x * np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)])
    i = secs(t0); j = min(i + len(x), N); x = x[:j - i]
    if env is not None: x = x * env[i:j, None]
    buf[i:j] += x
    if cause is None: return
    CUES.append(dict(t=round(t0, 2), dur=round(len(x) / SR, 2), id=fid if isinstance(fid, int) else os.path.basename(fid),
                     name=IDX[fid]['name'] if isinstance(fid, int) else os.path.basename(fid), gain=gain_db, cause=cause))


MUS = f'{LIB}/music'
tt = np.arange(N) / SR
def ramp(pts):
    """gain envelope (linear) from (time, dB) points"""
    ts, ds = zip(*pts); return 10 ** (np.interp(tt, ts, ds) / 20)
def tile(buf, t0, t1, fid, gain_db, cause, off=0.0, lp=None, env=None, pan=0.0, xf=.4):
    """loop a recording from t0 to t1 with short crossfades (beds)"""
    x = clip(fid)[secs(off):]; L = len(x); t = t0; first = True
    while t < t1:
        d = min(L / SR, t1 - t + xf)
        put(buf, t, fid, gain_db, cause if first else None, off=off, dur=d, fi=.02 if first else xf, fo=xf, lp=lp, env=env, pan=pan)
        first = False; t += d - xf
hush = ramp([(0, 0), (S.CD0 - .05, 0), (S.CD0 + .25, -16), (S.CD1 - .15, -16), (S.CD1 + .05, 0), (END, 0)])   # the 3-2-1 freeze empties the room
outside = lambda t: S.T4 <= t < S.T4b or S.T10c <= t < S.T11 or t >= S.T12

# ---------- beds
put(amb, 0.0, 656629, -24, 'quiet house at night (room tone) under the bedroom shots', off=3, dur=END, fi=.05, fo=1.5, env=hush)
# the smoke alarm: loud on the cover, then it keeps going under everything, muffled when we are outside
alarm = ramp([(0, 0), (1.6, 0), (2.6, -9), (S.T4 - .05, -9), (S.T4, -22), (S.T4b - .05, -22), (S.T4b, -10), (S.T6, -12), (S.CD0, -14), (S.CD0 + .3, -40),
              (S.CD1 - .1, -40), (S.CD1 + .1, -13), (S.T10c - .05, -14), (S.T10c, -24), (S.T11 - .05, -24), (S.T11, -16), (S.T12 - .05, -16), (S.T12, -30), (END, -34)])
tile(amb, 0.0, END, 369848, -8, 'the smoke alarm on the ceiling: loud on the cover (S1), under every room shot, muffled outside', off=.0, env=alarm, lp=6000)
# fire: a muffled layer (behind the door / through walls) and an open layer (when we see flames)
fm = ramp([(0, -40), (2.6, -30), (5, -24), (S.T5, -22), (S.T6, -20), (S.CD0, -20), (S.CD0 + .3, -36), (S.CD1 - .1, -36), (S.CD1, -18), (S.T_OPEN, -16), (S.T_OPEN + .3, -60),
           (S.T8 - .05, -60), (S.T8, -17), (S.T9 - .05, -14), (S.T9, -60), (S.T10, -60), (S.T10 + .05, -18), (S.T11, -24), (END, -26)])
tile(amb, 0.0, END, 676385, 3, 'fire behind the door and walls, muffled; grows as the smoke thickens', lp=650, env=fm)
fo_ = ramp([(0, -60), (S.T4, -60), (S.T4 + .05, -18), (S.T4b - .05, -18), (S.T4b, -60), (S.T5 - .05, -60), (S.T5, -8), (S.T5b - .05, -8), (S.T5b, -60),
            (S.T_OPEN, -60), (S.T_OPEN + .25, -4), (S.T8 - .3, -8), (S.T8 - .05, -60), (S.T9, -60), (S.T9 + .05, -11), (S.T10 - .05, -11), (S.T10, -60),
            (S.T10c, -60), (S.T10c + .05, -20), (S.T11 - .05, -20), (S.T11, -60), (S.T12, -60), (S.T12 + .05, -18), (END, -20)])
tile(amb, 0.0, END, 558983, 3, 'open fire: the house from outside (S4a/S10c/S12), the stairwell (S5a), the open door (S7), the open test room (S9)', env=fo_)
tile(amb, 0.0, END, 852107, -4, 'second open-fire layer for width', off=1.0, env=fo_, pan=-.2)

# ---------- events (each names what we see)
put(sfx, S.T_UP - .02, 475005, -12, 'sub hit as you jolt awake (cut to S2)', fo=.4)
put(sfx, S.T_UP, 320141, -13, 'the duvet thrown back as you sit up (S2)', dur=1.4, fo=.3)
put(sfx, S.T3 + .6, 590169, -22, 'the house creaks as smoke curls under the door (S3)', lp=3000)
put(sfx, S.T4 - .55, 648614, -14, 'whoosh into the exterior of the burning house (S4a)', fo=.3)
for k, t0 in enumerate(np.arange(S.T4b + .05, S.T4b + 1.0, .52)):
    put(sfx, t0, 864782, -17 - k, 'bare feet on the floor as you get up and step toward the door (S4b)', off=[0.0, .62, 1.3][k % 3], dur=.45, fi=.005, fo=.12)
put(sfx, S.T_NOW - .02, 755054, -11, 'hit on "your clock starts now": the 2:00 timer appears')
put(sfx, S.T5 - .3, 242721, -12, 'fire roar as we cut into the hall and see the stairs burning (S5a)', off=1.2, dur=3.0, fi=.15, fo=.8)
for c0 in (S.wt('few') + .2, S.wt('think') - .1):
    put(sfx, c0, 484026, -10, 'you cough, smoke puffs from your mouth (S5b)', fo=.1)
put(sfx, S.T5b + .1, 508390, -18, 'your shallow, scared breathing in the smoke (S5b)', dur=2.0, fi=.1, fo=.5)
hb = ramp([(0, -60), (S.T6, -30), (S.CD0 - .2, -20), (S.CD0 + .1, -8), (S.CD1 - .1, -6), (S.CD1 + .3, -40), (S.CD1 + .6, -60), (END, -60)])
tile(sfx, S.T6, S.CD1 + .7, 332819, 0, 'your heartbeat while you choose; loudest in the 3-2-1 freeze (S6)', env=hb, lp=900)
import ui4
for tok in ('A:', 'B:', 'C:'):
    put(sfx, ui4.wraw(tok) - .05, 444683, -21, f'card {tok[0]} pops on screen (S6)', dur=.25, fo=.05)
for k in range(3):
    put(sfx, S.CD0 + k, 534094, -9, f'countdown tick: the big {3 - k} appears (freeze)', fo=.05)
put(sfx, S.CD0 + .1, 822419, -17, 'tension riser under the 3-2-1, peaks as it ends', off=4.6, dur=S.CD1 - S.CD0 - .1, fi=.3, fo=.05)
put(sfx, S.CD1 - .02, 754422, -10, 'impact as the freeze breaks into the answer (S7)', dur=3.0, fo=1.0)
put(sfx, S.T_GRAB + .3, 86130, -12, 'your hand turns the door handle (S7)')
put(sfx, S.T_OPEN, 273466, -15, 'the door swings open (S7)', dur=1.4, fo=.4)
put(sfx, S.T_WALL - .3, 186932, -6, 'the wall of heat and smoke blasts in (S7)', off=.5, fo=1.0)
put(sfx, S.T_WALL - .2, 757897, -9, 'boom under the blast', fo=.8)
put(sfx, S.T_WALL - .1, 242721, -10, 'fire roars through the open doorway (S7)', off=2.0, dur=3.0, fi=.05, fo=1.0)
put(sfx, S.wt('Back') - .05, 389999, -16, 'the back of your hand meets the door (S8)', off=.25, dur=.6, fo=.2)
put(sfx, S.wt('hot') - .1, 232841, -20, 'heat ticking and sparks on the hot door as you flinch (S8)', off=2.5, dur=1.4, fi=.05, fo=.5, lp=5000)
put(sfx, S.wt('hot') - .05, 755054, -16, 'hit on "It\'s hot." with the HOT tag')
put(sfx, S.T9 - .3, 648614, -14, 'whoosh up to the fire-test rooms seen from above (S9)', fo=.3)
put(sfx, S.wt('Open', 2) - .1, 242721, -15, 'roar of the open room burning (S9, left room)', off=1.0, dur=2.0, fi=.1, fo=.6, pan=-.4)
put(sfx, S.T10 + .05, 667271, -12, 'you grab the towel (S10a)')
put(sfx, S.T10 + .5, 481863, -16, 'the towel is pushed along the floor into the gap (S10a)', dur=.8, fo=.3)
for k, t0 in enumerate(np.arange(S.T10b + .02, S.T10c - .15, .28)):
    put(sfx, t0, 864782, -18, 'quick bare steps to the window (S10b)', off=[0.0, .62, 1.3][k % 3], dur=.3, fi=.005, fo=.1)
put(sfx, S.T10c + .25, 704392, -12, 'phone flashlight clicks on (S10c)')
put(sfx, S.wt('call') + .05, 178817, -22, 'you dial 9-1-1 (S10c)', dur=1.2, fo=.2)
sir = ramp([(0, -60), (S.wt('wave') - .2, -60), (S.wt('wave') + .3, -26), (S.T11, -30), (S.T12, -24), (END, -24)])
put(amb, S.wt('wave') - .2, 469363, 0, 'distant sirens coming after the call (S10c onward)', off=6.0, dur=END - S.wt('wave') + .2, fi=.4, fo=.5, env=sir)
put(sfx, S.T11 + .2, 481863, -20, 'your knees and hands dragging on the floor as you crawl (S11)', dur=3.0, fi=.2, fo=.4, lp=2500)
put(sfx, S.T12 - .3, 315758, -13, 'the fire truck arrives, lights flashing (S12)', off=.3, dur=END - S.T12 + .3, fi=.3, fo=1.2)
for w in ('Feel', 'Close', 'Signal'):
    put(sfx, S.wt(w) - .03, 755054, -13, f'hit on "{w.upper()}" in the recap (S12)')

# ---------- music (Kevin MacLeod, CC BY 4.0): Interloper drives the danger; Lightless Dawn once help is on the way
mu1 = ramp([(0, -3), (S.T5, 0), (S.CD0 - .1, 0), (S.CD0 + .2, -14), (S.CD1 - .1, -14), (S.CD1 + .1, 1), (S.T10 - .6, 0), (S.T10 + .4, -60), (END, -60)])
put(mus, 0.0, f'{MUS}/interloper.mp3', -4, 'driving tension score through the danger', off=20.0, dur=S.T10 + .5, fi=.3, fo=.6, env=mu1)
put(mus, S.T10 - .2, f'{MUS}/lightless-dawn.mp3', -5, 'the score turns hopeful once you act and call for help', off=190.0, dur=END - S.T10 + .2, fi=.8, fo=1.5)

# ---------- voice, duck, mix
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(ROOT, 'episodes/ep04/voice.wav'), '-ar', str(SR), '-ac', '1', f'{OUT}/voice48.wav'], check=True)
v, _ = sf.read(f'{OUT}/voice48.wav'); vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
vv = vv / (np.sqrt(np.mean(vv[np.abs(vv) > .02] ** 2)) + 1e-9) * 10 ** (-16 / 20)
ve = mavg(np.abs(vv), secs(.05))
on = (ve > ve.max() * .04).astype(float); on = mavg(on, secs(.25)).clip(0, 1)
duck_m = 10 ** (-9 * on / 20); duck_s = 10 ** (-5 * on / 20)
voice = np.stack([vv, vv], 1)
rest = mus * duck_m[:, None] + (amb + sfx) * duck_s[:, None]
mix = (voice + rest)[:secs(END)]
sf.write(f'{OUT}/mix_raw.wav', mix / (np.abs(mix).max() + 1e-9) * .9, SR)
spk = on[:secs(END)] > .9
def db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-12)
V = voice[:secs(END)]
print('voice over everything else while speaking: %.1f dB' % (db(V[spk]) - db(rest[:secs(END)][spk])))
for nm, x in (('music', mus * duck_m[:, None]), ('sfx', sfx * duck_s[:, None]), ('amb', amb * duck_s[:, None])):
    x = x[:secs(END)]; w = secs(.5)
    e = [(round(i / SR, 1), round(db(x[i:i + w][spk[i:i + w]]) - db(V[i:i + w][spk[i:i + w]]), 1)) for i in range(0, len(x) - w, w) if spk[i:i + w].sum() > w * .5]
    e.sort(key=lambda z: -z[1]); print(f'{nm}: gap {db(V[spk]) - db(x[spk]):.1f} dB; loudest vs voice', e[:4])
r = subprocess.run(['ffmpeg', '-i', f'{OUT}/mix_raw.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = f"loudnorm=I=-15:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/mix_raw.wav', '-af', af, '-ar', str(SR), f'{OUT}/mix.wav'], check=True)
json.dump(CUES, open(f'{OUT}/cues.json', 'w'), indent=1)
print('cues', len(CUES), '->', f'{OUT}/mix.wav')
