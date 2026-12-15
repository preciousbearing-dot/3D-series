"""Procedural textures: windshield cracks (staged), phone screen."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
_F = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
FB = os.path.join(_F, 'Inter-ExtraBold.otf')
FM = os.path.join(_F, 'Inter-Medium.otf')

def crack_paths(seed=7, c=(.68, .55)):
    rng = np.random.default_rng(seed); paths = []
    for k in range(22):
        a = k / 22 * 2 * np.pi + rng.uniform(-.12, .12); p = np.array(c); pts = [p.copy()]; L = rng.uniform(.25, .75)
        n = 14
        for i in range(n):
            a += rng.uniform(-.35, .35); p = p + np.array([np.cos(a), np.sin(a) * .55]) * L / n; pts.append(p.copy())
        paths.append(np.array(pts))
    return paths

def crack_tex(prog, size=768):
    """prog 0..1: how far cracks have spread. RGBA (white lines with alpha)."""
    img = Image.new('RGBA', (size, int(size * .45)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    W, H = img.size; c = np.array([.68, .55])
    paths = crack_paths()
    for P in paths:
        r = np.linalg.norm((P - c) * [1, 1.8], axis=1); keep = P[r <= prog * .9 + 1e-3]
        if len(keep) > 1:
            d.line([(x * W, y * H) for x, y in keep], fill=(235, 245, 255, 230), width=2)
    # concentric rings
    for k, rr in enumerate((.04, .09, .16, .25)):
        if prog * .9 > rr:
            ang = np.linspace(0, 2 * np.pi, 40)
            pts = [((c[0] + np.cos(a) * rr * (1 + .2 * np.sin(a * 5 + k))) * W, (c[1] + np.sin(a) * rr * .55 * (1 + .2 * np.cos(a * 3))) * H) for a in ang]
            d.line(pts, fill=(220, 235, 250, 170), width=1)
    if prog > 0:
        d.ellipse([c[0] * W - 14, c[1] * H - 10, c[0] * W + 14, c[1] * H + 10], fill=(240, 248, 255, 200))
    base = Image.new('RGBA', img.size, (110, 150, 175, 95))  # tinted glass alpha
    out = Image.alpha_composite(base, img)
    return np.array(out)

def phone_screen(state='calling', size=(300, 630)):
    W, H = size; img = Image.new('RGBA', size, (14, 18, 26, 255)); d = ImageDraw.Draw(img)
    if state == 'calling':
        d.rectangle([0, 0, W, H], fill=(20, 60, 40, 255))
        f1 = ImageFont.truetype(FB, 64); f2 = ImageFont.truetype(FM, 30)
        d.text((W / 2, 170), '911', font=f1, fill=(255, 255, 255, 255), anchor='mm')
        d.text((W / 2, 235), 'Calling…', font=f2, fill=(200, 230, 210, 255), anchor='mm')
        d.ellipse([W / 2 - 50, H - 170, W / 2 + 50, H - 70], fill=(230, 50, 50, 255))
    return np.array(img)

def side_crack_tex(prog, size=640, c=(.82, .62), seed=5):
    """tempered side glass: radial cracks from the strike point, then a fine crazed web over the whole pane (prog 0..1)."""
    rng = np.random.default_rng(seed)
    img = Image.new('RGBA', (size, int(size * .46)), (0, 0, 0, 0)); d = ImageDraw.Draw(img); W, H = img.size
    cx, cy = c[0] * W, c[1] * H
    for k in range(22):   # radial cracks
        a = k / 22 * 2 * np.pi + rng.uniform(-.12, .12); L = rng.uniform(.6, 1.3) * W * min(1, prog * 1.6)
        pts = [(cx, cy)]; x, y = cx, cy
        for s in range(10):
            a += rng.uniform(-.18, .18); x += np.cos(a) * L / 10; y += np.sin(a) * L / 10 * .9; pts.append((x, y))
        d.line(pts, fill=(235, 245, 255, 235), width=2)
    if prog > .45:        # crazing: small irregular cells everywhere
        k2 = (prog - .45) / .55
        for i in range(int(900 * k2)):
            x, y = rng.uniform(0, W), rng.uniform(0, H); a = rng.uniform(0, np.pi); l = rng.uniform(6, 18)
            d.line([(x, y), (x + np.cos(a) * l, y + np.sin(a) * l)], fill=(225, 238, 250, 190), width=1)
    d.ellipse([cx - 9, cy - 7, cx + 9, cy + 7], fill=(245, 250, 255, 230))
    base = Image.new('RGBA', img.size, (110, 150, 175, 90))
    return np.array(Image.alpha_composite(base, img))
