import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys
exec(open(os.path.join(ROOT, 'episodes/ep03/look.py')).read().split("if __name__")[0])
import hiker as Hk, importlib
from engine3d.mathx import T, Ry
x, z = .4, 2.4; y = F.height(x, z)
P = Hk.root(x, y + Hk.STAND_Y, z, np.pi)
p = Hk.TORCH
NE = dict(ENV, sunCol=(3, 3, 3), skyAmb=(.6, .6, .6), groundAmb=(.3, .3, .3), fogDens=.01)
NP = dict(POST, expo=1.0)
def neutral(eye, tgt, fov, extra):
    sc = scene(eye, tgt, fov=fov, torch=False, extra=extra); sc['env'] = dict(NE, shadowCenter=sc['env']['shadowCenter']); sc['post'] = NP; return sc
hh = y + Hk.STAND_Y + .72
out = []
it = Hk.hiker(P, p, phone='R', torch=True)
out.append(R.render(neutral((x + .25, hh, z - .9), (x, hh - .05, z), 30, it)))
out.append(R.render(neutral((x + 1.2, y + 1.2, z - 3.0), (x, y + .9, z), 40, it)))
out.append(R.render(neutral((x - .9, y + 1.4, z + 2.6), (x, y + .9, z), 40, it)))
Image.fromarray(np.concatenate(out, 1)).save(os.path.join(ROOT, 'episodes/ep03/look_hk3.png'))
