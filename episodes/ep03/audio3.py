"""Episode 3 sound (night forest). Real Freesound recordings (CC0) + Kevin MacLeod music (CC BY 4.0), voice on top.
Every cue names its visible cause. Output: out3/mix.wav (48 kHz stereo, -15 LUFS) + out3/cues.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, subprocess, sys, os, numpy as np, soundfile as sf
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02')); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep03'))
import shots as S
from shots import wt

SR = 48000; END = S.END; N = int(END * SR) + SR
LIB = os.path.join(ROOT, 'assets'); OUT = os.path.join(WORK, 'out3'); os.makedirs(OUT, exist_ok=True)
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
    CUES.append(dict(t=round(t0, 2), dur=round(len(x) / SR, 2), id=fid if isinstance(fid, int) else os.path.basename(fid),
                     name=IDX[fid]['name'] if isinstance(fid, int) else os.path.basename(fid), gain=gain_db, cause=cause))


tt = np.arange(N) / SR
def ramp(pts):
    """gain envelope (linear) from (time, dB) points"""
    ts, ds = zip(*pts); return 10 ** (np.interp(tt, ts, ds) / 20)
def steps_at(times, gain, cause, lp=None, pan=0.0):
    """single footsteps cut from a clean 6-step forest recording, one per foot contact"""
    starts = [0.0, .62, 1.24, 1.86, 2.48, 3.10]
    for k, t0 in enumerate(times):
        o = starts[(k * 5 + 1) % 6]
        put(sfx, t0 - .02, 744710, gain + (k % 3 - 1) * 1.2, cause, off=max(0, o - .01), dur=.42, fi=.005, fo=.12, lp=lp, pan=pan)

# ---------- night beds (run under everything; nothing here is a single event)
crick = ramp([(0, -1), (21.6, -1), (29.9, -1), (30.4, 1.5), (34.5, 2.5), (35, 0), (42.9, 0), (43.3, -4), (46.8, -4), (47.6, 0), (51.4, 1), (END, 2)])
put(amb, 0.0, 662095, -13, 'night forest air: crickets and insects all around him (whole film)', off=4, dur=END, fi=.05, fo=1.5, env=crick)
put(amb, 0.0, 587911, -21, 'second cricket layer, wider and further away', off=2, dur=END, fi=.05, fo=1.5, env=crick)
wind = ramp([(0, -2), (10.9, -2), (16.8, -6), (21.6, -3), (24.4, -3), (25.4, 2), (29.3, 2), (29.5, -4), (51.4, -4), (53, 1), (END, 1)])
put(amb, 0.0, 378725, -20, 'wind moving the leaves overhead; louder when the camera rises into the canopy (S6b, S12)', off=3, dur=END, fi=.05, fo=1.5, env=wind)
put(amb, 16.85, 588179, -15, 'the stream beside him as he walks the bank (S5)', off=6, dur=2.3, fi=.25, fo=.6)
fall = ramp([(0, -60), (16.85, -14), (18.9, -6), (19.0, 0), (21.5, 0), (21.6, -60), (END, -60)])
put(amb, 16.85, 348826, -13, 'waterfall ahead, growing as he nears the cliff; full on the cliff shot (S5b)', off=3, dur=21.6 - 16.85, fi=.4, fo=.12, env=fall)
put(amb, 19.0, 178734, -19, 'white water at the foot of the falls (S5b)', off=4, dur=2.6, fi=.2, fo=.12)

# ---------- events, each tied to something on screen
put(sfx, wt('moved') - .1, 164472, -12, 'branch cracks where the eyeshine appears in the trees (S2)', pan=-.35)
put(sfx, wt('moved') + .25, 354103, -24, 'small twigs settle after the crack (S2)', off=.6, dur=1.0, pan=-.35, lp=4000)
# S4 walking: contacts at walk phase .25 + .5n (ph = (t - 10.95) * 1.05)
s4 = [10.95 + (.25 + .5 * n) / 1.05 for n in range(12)]; s4 = [x for x in s4 if x < S.T_TRIP - .05]
steps_at(s4, -15, 'his boots on dry leaves (S4 walk)')
put(sfx, S.T_TRIP - .02, 452570, -13, 'his boot catches the root and snaps a twig (S4b)')
put(sfx, S.T_TRIP + .38, 346692, -12, 'he hits the forest floor (S4c)', fo=.2)
put(sfx, S.T_TRIP + .4, 106130, -13, 'leaves scatter as he lands (S4c)')
put(sfx, S.T_TRIP + .8, 106131, -22, 'leaves settle around him on the ground', dur=.9)
# S5 bank walk: ph = t - 16.85 until he stops at the edge
s5 = [16.85 + .25 + .5 * n for n in range(12)]; s5 = [x for x in s5 if x < S.T_EDGE + 1.7]
steps_at(s5, -17, 'his steps along the stream bank (S5)')
put(sfx, S.T_EDGE + 1.75, 488660, -21, 'pebbles break off the edge and drop into the falls (S5b)', dur=1.8, lp=3500, fo=.4)
# S6 stop: sits against the tree
put(sfx, S.T_SIT + .05, 789038, -14, 'jacket rustles as he lowers himself (S6)')
put(sfx, S.T_SIT + .85, 346695, -19, 'his back and pack settle against the trunk (S6)', lp=1500, fo=.2)
put(sfx, S.T_SIT + .9, 106131, -22, 'leaves under him as he sits', dur=.8)
# S7 torch off, owl
put(sfx, S.T_OFF - .03, 335241, -13, 'he taps the torch button, light dies (S7)', off=.12, dur=.25)
put(sfx, S.T_OWL + .5, 450214, -11, 'the owl on the dead branch hoots (S7b)', off=1.95, dur=1.25, fo=.25, pan=.2)
put(sfx, S.T_OWL + 1.95, 450214, -16, 'the owl hoots again (S7b)', off=7.35, dur=.75, fo=.25, pan=.2)
# S8 send location
put(sfx, S.T_TAP - .03, 335241, -14, 'his thumb taps Send on the screen (S8)', off=.42, dur=.25)
put(sfx, S.T_SENT - .02, 760370, -17, 'message sent sound as the screen turns green (S8)')
# S9 off the cold ground
for k, lt in enumerate(S.LEAF_T):
    put(sfx, lt - .05, 106131 if k % 2 == 0 else 106130, -14 - k % 2, 'he sweeps an armful of leaves onto the pile (S9)', dur=.9)
put(sfx, S.T_BAG + .05, 789038, -15, 'he sits down on the bag (S9)')
put(sfx, S.T_BAG + .4, 106130, -18, 'the leaf pile crunches under the bag')
for b0 in (39.0, 41.6):
    put(sfx, b0, 554906, -27, 'his slow cold exhale, the visible breath cloud (S9)', off=.05, dur=1.2, fi=.15, fo=.4, lp=5000)
# S10 the sound, the deer
put(sfx, wt('sound') - .7, 354103, -15, 'twigs snap off in the dark where the eyes appear (S10)', off=.6, dur=1.1, pan=.25, fo=.3)
put(sfx, S.T_EYE - .05, 554906, -22, 'his sharp breath as he turns to the sound (S10)', off=.05, dur=.7, fi=.05, fo=.3)
steps_at([S.T_STEP + .15, S.T_STEP + .7, S.T_STEP + 1.25], -24, 'deer steps out onto the leaves (S10)', lp=3000, pan=.25)
bolt = ramp([(0, 0), (S.T_BOLT, 0), (S.T_BOLT + .7, -4), (S.T_BOLT + 1.4, -16), (END, -40)])
put(sfx, S.T_BOLT - .05, 452570, -14, 'deer bolts, snapping a twig (S10)', pan=.3)
put(sfx, S.T_BOLT, 825209, -16, 'deer bounds away through the leaves, fading (S10)', off=.07, dur=1.3, fo=.4, lp=3500, env=bolt, pan=.3)
# S11 whistle: three blasts he blows in the close-up
for b in S.BLASTS:
    put(sfx, b - .03, 538422, -13, 'he blows the whistle, one blast (S11)', dur=.26, fo=.05)
    put(sfx, b + .18, 538422, -30, 'the blast echoes back off the trees', dur=.26, fi=.05, fo=.15, lp=2000)

# ---------- music (Kevin MacLeod, CC BY 4.0): low and uneasy while he is lost, warmer when help is near
MUS = f'{LIB}/music'
put(mus, 0.0, f'{MUS}/unseen-horrors.mp3', -10, 'low uneasy drone while he is lost', off=4, dur=48.0, fi=.6, fo=1.5)
put(mus, 47.2, f'{MUS}/lightless-dawn.mp3', -9, 'warmer score once rescuers are near', off=2, dur=END - 47.2, fi=1.5, fo=1.5)

# ---------- voice, duck, mix
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(ROOT, 'episodes/ep03/voice.wav'), '-ar', str(SR), '-ac', '1', f'{OUT}/voice48.wav'], check=True)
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
