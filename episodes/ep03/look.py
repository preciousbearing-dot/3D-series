import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys, time, numpy as np
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02')); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep03'))
from engine3d.gl import Renderer
from engine3d.mathx import norm
from PIL import Image
import models as md, forest as F
W, H = int(sys.argv[2]) if len(sys.argv) > 2 else 540, int(sys.argv[3]) if len(sys.argv) > 3 else 960
R = Renderer(W, H, shadow_res=2048); md.register(R); md.register_tapers(R); F.register(R)
MOON = norm(np.array([-.3, -.8, -.5]))
ENV = dict(sunDir=MOON, sunCol=(1.5, 1.9, 2.8), skyAmb=(.13, .17, .27), groundAmb=(.035, .04, .055), fogCol=(.07, .095, .15), fogDens=.055,
           skyHi=(.006, .01, .025), skyLo=(.07, .09, .14), skyGlow=(.06, .07, .1), glowK=.3, horizFog=.9, stars=.8, shadowRadius=16, envK=.25)
POST = dict(bloomThr=.8, bloomK=.9, vig=.45, grain=.045, contrast=1.1, sat=.75, gain=(.9, 1.0, 1.15), lift=(.004, .007, .014), ao=.8, aoR=.5, aoStr=1.6, expo=1.5, rays=.0)
def scene(eye, tgt, fov=55, torch=True, extra=()):
    L = []
    if torch:
        tp = np.array(eye) + np.array([.15, -.25, -.2]); td = norm(np.array(tgt) - tp)
        L.append(dict(pos=tuple(tp), col=(2.4, 2.2, 1.85), radius=5, dir=tuple(td), cone=24))
    it = F.static_items(near=(eye[0], eye[2]), rad=40) + list(extra)
    e = dict(ENV); e['shadowCenter'] = (eye[0], 0, eye[2] - 6)
    return dict(cam=dict(eye=eye, target=tgt, fov=fov, focus=4, aperture=0), items=it, lights=L, env=e, post=POST, time=0.0)
if __name__ == '__main__':
    shots = {'a': ((0.3, 1.6, 4.5), (0, 1.2, -2)), 'b': ((-7, 1.4, 2), (-9, -.3, -12)), 'c': ((0.5, .6, 4), (1.4, 6, 6.5)), 'd': ((9, 30, 16), (0, 0, 0))}
    for k in sys.argv[1]:
        t = time.time(); e, g = shots[k]; im = R.render(scene(e, g, torch=k != 'd')); print(k, '%.1fs' % (time.time() - t))
        Image.fromarray(im).save(os.path.join(ROOT, f'episodes/ep03/look_{k}.png'))
