"""Procedural textures for ep02: monitor screens (dashboard / spreadsheet / code), a flicker variant."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FR = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
def _f(p, s):
    try: return ImageFont.truetype(p, s)
    except Exception: return ImageFont.load_default()
def screen(kind=0, w=640, h=364, seed=0):
    rng = np.random.default_rng(seed)
    im = Image.new('RGB', (w, h), (18, 22, 30)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 26], fill=(34, 40, 54))
    for i, c in enumerate([(240, 90, 80), (240, 190, 70), (90, 200, 110)]): d.ellipse([10 + i * 18, 8, 20 + i * 18, 18], fill=c)
    if kind == 0:   # dashboard
        d.rectangle([0, 26, 110, h], fill=(26, 31, 42))
        for i in range(7): d.rounded_rectangle([14, 44 + i * 34, 96, 62 + i * 34], 4, fill=(60, 120, 230) if i == 1 else (44, 52, 68))
        for j in range(3):
            x0 = 126 + j * 170; d.rounded_rectangle([x0, 40, x0 + 158, 110], 8, fill=(32, 38, 52))
            d.text((x0 + 12, 50), ['REVENUE', 'USERS', 'UPTIME'][j], font=_f(FR, 14), fill=(150, 160, 180))
            d.text((x0 + 12, 70), ['$48.2k', '12,904', '99.9%'][j], font=_f(FB, 26), fill=(235, 240, 250))
        d.rounded_rectangle([126, 124, w - 14, h - 14], 8, fill=(32, 38, 52))
        pts = np.cumsum(rng.normal(0, 6, 40)); pts = (pts - pts.min()) / (np.ptp(pts) + 1e-6)
        xs = np.linspace(146, w - 34, 40); ys = h - 40 - pts * (h - 200)
        d.line(list(zip(xs, ys)), fill=(80, 170, 255), width=4)
        for x, y in zip(xs[::4], ys[::4]): d.rectangle([x - 5, y, x + 5, h - 34], fill=(60, 110, 200))
    elif kind == 1:  # spreadsheet
        im.paste((236, 238, 242), [0, 26, w, h]); d.rectangle([0, 26, w, 52], fill=(30, 120, 70))
        for r in range(12):
            y = 56 + r * 26
            for c in range(6):
                x = 6 + c * 105; d.rectangle([x, y, x + 102, y + 24], outline=(200, 204, 210))
                if r == 0: d.text((x + 6, y + 4), 'ABCDEF'[c] + ' total', font=_f(FB, 13), fill=(40, 50, 60))
                elif rng.random() < .8: d.text((x + 6, y + 4), f'{rng.integers(100, 99999):,}', font=_f(FR, 13), fill=(50, 56, 66))
        d.rectangle([6 + 2 * 105, 56 + 5 * 26, 108 + 2 * 105, 80 + 5 * 26], outline=(30, 120, 70), width=3)
    else:            # code editor
        y = 36
        for i in range(15):
            ind = int(rng.integers(0, 4)) * 22; x = 40 + ind
            d.text((8, y), f'{i + 1:>2}', font=_f(FR, 14), fill=(90, 100, 120))
            for k in range(int(rng.integers(1, 5))):
                ln = int(rng.integers(30, 120)); col = [(200, 120, 240), (110, 190, 250), (240, 200, 110), (150, 220, 140), (210, 215, 225)][int(rng.integers(0, 5))]
                d.rounded_rectangle([x, y + 4, x + ln, y + 14], 3, fill=col); x += ln + 10
            y += 21
    a = np.asarray(im, np.float32) / 255.
    a = a ** 2.2 * 2.2   # into linear light, a bit hot so it glows
    out = np.concatenate([np.clip(a, 0, 4) / 4, np.ones(a.shape[:2] + (1,), np.float32)], -1)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
