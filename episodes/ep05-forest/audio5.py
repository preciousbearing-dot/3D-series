"""Ep05 'Lost in the forest at night' sound: Algieba take B (voice.wav, words_new.json), real recorded CC0 effects
(Freesound, assets/sfx), a night-forest bed, and a cinematic suspense bed (drones and swells, no music).
Every effect has a visible cause (written beside it). Times are authored on animation time and mapped to output time.
Stems: voice, sfx (things you see happen), forest (the place), bed (the suspense layer).
Output: work/out_ep05/mix.wav (48 kHz stereo, -15 LUFS), mix_nobed.wav (same mix, same gain, no suspense bed), mix_voice_sfx.wav (voice + effects only),
cues.json.     python3 episodes/ep05-forest/audio5.py [--mp3]
Decodes with soundfile (no ffmpeg needed); loudness is measured with BS.1770 K-weighting and gating."""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'episodes', 'ep01v2'), ROOT]
import shots
from shots import wt, lt, le, FREEZE, blasts, t_trip, SEARCH0
import forest5 as F
SR = 48000; END = shots.END_OUT; N = int(END * SR) + SR
OUT = os.path.join(ROOT, 'work', 'out_ep05'); os.makedirs(OUT, exist_ok=True)
SFX = os.path.join(ROOT, 'assets', 'sfx')
rng = np.random.default_rng(5)

def nt(ta): return float(np.interp(ta, shots.WARP_O, shots.WARP_N))      # animation time -> output time
def secs(x): return int(round(x * SR))
def span(ta, tb): return nt(tb) - nt(ta)

_cache = {}
def load(name):
    if name not in _cache:
        x, sr = sf.read(os.path.join(SFX, name + ('' if name.endswith('.mp3') else '.mp3')), always_2d=True)
        x = x.mean(1)
        if sr != SR:
            g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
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
    """gain curve over n samples from (output_time_rel, dB) points."""
    t = np.arange(n) / SR; tt, dd = zip(*pts); return 10 ** (np.interp(t, tt, dd) / 20)

STEMS = {k: np.zeros((N, 2)) for k in ('sfx', 'forest', 'bed')}; CUES = []
def put(stem, ta, x, gain_db=0.0, pan=0.0, name=None, cause=None, out_time=False):
    t0 = ta if out_time else nt(ta); buf = STEMS[stem]
    i = secs(t0); x = x * 10 ** (gain_db / 20)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], 1) * np.sqrt(2)
    if i < 0: x = x[-i:]; i = 0
    j = min(i + len(x), N)
    if j > i: buf[i:j] += x[:j - i]
    if name: CUES.append(dict(t=round(t0, 2), stem=stem, sound=name, cause=cause))

# ------------------------------------------------------------------ footsteps on dry leaves, one per footfall
GRAINS = []
for nm, on in (('forest-footsteps-6x-744710', (0.05, 0.63, 1.25, 1.87, 2.49, 3.11)), ('footstep-leaves-2-842187', (None,)),
               ('footstep-leaves-842188', (None,)), ('woodland-footsteps-mono-419312', (0.48, 0.83, 1.51, 2.22, 2.86, 3.86, 4.17, 4.82))):
    x, o = load(nm)
    for s in on:
        i = o if s is None else max(0, secs(s) - secs(.02)); g = x[i:i + secs(.42)].copy()
        g[:secs(.004)] *= np.linspace(0, 1, secs(.004)); g[-secs(.15):] *= np.linspace(1, 0, secs(.15))
        GRAINS.append(g / (np.sqrt(np.mean(g[:secs(.2)] ** 2)) + 1e-9) * .12)
_last = [-1]
def step(ta, gain, pan=0.0, cause='', heavy=False, bright=1.0):
    k = int(rng.integers(len(GRAINS)))
    while k == _last[0]: k = int(rng.integers(len(GRAINS)))
    _last[0] = k; g = GRAINS[k]
    if heavy: g = g + .6 * lowpass(g, 400)
    if bright < 1: g = lowpass(g, 2500 + 6000 * bright)
    put('sfx', ta, g, gain + rng.uniform(-1.5, 1.5), pan, None)
    CUES.append(dict(t=round(nt(ta), 2), stem='sfx', sound='leaf step', cause=cause))
