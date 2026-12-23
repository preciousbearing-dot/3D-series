"""Phone-speaker check for a mix (R&D lab 23 Dec): phone speakers play little below ~450 Hz, so a cue that lives in the
lows (heartbeat, sub boom, drone) can vanish on a phone while it sounds fine on headphones.

  python3 tools/phone_check.py VOICE.wav CUES.json [--limit 10]

For every effect in the cue sheet it reads the sound file named in brackets (assets/sfx/<name>.mp3) and measures it twice:
as is, and through a phone-speaker model (4th-order high-pass at 450 Hz, low-pass at 9 kHz). Its drop is compared with the
narration's drop (VOICE.wav). Measuring each sound alone matters: a heartbeat under a spoken line hides inside the voice in
a window of the mix. When the audio script stores the placed sound's own loss in the cue ("phone_loss_db", Ep08 audio8.py onward), that is used
instead, so a cue with an added high layer is measured as it really plays. A cue that loses more than LIMIT dB beyond the voice is flagged: give it a higher layer
(a filtered and gently saturated copy, a click or knock on its attack) so it still reads on a phone.
Writes nothing; prints one line per cue and exits 1 if any cue is flagged. Uses numpy, scipy, soundfile.
"""
import sys, json
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

def phone(x, sr):
    return sosfilt(butter(4, min(9000, .45 * sr), 'lowpass', fs=sr, output='sos'), sosfilt(butter(4, 450, 'highpass', fs=sr, output='sos'), x, axis=0), axis=0)

def db(x): return 10 * np.log10(np.mean(np.square(x)) + 1e-12)

def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    lim = float(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 10.0
    if len(a) < 2: print(__doc__); sys.exit(2)
    import os, re
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    x, sr = sf.read(a[0], always_2d=True); x = x.mean(1)
    ref = db(x) - db(phone(x, sr))                   # how much the narration loses on a phone
    cues = json.load(open(a[1])); bad = 0; seen = set()
    for c in cues:
        if c.get('stem', 'sfx') != 'sfx' or not c.get('sound'): continue
        if 'phone_loss_db' in c:
            loss = c['phone_loss_db'] - ref; flag = loss > lim; bad += flag
            print(f"{'FLAG' if flag else 'ok  '} {c['t']:6.2f}s  loses {loss:5.1f} dB more than the voice  {c['sound'][:70]}"); continue
        m = re.search(r'\(([^)]+)\)', c['sound'])
        if not m: continue
        for nm in [n.strip() for n in m.group(1).split(',')]:
            f = os.path.join(root, 'assets', 'sfx', nm + '.mp3')
            if nm in seen or not os.path.exists(f): continue
            seen.add(nm)
            y, s2 = sf.read(f, always_2d=True); y = y.mean(1)
            loss = db(y) - db(phone(y, s2)) - ref; flag = loss > lim; bad += flag
            print(f"{'FLAG' if flag else 'ok  '} {c['t']:6.2f}s  loses {loss:5.1f} dB more than the voice  {nm}")
    print(f'phone check: the voice loses {ref:.1f} dB on a phone; {bad} sound(s) flagged (limit {lim} dB more than the voice)')
    sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
