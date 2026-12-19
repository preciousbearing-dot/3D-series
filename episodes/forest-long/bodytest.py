"""Body check: front, three-quarter, waving and back views. python3 bodytest.py [OUT.jpg]"""
import sys, numpy as np
_o = sys.argv[1:]; sys.argv = ['x']; import look as LK
from look import *
R = Renderer(640, 800, shadow_res=2048); SH.init_textures(R); LK._RR[0] = R
R.mesh('boomM', lambda: geo.cylinder(1, 1, 24, r2=.42)); R.mesh('grassM', grass_mesh)
R.mesh('lidU', lambda: LK._hemi(True)); R.mesh('lidL', lambda: LK._hemi(False))
R.mesh('jacket3', LK.jacket_mesh); R.mesh('boot3', LK.boot_mesh); R.mesh('sole3', LK.sole_mesh); R.mesh('hips3', LK.hips_mesh); R.mesh('clothM', LK.cloth_mesh)
LK.NEEDLE_MAT[0] = Mat((1, 1, 1), .75, wrap=.6, tex=R.texture('needle', TX.to_lin(needle_tex())), atest=.5)
LK.FOG_TEX[0] = R.texture('fogsheet', fog_tex())
LK.GRASS_MAT[0] = Mat((1, 1, 1), .8, wrap=.7, tex=R.texture('grass', TX.to_lin(grass_tex())), atest=.5)
tiles = []
for k, (yaw, pose, cp) in enumerate([(0.0, dict(), (0, .1, 3.2)), (0.6, dict(), (0, .1, 3.2)),
                                     (0.0, dict(base=HK.WAVE, handR=(.4, 1.22, .15), handL=(-.36, 1.15, .14), elbowL=(-.6, .6, -.1), palmL=(0, 0, 1)), (.3, .1, 3.2)),
                                     (3.14, dict(), (0, .1, 3.2))]):
    P = HK.root(CLR[0], gy(CLR[0], CLR[1]) + HK.STAND_Y, CLR[1], yaw)
    base = pose.pop('base', HK.STAND)
    p = HK.P_(base, eyes='open', **pose); it, info = HK.person(P, p)
    ctr = P[:3, 3] + np.array([0, .1, 0])
    c = cam(ctr + np.array(cp), ctr, fov=34, ap=0.0)
    L = sun_fill(info, c, (.9, .8, .7), 1.0)
    sc = scene(1.0, c, it, L, 'morning', grass=False, fog_layers=None, noleaf=(CLR[0], CLR[1], 9))
    tiles.append(Image.fromarray(R.render(sc)))
out = Image.new('RGB', (1280, 1600))
for i, t in enumerate(tiles): out.paste(t, ((i % 2) * 640, (i // 2) * 800))
out.save(_o[0] if _o else 'body_test.jpg')