def footfalls(t0, t1, rate, ph0=0.0):
    """animation times where ph = ph0 + (t - t0) * rate crosses .25 or .75 (heel strikes of the walk cycle)."""
    out = []; k = int(np.floor((ph0 - .25) * 2)) + 1
    while True:
        t = t0 + ((k * .5 + .25) - ph0) / rate
        if t >= t1: break
        if t >= t0: out.append((t, 'R' if k % 2 == 0 else 'L'))
        k += 1
    return out

# ================================================================== FOREST: the place (always on)
put('forest', 0.0, loop('forest-at-night-ambience-587907', END + .5, fin=1.2, fout=2.5), -22, 0, 'night forest (forest-at-night-ambience-587907)', 'the forest around him')
put('forest', 0.0, loop('north-georgia-forest-ambience-at-night-587787', END + .5, fin=1.5, fout=2.5), -28, .25, 'crickets (north-georgia-forest-ambience-at-night-587787)', 'night forest')
wind = loop('leaves-rustling-in-wind-zoom-h6-378725', END + .5, fin=1.5, fout=2.5)
wind *= ramp(len(wind), [(0, -2), (nt(lt(2)), -2), (nt(lt(2)) + 1.5, 3), (nt(lt(3)), 0), (nt(lt(9)), 0), (nt(lt(9)) + 1, 2), (nt(lt(10)), -1), (END, -1)])
put('forest', 0.0, wind, -29, -.2, 'wind in the leaves (leaves-rustling-in-wind-zoom-h6-378725)', 'leaves moving overhead; gusts as the camera cranes up')
for ta, nm, sk, g, pn, why in ((lt(2) + 1.2, 'birds-of-prey-barred-owl-hooting-784609', 0, -27, -.5, 'wide shot: the forest goes on forever'),
                                (lt(9) + 1.4, 'tawny-owl-in-molkom-sweden-450214', 1.9, -29, .5, 'overhead shot of the clearing'),
                                (lt(12) - 1.0, 'owl-4-871240', 0, -31, -.4, 'sitting still in the dark')):
    put('forest', ta, clip(nm, 3.0, skip=sk, fade_out=.8), g, pn, f'owl ({nm})', why)
for ta, g, pn in ((lt(3) + .8, -30, .4), (lt(8) + 1.0, -31, -.4), (lt(11) + .5, -30, .3)):
    put('forest', ta, clip('tree-creak-05-95263', 2.5, fade_out=.8), g, pn, 'tree creak (tree-creak-05-95263)', 'tall trunks swaying around him')
put('forest', lt(10), clip('whip-poor-wills-at-night-572768', span(lt(10), lt(13)), fade_in=1.5, fade_out=2.0), -33, -.3, 'night birds (whip-poor-wills-at-night-572768)', 'he sits still and the forest comes back')
# the stream: faint when it is pointed out, close while he follows it
put('forest', wt('Follow') - .2, clip('water-flowing-through-close-rapids-4-349063', span(wt('Follow') - .2, wt('climb')), from_onset=False, fade_in=.4, fade_out=.5), -30, -.6, 'stream, far (water-flowing-through-close-rapids-4-349063)', 'camera turns toward the stream')
put('forest', lt(6) - .15, clip('water-flowing-through-close-rapids-6-349067', span(lt(6) - .15, lt(7)) + .1, from_onset=False, fade_in=.15, fade_out=.12), -17, -.45, 'stream close (water-flowing-through-close-rapids-6-349067)', 'he walks beside the water')
wf = clip('ambiance-waterfall-small-close-loop-02-698306', span(lt(6) - .15, lt(7)) + .1, from_onset=False, fade_in=.15, fade_out=.12)
wf *= ramp(len(wf), [(0, -14), (span(lt(6), wt('Ledges')) - .2, -7), (span(lt(6), wt('Ledges')), 0), (span(lt(6), lt(7)), 2)])
put('forest', lt(6) - .15, wf, -16, .1, 'waterfall (ambiance-waterfall-small-close-loop-02-698306)', 'the drop ahead; loud once the camera hangs over it')
put('forest', wt('Ledges') - .05, clip('water-pouring-onto-stone-363119', span(wt('Ledges'), lt(7)) + .1, from_onset=False, fade_in=.1, fade_out=.12), -21, -.2, 'water on rock (water-pouring-onto-stone-363119)', 'water pouring over the lip')
# the freeze: the world holds its breath (forest dips while the 3-2-1 runs)
f0, f1 = secs(nt(FREEZE[0])), secs(nt(FREEZE[1]))
dip = np.ones(N); dip[f0:f1] = 10 ** (-9 / 20)
dip = np.convolve(dip, np.ones(secs(.12)) / secs(.12), 'same'); STEMS['forest'] *= dip[:, None]

