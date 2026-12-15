"""Ep03 textures: leaf-cluster atlas, fern frond, phone screens. RGBA uint8."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; FR = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'; FS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
def _f(p, s):
    try: return ImageFont.truetype(p, s)
    except Exception: return ImageFont.load_default()
def leaf(d, cx, cy, L, W, ang, col, vein):
    ca, sa = np.cos(ang), np.sin(ang); pts = []
    for i in range(24):
        t = i / 23; w = W * np.sin(np.pi * t) ** .8 * (1 - .25 * t)
        pts.append((t * L, w))
    pts = pts + [(x, -y) for x, y in pts[::-1]]
    P = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
    d.polygon(P, fill=col)
    d.line([(cx, cy), (cx + L * .95 * ca, cy + L * .95 * sa)], fill=vein, width=2)
    d.line([(cx - L * .25 * ca, cy - L * .25 * sa), (cx, cy)], fill=(60, 45, 25, 255), width=2)  # stem
def leaves(seed=1, n=70, size=512, hue=0):
    rng = np.random.default_rng(seed); im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(n):
        r = rng.uniform(0, .42) * size; a = rng.uniform(0, 6.283); cx, cy = size / 2 + r * np.cos(a), size / 2 + r * np.sin(a)
        L = rng.uniform(.10, .17) * size; g = rng.uniform(.7, 1.15)
        base = np.array([62, 98, 40]) if hue == 0 else np.array([88, 96, 38])
        col = tuple(int(c) for c in np.clip(base * g + rng.normal(0, 10, 3), 0, 255)) + (255,)
        vein = tuple(int(c * 1.25) for c in col[:3]) + (255,)
        leaf(d, cx, cy, L, L * rng.uniform(.26, .36), rng.uniform(0, 6.283), col, vein)
    return np.asarray(im)
def fern(size=(512, 256), seed=3):
    W, H = size; rng = np.random.default_rng(seed); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # frond along x (base at x=0), pinnae both sides, tapering
    for i in range(34):
        t = i / 33; x = 10 + t * (W - 20); w = (H / 2 - 8) * (np.sin(np.pi * (t * .92 + .04)) ** .7) * (1 - .3 * t)
        for sg in (1, -1):
            col = tuple(int(c) for c in np.clip(np.array([58, 96, 38]) * rng.uniform(.8, 1.15), 0, 255)) + (255,)
            pts = [(x - 4, H / 2), (x + w * .55, H / 2 + sg * w * .55), (x + w * .35, H / 2 + sg * w), (x + 5, H / 2 + sg * 3)]
            d.polygon(pts, fill=col)
    d.line([(4, H / 2), (W - 4, H / 2)], fill=(70, 80, 35, 255), width=4)
    return np.asarray(im)
def to_lin(im, k=1.0):
    a = np.asarray(im, np.float32) / 255.; a[..., :3] = (a[..., :3] ** 2.2) * k
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)
def phone_screen(kind, w=360, h=760, t=0.0):
    """kind: 'torch' battery 9% + torch on, 'map' location pin + send, 'sent', 'dark'."""
    im = Image.new('RGB', (w, h), (8, 10, 14)); d = ImageDraw.Draw(im)
    d.text((22, 18), '9:47', font=_f(FS, 22), fill=(235, 238, 245))
    d.rounded_rectangle([w - 74, 22, w - 30, 42], 5, outline=(240, 80, 70), width=3); d.rectangle([w - 70, 26, w - 66, 38], fill=(240, 80, 70)); d.text((w - 118, 19), '9%', font=_f(FS, 20), fill=(240, 90, 80))
    d.rectangle([w - 28, 28, w - 24, 36], fill=(240, 80, 70))
    if kind == 'map' or kind == 'sent':
        im.paste((32, 44, 40), [0, 70, w, h - 190])
        rng = np.random.default_rng(4)
        for i in range(30):
            x0, y0 = rng.integers(0, w), rng.integers(70, h - 190); d.line([(x0, y0), (x0 + rng.integers(-120, 120), y0 + rng.integers(-120, 120))], fill=(48, 62, 56), width=int(rng.integers(2, 7)))
        cx, cy = w // 2, (h - 120) // 2
        d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=(40, 110, 220, 60), outline=(70, 140, 255), width=3)
        d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(70, 150, 255), outline=(255, 255, 255), width=4)
        d.rounded_rectangle([18, h - 176, w - 18, h - 100], 18, fill=(28, 32, 40))
        d.text((36, h - 162), 'My location', font=_f(FB, 24), fill=(240, 242, 248)); d.text((36, h - 130), '±8 m  ·  shared', font=_f(FR, 18), fill=(150, 160, 175))
        if kind == 'map':
            d.rounded_rectangle([18, h - 86, w - 18, h - 26], 30, fill=(40, 120, 255)); d.text((w // 2 - 36, h - 72), 'SEND', font=_f(FB, 26), fill=(255, 255, 255))
        else:
            d.rounded_rectangle([18, h - 86, w - 18, h - 26], 30, fill=(40, 170, 90)); d.text((w // 2 - 50, h - 72), 'SENT ✓', font=_f(FB, 26), fill=(255, 255, 255))
    elif kind == 'torch':
        d.ellipse([w // 2 - 70, h // 2 - 70, w // 2 + 70, h // 2 + 70], fill=(250, 250, 245)); d.text((w // 2 - 62, h // 2 + 90), 'Torch on', font=_f(FS, 26), fill=(220, 225, 235))
    a = np.asarray(im, np.float32) / 255.; a = a ** 2.2
    return (np.concatenate([np.clip(a, 0, 1), np.ones(a.shape[:2] + (1,), np.float32)], -1) * 255).astype(np.uint8)
