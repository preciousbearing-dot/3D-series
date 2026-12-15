"""Real-time engine version of the Blender round-2 stills (same geometry, engine lighting). Usage: rt_still.py <shot> <out.png> [w h]"""
import os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); sys.path.insert(0, ROOT)
import numpy as np; from PIL import Image
from engine3d.gl import Renderer
from engine3d import bscene
shot, out = sys.argv[1], sys.argv[2]; W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (720, 1280)
R = Renderer(W, H, shadow_res=2048)
items, L, cam = bscene.load(R, f'{ROOT}/work/rt/{shot}.npz', near=None)
cam = dict(cam, near=.05, far=900, focus=float(np.linalg.norm(np.subtract(cam['target'], cam['eye']))) , aperture=0.0)
eye = np.asarray(cam['eye']); L.sort(key=lambda l: np.linalg.norm(np.asarray(l['pos']) - eye)); L = L[:16]
env = dict(sunDir=(-.5, -.6, .4), sunCol=(.05, .06, .09), skyAmb=(0, 0, 0), groundAmb=(0, 0, 0), fogCol=(.05, .06, .1), fogDens=.004,
           waterY=0.0, uwCol=(.01, .05, .05), uwDens=.14, shadowRadius=20, envK=1.0, hdri=f'{ROOT}/assets/3d/env/shanghai_bund.npz',
           hdriRot=float(os.environ.get('HROT', .75)), hdriK=.32, hdriBg=.9, hdriGround=.06, horizFog=0.0, stars=0.0)
water = dict(reflect=True, amp=.35, deep=(.001, .004, .006), alpha=.98, center=tuple(eye[[0, 2]]), rDist=(.03, .22), micro=.5, streak=9.0, reflK=.6)
post = dict(tone='agx', punch=1.0, expo=1.0, bloomK=.25, bloomThr=2.5, vig=.25, grain=.02, ca=.0008, contrast=1.0, ao=.6)
parts = []
if shot == 'underwater':
    import json
    meta = json.loads(str(np.load(f'{ROOT}/work/rt/{shot}.npz')['meta']))
    env.update(uwCol=(.012, .05, .05), uwDens=.11, hdriK=.12)
    post.update(bloomK=.35, bloomThr=1.5, ao=0.0)
    rng = np.random.default_rng(3); P_ = []
    for l in meta['lights']:
        if not l['name'].startswith('hb'): continue
        p0 = np.asarray(l['pos']); d = np.asarray(l['dir']); d /= np.linalg.norm(d); ang = np.radians(l['cone'] or 17)
        n = 1400; t = rng.random(n) ** 1.3 * 9.0
        a = rng.normal(0, 1, (n, 3)); a -= np.outer(a @ d, d); a /= np.linalg.norm(a, axis=1, keepdims=True)
        rr = np.tan(ang) * t * np.sqrt(rng.random(n))
        pos = p0 + np.outer(t, d) + a * rr[:, None]
        k = (np.exp(-t * .3) * .02)[:, None]
        o = np.zeros((n, 12), 'f4'); o[:, :3] = pos; o[:, 3] = .25 + t * .09; o[:, 4:7] = k * np.array([.75, 1.0, .9]); o[:, 7] = 1
        P_.append(o)
    parts.append((np.concatenate(P_), 'add'))
sc = dict(cam=cam, items=items, lights=L, env=env, water=water, post=post, time=1.0, particles=parts)
t0 = time.time(); img = R.render(sc); t1 = time.time(); img = R.render(sc); t2 = time.time()
Image.fromarray(img).save(out); print(f'first frame {t1 - t0:.2f}s, next frame {t2 - t1:.2f}s')