# ================================================================== SFX: things you see happen
# S1 hook: something moves in the trees; he snaps his head round
tm = wt('moved')
put('sfx', tm - .3, clip('bushmovement-106114', 1.6, fade_out=.5), -13, .35, 'bush rustle (bushmovement-106114)', 'something moves in the trees (eyes appear)')
put('sfx', tm - .1, clip('crack-of-branch-3-164472'), -17, .4, 'twig snap (crack-of-branch-3-164472)', 'a branch cracks where the eyes are')
put('sfx', tm - .05, clip('fabric-foley-1-789038'), -20, 0, 'jacket rustle (fabric-foley-1-789038)', 'he whips his head round')
put('sfx', 0.0, clip('nylon-jacket-or-raincoat-658410', 1.3, skip=.1, fade_out=.6), -30, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'his jacket as he shifts')
# S3 / S4 the choice: cards, label, countdown
for w_ in ('Walk', 'Follow', 'climb'):
    put('sfx', wt(w_) - .04, clip('swish-single-4-393811'), -22, 0, 'card swish (swish-single-4-393811)', f'choice card for "{w_}" pops in')
put('sfx', wt('Pick') - .05, clip('soft-ui-button-click-528561'), -18, 0, 'soft click (soft-ui-button-click-528561)', 'PICK ONE label')
for k in range(3):
    put('sfx', FREEZE[0] + k * (FREEZE[1] - FREEZE[0]) / 3, clip('menu-selection-click-171697'), -12, 0, 'count tick (menu-selection-click-171697)', f'countdown shows {3 - k}')
# S5 A: walking blind -> roots -> the bad step
tt = t_trip(); ff = footfalls(lt(5), tt, 1.2)
for i, (t_, s_) in enumerate(ff):
    close = t_ < wt('One')
    step(t_, -9 if close else -15, (.15 if s_ == 'R' else -.15), 'his boots in the leaves (low dolly at his feet)' if close else 'his steps (side wide)')
    if close and i in (2, 5):
        put('sfx', t_ + .03, clip('the-snapping-of-twigs-underfoot-379176', .35, skip=.4 * i % 1.2), -19, .1, 'twigs underfoot (the-snapping-of-twigs-underfoot-379176)', 'he steps over roots')
put('sfx', tt - .02, clip('crack-of-branch-3-164472'), -11, 0, 'root snap (crack-of-branch-3-164472)', 'his foot catches the root')
put('sfx', tt + .25, clip('a-body-falling-to-the-ground-853591', 1.1, skip=.0, fade_out=.4), -6, 0, 'body into leaves (a-body-falling-to-the-ground-853591)', 'he goes down into the leaves')
put('sfx', tt + .3, clip('body-fall-04-346692'), -15, 0, 'thud (body-fall-04-346692)', 'he hits the ground')
put('sfx', wt('hurt') - .1, clip('soft-ui-button-click-528561'), -22, 0, 'soft click', 'LOST AND HURT label')
# S6 B: along the stream toward the drop (slower steps, wetter ground)
z_stop = (-6.5 - (F.CLIFF_Z + 1.6)) / .8
for t_, s_ in footfalls(lt(6), min(lt(7), lt(6) + z_stop), 1.15):
    far = t_ >= wt('Ledges')
    step(t_, -24 if far else -14, (.1 if s_ == 'R' else -.1), 'his steps beside the stream' + (' (seen from over the drop)' if far else ''), bright=.6 if far else 1)
put('sfx', wt('Water') - .05, clip('soft-ui-button-click-528561'), -23, 0, 'soft click', 'WATER FINDS THE STEEPEST WAY label')
put('sfx', wt('edge') - .1, clip('slow-pebble-tumble-398698', .9, fade_out=.3), -21, .15, 'pebbles over the lip (slow-pebble-tumble-398698)', 'red line traces the edge he cannot see')
# S7 C: climbing for signal (uphill, heavier steps, phone held up calling)
for i, (t_, s_) in enumerate(footfalls(lt(7), lt(8), 1.0)):
    step(t_, -14, (.12 if s_ == 'R' else -.12), 'his steps up the slope', heavy=True)
    if i % 2 == 1:
        put('sfx', t_ + .02, clip('gravel-536760', .45, fade_out=.25), -24, .1, 'grit slips (gravel-536760)', 'his boot slides on the slope')
