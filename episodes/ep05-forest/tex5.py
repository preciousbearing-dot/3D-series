"""Ep05 textures: leaf-cluster atlas, fern frond, fallen-leaf litter, bark moss, phone screens. RGBA uint8."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
_FD = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
FB = os.path.join(_FD, 'Inter-ExtraBold.otf'); FR = os.path.join(_FD, 'Inter-Regular.otf'); FS = os.path.join(_FD, 'Inter-SemiBold.otf')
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
def litter(seed=11, n=140, size=512):
    """fallen leaves, brown and ochre, for the forest floor cards near the camera."""
    rng = np.random.default_rng(seed); im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(n):
        cx, cy = rng.uniform(.08, .92) * size, rng.uniform(.08, .92) * size
        L = rng.uniform(.06, .12) * size
        base = np.array([[96, 62, 30], [120, 84, 38], [70, 46, 26], [104, 92, 46], [58, 40, 24]][rng.integers(0, 5)])
        col = tuple(int(c) for c in np.clip(base * rng.uniform(.75, 1.15) + rng.normal(0, 6, 3), 0, 255)) + (255,)
        vein = tuple(int(c * .7) for c in col[:3]) + (255,)
        leaf(d, cx, cy, L, L * rng.uniform(.3, .42), rng.uniform(0, 6.283), col, vein)
    return np.asarray(im)

def _status(d, w, bars=0, batt=9, clock='9:47'):
    d.text((22, 18), clock, font=_f(FS, 22), fill=(235, 238, 245))
    for i in range(4):   # signal bars
        h = 6 + i * 4; x = w - 172 + i * 9
        d.rectangle([x, 40 - h, x + 5, 40], fill=(235, 238, 245) if i < bars else (80, 84, 92))
    red = batt <= 10
    c = (240, 80, 70) if red else (235, 238, 245)
    d.rounded_rectangle([w - 74, 22, w - 30, 42], 5, outline=c, width=3)
    d.rectangle([w - 70, 26, w - 70 + max(2, int(36 * batt / 100)), 38], fill=c); d.rectangle([w - 28, 28, w - 24, 36], fill=c)
    d.text((w - 118, 19), f'{batt}%', font=_f(FS, 20), fill=c)

def phone_screen(kind, w=360, h=760, batt=9, bars=0):
    """kind: 'torch' (flashlight on), 'calling' (call failed), 'text' (location in a message, SEND),
    'sending', 'sent' (one bar, delivered), 'dark' (screen off)."""
    if kind == 'dark':
        a = np.zeros((h, w, 4), np.uint8); a[..., 3] = 255; a[..., :3] = 2; return a
    im = Image.new('RGB', (w, h), (8, 10, 14)); d = ImageDraw.Draw(im)
    _status(d, w, bars, batt)
    if kind == 'torch':
        d.ellipse([w // 2 - 70, h // 2 - 120, w // 2 + 70, h // 2 + 20], fill=(250, 250, 245))
        d.text((w // 2, h // 2 + 60), 'Flashlight on', font=_f(FS, 26), fill=(220, 225, 235), anchor='mm')
    elif kind == 'calling':
        d.text((w // 2, 190), 'Emergency call', font=_f(FS, 28), fill=(235, 238, 245), anchor='mm')
        d.text((w // 2, 236), 'Call failed', font=_f(FB, 34), fill=(240, 90, 80), anchor='mm')
        d.text((w // 2, 280), 'No service', font=_f(FR, 22), fill=(150, 160, 175), anchor='mm')
        d.ellipse([w // 2 - 46, h - 190, w // 2 + 46, h - 98], fill=(225, 60, 55))
    else:
        d.rectangle([0, 60, w, 120], fill=(20, 24, 30)); d.text((w // 2, 90), 'Message', font=_f(FS, 24), fill=(235, 238, 245), anchor='mm')
        # location card bubble
        x0, y0, x1, y1 = 60, 170, w - 20, 470
        d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(40, 110, 230) if kind != 'text' else (34, 40, 52))
        d.rounded_rectangle([x0 + 10, y0 + 10, x1 - 10, y0 + 200], 18, fill=(36, 50, 44))
        rng = np.random.default_rng(4)
        for i in range(16):
            ax, ay = rng.integers(x0 + 14, x1 - 14), rng.integers(y0 + 14, y0 + 196)
            d.line([(ax, ay), (ax + rng.integers(-60, 60), ay + rng.integers(-50, 50))], fill=(56, 74, 64), width=int(rng.integers(2, 6)))
        cx, cy = (x0 + x1) // 2, y0 + 105
        d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(60, 120, 230), outline=(110, 160, 255), width=3)
        d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(80, 160, 255), outline=(255, 255, 255), width=4)
        d.text((x0 + 22, y0 + 222), 'My location', font=_f(FB, 24), fill=(245, 246, 250))
        d.text((x0 + 22, y0 + 256), 'within 8 m', font=_f(FR, 20), fill=(210, 220, 235))
        if kind == 'text':
            d.rounded_rectangle([18, h - 110, w - 18, h - 40], 30, fill=(40, 120, 255)); d.text((w // 2, h - 75), 'SEND', font=_f(FB, 28), fill=(255, 255, 255), anchor='mm')
        elif kind == 'sending':
            d.text((x1, y1 + 30), 'Sending…', font=_f(FR, 22), fill=(150, 160, 175), anchor='rm')
        else:
            d.text((x1, y1 + 30), 'Delivered', font=_f(FS, 22), fill=(90, 210, 130), anchor='rm')
    a = np.asarray(im, np.float32) / 255.; a = a ** 2.2
    return (np.concatenate([np.clip(a, 0, 1), np.ones(a.shape[:2] + (1,), np.float32)], -1) * 255).astype(np.uint8)
