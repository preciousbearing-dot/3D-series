"""Ep06 'The ice just broke' sound: Algieba take A (voice.wav, words_new.json), real recorded CC0 effects (Freesound,
assets/sfx, every one verified in screen.json), an open-frozen-lake bed, and a cinematic suspense layer (drones, no music).
Every effect has a visible cause (written beside it). Times are authored on animation time and mapped to output time.
Stems: voice, sfx (things you see happen), lake (the place), bed (the suspense layer).
Output: work/out_ep06/mix.wav (48 kHz stereo, -15 LUFS), mix_nobed.wav, mix_voice_sfx.wav (voice + effects only), cues.json.
    python3 episodes/ep06-ice/audio6.py [--mp3]
Narrator voice is never processed (no pitch, breath layers or saturation): it is only placed and gained."""
import os, sys, json
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, ROOT]
import shots
from shots import wt, lt, le, FREEZE, T_BREAK
SR = 48000; END = shots.END_OUT; N = int(END * SR) + SR
OUT = os.path.join(ROOT, 'work', 'out_ep06'); os.makedirs(OUT, exist_ok=True)
SFX = os.path.join(ROOT, 'assets', 'sfx')
rng = np.random.default_rng(6)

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

STEMS = {k: np.zeros((N, 2)) for k in ('sfx', 'lake', 'wind', 'bed')}; CUES = []
WIND_DB = float(os.environ.get('WIND_DB', -6))
def put(stem, ta, x, gain_db=0.0, pan=0.0, name=None, cause=None, out_time=False):
    t0 = ta if out_time else nt(ta); buf = STEMS[stem]
    i = secs(t0); x = x * 10 ** (gain_db / 20)
    if x.ndim == 1: x = np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], 1) * np.sqrt(2)
    if i < 0: x = x[-i:]; i = 0
    j = min(i + len(x), N)
    if j > i: buf[i:j] += x[:j - i]
    if name: CUES.append(dict(t=round(t0, 2), stem=stem, sound=name, cause=cause))


def wl(word, line, n=1):
    """start of the n-th `word` at or after the start of script line `line`."""
    k = 0
    for w in shots.WORDS['words']:
        if w['s'] >= lt(line) - .01 and w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError((word, line))
def click(ta, why, g=-21): put('sfx', ta, clip('soft-ui-button-click-528561'), g, 0, 'soft click (soft-ui-button-click-528561)', why)

TB = T_BREAK; TOUT = TB + .9              # he breaks through / surfaces
T_OUT = le(11) + .3                        # out of the water onto the ice

# ================================================================== LAKE: the place (always on)
w1 = loop('forest-light-wind-through-bare-trees-637566', END + .5, fin=.8, fout=2.5)
w1 *= ramp(len(w1), [(0, -1), (nt(lt(2)), -1), (nt(lt(2)) + 1.5, 4), (nt(lt(3)), 0), (nt(lt(7)), 0), (nt(lt(7)) + 2.5, 3), (nt(lt(8)), -2),
                     (nt(lt(13)), -2), (nt(lt(13)) + 1, -6), (END, -6)])
put('lake', 0.0, w1, -25, -.2, 'wind over the open ice (forest-light-wind-through-bare-trees-637566)', 'snow drifting across the lake; gusts on the wide crane shots')
put('lake', 0.0, loop('soft-tonal-wind-01-397091', END + .5, fin=1.0, fout=2.5), -31, .3, 'airy wind tone (soft-tonal-wind-01-397091)', 'open, empty lake')
for ta, sk, g, pn, why in ((lt(2) + .9, 0.0, -24, -.5, 'wide crane: the huge frozen lake'),
                           (lt(7) + 1.8, 4.0, -26, .5, 'crane shows how far the shore is'),
                           (lt(10) + .4, 8.0, -28, -.3, 'orbit across the lake to his footprints')):
    put('lake', ta, clip('ice-lake-fractures-737896', 3.0, skip=sk, fade_in=.2, fade_out=1.0), g, pn, 'lake ice booming (ice-lake-fractures-737896)', why)
