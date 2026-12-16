"""Hand lab: renders grips from several angles on a plain set, for checking contact. python3 tools/handlab.py OUT.png [grip]"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path[:0] = [ROOT]
import numpy as np
from PIL import Image
from engine3d.gl import Renderer, Mat
from engine3d.mathx import T, S, Rx, Ry, Rz, chain, look_at
from engine3d import geo, limb as LB, hands as HD
skin = Mat((.27, .095, .04), .5, wrap=.45); phoneM = Mat((.015, .015, .02), .22); scr = Mat((.1, .3, .6), .3, emis=(.2, .5, 1.0))
grid = Mat((.35, .35, .38), .9)
def build(grip):
    it = []
    if grip == 'phone':
        Fm = chain(T(0, 1.2, 0), Rx(-.5)); half = (.039, .079, .0055)
        it.append(('rbox2', Fm @ S(.078, .158, .011), phoneM)); it.append(('quad', Fm @ chain(T(0, 0, .0058), S(.07, .148, 1)), scr))
        Hm, th, sdf = HD.phone_grip(Fm, half, 1)
        h, info = HD.hand(Hm, 1, skin, sdf=sdf, thumb_tip=th)
        it += h; tgt = Fm[:3, 3]
    elif grip == 'whistle':
        side = 1; wa = np.array([0, 1.2, 0]); wb = wa + np.array([0, 0, .07]); ax = (wa - wb) / .07
        up = np.array([0, 1.0, 0]); ez = np.cross(ax, up) * -side + up * .35; ez /= np.linalg.norm(ez)
        ey = side * np.cross(ez, ax); c = wb - ax * .028
        org = c - ey * .075 - ez * (HD.PALM_HALF_T + .0125 + .004)
        Hm = HD.frame(org, ey, ez, side)
        h, info = HD.hand(Hm, side, skin, sdf=HD.sdf_capsule(wa, wb, .0125), thumb_opp=.45, thumb_wrap=True); it += h
        it += LB.limb(wa, wb, .0125, .0115, Mat((.95, .45, .03), .35)); tgt = (wa + wb) / 2
    elif grip == 'relaxed':
        Hm = HD.frame(np.array([0, 1.2, 0]), (0, -1, 0), (-1, 0, 0), 1); h, _ = HD.hand(Hm, 1, skin, curl=.4); it += h; tgt = np.array([0, 1.15, 0])
    return it, tgt
def main():
    out = sys.argv[1]; grip = sys.argv[2] if len(sys.argv) > 2 else 'phone'
    R = Renderer(480, 480, shadow_res=1024); LB.bind(R)
    R.mesh('rbox2', lambda: geo.rounded_box(.5, .5, .5, .25, 5)); R.mesh('quad', lambda: geo.quad_xy(1, 1))
    R.mesh('box', lambda: geo.rounded_box(.5, .5, .5, .001, 1))
    it, tgt = build(grip)
    it.append(('box', chain(T(0, .5, 0), S(4, .02, 4)), grid))
    views = [(0, .1, .35), (.3, .15, -.25), (-.3, .1, .2), (0, -.25, -.05), (.35, .05, .05), (-.05, .3, .15)]
    tiles = []
    for v in views:
        eye = tgt + np.array(v)
        sc = dict(time=0, cam=dict(eye=eye, target=tgt, fov=35, roll=0, aperture=0, focus=.4, far=50, near=.01),
                  env=dict(sunDir=(-.4, -.8, -.4), sunCol=(2.2, 2.1, 2.0), skyAmb=(.25, .27, .32), groundAmb=(.12, .11, .1), fogCol=(0, 0, 0), fogDens=0, shadowRadius=1, shadowCenter=tuple(tgt), envK=.3),
                  post=dict(tone='agx', expo=1.2, bloomThr=3, bloomK=.1, vig=.2, grain=0, ca=0, contrast=1, sat=1, ao=.6, aoR=.1, aoStr=1),
                  items=it, lights=[dict(pos=tuple(eye + np.array([.1, .2, 0])), col=(.6, .6, .6), radius=3)])
        tiles.append(Image.fromarray(R.render(sc)))
    G = Image.new('RGB', (480 * 3, 480 * 2))
    for i, t in enumerate(tiles): G.paste(t, ((i % 3) * 480, (i // 3) * 480))
    G.save(out); print('saved', out)
main()
