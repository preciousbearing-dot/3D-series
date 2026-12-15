import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import numpy as np, soundfile as sf, sys
from kokoro_onnx import Kokoro
k = Kokoro(os.path.join(KOKORO, 'kokoro-v1.0.onnx'), os.path.join(KOKORO, 'voices-v1.0.bin'))
txt = "You're forty floors up. And the whole building just moved! Your gut says run. Get out. Now."
def f0(a, sr):
    fr = int(.04*sr); hop = int(.01*sr); out=[]
    for i in range(0, len(a)-fr, hop):
        x = a[i:i+fr]; 
        if np.sqrt((x**2).mean()) < .02: continue
        x = x - x.mean(); c = np.correlate(x, x, 'full')[fr-1:]
        lo, hi = int(sr/300), int(sr/70); j = lo + np.argmax(c[lo:hi])
        if c[j] > .45*c[0]: out.append(sr/j)
    return np.array(out)
for v in sys.argv[1:]:
    a, sr = k.create(txt, voice=v, speed=1.12, lang='en-us'); a=np.asarray(a,'f4')
    sf.write(f'{v}.wav', a, sr); p = f0(a, sr); st = 12*np.log2(p/np.median(p))
    print(f'{v:10s} dur {len(a)/sr:5.2f}s  f0 med {np.median(p):5.0f}Hz  range(5-95%) {np.percentile(st,95)-np.percentile(st,5):4.1f} st  sd {st.std():4.2f}')
