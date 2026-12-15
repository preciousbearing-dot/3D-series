"""Quick stills of the ep04 set: python3 episodes/ep04/look.py [names...] -> work/ep04/look_<name>.png (540x960)."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'episodes/ep04'), os.path.join(ROOT, 'episodes/ep02')]
import numpy as np
from PIL import Image
from engine3d.gl import Renderer, Mat
from engine3d.mathx import norm
import house as Hs
OUT = os.path.join(os.environ.get('E3D_WORK', os.path.join(ROOT, 'work')), 'ep04')
MOON = norm(np.array([.55, -.6, -.25]))
ENV = dict(sunDir=MOON, sunCol=(.5, .65, 1.0), skyAmb=(.035, .045, .07), groundAmb=(.015, .015, .02), fogCol=(.02, .02, .025), fogDens=.02,
           skyHi=(.004, .008, .02), skyLo=(.03, .04, .07), skyGlow=(.02, .02, .03), glowK=.2, stars=.7, shadowRadius=9, envK=.2)
POST = dict(bloomThr=.8, bloomK=.9, vig=.45, grain=.04, contrast=1.1, sat=.85, ao=.8, aoR=.4, aoStr=1.6, expo=1.6)
def cam(eye, tgt, fov=50): return dict(eye=np.array(eye, float), target=np.array(tgt, float), fov=fov, aperture=0.0, focus=3.0)
def run(names):
    R = Renderer(540, 960, shadow_res=2048); Hs.register(R)
    room = Hs.bedroom_shell() + Hs.door_items(0) + Hs.bed_items() + Hs.nightstand_items() + Hs.smoke_alarm_items(1) + Hs.furniture_items() + Hs.hall_items()
    glow = [dict(pos=(Hs.DOOR_CX, .03, Hs.Z0 + .12), col=(.5, .18, .05), radius=.8)]
    hallL = [dict(pos=(Hs.STAIR_X, .3, -2.8), col=(2.5, .9, .2), radius=4.5)]
    shots = dict(
        wide=(cam((1.75, 1.9, 2.0), (-.2, .6, -1.2), 60), room, glow),
        door=(cam((.4, .35, -.6), (Hs.DOOR_CX, .3, Hs.Z0), 60), room, glow),
        hall=(cam((2.6, 1.0, -2.8), (-3.5, .9, -2.8), 55), room, hallL),
        ext=(cam((Hs.EXT_X - 13, -1.4, -6), (Hs.EXT_X, 0.2, 0.5), 45), Hs.exterior_items(1.0, truck_x=-9), [dict(pos=(Hs.EXT_X - 2, -1.5, -1.5), col=(1.5, .55, .15), radius=4)]),
        test=(cam((2.6, 8.5, -5.0), (2.6, 0, .2), 52), Hs.test_rooms(1.0), [dict(pos=(0, 2.0, 0), col=(.4, .45, .6), radius=5), dict(pos=(5.2, 2.0, 0), col=(3, 1, .25), radius=5)]),
    )
    for n in names:
        c, items, L = shots[n]
        img = R.render(dict(time=0.0, cam=c, env=ENV, post=POST, items=items, lights=L))
        Image.fromarray(img).save(os.path.join(OUT, f'look_{n}.png')); print('saved', n)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); run(sys.argv[1:] or ['wide', 'door', 'hall', 'ext', 'test'])
