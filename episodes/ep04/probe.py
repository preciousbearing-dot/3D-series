"""python probe.py t [t...]: print camera and items close to / containing the eye (local coords within 1.2)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
for p in ('episodes/ep02', 'episodes/ep04', ''): sys.path.insert(0, os.path.join(ROOT, p))
import numpy as np, shots
for t in map(float, sys.argv[1:]):
    sc, info = shots.build(t); c = sc['cam']; e = np.r_[c['eye'], 1]
    print(f"t={t} {info['shot']} eye={np.round(c['eye'],2)} tgt={np.round(c['target'],2)}")
    for k, M, m in sc['items']:
        l = np.linalg.solve(np.asarray(M, float), e)[:3]
        if np.all(np.abs(l) < .5): print('   inside-ish', k, np.round(l, 2), np.round(np.asarray(M)[:3, 3], 2), getattr(m, 'base', None))
