import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys, numpy as np
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'episodes/ep02'))
from engine3d.gl import Renderer
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, norm
from PIL import Image
import models as md
ENV = dict(sunDir=norm(np.array([.45, -.15, .88])), sunCol=(4.2, 2.3, 1.05), skyAmb=(.30, .30, .40), groundAmb=(.12, .09, .08),
           fogCol=(.62, .38, .30), fogDens=.0005, skyHi=(.10, .16, .42), skyLo=(1.0, .48, .28), horizFog=.35, skyGlow=(1.4, .55, .2), glowK=.9, sunGlow=1.2,
           sunDisc=12.0, clouds=.8, cloudCol=(.95, .55, .45), stars=0.0, shadowRadius=9.5, shadowCenter=(0, 1, 0), envK=.35)
POST = dict(bloomThr=1.0, bloomK=.6, vig=.3, grain=.025, contrast=1.06, sat=1.08, gain=(1.03, 1.0, .96), lift=(.01, .008, .015), ao=.85, aoR=.4, aoStr=1.8, rays=.5, raysLen=.9)
def static_world():
    it = md.room_items() + md.tower_items() + md.skyline()
    for i, (x, z, a) in enumerate(md.DESKS):
        D = chain(T(x, 0, z), Ry(a)); it += md.desk_items(D)
        it += md.monitor_stand(D); it += md.monitor_items(D @ chain(T(0, md.DESK_H + .42, -.2)))
        it += md.keyboard_items(D @ chain(T(0, md.DESK_H + .015, .12)))
        it += md.mug_items(D @ T(.5, md.DESK_H, .05), [md.M['mugW'], md.M['mugR'], md.M['mugY']][i % 3])
        if i % 2 == 0: it += md.plant_items(D @ T(-.55, md.DESK_H, -.2))
        it += md.chair_items(D @ chain(T(0, 0, .75), Ry(np.pi + .2 * np.sin(i))))
    for lx, lz in md.LIGHTS:
        it.append(('box', chain(T(lx, 2.36, lz), S(1.4, .06, .14)), md.M['lightBody']))
        it.append(('box', chain(T(lx, 2.327, lz), S(1.34, .01, .1)), md.M['lightBar']))
        for sx in (-1, 1): it.append(('cyl', chain(T(lx + sx * .6, 2.39, lz), S(.004, .46, .004)), md.M['cable']))
    return it
def lights():
    return [dict(pos=(lx, 2.2, lz), col=(1.1, 1.0, .9), radius=2.2) for lx, lz in md.LIGHTS]
if __name__ == '__main__':
    R = Renderer(1080, 1920); md.register(R); md.register_tapers(R)
    import time
    world = static_world()
    seated = md.P_(lean=-.08, handR=(.16, .05, .52), handL=(-.2, .05, .5), elbowR=(.4, -.2, .1), elbowL=(-.4, -.2, .1), palmR=(0, -1, 0), palmL=(0, -1, 0),
                   footR=(.13, -.48, .55), footL=(-.13, -.48, .5), kneeR=(.12, .3, .6), kneeL=(-.12, .3, .6), gripR=.1, gripL=.2, head=(.1, .05))
    x, z, a = md.DESKS[0]
    Pp = chain(T(x, .52, z + .78), Ry(np.pi))
    items = world + md.person(Pp, seated)
    shots = {
      'wide': dict(eye=(3.8, 1.55, 4.6), target=(-1.0, 1.0, -1.5), fov=46, aperture=.0, focus=5),
      'hero': dict(eye=(-0.3, 1.35, 2.6), target=(-1.35, 1.12, 1.2), fov=34, aperture=.25, focus=1.8),
      'face': dict(eye=(-1.05, 1.28, .72), target=(-1.4, 1.2, 1.33), fov=30, aperture=.3, focus=.72),
      'window': dict(eye=(2.0, 1.4, 1.5), target=(-1.5, 1.6, -6.5), fov=50, aperture=0, focus=5),
    }
    for nm in sys.argv[1:] or shots:
        t0 = time.time(); img = R.render(dict(cam=shots[nm], items=items, lights=lights(), env=ENV, post=POST, time=1.0))
        Image.fromarray(img).save(os.path.join(ROOT, f'episodes/ep02/look_{nm}.png')); print(nm, round(time.time() - t0, 2))
