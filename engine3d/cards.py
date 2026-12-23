"""Reusable on-screen devices from the R&D lab (added 23 Dec 2026, Ep08). All opt-in: an episode's ui imports what it uses.

- Movie vs Real Life (lab 20 Dec): tag_movie() / tag_real() pills, letterbox() bars and MOVIE_POST, a warm
  teal-and-orange "Hollywood" grade for the movie beat. The real-life beat goes back to the episode's own grade.
- Brain trap card (lab 19 Dec): brain_card() shows why the viewer's instinct is the trap, for 2 to 3 s at the trap
  step. Checked claim: Leach's 10-80-10 (Survival Psychology, 1994): about 1 in 10 stay calm, about 8 in 10 are
  "stunned and bewildered" with impaired reasoning, about 1 in 10 do the wrong thing. The lab's "8 to 10 seconds" line
  was NOT found at source: never use it.
- First 3 seconds (lab 21 Dec): hook_times() reads words_new.json and says when "you"/"your" and the danger are
  first spoken; tools/hook_check.py fails an episode whose voice is later than 1.5 s for either (PRODUCTION.md rule 22).
Sprites are RGBA PIL images at 1080 px frame width times `s`; place them inside the episode's safe area and keep them
out of the bottom 20 % (Shorts title) and off the face (rule 17)."""
import os
from PIL import Image, ImageDraw, ImageFont

_FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
FB = os.path.join(_FONTS, 'Inter-ExtraBold.otf')
GOLD = (255, 196, 60); INK = (12, 14, 20); WHT = (250, 248, 240); RED = (235, 55, 50); PINK = (255, 120, 170)

def _f(sz): return ImageFont.truetype(FB, max(8, int(sz)))
def _tw(text, f): l, t, r, b = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), text, font=f); return r - l, b - t, l, t

def _pill(text, s, fg, bg, border, icon):
    f = _f(46 * s); tw, th, l, t = _tw(text, f)
    h = int(86 * s); ic = int(64 * s); w = int(tw + ic + 82 * s)
    im = Image.new('RGBA', (w + 6, h + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, w + 2, h + 2], radius=int(18 * s), fill=bg, outline=border, width=max(2, int(4 * s)))
    icon(d, int(30 * s), (h + 6) // 2, ic, s)
    d.text((int(30 * s + ic + 18 * s) - l, (h + 6 - th) // 2 - t), text, font=f, fill=fg)
    return im

def _clapper(d, x, cy, ic, s):
    """clapperboard: a gold slate with a hinged stick lifted open, black diagonal stripes on both"""
    import math
    w = ic; top = cy + int(2 * s); h = int(28 * s)
    d.rectangle([x, top, x + w, top + h], fill=GOLD)                        # slate
    sh = int(11 * s)
    d.rectangle([x, top - sh, x + w, top - 2], fill=GOLD)                   # bottom stick
    a = math.radians(-17); L = w; ca, sa = math.cos(a), math.sin(a)
    hx, hy = x, top - sh - int(3 * s)                                       # hinge at the left
    def P(u, v): return (hx + u * ca - v * sa, hy + u * sa + v * ca)
    d.polygon([P(0, 0), P(L, 0), P(L, -sh), P(0, -sh)], fill=GOLD)          # top stick, lifted
    st = int(13 * s)
    for i in range(4):                                                      # stripes
        u = int(6 * s) + i * st
        d.polygon([P(u, 0), P(u + st * .5, 0), P(u + st * .5 + sh * .5, -sh), P(u + sh * .5, -sh)], fill=INK)
        v = x + int(6 * s) + i * st
        d.polygon([(v, top - 2), (v + st * .5, top - 2), (v + st * .5 + sh * .5, top - sh), (v + sh * .5, top - sh)], fill=INK)

def _rec(d, x, cy, ic, s):
    r = int(17 * s); cx = x + ic // 2
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)

def tag_movie(s=1.0): return _pill('MOVIE', s, GOLD, (10, 10, 12, 235), GOLD, _clapper)
def tag_real(s=1.0): return _pill('REAL LIFE', s, WHT, (10, 10, 12, 235), (250, 248, 240, 200), _rec)

def letterbox(img, k, frac=.115):
    """black cinema bars, k 0..1 slides them in"""
    if k <= 0: return img
    W, H = img.size; b = int(H * frac * k); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, b], fill=(0, 0, 0, 255)); d.rectangle([0, H - b, W, H], fill=(0, 0, 0, 255)); return img

# warm highlights, teal shadows, extra contrast and bloom: reads as "Hollywood" at a glance
MOVIE_POST = dict(gain=(1.10, 1.0, .86), lift=(-.01, .012, .03), sat=1.22, contrast=1.24, vig=.42, bloomK=.45, bloomThr=1.1)

def brain_card(title, body, s=1.0, width=820):
    """two-part card: a small pink BRAIN TRAP header, then 1-3 short lines (body may hold \\n)"""
    fh, fb = _f(34 * s), _f(44 * s); lines = body.split('\n')
    lw = max(_tw(x, fb)[0] for x in lines); w = int(max(width * s, lw + 80 * s)); lh = int(58 * s)
    h = int(92 * s + lh * len(lines) + 24 * s)
    im = Image.new('RGBA', (w + 6, h + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, w + 2, h + 2], radius=int(26 * s), fill=(14, 12, 22, 238), outline=PINK, width=max(2, int(4 * s)))
    # header: a simple brain mark (two lobes and a fold) and the title
    bx, by, r = int(40 * s), int(48 * s), int(17 * s)
    for dx in (-r // 2, r // 2): d.ellipse([bx + dx - r, by - r, bx + dx + r, by + r], outline=PINK, width=max(2, int(4 * s)))
    d.line([bx, by - r, bx, by + r], fill=PINK, width=max(2, int(3 * s)))
    tw, th, l, t = _tw(title, fh); d.text((int(76 * s) - l, by - th // 2 - t), title, font=fh, fill=PINK)
    y = int(92 * s)
    for x in lines:
        tw, th, l, t = _tw(x, fb); d.text((int(36 * s) - l, y - t), x, font=fb, fill=WHT); y += lh
    return im

def hook_times(words, danger):
    """first start time of 'you'/'your'/'you're' and of any danger word (lower case, punctuation stripped)"""
    you = dng = None
    for w in words['words']:
        k = w['w'].strip('.,?!"\'').lower().replace('\u2019', "'")
        if you is None and k in ('you', 'your', "you're", 'youre', "you've", "you'd"): you = w['s']
        if dng is None and k in danger: dng = w['s']
    return you, dng