# water moving in the hole while he is in it; muffled while the camera is below the waterline (S6)
d = span(TOUT - .2, T_OUT); x = loop('water-lapping-on-lake-pukaki-south-528067', d, fin=.4, fout=.8)
x *= ramp(len(x), [(0, 0), (span(TOUT, lt(6)) - .15, 0), (span(TOUT, lt(6)), -14), (span(TOUT, lt(7)) - .2, -14), (span(TOUT, lt(7)), 0), (d, 0)])
put('lake', TOUT - .2, x, -19, .1, 'water lapping in the hole (water-lapping-on-lake-pukaki-south-528067)', 'water moving around him at the broken edge')
put('lake', lt(6) - .1, clip('underwater-ambience-504641', span(lt(6) - .1, lt(7)) + .1, from_onset=False, fade_in=.15, fade_out=.15), -15, 0,
    'underwater hum (underwater-ambience-504641)', 'camera below the waterline')
put('lake', lt(13) - .6, clip('outdoor-winter-ambience-birds-light-wind-260633', span(lt(13) - .6, shots.END_ANIM) + 1.0, from_onset=False, fade_in=1.5, fade_out=1.5),
    -26, 0, 'winter birds, light wind (outdoor-winter-ambience-birds-light-wind-260633)', 'warm low sun on the shore; he is out')
f0, f1 = secs(nt(FREEZE[0])), secs(nt(FREEZE[1]))
dip = np.ones(N); dip[f0:f1] = 10 ** (-9 / 20)
dip = np.convolve(dip, np.ones(secs(.12)) / secs(.12), 'same'); STEMS['lake'] *= dip[:, None]

# ================================================================== WIND: cold wind blowing the whole time he is outside (Precious, 17 Dec)
# A low howl that never stops, a whistling arctic layer that gusts on top, slow gust swells, louder on the wide shots.
# Under the water it does not cut: it is low-passed hard and pulled down, then opens up again when he surfaces.
d = END + .5
howl = loop('wind-phonelines-135779', d, fin=1.2, fout=2.5)
whis = loop('wind-arctic-storm-breeze-003-407011', d, skip=.5, fin=1.5, fout=2.5)
tt = np.arange(len(howl)) / SR
gust = 10 ** ((3.0 * np.sin(2 * np.pi * .071 * tt + .4) + 2.0 * np.sin(2 * np.pi * .127 * tt + 2.1)) / 20)     # slow gusts, +-5 dB
gust2 = 10 ** ((4.0 * np.sin(2 * np.pi * .093 * tt + 1.3) + 2.5 * np.sin(2 * np.pi * .171 * tt)) / 20)
shape = ramp(len(howl), [(0, 0), (nt(lt(2)), 0), (nt(lt(2)) + 1.5, 3), (nt(lt(3)), 0), (nt(lt(7)), 0), (nt(lt(7)) + 2.5, 3), (nt(lt(8)), -1),
                         (nt(lt(10)), 0), (nt(lt(10)) + 1.5, 2), (nt(lt(11)), 0), (nt(lt(13)), 0), (nt(lt(13)) + 1.5, -4), (END, -5)])
wL = highpass(howl, 60) * gust * shape; wR = highpass(whis, 200) * gust2 * shape
W = np.stack([.75 * wL + .35 * 10 ** (-5 / 20) * wR, .45 * wL + .9 * 10 ** (-5 / 20) * wR], 1)
under = np.zeros(len(howl))
for a, b in ((nt(TB + .08), nt(TOUT)), (nt(lt(6) - .1), nt(lt(7)))):
    under[secs(a):secs(b)] = 1
under = np.convolve(under, np.ones(secs(.15)) / secs(.15), 'same')[:, None]
Wm = np.stack([lowpass(W[:, 0], 300), lowpass(W[:, 1], 300)], 1) * 10 ** (-10 / 20)
W = W * (1 - under) + Wm * under
STEMS['wind'][:len(W)] += W[:N] * 10 ** (WIND_DB / 20)
CUES.append(dict(t=0.0, stem='wind', sound='cold wind howl (wind-phonelines-135779) + arctic whistle (wind-arctic-storm-breeze-003-407011)',
                 cause='cold wind blowing across the open ice the whole time he is outside; muffled while the camera is under the water'))