put('sfx', lt(7) + .1, clip('nylon-jacket-or-raincoat-658410', span(lt(7), lt(8)) - .2, skip=4.4, fade_in=.2, fade_out=.4), -27, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'arm up, climbing')
put('sfx', lt(7) + .2, clip('ring-back-tone-475550', span(lt(7) + .2, lt(8)) - .1, fade_in=.05, fade_out=.1), -31, .25, 'ring tone (ring-back-tone-475550)', 'phone shows CALLING, nobody picks up')
put('sfx', wt('further') - .05, clip('soft-ui-button-click-528561'), -23, 0, 'soft click', "AWAY FROM WHERE THEY'LL LOOK label")
# S8 the twist: all three keep you moving -> he stops
ts = wt('stop')
for t_, s_ in footfalls(lt(8), ts - .5, 1.1):
    step(t_, -17, (.1 if s_ == 'R' else -.1), 'his steps (cards crossing out above)')
step(ts - .3, -13, 0, 'his last step: he plants his feet and stops')
for i, w_ in enumerate((wt('Every', 2) + .05, wt('those'), wt('keeps'))):
    put('sfx', w_, clip('water-swish-321489'), -19, (i - 1) * .4, 'strike swish (water-swish-321489)', f'red line crosses card {"ABC"[i]}')
# S9 searchers start where you were last seen
put('sfx', wt('Searchers'), clip('whoosh-stereo-light-transition-701104', 1.2, fade_out=.4), -24, 0, 'soft whoosh (whoosh-stereo-light-transition-701104)', 'yellow ring draws around him')
put('sfx', wt('last') - .05, clip('soft-ui-button-click-528561'), -18, 0, 'soft click', 'LAST SEEN pin drops')
put('sfx', wt('findable') - .05, clip('soft-ui-button-click-528561'), -21, 0, 'soft click', 'STAY FINDABLE label')
# S10 sat with the phone: call, no connection, text, sent, light off
put('sfx', wt('Call') - .15, clip('tap-332713'), -14, .2, 'screen tap (tap-332713)', 'his thumb taps call')
put('sfx', wt('Call') + .05, clip('ring-back-tone-475550', span(wt('Call') + .05, wt("Won't")), fade_out=.05), -24, .2, 'ring tone (ring-back-tone-475550)', 'phone screen: CALLING')
put('sfx', wt("Won't"), clip('busy-signal-us-178820', 1.0, fade_out=.2), -22, .2, 'call fails (busy-signal-us-178820)', 'NO CONNECTION')
put('sfx', wt('Text') - .05, clip('iphone-text-type-keypress-keyboard-640365', span(wt('Text'), wt('slip')) - .1, skip=1.2, fade_out=.1), -20, .2, 'typing (iphone-text-type-keypress-keyboard-640365)', 'he types his location')
put('sfx', wt('slip') - .05, clip('message-sent-760370'), -16, .2, 'message sent (message-sent-760370)', 'screen: SENT')
put('sfx', wt('Light') + .12, clip('click-704392'), -12, .2, 'torch off (click-704392)', 'the phone light goes out')
put('sfx', wt('Light') + .35, clip('soft-ui-button-click-528561'), -21, 0, 'soft click', 'BATTERY SAVED label')
# S11 off the cold ground: pack under him, leaves piled on
tp, tl = wt('Sit'), wt('Pile')
put('sfx', tp - .15, clip('nylon-jacket-or-raincoat-658410', 1.1, skip=2.9, fade_out=.4), -18, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'he lifts himself')
put('sfx', tp + .35, clip('bag-drops-494615', .9, from_onset=False, skip=3.15, fade_out=.4), -9, -.1, 'sits on the pack (bag-drops-494615)', 'he drops onto his pack')
put('sfx', tp + .4, clip('the-rustle-of-a-bush-178615'), -20, .1, 'leaves (the-rustle-of-a-bush-178615)', 'leaves crunch under the pack')
put('sfx', wt('Get') - .05, clip('soft-ui-button-click-528561'), -23, 0, 'soft click', 'OFF THE COLD GROUND label')
t_ = tl + .15; k = 0
while t_ < le(11) + .2:
    nm = ('leafpilehit-106130', 'leafrustle-106131', 'the-rustle-of-a-bush-178615')[k % 3]
    put('sfx', t_, clip(nm, .7, fade_out=.3), -15 + rng.uniform(-2, 1), (.25 if k % 2 else -.25), f'leaf scoop ({nm})', 'his hands scoop leaves onto his legs')
    t_ += np.pi / 7.0; k += 1
