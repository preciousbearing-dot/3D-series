"""ep04 overlay (from ep03): shaking counter, captions, A/B/C cards, stamps, checklist, 3D-anchored labels. Every box is registered for the safe-area check."""
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from engine3d.mathx import *
import shots
from shots import wt

import os
_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts')
FB = os.path.join(_FONTS, 'Inter-ExtraBold.otf')
FD = os.path.join(_FONTS, 'InterDisplay-Bold.otf')
YEL = (255, 210, 63); RED = (240, 60, 50); GRN = (60, 220, 120); WHT = (250, 248, 240); INK = (12, 14, 20)
S = 1.0; Wd = 1080; Ht = 1920
_f = {}
BOXES = []   # (t, name, box) for the safe-area check
SAFE = (0.06, 0.08, 0.94, 0.80)

def init(W, H):
    global S, Wd, Ht; Wd, Ht = W, H; S = W / 1080; _f.clear()

def F(sz, bold=True):
    k = (sz, bold)
    if k not in _f: _f[k] = ImageFont.truetype(FB if bold else FD, max(8, int(sz * S)))
    return _f[k]

def pop(t, t0, d=.28):
    u = clamp01((t - t0) / d)
    if u <= 0: return 0.0
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

def project(c, p):
    V = look_at(c['eye'], c['target'], roll=c.get('roll', 0.0)); Pm = perspective(c['fov'], Wd / Ht, .05, 600)
    q = Pm @ V @ np.r_[p, 1.0]
    if q[3] <= 0: return None
    q = q[:3] / q[3]
    return np.array([(q[0] * .5 + .5) * Wd, (1 - (q[1] * .5 + .5)) * Ht])

