"""Ep06 cover frame (T0): he is in the water, forearms on the near edge, gasping; cracks run out from the hole.
python3 cover.py [W H] -> stills/cover.png (and cover_raw.png without the title)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, ROOT]
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine3d.mathx import T, S, Rx, Ry, chain, norm
from engine3d.gl import Renderer
import lake6 as LK, hero6 as HE, hiker5 as HK

SUN_TO = norm(np.array([-.55, .62, .55]))      # direction to the sun: high, camera-left, a little in front
ENV = dict(sunDir=tuple(-SUN_TO), sunCol=(3.1, 2.95, 2.7), skyAmb=(.42, .55, .8), groundAmb=(.6, .62, .66),
           fogCol=(.62, .74, .9), fogDens=.006, shadowRadius=6, envK=.8, skyHi=(.12, .3, .75), skyLo=(.72, .82, .95),
           skyGlow=(.2, .2, .2), glowK=.2, sunDisc=1.0, waterY=0.0, uwCol=(.0, .07, .08), uwDens=.6, horizFog=.4)
POST = dict(tone='agx', punch=1.0, expo=1.15, bloomThr=1.4, bloomK=.25, vig=.22, grain=.02, ca=.0006, contrast=1.12, sat=1.12,
            gain=(1.0, 1.0, 1.02), lift=(.0, .0, .0), ao=.6, aoR=.4, aoStr=1.2, rays=.0)
WATER = dict(amp=.1, deep=(.0, .028, .036), alpha=.97, micro=.08, reflK=.5)

IN_WATER = dict(freeFeet=True, lean=.5, footR=(.16, -.85, -.15), footL=(-.16, -.8, .05), kneeR=(.2, -.45, .25), kneeL=(-.2, -.4, .35),
                handR=(.27, .43, .78), handL=(-.3, .43, .74), elbowR=(.55, .3, .35), elbowL=(-.55, .3, .35),
                palmR=(.1, -1, .05), palmL=(-.1, -1, .05), curlR=.3, curlL=.42, head=(0, -.18), look=(.05, .45),
                eyes='wide', brow=.95, mouth=1.0)
HERO_AT = (0.0, -.33, -.02)

def thumb_scene(t=0.3):
    P = chain(T(*HERO_AT), Rx(0.0))
    it, info = HE.person(P, IN_WATER)
    face = info['face']
    eye = np.array([-.5, .95, 2.45]); tgt = face + np.array([.1, -.16, -.2])
    c = dict(eye=eye, target=tgt, fov=47, roll=0.0, aperture=.02, focus=float(np.linalg.norm(face - eye)), far=500.)
    it += LK.static_items() + LK.shard_items(t)
    fill = dict(pos=tuple(eye + np.array([.3, .5, -.2])), col=(.5, .52, .58), radius=4.0)
    e = dict(ENV); e['shadowCenter'] = tuple(face * .7 + eye * .3)
    rip = [(face[0], face[2] - .2, t - 1.2, .25), (.3, .55, t - .6, .12)]
    return dict(time=t, cam=c, env=e, post=dict(POST), items=it, lights=[fill], water=dict(WATER, ripples=rip)), dict(shot='T0', info=info, c=c)

_FONTS = os.path.join(ROOT, 'fonts'); FB = os.path.join(_FONTS, 'Inter-ExtraBold.otf')
def outlined(text, size, fill, sw):
    f = ImageFont.truetype(FB, size); d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1))); l, tp, r, b = d0.textbbox((0, 0), text, font=f, stroke_width=sw)
    im = Image.new('RGBA', (r - l + 4, b - tp + 4), (0, 0, 0, 0)); ImageDraw.Draw(im).text((2 - l, 2 - tp), text, font=f, fill=fill, stroke_width=sw, stroke_fill=(12, 14, 20))
    return im

def strength_chip(Wd, k=.82):
    s = Wd / 1080; f = ImageFont.truetype(FB, int(44 * s)); col = (240, 60, 50)
    w, h = int(470 * s), int(78 * s); im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w + 1, h + 1], radius=h // 2, fill=(8, 10, 16, 215), outline=col, width=int(4 * s))
    d.text((int(30 * s), int(14 * s)), 'STRENGTH', font=f, fill=col)
    bx0, bx1, by0, by1 = int(300 * s), int(440 * s), int(30 * s), int(52 * s)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=int(6 * s), outline=col, width=int(3 * s))
    d.rectangle([bx0 + int(5 * s), by0 + int(5 * s), bx0 + int(5 * s) + int((bx1 - bx0 - 10 * s) * k), by1 - int(5 * s)], fill=col)
    return im

def overlay(img):
    Wd, Ht = img.size; s = Wd / 1080; base = img.convert('RGBA')
    a = outlined('THE ICE', int(150 * s), (250, 248, 240), int(10 * s)); b = outlined('JUST BROKE', int(128 * s), (130, 205, 255), int(10 * s))
    base.alpha_composite(a, (int(Wd / 2 - a.size[0] / 2), int(.075 * Ht)))
    base.alpha_composite(b, (int(Wd / 2 - b.size[0] / 2), int(.075 * Ht + a.size[1] + 6 * s)))
    ch = strength_chip(Wd); base.alpha_composite(ch, (int(.07 * Wd), int(.72 * Ht)))
    return base.convert('RGB')

if __name__ == '__main__':
    W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (540, 960)
    R = Renderer(W, H, shadow_res=2048); LK.register(R); HE.register(R)
    sc, info = thumb_scene()
    img = Image.fromarray(R.render(sc)); os.makedirs(os.path.join(HERE, 'stills'), exist_ok=True)
    img.save(os.path.join(HERE, 'stills', 'cover_raw.png')); overlay(img).save(os.path.join(HERE, 'stills', 'cover.png'))
    f = info['info']['face']; print('face', f.round(3))