# S12 that rustle? just a deer
tr = wt('rustle')
put('sfx', tr - .45, clip('bushmovement-106114', 2.0, fade_out=.6), -12, -.35, 'bush rustle (bushmovement-106114)', 'the deer moves through the brush')
put('sfx', tr - .2, clip('crack-of-branch-3-164472'), -20, -.35, 'twig snap (crack-of-branch-3-164472)', 'a twig breaks under the deer')
for t_, _ in footfalls(lt(12), lt(13), .9) + [(a + .06, 0) for a, _ in footfalls(lt(12), lt(13), .9)]:
    step(t_, -27, -.3, 'deer hooves in the leaves', bright=.5)
put('sfx', wt('deer') + .2, clip('the-rustle-of-a-bush-178615', fade_out=.4), -25, -.3, 'leaves (the-rustle-of-a-bush-178615)', 'the deer lowers its head to graze')
# S13 hear voices: three blasts, pause, three; searchers walking in from far off
for b in blasts(0):
    bl = clip('referee-whistle-sound-538422', .34, fade_out=.06)
    put('sfx', b, bl, -8, 0, 'whistle blast (referee-whistle-sound-538422)', 'he blows the whistle (blast dot lights)')
    put('sfx', b + .19, lowpass(bl, 2500), -19, -.5, None); put('sfx', b + .43, lowpass(bl, 1600), -25, .5, None)   # echo off the trees
put('sfx', blasts(0)[0] - .35, clip('fabric-foley-1-789038'), -20, 0, 'jacket rustle (fabric-foley-1-789038)', 'he brings the whistle to his mouth')
put('sfx', wt('Three') + .2, clip('soft-ui-button-click-528561'), -22, 0, 'soft click', '3 BLASTS = HELP label')
t0s = lt(13) - 2.5
for i, (x0, z0) in enumerate(SEARCH0):
    zs = 4.2 + .35 * i; dist = z0 - zs; v = dist / (lt(14) + .6 - t0s)
    for t_, s_ in footfalls(lt(13), shots.END_ANIM, .9 * v, ph0=(lt(13) - t0s) * v * .9 + i * .37):
        d = max(z0 - (t_ - t0s) * v - 1.0, 1.0)
        if t_ - t0s > dist / v: break
        step(t_, -22 - 14 * np.log10(d), (-.35 if i == 0 else .35), f'searcher {i + 1} walking in through the leaves', bright=.35)
# far-off searchers calling: one call just before "Hear voices?", one answering the first three blasts
for to_, g_, pn in ((63.32, -9, -.45), (66.22, -7, .4)):
    hc = lowpass(clip('hey-very-low-4-345083', fade_out=.12), 1700)
    put('sfx', to_, hc, g_, pn, 'far-off searcher calling "Hey!" (hey-very-low-4-345083)', 'searchers calling from the trees (beams off screen)', out_time=True)
    put('sfx', to_ + .23, lowpass(hc, 1100), g_ - 9, -pn, None, out_time=True); put('sfx', to_ + .52, lowpass(hc, 800), g_ - 15, pn * .5, None, out_time=True)
# S14 the beams find him: he stands and waves
put('sfx', lt(14) - .1, clip('nylon-jacket-or-raincoat-658410', 1.4, skip=6.2, fade_out=.5), -16, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'he stands up off the pack')
put('sfx', lt(14) + .1, clip('leafrustle-106131', fade_out=.4), -17, 0, 'leaves (leafrustle-106131)', 'leaves slide off his legs as he stands')
put('sfx', lt(14) + .9, clip('nylon-jacket-or-raincoat-658410', 2.2, skip=1.0, fade_out=.8), -22, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'he waves his arm')
for k, w_ in enumerate((wt('Stop', 2), wt('Stay', 4), wt('Signal', 2))):
    put('sfx', w_ - .03, clip('swinging-staff-whoosh-low-03-422495'), -18, 0, 'recap swish (swinging-staff-whoosh-low-03-422495)', 'recap word lands')