class Layer:
    def __init__(s, t):
        s.im = Image.new('RGBA', (Wd, Ht), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.t = t
    def reg(s, name, box):
        BOXES.append((s.t, name, tuple(float(v) for v in box)))
    def sprite(s, spr, cx, cy, scale=1.0, alpha=1.0, name='ui', clamp=True):
        if scale <= .01 or alpha <= .01: return
        w, h = spr.size; nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        sp = spr.resize((nw, nh), Image.LANCZOS) if (nw, nh) != (w, h) else spr
        if alpha < 1:
            a = sp.getchannel('A').point(lambda v: int(v * alpha)); sp = sp.copy(); sp.putalpha(a)
        x, y = cx - nw / 2, cy - nh / 2
        if clamp:  # keep fully inside the safe area
            x = min(max(x, SAFE[0] * Wd), SAFE[2] * Wd - nw); y = min(max(y, SAFE[1] * Ht), SAFE[3] * Ht - nh)
        s.im.alpha_composite(sp, (int(x), int(y)))
        if scale > .9: s.reg(name, (x, y, x + nw, y + nh))
        return (x, y, x + nw, y + nh)

def pill(text, size, fg=WHT, bg=(10, 12, 18, 200), pad=(26, 14), font=None, border=None):
    f = font or F(size); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d.textbbox((0, 0), text, font=f)
    w, h = r - l + 2 * pad[0] * S, b - tp + 2 * pad[1] * S
    im = Image.new('RGBA', (int(w) + 4, int(h) + 4), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([2, 2, w + 1, h + 1], radius=int(h / 2), fill=bg, outline=border, width=int(4 * S) if border else 0)
    dd.text((2 + pad[0] * S - l, 2 + pad[1] * S - tp), text, font=f, fill=fg)
    return im

def outlined(text, size, fill=WHT, stroke=INK, sw=7):
    f = F(size); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d.textbbox((0, 0), text, font=f, stroke_width=int(sw * S))
    im = Image.new('RGBA', (r - l + 4, b - tp + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - tp), text, font=f, fill=fill, stroke_width=int(sw * S), stroke_fill=stroke)
    return im

# ------------------------------------------------------------------ captions
def chunks():
    W_ = shots.WORDS['words']; out = []; cur = []
    FUNC = {'a', 'the', 'to', 'in', 'of', 'for', 'and', 'with', 'your', 'is', 'it', 'at', 'up', 'who', 'can'}
    for i, w in enumerate(W_):
        cur.append(w)
        nxt = W_[i + 1] if i + 1 < len(W_) else None
        chars = sum(len(x['w']) + 1 for x in cur)
        if w['w'][-1] in '.,?!':
            out.append(cur); cur = []; continue
        if nxt is not None and nxt['w'][-1] in '.,?!' and chars + len(nxt['w']) <= 21 and len(cur) < 4:
            continue  # keep the clause together
        if len(cur) >= 3 or chars > 15:
            if cur[-1]['w'].lower() in FUNC and len(cur) > 1:
                out.append(cur[:-1]); cur = [cur[-1]]
            else:
                out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CH = None
NO_CAP = [(0, 1.45), (51.35, 99)]   # cover title / recap / share carry these lines

def draw_captions(L, t):
    global CH
    if CH is None: CH = chunks()
    for a, b in NO_CAP:
        if a <= t < b: return
    cur = None
    for i, c in enumerate(CH):
        s0 = c[0]['s']; e = CH[i + 1][0]['s'] if i + 1 < len(CH) else c[-1]['e'] + .6
        e = min(e, c[-1]['e'] + .5)
        if s0 - .04 <= t < e: cur = c; break
    if cur is None: return
    words = [w['w'].upper() for w in cur]
    f = F(80); sw = int(8 * S); gap = int(22 * S)
    d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    ws = [d.textbbox((0, 0), w, font=f, stroke_width=sw) for w in words]
    widths = [b[2] - b[0] for b in ws]; tot = sum(widths) + gap * (len(words) - 1)
    hgt = max(b[3] - b[1] for b in ws)
    scale = min(1.0, .80 * Wd / tot)
    im = Image.new('RGBA', (int(tot) + 8, int(hgt * 1.4) + 8), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    x = 4
    for w, b, wd, wobj in zip(words, ws, widths, cur):
        on = wobj['s'] - .03 <= t
        col = YEL if (on and t < wobj['e'] + .05) else (WHT if on else (WHT[0], WHT[1], WHT[2], 255))
        dd.text((x - b[0], 4 - b[1]), w, font=f, fill=col, stroke_width=sw, stroke_fill=INK)
        x += wd + gap
    s0 = cur[0]['s']
    L.sprite(im, Wd / 2, 0.70 * Ht, scale * (.92 + .08 * pop(t, s0 - .04, .18)), name='caption')

def header(L, t, text, t0, col=YEL):
    L.sprite(pill(text, 40, fg=INK, bg=col + (255,), pad=(24, 12)), Wd / 2, 0.215 * Ht, pop(t, t0), name='header')

# ------------------------------------------------------------------ labels anchored to the 3D scene
def tag_at(L, c, p, text, t, t0, dy=-90, col=YEL, size=40, fg=INK, name='tag'):
    q = project(c, p)
    if q is None or t < t0: return
    sp = pill(text, size, fg=fg, bg=col + (255,), pad=(22, 11)); cy = q[1] + dy * S; hh = sp.size[1] / 2
    if cy + hh > .655 * Ht and cy - hh < .745 * Ht: cy = .655 * Ht - hh   # keep off the caption line
    L.sprite(sp, q[0], cy, pop(t, t0), name=name)

def big_x(L, cx, cy, t, t0, size=220, t1=None):
    k = ease_out(seg(t, t0, t0 + .22)) * (1 - (smooth(seg(t, t1, t1 + .25)) if t1 else 0))
    if k <= 0: return
    sz = int(size * S); im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(30 * S)
    d.line([w, w, sz - w, sz - w], fill=RED, width=w); d.line([sz - w, w, w, sz - w], fill=RED, width=w)
    L.sprite(im, cx, cy, .6 + .4 * k, alpha=k, name='bigx')



# ------------------------------------------------------------------ shared pieces from ep02
CARDS = [('A', 'THROW THE\nDOOR OPEN'), ('B', 'TOUCH THE\nDOOR FIRST'), ('C', 'HIDE UNDER\nTHE BED')]
_cc = {}
def card(i, hl=False):
    key = (i, hl, S)
    if key in _cc: return _cc[key]
    w, h = int(300 * S), int(250 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(28 * S), fill=(12, 14, 22, 225), outline=YEL if hl else (255, 255, 255, 70), width=int(5 * S))
    r = int(38 * S); cx = w // 2
    d.ellipse([cx - r, int(26 * S), cx + r, int(26 * S) + 2 * r], fill=YEL)
    d.text((cx, int(26 * S) + r), CARDS[i][0], font=F(50), fill=INK, anchor='mm')
    d.multiline_text((cx, int(178 * S)), CARDS[i][1], font=F(36), fill=WHT, anchor='mm', align='center', spacing=int(4 * S))
    _cc[key] = im; return im

def warn(L, t, text, t0, t1=None, col=RED, fg=WHT, y=.45, size=44, name='warn'):
    if t < t0 or (t1 is not None and t >= t1): return
    L.sprite(pill(text, size, fg=fg, bg=col + (240,), pad=(24, 12)), Wd / 2, y * Ht, pop(t, t0), name=name)

def tick(L, cx, cy, t, t0, size=150, name='tick'):
    k = ease_out(seg(t, t0, t0 + .25))
    if k <= 0: return
    sz = int(size * S); im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(24 * S)
    d.ellipse([0, 0, sz - 1, sz - 1], fill=GRN + (240,))
    d.line([(sz * .27, sz * .53), (sz * .44, sz * .70), (sz * .75, sz * .34)], fill=WHT, width=w, joint='curve')
    L.sprite(im, cx, cy, .6 + .4 * k, alpha=k, name=name)

# ------------------------------------------------------------------ ep04 pieces
BLUE = (110, 170, 255); ORG = (255, 140, 40)
def wraw(tok):
    return next(w['s'] for w in shots.WORDS['words'] if w['w'] == tok)
CD0, CD1 = shots.CD0, shots.CD1

def cover(L, t):
    k = 1 - seg(t, 1.2, 1.45)
    if k <= 0: return
    L.sprite(pill('3:07 AM', 46, fg=WHT, bg=RED + (255,), pad=(28, 12)), Wd / 2, 0.165 * Ht, 1.0, alpha=k, name='cov0')
    L.sprite(outlined('SMOKE IN', 130, sw=10), Wd / 2, 0.25 * Ht, 1.0 + .015 * t, alpha=k, name='cov1')
    L.sprite(outlined('THE HALL', 170, fill=ORG, sw=12), Wd / 2, 0.335 * Ht, 1.0 + .015 * t, alpha=k, name='cov2')
    L.sprite(pill('WHAT DO YOU DO?', 46, fg=INK, bg=YEL + (255,), pad=(26, 12)), Wd / 2, 0.42 * Ht, 1.0, alpha=k, name='cov4')

def story_clock(L, t):
    """the 2:00 clock from 'Your clock starts now' until the recap; frozen during the 3-2-1"""
    t0 = shots.T_NOW - .05
    if t < t0 or t >= shots.T12: return
    s = shots.story_clock(t); m, sec = int(s // 60), int(s % 60)
    frozen = CD0 <= t < CD1
    col = RED if s < 105 else (30, 32, 44)
    im = pill(f'{m}:{sec:02d}', 54, fg=WHT, bg=col + (235,), pad=(30, 10), border=WHT if frozen else None)
    L.sprite(im, Wd / 2, 0.115 * Ht, pop(t, t0) * (1 + .04 * np.exp(-((t - t0 - .2) / .15) ** 2)), name='clock')

def draw_cards(L, t):
    apps = [wraw('A:'), wraw('B:'), wraw('C:')]; tp = wt('Pick')
    hl = 0 if t < apps[1] else 1 if t < apps[2] else 2
    for i in range(3):
        sc = pop(t, apps[i] - .05)
        if t > tp and not (CD0 <= t < CD1): sc *= 1 + .025 * np.sin(t * 7 + i)
        L.sprite(card(i, hl=(t < tp and i == hl) or t >= tp), Wd / 2 + (i - 1) * 318 * S, 0.30 * Ht, sc, name=f'card{i}')
    if t > tp - .05:
        L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, 0.405 * Ht, pop(t, tp - .05), name='comment')

def countdown(L, t):
    """big 3-2-1 with a draining ring: the quick freeze before the answer"""
    if not (CD0 <= t < CD1): return
    a = t - CD0; n = 3 - int(a); f = a % 1.0
    sz = int(300 * S); im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(18 * S)
    d.ellipse([w, w, sz - w, sz - w], fill=(10, 12, 18, 215))
    d.ellipse([w, w, sz - w, sz - w], outline=(255, 255, 255, 50), width=w)
    d.arc([w, w, sz - w, sz - w], -90, -90 + 360 * (1 - f), fill=YEL, width=w)
    d.text((sz / 2, sz / 2), str(n), font=F(170), fill=WHT, anchor='mm')
    k = 1 + .18 * np.exp(-f / .12)
    L.sprite(im, Wd / 2, 0.505 * Ht, k, alpha=min(1, (CD1 - t) / .12), name='countdown')

def recap(L, t):
    words = [('FEEL', wt('Feel')), ('CLOSE', wt('Close')), ('SIGNAL', wt('Signal'))]
    for i, (w, t0) in enumerate(words):
        if t < t0 - .04: continue
        im = outlined(f'{i + 1}. {w}', 140, fill=YEL if i == 2 else WHT, sw=10)
        L.sprite(im, Wd / 2, 0.24 * Ht + i * 165 * S, pop(t, t0 - .04, .22), name=f'recap{i}')

def share(L, t):
    t0 = wt('Send') - .04
    if t < t0: return
    L.sprite(outlined('SEND THIS TO SOMEONE', 62, sw=7), Wd / 2, 0.56 * Ht, pop(t, t0), name='share1')
    L.sprite(outlined('WHO SLEEPS WITH', 74, fill=YEL, sw=8), Wd / 2, 0.625 * Ht, pop(t, wt('sleeps') - .04), name='share2')
    L.sprite(outlined('THE DOOR OPEN', 74, fill=YEL, sw=8), Wd / 2, 0.68 * Ht, pop(t, wt('door', 6) - .04), name='share3')

def checklist(L, t):
    steps = [('TOWEL IN THE GAP', wt('Towel'), wt('Get', 2)), ('GET TO THE WINDOW', wt('Get', 2), wt('Phone')),
             ('LIGHT ON + CALL 911', wt('Phone'), wt('wave')), ('WAVE IT', wt('wave'), wt('wave') + .6)]
    for i, (txt, t0, tdone) in enumerate(steps):
        if t < t0 - .05: continue
        done = t >= tdone
        im = pill(f'{i + 1}  {txt}', 40, fg=INK if done else WHT, bg=(GRN + (255,)) if done else (12, 14, 22, 220), pad=(22, 10))
        L.sprite(im, SAFE[0] * Wd + im.size[0] / 2 + 6, 0.19 * Ht + i * 82 * S, pop(t, t0 - .05), name=f'step{i}')

def in_view(q, m=.12):
    return q is not None and m * Wd < q[0] < (1 - m) * Wd and .15 * Ht < q[1] < .62 * Ht

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    L = Layer(t); c = sc['cam']; sh = info['shot']
    cover(L, t)
    if sh == 'S6':
        draw_cards(L, t); countdown(L, t)
    elif sh == 'S7':
        header(L, t, 'A  ·  THROW IT OPEN', CD1)
        warn(L, t, 'HEAT + SMOKE RUSH IN', wt('wall') - .05, col=ORG, fg=INK, y=.30)
        if t > wt('wall') + .35: big_x(L, Wd / 2, .45 * Ht, t, wt('wall') + .35, 260)
    elif sh == 'S8':
        header(L, t, 'B  ·  TOUCH IT FIRST', shots.T8, col=GRN)
        if t < wt('hot') - .3: warn(L, t, 'BACK OF YOUR HAND', wt('Back') - .05, col=YEL, fg=INK, y=.30)
        elif 'hand' in info and t < wt('stays') - .05: tag_at(L, c, info['hand'], 'HOT', t, wt('hot') - .05, dy=-90, col=RED, fg=WHT, size=56)
        warn(L, t, 'HOT = KEEP IT SHUT', wt('stays') - .05, col=GRN, fg=INK, y=.30, name='keepshut')
        tick(L, Wd / 2, .38 * Ht, t, wt('shut') + .1)
    elif sh == 'S9':
        o = shots.Hs.TEST_OFF
        tag_at(L, c, np.array([0, 2.7, 0]), 'DOOR CLOSED', t, wt('closed') - .05, dy=-40, col=GRN, size=40, name='tagclosed')
        tag_at(L, c, np.array([0, 2.7, 0]), 'UNDER 100°F', t, wt('hundred') - .05, dy=30, col=(18, 22, 34), fg=WHT, size=40, name='tagcool')
        tag_at(L, c, np.array([o, 2.7, 0]), 'DOOR OPEN', t, wt('Open', 2) - .05, dy=-40, col=RED, fg=WHT, size=40, name='tagopen')
        tag_at(L, c, np.array([o, 2.7, 0]), 'OVER 1000°F', t, wt('thousand') - .05, dy=30, col=ORG, fg=INK, size=40, name='taghot')
        warn(L, t, 'UL FIRE SAFETY RESEARCH TESTS', shots.T9 + .3, col=(18, 22, 34), fg=WHT, y=.62, size=30, name='source')
    elif sh in ('S10a', 'S10b', 'S10c'):
        checklist(L, t)
    elif sh == 'S11':
        header(L, t, 'DOOR COOL?  GET LOW', wt('If') - .05, col=BLUE)
        warn(L, t, 'CLEANER AIR NEAR THE FLOOR', wt('crawl') - .05, col=(18, 22, 34), fg=WHT, y=.30)
    elif sh == 'S12':
        recap(L, t)
        share(L, t)
    story_clock(L, t)
    draw_captions(L, t)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