# ================================================================== SFX: things you see happen
# S1 hook: cracks under his boots, the sheet gives way, he drops, surfaces gasping
put('sfx', 0.02, clip('icecrackonpour44-206156', 1.0, fade_out=.3), -13, .1, 'ice creak (icecrackonpour44-206156)', 'cracks already under him on the cover frame')
put('sfx', .42, clip('imp-01-52143', fade_out=.2), -15, -.2, 'ice cracking (imp-01-52143)', 'cyan cracks race out from his boots')
put('sfx', .7, clip('ice-cracking-342546', .6, fade_out=.2), -14, .25, 'ice snaps (ice-cracking-342546)', 'cracks spreading')
put('sfx', TB - .05, clip('ice-breaking-4-666475'), -5, 0, 'ice breaks (ice-breaking-4-666475)', 'the sheet gives way under him')
put('sfx', TB + .08, clip('ice-sheets-breaking-wet-splashing-st-347389', 1.4, fade_out=.5), -9, 0, 'ice sheets into water (ice-sheets-breaking-wet-splashing-st-347389)', 'slabs tip into the hole')
put('sfx', TB + .25, clip('big-water-splash-442773', fade_out=.6), -3, 0, 'plunge (big-water-splash-442773)', 'he drops through, splash')
put('sfx', TB + .38, lowpass(clip('dive-mixdown-67882', .7, fade_out=.3), 900), -10, 0, 'under (dive-mixdown-67882)', 'he goes under for a moment')
put('sfx', TOUT - .05, clip('splash-398032'), -9, 0, 'surfaces (splash-398032)', 'he bursts back up')
put('sfx', TOUT + .02, clip('gasp-inhale-169931', fade_out=.15), -6, 0, 'cold-shock gasp (gasp-inhale-169931)', 'mouth open, gasping, vapour bursts')
put('sfx', TOUT + .3, clip('splashes-in-a-bathtub-382649', 1.4, fade_out=.6), -15, .1, 'thrashing (splashes-in-a-bathtub-382649)', 'arms thrash at the edge')
br = clip('male-breath-scared-frozen-loop-stereo-554906', span(TOUT + 1.0, lt(3)), fade_in=.3, fade_out=1.0)
put('sfx', TOUT + 1.0, br, -25, 0, 'fast breathing (male-breath-scared-frozen-loop-stereo-554906)', 'his chest heaving, breath clouds')
put('sfx', TOUT + .1, clip('nylon-jacket-or-raincoat-658410', 1.0, fade_out=.4), -22, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'his wet parka against the ice')
# S3 / S4 the choice: one action and one card per option, then the countdown
put('sfx', wt('Pull') + .05, clip('splash-398032'), -14, -.15, 'hands slap the edge (splash-398032)', 'option A: gloves slap onto the ice edge')
put('sfx', wt('Take') + .15, clip('zippering-a-backpack-469296', .7, fade_out=.25), -16, .15, 'zip tug (zippering-a-backpack-469296)', 'option B: he tugs his jacket zip')
put('sfx', wt('swim') + .05, clip('splash-488507', fade_out=.3), -20, 0, 'small splash (splash-488507)', 'option C: he turns to the far shore')
for w_ in ('Pull', 'Take', 'swim'):
    put('sfx', wt(w_) - .04, clip('swish-single-4-393811'), -22, 0, 'card swish (swish-single-4-393811)', f'choice card for "{w_}" pops in')
click(wt('Pick') - .05, 'PICK ONE label', -18)
for k in range(3):
    put('sfx', FREEZE[0] + k * (FREEZE[1] - FREEZE[0]) / 3, clip('menu-selection-click-171697'), -12, 0, 'count tick (menu-selection-click-171697)', f'countdown shows {3 - k}')
# S5 A: he heaves up, the edge snaps, he drops back; again
for i, t1 in enumerate((wt('weight') - .5, wt('Again') - .7)):
    put('sfx', t1 + .05, clip('splash-488507', .8, fade_out=.3), -17, 0, 'water streams off him (splash-488507)', 'he heaves up out of the water')
    put('sfx', t1 + .58, clip('breaking-ice-422621', .8, skip=.3 * i, fade_out=.3), -6, 0, 'edge snaps (breaking-ice-422621)', 'the ice edge breaks under his chest')
    put('sfx', t1 + .6, clip('ice-cracking-342546', .5, skip=.2 * i, fade_out=.2), -12, .2, 'ice snap (ice-cracking-342546)', 'shards break off')
    put('sfx', t1 + .74, clip('rock-splash-583348', 1.2, fade_out=.5), -8, 0, 'drops back (rock-splash-583348)', 'he falls back into the water')