# ================================================================== BED: cinematic suspense (no music)
def drone(name, ta, tb, gain, fin=1.0, fout=1.0, lp=None, skip=0.0, pan=0.0, why=''):
    d = span(ta, tb); x = loop(name, d, skip=skip, fin=fin, fout=fout)
    if lp: x = lowpass(x, lp)
    put('bed', ta, x, gain, pan, f'drone ({name})', why)
    return x
# hook to the choice: a low, uneasy tone; tightens into the countdown
x = loop('ooooo-chorus-and-reverb-607205', span(0, lt(5)), fin=1.5, fout=.3)
x *= ramp(len(x), [(0, -4), (nt(wt('moved')), -1), (nt(lt(3)), -3), (nt(FREEZE[0]), 1), (nt(FREEZE[1]), 2)])
put('bed', 0.0, lowpass(x, 900), -27, 0, 'drone (ooooo-chorus-and-reverb-607205)', 'suspense under the hook and the choice')
# a mid-register string bed so the suspense carries on phone speakers too (the drones sit very low)
for ta, tb, g in ((wt('moved') - .3, FREEZE[1], -31), (lt(5) - .2, wt('stop'), -29)):
    x = highpass(loop('strings-12-400360', span(ta, tb), skip=1.0, fin=1.2, fout=.15), 150)
    put('bed', ta, x, g, 0, 'string bed (strings-12-400360)', 'tension under the hook and the bad choices')
put('bed', wt('moved') - .35, clip('strings-12-400360', 4.0, skip=.4, fade_out=2.0), -26, .2, 'string swell (strings-12-400360)', 'eyes in the dark')
put('bed', FREEZE[0], clip('simple-heartbeat-493132', span(*FREEZE) + .25, fade_out=.15), -11, 0, 'heartbeat (simple-heartbeat-493132)', 'everything freezes on the choice')
# the three wrong ways: darker, heavier
x = loop('postapocalyptic-drone-452999', span(lt(5) - .2, wt('stop')), fin=.6, fout=.05)
x *= ramp(len(x), [(0, -3), (span(lt(5), lt(6)), 0), (span(lt(5), wt('Ledges')), 2), (span(lt(5), lt(8)), 1), (span(lt(5), wt('stop')), 3)])
put('bed', lt(5) - .2, lowpass(x, 1200), -27, 0, 'drone (postapocalyptic-drone-452999)', 'the bad choices play out, the moon dims')
put('bed', lt(5) - .2, lowpass(loop('ooooo-chorus-and-reverb-607205', span(lt(5) - .2, wt('stop')), skip=3.0, fin=.6, fout=.05), 700), -30, 0, None)
put('bed', tt + .25, clip('muffled-distant-explosion-149966', 2.5, fade_out=1.2), -15, 0, 'low impact (muffled-distant-explosion-149966)', 'he falls')
put('bed', wt('edge') - .2, clip('strings-12-400360', 3.0, skip=6.0, fade_in=.3, fade_out=1.2), -25, -.2, 'string swell (strings-12-400360)', 'the edge he cannot see')
put('bed', wt('stop') - 1.9, clip('cinematic-woosh-sfx-009-648614', 2.0, fade_out=.05), -21, 0, 'riser (cinematic-woosh-sfx-009-648614)', 'his steps slow before he stops')
put('bed', wt('stop') - .05, clip('sound-design-elements-impact-sfx-ps-755054'), -13, 0, 'stop hit (sound-design-elements-impact-sfx-ps-755054)', 'STOP lands, he plants his feet')
# the way out: lighter, still suspended, low under the steps
x = loop('ooooo-chorus-and-reverb-607205', span(wt('stop') + .4, lt(12)), skip=8.0, fin=2.5, fout=.6)
put('bed', wt('stop') + .4, lowpass(x, 500), -32, 0, 'drone (ooooo-chorus-and-reverb-607205)', 'calm, but still alone in the dark')
put('bed', tr - .4, clip('strings-12-400360', span(tr - .4, wt('deer') + 1.2), skip=2.0, fade_in=.25, fade_out=1.0), -24, -.2, 'string swell (strings-12-400360)', 'that rustle?')
x = loop('ooooo-chorus-and-reverb-607205', span(lt(12) + .5, lt(14)), skip=14.0, fin=1.5, fout=.4)
x *= ramp(len(x), [(0, -4), (span(lt(12), lt(13)), -2), (span(lt(12), lt(14)), 1)])
put('bed', lt(12) + .5, lowpass(x, 800), -29, 0, 'drone (ooooo-chorus-and-reverb-607205)', 'waiting; headlamps far off')
# found: the tension lets go into a soft, open chord (code-made pad, quiet)
def pad(d, freqs, cutoff=1200):
    t = np.arange(secs(d)) / SR
    x = sum(np.sin(2 * np.pi * f * (1 + dt) * t + p) for f in freqs for dt, p in ((-.003, 0), (0, 1.3), (.004, 2.1)))
    x = lowpass(x, cutoff); return x / (np.abs(x).max() + 1e-9)
