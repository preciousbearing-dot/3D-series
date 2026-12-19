"""Face check: four expressions close up. python3 facetest.py [OUT.jpg]"""
import sys, numpy as np
_o = sys.argv[1:]; sys.argv = ['x']; import look as LK
from look import *
R = Renderer(640, 640, shadow_res=2048); SH.init_textures(R); LK._RR[0] = R
R.mesh('boomM', lambda: geo.cylinder(1, 1, 24, r2=.42)); R.mesh('grassM', grass_mesh)
R.mesh('lidU', lambda: LK._hemi(True)); R.mesh('lidL', lambda: LK._hemi(False))
for k_, f_ in [('jacket3', LK.jacket_mesh), ('boot3', LK.boot_mesh), ('sole3', LK.sole_mesh), ('hips3', LK.hips_mesh), ('clothM', LK.cloth_mesh)]: R.mesh(k_, f_)
LK.NEEDLE_MAT[0] = Mat((1, 1, 1), .75, wrap=.6, tex=R.texture('needle', TX.to_lin(needle_tex())), atest=.5)
LK.FOG_TEX[0] = R.texture('fogsheet', fog_tex())
LK.GRASS_MAT[0] = Mat((1, 1, 1), .8, wrap=.7, tex=R.texture('grass', TX.to_lin(grass_tex())), atest=.5)
ex = dict(hope=dict(eyes='wide', brow=.6, mouth=.22, smile=.2, look=(0, .5), head=(0, .35), tilt=.08),
          fear=dict(eyes='wide', brow=1.0, mouth=.18, smile=-.4, look=(.8, 0), head=(.4, 0), tilt=-.05),
          cold=dict(eyes='soft', brow=.8, mouth=0, smile=-.6, look=(-.2, -.4), head=(0, -.15), tilt=.1),
          joy=dict(eyes='open', brow=.3, **{'raise': .4}, mouth=.75, smile=1.0, look=(0, .4), head=(0, .3), tilt=-.06))
tiles = []
for k, e in ex.items():
    P = HK.root(CLR[0], gy(CLR[0], CLR[1]) + HK.STAND_Y, CLR[1], 0.0)
    p = HK.P_(HK.STAND, **e); it, info = HK.person(P, p)
    f = info['face']; c = cam(f + np.array([0.1, .03, .75]), f + np.array([0, -.03, 0]), fov=26, ap=0.0)
    L = sun_fill(info, c, (.9, .8, .7), 1.0)
    sc = scene(1.0, c, it, L, 'morning', grass=False, fog_layers=None, noleaf=(CLR[0], CLR[1], 9))
    tiles.append(Image.fromarray(R.render(sc)))
out = Image.new('RGB', (1280, 1280))
for i, t in enumerate(tiles): out.paste(t, ((i % 2) * 640, (i // 2) * 640))
out.save(_o[0] if _o else 'faces_test.jpg')