click(wt('weight') - .1, 'WEIGHT ON THE BROKEN EDGE label')
# S6 B: below the waterline, air bubbles out of the jacket, he sinks; zips it back
put('sfx', lt(6) + .05, clip('cloth-plastic-jacket-2-478194', 1.2, fade_out=.5), -15, 0, 'jacket (cloth-plastic-jacket-2-478194)', 'jacket pulled half open')
put('sfx', lt(6) + .2, lowpass(clip('bubbles-001-539823', span(lt(6) + .2, wt('Keep')), fade_out=.3), 2500), -14, 0, 'air bubbles (bubbles-001-539823)', 'silver bubbles stream out of the jacket')
put('sfx', wt('Keep') + .05, clip('zippering-a-backpack-469296', .8, fade_out=.25), -14, 0, 'zip (zippering-a-backpack-469296)', 'he zips the jacket back up')
click(wt('Keep') - .05, 'KEEP IT ON label')
# S7 C: strokes that shorten and stop
x = loop('splashes-in-a-bathtub-382649', span(lt(7), lt(8)), fin=.2, fout=.8)
x *= ramp(len(x), [(0, 0), (span(lt(7), lt(8)) * .6, -8), (span(lt(7), lt(8)), -24)])
put('sfx', lt(7), x, -13, 0, 'swim strokes (splashes-in-a-bathtub-382649)', 'his strokes, shorter and shorter')
click(wt('quit') - .05, 'ARMS QUIT label')
# S8 the reveal: the three cards cross out, then he breathes
for i, w_ in enumerate((wt('All'), wt('three'), wt('burn'))):
    put('sfx', w_, clip('water-swish-321489'), -19, (i - 1) * .4, 'strike swish (water-swish-321489)', f'red line crosses card {"ABC"[i]}')
put('sfx', le(8) + .1, clip('inhale-exhale-273979', fade_out=.3), -13, 0, 'slow breath (inhale-exhale-273979)', 'he takes a long, slow breath; vapour puffs slow down')
# S9 the clock: gloves stiffening
put('sfx', wl('arms', 9) + .1, clip('fabric-foley-1-789038', fade_out=.3), -22, .2, 'gloves (fabric-foley-1-789038)', 'his gloved fingers curl and stiffen')
click(wt('gasp') - .05, 'GASP EASES label')
click(wt('Ten') - .05, '~10 MIN label', -18)
# S10 turn back the way you came
put('sfx', lt(10) + .15, clip('slosh-a-393494', 1.5, fade_out=.5), -16, 0, 'water swirls (slosh-a-393494)', 'he turns in the water to face his footprints')
put('sfx', wt('held') - .1, clip('whoosh-simple-er-sfx-1-521044', 1.2, fade_out=.4), -24, 0, 'soft whoosh (whoosh-simple-er-sfx-1-521044)', 'dashed arrow draws along the footprints')
# S11 arms flat, kick, slide out
put('sfx', lt(11) + .05, clip('splash-398032'), -12, 0, 'arms flat on the ice (splash-398032)', 'he lays both forearms flat on the edge')
x = loop('splashes-in-a-bathtub-382649', span(wt('Kick') - .1, wt('Slide') + .2), skip=2.0, fin=.1, fout=.3)
put('sfx', wt('Kick') - .1, x, -11, 0, 'kicking (splashes-in-a-bathtub-382649)', 'his legs kick up behind him')
# the slide out (Precious, 17 Dec: the old drag sounded like a floor, not ice): a smooth glassy hiss on hard ice, his wet jacket
# rubbing over it, and only a little of the heavy body drag underneath for weight. Swells in as he gains speed, eases off as he stops.
ds = span(wt('Slide'), T_OUT) + .35
x = lowpass(clip('skating-379329', ds, skip=.3, fade_in=.15, fade_out=.45), 3200) * ramp(secs(ds), [(0, -6), (.5, 0), (ds - .5, 0), (ds, -8)])
put('sfx', wt('Slide') - .05, x, -11, 0, 'glide on ice (skating-379329, low-passed)', 'his body glides over the smooth ice')
x = lowpass(clip('sliding-against-console-371022', ds, fade_in=.08, fade_out=.4), 7000)
put('sfx', wt('Slide'), x, -10, .1, 'wet jacket slides (sliding-against-console-371022)', 'his parka rubs over the ice as he slides out on his belly')
put('sfx', wt('Slide') + .05, clip('r18-35-drag-body-across-floor-481863', ds - .1, fade_in=.1, fade_out=.4), -20, 0, 'body weight (r18-35-drag-body-across-floor-481863, low)', 'the weight of him moving across the ice')
put('sfx', wt('Slide') + .25, clip('splash-488507', fade_out=.4), -18, 0, 'water pours off (splash-488507)', 'water streams off him as he slides out')
for w_, nm in (('flat', 'ARMS FLAT'), ('Kick', 'KICK'), ('Slide', 'SLIDE')):
    click(wt(w_) - .05, f'{nm} step label', -23)
