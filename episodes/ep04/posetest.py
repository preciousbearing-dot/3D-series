import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'episodes/ep04'), os.path.join(ROOT, 'episodes/ep02')]
import numpy as np
from PIL import Image
from engine3d.gl import Renderer
from engine3d.mathx import norm, Rx, Ry, chain, T
import models as md, house as Hs, char as C
from look import ENV, POST, cam
R = Renderer(360, 640); md.register(R); md.register_tapers(R); Hs.register(R)
poses = [('lie', C.root(-.55, .62, 1.0, np.pi, -1.5708), C.LIE), ('sit', C.root(-.55, C.SIT_Y, 1.55, np.pi), C.SITUP),
         ('tense', C.root(0, C.STAND_Y, 0, np.pi), C.TENSE), ('back', C.root(0, C.STAND_Y, 0, np.pi), C.BACKHAND),
         ('kneel', C.root(0, C.KNEEL_Y, 0, np.pi), C.KNEEL_PUSH), ('crawl', C.root(0, C.CRAWL_Y, 0, np.pi), C.crawl(.2)),
         ('wave', C.root(0, C.STAND_Y, 0, np.pi), C.wave(.3)), ('recoil', C.root(0, C.STAND_Y, 0, np.pi), C.RECOIL)]
ims = []
for n, P, p in poses:
    it = C.person(P, p) + [('box', chain(T(0, -.025, 0), np.diag([6, .05, 6, 1])), Hs.M['floor'])]
    c = cam((2.2, 1.3, 1.6), (0, .6, 0), 45) if n not in ('lie', 'sit') else cam((1.6, 1.6, -.6), (-.55, .7, 1.2), 45)
    if n in ('lie', 'sit'): it += Hs.bed_items()
    L = [dict(pos=(1.5, 2.5, -1.5), col=(3, 3, 3), radius=8)]
    ims.append(R.render(dict(time=0, cam=c, env=ENV, post=dict(POST, expo=1.2), items=it, lights=L)))
Image.fromarray(np.concatenate(ims, 1)).save(os.path.join(ROOT, 'work/ep04/poses.png'))
