"""python3 stills7.py OUTDIR [SHOT ...] [--size W H]: raw proposal stills for Ep07 (no UI yet), plus cover.png
(T0 with the title and hook chip) and cover_180.png (the cover at phone-feed size, 180 px wide)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, ROOT]
from PIL import Image, ImageDraw, ImageFont
from engine3d.gl import Renderer
import scene7 as SC

FB = os.path.join(ROOT, 'fonts', 'Inter-ExtraBold.otf')

def outlined(text, size, fill, sw):
    f = ImageFont.truetype(FB, size); d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d0.textbbox((0, 0), text, font=f, stroke_width=sw)
    im = Image.new('RGBA', (r - l + 4, b - tp + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - tp), text, font=f, fill=fill, stroke_width=sw, stroke_fill=(12, 14, 20))
    return im

def chip(Wd, text='LIVE WIRE'):
    s = Wd / 1080; f = ImageFont.truetype(FB, int(50 * s)); col = (255, 210, 40)
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1))); tw = d0.textbbox((0, 0), text, font=f)[2]
    w, h = int(tw + 150 * s), int(84 * s); im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w + 1, h + 1], radius=h // 2, fill=(10, 10, 14, 225), outline=col, width=int(4 * s))
    bx, by = int(34 * s), int(14 * s)    # lightning bolt
    bolt = [(bx + 26 * s, by), (bx + 4 * s, by + 32 * s), (bx + 20 * s, by + 32 * s), (bx + 10 * s, by + 58 * s),
            (bx + 36 * s, by + 22 * s), (bx + 20 * s, by + 22 * s), (bx + 30 * s, by)]
    d.polygon([(int(x), int(y)) for x, y in bolt], fill=col)
    d.text((int(92 * s), int(13 * s)), text, font=f, fill=col)
    return im

def overlay(img):
    Wd, Ht = img.size; s = Wd / 1080; base = img.convert('RGBA')
    a = outlined('POWER LINE', int(140 * s), (250, 248, 240), int(10 * s)); b = outlined('ON YOUR CAR', int(128 * s), (255, 205, 40), int(10 * s))
    y = int(.06 * Ht)
    base.alpha_composite(a, (int(Wd / 2 - a.size[0] / 2), y)); base.alpha_composite(b, (int(Wd / 2 - b.size[0] / 2), y + a.size[1] + int(6 * s)))
    ch = chip(Wd); base.alpha_composite(ch, (int(Wd / 2 - ch.size[0] / 2), int(.8 * Ht)))
    return base.convert('RGB')

if __name__ == '__main__':
    args = sys.argv[1:]; W, H = 540, 960
    if '--size' in args: i = args.index('--size'); W, H = int(args[i + 1]), int(args[i + 2]); args = args[:i] + args[i + 3:]
    out = args[0]; names = args[1:] or list(SC.SHOTS)
    os.makedirs(out, exist_ok=True)
    R = Renderer(W, H, shadow_res=2048); SC.register(R)
    for n in names:
        sc, info = SC.SHOTS[n]()
        img = Image.fromarray(R.render(sc)); img.save(f'{out}/{n}.png'); print(n, flush=True)
        if n == 'T0':
            cv = overlay(img); cv.save(f'{out}/cover.png')
            cv.resize((180, 320), Image.LANCZOS).save(f'{out}/cover_180.png')