# S12 don't stand; roll away
click(wt("Don't") - .05, "DON'T STAND label", -18)
ra, rb = wt('Roll') - .1, wt('warm') + .2
for k, u in enumerate((.18, .42, .6, .8)):
    put('sfx', ra + u * (rb - ra), clip('blanket-movement-6-320144', .7, skip=.3 * k, fade_out=.3), -13, (.2 if k % 2 else -.2), 'roll on snow (blanket-movement-6-320144)', 'he rolls over on the snow-dusted ice')
put('sfx', ra + .1, clip('nylon-jacket-or-raincoat-658410', span(ra, rb), skip=2.0, fade_in=.2, fade_out=.5), -20, 0, 'jacket (nylon-jacket-or-raincoat-658410)', 'his parka as he rolls')
# S13 someone on the shore: dog, a call, the recap
put('sfx', lt(13) + .2, clip('distant-dog-bark-813116', fade_out=.3), -14, .45, 'dog bark (distant-dog-bark-813116)', 'the dog on the shore barks')
put('sfx', lt(13) + 1.6, lowpass(clip('trap-hey-390533', fade_out=.15), 2200), -13, .4, 'call from the shore "Hey!" (trap-hey-390533)', 'the figure on the shore waves and calls')
put('sfx', lt(14) + .4, clip('dogs-barking-in-distance-rural-581478', 2.5, fade_out=1.0), -22, .45, 'dog barks (dogs-barking-in-distance-rural-581478)', 'dog running on the shore')
for k, w_ in enumerate((wt('Breathe', 2), wt('Turn', 2), wt('Roll', 2))):
    put('sfx', w_ - .03, clip('swinging-staff-whoosh-low-03-422495'), -18, 0, 'recap swish (swinging-staff-whoosh-low-03-422495)', 'recap word lands')

# ================================================================== BED: cinematic suspense (no music)
x = loop('ooooo-chorus-and-reverb-607205', span(0, lt(5)), fin=.6, fout=.3)
x *= ramp(len(x), [(0, -3), (nt(TB), 1), (nt(lt(3)), -3), (nt(FREEZE[0]), 1), (nt(FREEZE[1]), 2)])
put('bed', 0.0, lowpass(x, 900), -27, 0, 'drone (ooooo-chorus-and-reverb-607205)', 'suspense under the hook and the choice')
put('bed', TB, clip('muffled-distant-explosion-149966', 2.5, fade_out=1.2), -13, 0, 'low impact (muffled-distant-explosion-149966)', 'the ice breaks')
for ta, tb, g in ((lt(2) - .2, FREEZE[1], -31), (lt(5) - .2, le(8) - .4, -29)):
    xs = highpass(loop('strings-12-400360', span(ta, tb), skip=1.0, fin=1.2, fout=.15), 150)
    put('bed', ta, xs, g, 0, 'string bed (strings-12-400360)', 'tension under the choice and the bad choices')
put('bed', FREEZE[0], clip('simple-heartbeat-493132', span(*FREEZE) + .25, fade_out=.15), -11, 0, 'heartbeat (simple-heartbeat-493132)', 'everything freezes on the choice')
x = loop('postapocalyptic-drone-452999', span(lt(5) - .2, le(8) - .4), fin=.6, fout=.05)
x *= ramp(len(x), [(0, -3), (span(lt(5), lt(6)), 0), (span(lt(5), lt(7)), 1), (span(lt(5), lt(8)), 3), (span(lt(5), le(8) - .4), 3)])
put('bed', lt(5) - .2, lowpass(x, 1200), -27, 0, 'drone (postapocalyptic-drone-452999)', 'the three wrong choices play out')
put('bed', wt('running') - 1.6, clip('cinematic-woosh-sfx-009-648614', 2.0, fade_out=.05), -22, 0, 'riser (cinematic-woosh-sfx-009-648614)', 'push in on his face before the reveal')
# "breathe": the bed drops out so the breath carries the twist, then a calm low tone returns
x = loop('ooooo-chorus-and-reverb-607205', span(le(8) + 1.4, lt(13)), skip=8.0, fin=2.0, fout=.6)
put('bed', le(8) + 1.4, lowpass(x, 500), -32, 0, 'drone (ooooo-chorus-and-reverb-607205)', 'calmer: he has a plan, still in the water')
put('bed', wt('Ten') - .1, clip('heartbeat-1-164648', span(wt('Ten'), le(9)) + 1.0, fade_out=.6), -18, 0, 'heartbeat (heartbeat-1-164648)', '~10 MIN mark on the strength bar')
def pad(d, freqs, cutoff=1200):
    t = np.arange(secs(d)) / SR
    x = sum(np.sin(2 * np.pi * f * (1 + dt) * t + p) for f in freqs for dt, p in ((-.003, 0), (0, 1.3), (.004, 2.1)))
    x = lowpass(x, cutoff); return x / (np.abs(x).max() + 1e-9)
