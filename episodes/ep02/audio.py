"""Episode 2 sound. Real Freesound recordings (CC0) + Kevin MacLeod music (CC BY 4.0), voice on top.
Every cue names its visible cause. Output: out2/mix.wav (48 kHz stereo, -15 LUFS) + out2/cues.json."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import json, subprocess, sys, os, numpy as np, soundfile as sf
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02'))
import shots as S, physics as ph, world as wd
from shots import wt

SR = 48000; END = S.END; N = int(END * SR) + SR
LIB = os.path.join(ROOT, 'assets'); OUT = os.path.join(WORK, 'out2'); os.makedirs(OUT, exist_ok=True)
IDX = {x['id']: x for x in json.load(open(f'{LIB}/sfx/index.json'))}
_c = {}
def secs(x): return int(round(x * SR))
def load(path):
    if path not in _c:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
        if not raw: raise FileNotFoundError(path)
        x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
        w = secs(.05); r = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(w) / w, 'same'))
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

# ---------- shaking strength over the film (follows each shot's own quake clock)
def q_of(t):
    if t < 6.75: return t - 1.9
    if t < 10.95: return 4.9 + (t - 6.75) * .15
    if t < 16.4: return S.q4(t)
    if t < 21.45: return S.q5(t)
    if t < 39.25: return t - .4
    return -1
tt = np.arange(N) / SR
I = np.array([ph.intensity(q_of(t)) if q_of(t) >= 0 else 0.0 for t in tt[::480]])
I = np.interp(tt, tt[::480], I); I = np.convolve(I, np.ones(secs(.08)) / secs(.08), 'same')
SLOW = ((tt >= 6.75) & (tt < 10.95)).astype(float); SLOW = np.convolve(SLOW, np.ones(secs(.15)) / secs(.15), 'same')
bed = I * (1 - .75 * SLOW)

# ---------- ambience
put(amb, 0.0, 192529, -15, 'office room tone, computers on (S1-S2)', off=3, dur=6.9, fo=.4)
put(amb, 10.95, 192529, -21, 'office room tone under the quake (S4-S8)', off=12, dur=23.7, fi=.3, fo=.5)
put(amb, 15.0, 718317, -18, 'wind through the broken windows behind him (S4 on)', off=5, dur=19.6, fi=.6, fo=.5)
put(amb, 39.25, 570015, -15, 'empty lift lobby and stairwell air (S10)', off=4, dur=4.5, fi=.2, fo=.3)
put(amb, 43.75, 570015, -17, 'quiet office after the quake (S11-S12)', off=12, dur=END - 43.75, fi=.3, fo=1.2)
put(amb, 45.2, 93110, -17, 'city sirens outside the dusk window (S12)', off=4, dur=END - 45.2, fi=.5, fo=1.2)

# ---------- the quake itself: beds follow the shaking strength
put(sfx, 1.9, 680510, -14, 'building shaking: rumble bed, strength follows the shake', off=0.5, env=bed, fi=.01, fo=.5)
put(sfx, 1.9, 51114, -18, 'closets, fittings and furniture rattling while it shakes', off=1.0, env=bed, fi=.05, fo=.5)
put(sfx, 1.9, 321812, -17, 'deep sub rumble under the shaking', off=0.0, env=np.clip(I * 1.1, 0, 1), fi=.05, fo=.6)
put(sfx, 1.88, 749465, -9, 'first jolt: whole room lurches (S1)')
put(sfx, 2.0, 329557, -19, 'mug and desk items rattle on his desk (S1-S2)', off=.5, dur=4.7, fo=.4)
put(sfx, 3.0, 710043, -20, 'building structure groans as the window frame sways', off=0, dur=3.7, fo=.5)
put(sfx, wt('run') - .1, 761904, -16, 'his chair rolls back as he stands (S2)')
put(sfx, wt('run') + .2, 459965, -18, 'his running footsteps (S2)', dur=1.6, fo=.2)
put(sfx, S.T_STUM, 346695, -11, 'he is thrown to the floor (S2)')
# S3 slow motion: the world is slowed, so the rumble is slowed and darkened
put(sfx, 6.75, 119782, -16, 'slow-motion: frozen stumble, rumble slowed', rate=.6, dur=4.2, lp=500, fi=.15, fo=.4)
put(sfx, 6.9, 164648, -19, 'his heartbeat while he is frozen mid-fall (S3)', dur=4.0, fo=.4)
# S4 the stairs
put(sfx, 10.95, 459965, -16, 'running footsteps toward the exit (S4)', off=.4, dur=2.3, fo=.15)
put(sfx, wt('floor') - .05, 504626, -10, 'floor throws him down (S4)')
put(sfx, wt('glass') - .02, 448004, -11, 'window pane bursts behind him', pan=-.2)
put(sfx, wt('glass') + .2, 221528, -13, 'second pane bursts', pan=.25)
put(sfx, wt('raining') + .1, 444134, -13, 'third pane bursts', pan=-.1)
put(sfx, wt('glass') + .45, 566446, -15, 'glass shards land on the floor', pan=.1)
put(sfx, wt('raining') + .45, 407431, -16, 'more shards landing')
# S5 doorway: ceiling tiles fall
tr = wd.track(); names = [b['name'] for b in wd.BODIES]
for k, fid in zip(S.TILE_IDS, (148036, 583310, 554367)):
    bi = names.index(f'tile{k}'); y = tr.o['pos'][:, bi, 1]
    if y.min() < .05:
        tl = int(np.argmax(y < .05)) / 30.0 + 4.0
        if 16.4 <= tl < 21.45: put(sfx, tl - .03, fid, -11, f'ceiling tile {k} smashes on the floor near the doorway', dur=1.2, fo=.3)
put(sfx, 16.5, 238288, -18, 'door frame creaks as it twists (S5)', dur=2.5, fo=.4)
put(sfx, 19.1, 521955, -16, 'plaster dust crumbles down on him (flinch)', dur=1.4, fo=.4)
# S6 desk shifts away from him
put(sfx, 23.0, 871017, -13, 'the desk slides away from him (S6)', fo=.2)
put(sfx, 22.0, 554906, -22, 'his scared breathing under the desk', dur=2.4, fo=.3)
# S7-S8
put(sfx, wt('Drop') + .05, 346692, -14, 'he drops to his knees (S7)')
put(sfx, wt('Crawl') + .1, 494795, -18, 'clothes rustle as he crawls under', dur=1.0)
put(sfx, S.T_GRAB, 349273, -15, 'his hand grabs the desk leg (S8)', dur=.6, fo=.2)
for nm, fid, cause in (('mug6', 338018, 'mug falls and breaks'), ('mon5', 321294, 'monitor falls off the next desk')):
    bi = names.index(nm); y = tr.o['pos'][:, bi, 1]; ib = int(np.argmax(y < .12)); tf = ib / 30 + .4
    if 28.9 <= tf < 34.6: put(sfx, tf - .02, fid, -13, cause + ' (S8)', dur=1.8, fo=.3)
put(sfx, S.T_SLIDE, 832998, -10, 'desk slides half a metre, he goes with it (S8)', off=.2, dur=1.6, fo=.3)
put(sfx, S.T_SLIDE + .05, 485145, -16, 'desk legs scrape the floor', dur=1.2, fo=.3)
# S9 power, alarms, sprinklers
put(sfx, S.T_LOUT - .05, 636578, -12, 'lights cut out (S9)')
put(sfx, S.T_LOUT, 404049, -14, 'breaker trips as the lights die')
put(sfx, S.T_ALARM, 405592, -20, 'fire alarm with the strobe (S9-S10)', dur=39.25 - S.T_ALARM + .6, fi=.05, fo=.6)
put(sfx, 39.25, 405592, -30, 'alarm heard from the lobby and stairs (S10)', off=5, dur=4.5, fi=.3, fo=.4, lp=2500)
put(sfx, S.T_SPR, 62403, -17, 'sprinkler heads open, water spray (S9)', dur=39.25 - S.T_SPR + .4, fi=.1, fo=.5)
put(sfx, S.T_SPR + .5, 216134, -22, 'water hitting desks and the floor', dur=39.25 - S.T_SPR - .1, fi=.4, fo=.5)
# S10 lobby and stairs
put(sfx, 39.3, 459965, -24, 'his steps across the lobby', off=1.5, dur=2.3, lp=3000, fo=.3)
put(sfx, 41.75, 410359, -16, 'torch clicks on in the dark stairwell (S10b)')
put(sfx, 41.85, 233258, -16, 'footsteps going down the stairs', dur=1.9, fo=.3)
put(sfx, wt('glass', 2) - .05, 323421, -18, 'glass crunches on the steps', dur=1.0)
# S11 recap under the desk: sprinkler drip continues, very low
put(sfx, 43.75, 683102, -24, 'water drips from the desk edge (S11)', dur=1.4)

# ---------- music (Kevin MacLeod, CC BY 4.0): tense under the quake, calmer at the end
MUS = f'{LIB}/music'
put(mus, 1.9, f'{MUS}/interloper.mp3', -6, 'tense score under the quake', off=0, dur=39.25 - 1.9 + 1.0, fi=1.2, fo=1.2)
put(mus, 39.25, f'{MUS}/lightless-dawn.mp3', -7, 'calm score after the shaking stops', off=0, dur=END - 39.25, fi=1.0, fo=1.5)
m_slow = 1 - .55 * SLOW   # music dips in the slow-motion beat
mus *= m_slow[:, None]

# ---------- voice, duck, mix
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(ROOT, 'episodes/ep02/voice.wav'), '-ar', str(SR), '-ac', '1', f'{OUT}/voice48.wav'], check=True)
v, _ = sf.read(f'{OUT}/voice48.wav'); vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
vv = vv / (np.sqrt(np.mean(vv[np.abs(vv) > .02] ** 2)) + 1e-9) * 10 ** (-16 / 20)
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = (ve > ve.max() * .04).astype(float); on = np.convolve(on, np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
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
