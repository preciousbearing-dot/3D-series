import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys, time, numpy as np
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep01'))
from engine3d.gl import Renderer, Mat
from engine3d.mathx import *
from PIL import Image
import models as md
R = Renderer(540, 960, shadow_res=2048); md.register(R)
ENV = dict(sunDir=(-.35, -.55, -.75), sunCol=(.22, .3, .45), skyAmb=(.035, .05, .085), groundAmb=(.01, .012, .016),
           fogCol=(.03, .045, .07), fogDens=.009, waterY=0.0, moonDir=(.35, .3, .85), stars=1.0,
           uwCol=(.0, .04, .05), uwDens=.16, shadowRadius=14)
def car_P(t):
    return chain(T(0, -.80 + .03*np.sin(t*1.7), 0), Rx(np.radians(7) + .015*np.sin(t*1.3)), Rz(.02*np.sin(t*1.1)))
def _old(t):
    # float: nose down, gentle bob
    return chain(T(0, -.18 + .03*np.sin(t*1.7), 0), Rx(np.radians(7) + .015*np.sin(t*1.3)), Rz(.02*np.sin(t*1.1)))
def scene(t, cam, P, extra=()):
    it, L = md.world(t)
    it += md.car_items(P)
    it += md.person(md.driver_root(P), md.SEATED | dict(eyes='wide', brow=.3, head=(0.2, 0)))
    L = L + [dict(pos=tuple((P @ np.r_[.6, .66, 2.4, 1])[:3]), col=(9, 8, 6.5), radius=25, dir=tuple(P[:3, 2] - P[:3, 1]*.15), cone=28),
             dict(pos=tuple((P @ np.r_[-.6, .66, 2.4, 1])[:3]), col=(9, 8, 6.5), radius=25, dir=tuple(P[:3, 2] - P[:3, 1]*.15), cone=28),
             dict(pos=tuple((P @ np.r_[.3, 1.1, .4, 1])[:3]), col=(.15, .5, .7), radius=1.6)]
    return dict(time=t, cam=cam, env=ENV, lights=L, water=dict(ripples=[(0, .5, 2.0, .5)], amp=1.0), items=it + list(extra),
                post=dict(bloomThr=.9, bloomK=.9, vig=.4, grain=.03, contrast=1.08, gain=(1.0, 1.02, 1.06), lift=(0.005, .01, .02)))
shots = {
 'float_wide': dict(eye=(5.5, 1.1, 6.5), target=(0, .9, 0), fov=38, focus=8.5, aperture=.18),
 'float_side': dict(eye=(3.2, 1.15, .6), target=(.6, 1.05, .1), fov=34, focus=2.7, aperture=.35),
 'low_bridge': dict(eye=(3, .35, 9), target=(0, 5, -6), fov=46, focus=12, aperture=.1),
}
for k, cam in shots.items():
    t0 = time.time(); img = R.render(scene(3.0, cam, car_P(3.0))); print(k, round(time.time()-t0, 2))
    Image.fromarray(img).save(os.path.join(WORK, f'out/{k}.png'))