d = span(lt(10), lt(13)); x = pad(d, (110, 164.8, 220), 900)
x *= ramp(len(x), [(0, -40), (1.5, -8), (d - 1.0, -4), (d, -40)])
put('bed', lt(10), x, -30, 0, 'low pad (code-made)', 'the answer: the ice that already held him')
d = END - nt(lt(13) - .3); x = pad(d, (110, 164.8, 220, 277.2), 1400)
x *= ramp(len(x), [(0, -40), (1.6, -3), (d - 3.0, 0), (d, -40)])
put('bed', lt(13) - .3, x, -27, 0, 'warm pad (code-made)', 'he is out; warm low sun, someone on the shore')
put('bed', lt(13) - .25, clip('whoosh-simple-er-sfx-1-521044', 2.5, fade_out=1.0), -24, 0, 'soft swell (whoosh-simple-er-sfx-1-521044)', 'camera cranes up into the warm light')

# ================================================================== voice, duck, mix
v, vsr = sf.read(os.path.join(HERE, 'voice.wav'), always_2d=True); v = v.mean(1)
if vsr != SR: g = np.gcd(vsr, SR); v = resample_poly(v, SR // g, vsr // g)
vv = np.zeros(N); vv[:min(len(v), N)] = v[:N]
ve = np.convolve(np.abs(vv), np.ones(secs(.05)) / secs(.05), 'same')
on = np.convolve((ve > .01).astype(float), np.ones(secs(.25)) / secs(.25), 'same').clip(0, 1)
duck = {'sfx': 10 ** (-4 * on / 20), 'lake': 10 ** (-6 * on / 20), 'wind': 10 ** (-5 * on / 20), 'bed': 10 ** (-6 * on / 20)}
voice = np.stack([vv, vv], 1) * 10 ** (2 / 20)
L = secs(END)
STEM_DB = {'sfx': 0.0, 'lake': 3.0, 'wind': 0.0, 'bed': 6.0}                  # stem trims after listening checks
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
full = voice + stems['sfx'] + stems['lake'] + stems['wind'] + stems['bed']
nobed = voice + stems['sfx'] + stems['lake'] + stems['wind']
vsfx = voice + stems['sfx'] + stems['wind']                    # preview gate (c): voice + sound effects (cold wind counts as an effect, Precious 17 Dec)
gain = 10 ** ((-15 - lufs(full)) / 20)
REPORT = {}
for nm, x in (('mix', full), ('mix_nobed', nobed), ('mix_voice_sfx', vsfx)):
    y = limit(x * gain); sf.write(f'{OUT}/{nm}.wav', y.astype(np.float32), SR, subtype='PCM_16')
    REPORT[nm] = dict(lufs=round(lufs(y), 1), peak_db=round(20 * np.log10(np.abs(y).max()), 1))
    if '--mp3' in sys.argv:
        try: sf.write(f'{OUT}/{nm}.mp3', y.astype(np.float32), SR, format='MP3')
        except Exception as e: print('mp3 write failed:', e)
rest = stems['sfx'] + stems['lake'] + stems['wind'] + stems['bed']
REPORT['voice_over_rest_db'] = round(db(voice[spk]) - db(rest[spk]), 1)
for k in stems: REPORT[f'voice_over_{k}_db'] = round(db(voice[spk]) - db(stems[k][spk]), 1)
REPORT['dur'] = round(END, 2); REPORT['cues'] = len(CUES)
print(json.dumps(REPORT, indent=1))
json.dump(sorted(CUES, key=lambda c: c['t']), open(f'{OUT}/cues.json', 'w'), indent=1)