d = END - nt(lt(14) - .3); x = pad(d, (110, 164.8, 220, 277.2), 1400)
x *= ramp(len(x), [(0, -40), (1.6, -3), (d - 3.0, 0), (d, -40)])
put('bed', lt(14) - .3, x, -27, 0, 'warm pad (code-made)', 'the beams find him; he stands and waves')
put('bed', lt(14) - .25, clip('whoosh-simple-er-sfx-1-521044', 2.5, fade_out=1.0), -24, 0, 'soft swell (whoosh-simple-er-sfx-1-521044)', 'he stands into the light')

# ================================================================== voice, duck, mix
v, vsr = sf.read(os.path.join(HERE, 'voice.wav'), always_2d=True); v = v.mean(1)
if vsr != SR: g = np.gcd(vsr, SR); v = resample_poly(v, SR // g, vsr // g)
vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = np.convolve((ve > .01).astype(float), np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
duck = {'sfx': 10 ** (-4 * on / 20), 'forest': 10 ** (-6 * on / 20), 'bed': 10 ** (-6 * on / 20)}
voice = np.stack([vv, vv], 1) * 10 ** (2 / 20)
L = secs(END)
STEM_DB = {'sfx': 0.0, 'forest': 3.0, 'bed': 6.0}                  # stem trims after listening checks
stems = {k: (STEMS[k] * duck[k][:, None] * 10 ** (STEM_DB[k] / 20))[:L] for k in STEMS}
voice = voice[:L]

def lufs(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621]
    y = lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)
    blk, hop = secs(.4), secs(.1); z = np.array([np.mean(np.sum(y[i:i + blk] ** 2, 1)) for i in range(0, len(y) - blk, hop)])
    lk = -0.691 + 10 * np.log10(z + 1e-12); z = z[lk > -70]
    rel = -0.691 + 10 * np.log10(z.mean()) - 10; lk = -0.691 + 10 * np.log10(z + 1e-12)
    return -0.691 + 10 * np.log10(z[lk > rel].mean())
def limit(x, ceil_db=-1.5):
    """lookahead peak limiter: gain never above what keeps every sample under the ceiling, smoothed over ~5 ms."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    c = 10 ** (ceil_db / 20); g = np.minimum(1, c / (np.abs(x).max(1) + 1e-12)); w = secs(.005)
    g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return x * g[:, None]

spk = on[:L] > .9
def db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-12)
full = voice + stems['sfx'] + stems['forest'] + stems['bed']
nobed = voice + stems['sfx'] + stems['forest']
vsfx = voice + stems['sfx']                                    # preview gate (c): voice + sound effects only
gain = 10 ** ((-15 - lufs(full)) / 20)
REPORT = {}
for nm, x in (('mix', full), ('mix_nobed', nobed), ('mix_voice_sfx', vsfx)):
    y = limit(x * gain); sf.write(f'{OUT}/{nm}.wav', y.astype(np.float32), SR, subtype='PCM_16')
    REPORT[nm] = dict(lufs=round(lufs(y), 1), peak_db=round(20 * np.log10(np.abs(y).max()), 1))
    if '--mp3' in sys.argv:
        try: sf.write(f'{OUT}/{nm}.mp3', y.astype(np.float32), SR, format='MP3')
        except Exception as e: print('mp3 write failed:', e)
rest = stems['sfx'] + stems['forest'] + stems['bed']
REPORT['voice_over_rest_db'] = round(db(voice[spk]) - db(rest[spk]), 1)
for k in stems: REPORT[f'voice_over_{k}_db'] = round(db(voice[spk]) - db(stems[k][spk]), 1)
REPORT['dur'] = round(END, 2); REPORT['cues'] = len(CUES)
print(json.dumps(REPORT, indent=1))
json.dump(sorted(CUES, key=lambda c: c['t']), open(f'{OUT}/cues.json', 'w'), indent=1)
