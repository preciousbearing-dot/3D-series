import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('E3D_WORK', os.path.join(ROOT, 'work'))
KOKORO = os.environ.get('KOKORO_DIR', os.path.join(ROOT, 'models', 'kokoro'))
import sys
exec(open(os.path.join(ROOT, 'episodes/ep03/look.py')).read().split("if __name__")[0])
import hiker as Hk, tex as TX
from engine3d.mathx import T, Ry
from engine3d.gl import Mat
scr = R.texture('ph_map', TX.phone_screen('map'))
SM = Mat((1, 1, 1), .2, tex=scr, emis=(1.6, 1.6, 1.6), unlit=True, shadow=False)
x, z = .4, 2.4; y = F.height(x, z)
P = Hk.root(x, y + Hk.STAND_Y, z, np.pi * 0.9)
p = Hk.TORCH
L, lp, ld = Hk.torch_light(P, p)
out = []
# A: front 3/4 of the standing hiker, torch pointing toward camera-left
sc = scene((x + 1.0, y + 1.55, z - 2.4), (x, y + 1.3, z), fov=40, torch=False, extra=Hk.hiker(P, p, phone='R', torch=True))
sc['lights'] = [L, Hk.bounce_light(P, p), Hk.moon_rim(P, p)]; out.append(R.render(sc))
# B: seated against the hero tree, looking at the phone (screen lights the face)
hx, hz = F.HERO_TREE; Ps = Hk.root(hx, F.height(hx, hz + .5) + Hk.SIT_Y, hz + .55, 0)
ps = Hk.SIT_PHONE
sc = scene((hx + .45, F.height(hx, hz) + .95, hz + 1.55), (hx, F.height(hx, hz) + .75, hz + .6), fov=38, torch=False, extra=Hk.hiker(Ps, ps, phone='R', screen_mat=SM))
sc['lights'] = [Hk.screen_light(Ps, ps, power=1.0), Hk.moon_rim(Ps, ps, power=.6)]; out.append(R.render(sc))
# C: back view walking, beam into the forest
Pw = Hk.root(x, y + Hk.walk_y(.25), z, np.pi); pw = Hk.walk(.25)
L, lp, ld = Hk.torch_light(Pw, pw)
sc = scene((x + .5, y + 1.75, z + 2.0), (x - .2, y + 1.0, z - 4), fov=50, torch=False, extra=Hk.hiker(Pw, pw, phone='R', torch=True)); sc['lights'] = [L, Hk.bounce_light(Pw, pw, .7), Hk.moon_rim(Pw, pw, 1)]; out.append(R.render(sc))
im = np.concatenate(out, 1); Image.fromarray(im).save(os.path.join(ROOT, 'episodes/ep03/look_hiker.png'))
