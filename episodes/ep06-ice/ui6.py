"""Ep06 2D overlay: strength bar (the episode's clock), choice cards, drawn explainers, captions.
Built on the Ep05 overlay kit (same fonts, pills, chips, pop, safe-area log, face-box caption rule 17)."""
import os, numpy as np
from PIL import Image, ImageDraw
from engine3d.mathx import *
from engine3d import frame_rules as FR
import shots
from shots import wt, lt, le

_FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
FB = os.path.join(_FONTS, 'Inter-ExtraBold.otf'); FD = os.path.join(_FONTS, 'InterDisplay-Bold.otf')
YEL = (255, 210, 63); RED = (240, 60, 50); GRN = (60, 220, 120); WHT = (250, 248, 240); INK = (12, 14, 20); ICE = (130, 205, 255); ORG = (255, 140, 40)
S = 1.0; Wd = 1080; Ht = 1920
BOXES = []
FACE = [None]      # this frame's face box, beanie included: no label may sit on it
NOFACE = ('caption', 'strength', 'tenmin', 'cov1', 'cov2', 'face', 'count')
SAFE = (0.06, 0.08, 0.94, 0.80)
_f = {}

def init(W, H):
    global S, Wd, Ht; Wd, Ht = W, H; S = W / 1080; _f.clear(); _card_cache.clear()

def F(sz, bold=True):
    from PIL import ImageFont
    k = (sz, bold, S)
    if k not in _f: _f[k] = ImageFont.truetype(FB if bold else FD, max(8, int(sz * S)))
    return _f[k]

def pop(t, t0, d=.28):
    u = clamp01((t - t0) / d)
    if u <= 0: return 0.0
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

def fade(t, t0, t1, d=.25): return smooth(seg(t, t0, t0 + d)) * (1 - smooth(seg(t, t1 - d, t1)))

def project(c, p):
    V = look_at(c['eye'], c['target'], roll=c.get('roll', 0.0)); Pm = perspective(c['fov'], Wd / Ht, .05, 600)
    q = Pm @ V @ np.r_[p, 1.0]
    if q[3] <= 0: return None
    q = q[:3] / q[3]
    return np.array([(q[0] * .5 + .5) * Wd, (1 - (q[1] * .5 + .5)) * Ht])

class Layer:
    def __init__(s, t):
        s.im = Image.new('RGBA', (Wd, Ht), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.t = t
    def reg(s, name, box): BOXES.append((s.t, name, tuple(float(v) for v in box)))
    def sprite(s, spr, cx, cy, scale=1.0, alpha=1.0, name='ui', clamp=True):
        if scale <= .01 or alpha <= .01: return
        w, h = spr.size; nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        sp = spr.resize((nw, nh), Image.LANCZOS) if (nw, nh) != (w, h) else spr
        if alpha < 1:
            a = sp.getchannel('A').point(lambda v: int(v * alpha)); sp = sp.copy(); sp.putalpha(a)
        x, y = cx - nw / 2, cy - nh / 2
        fb = FACE[0]
        if fb is not None and name not in NOFACE and x < fb[2] and x + nw > fb[0] and y < fb[3] and y + nh > fb[1]:
            m = 14 * S; above = fb[1] - m - nh
            y = above if above >= SAFE[1] * Ht else fb[3] + m
        if clamp:
            x = min(max(x, SAFE[0] * Wd), SAFE[2] * Wd - nw); y = min(max(y, SAFE[1] * Ht), SAFE[3] * Ht - nh)
        s.im.alpha_composite(sp, (int(x), int(y)))
        if scale > .9: s.reg(name, (x, y, x + nw, y + nh))

def _tb(text, f, sw=0):
    return ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), text, font=f, stroke_width=sw)

def pill(text, size, fg=WHT, bg=(10, 12, 18, 200), pad=(26, 14), border=None):
    f = F(size); l, tp, r, b = _tb(text, f)
    w, h = r - l + 2 * pad[0] * S, b - tp + 2 * pad[1] * S
    im = Image.new('RGBA', (int(w) + 4, int(h) + 4), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([2, 2, w + 1, h + 1], radius=int(h / 2), fill=bg, outline=border, width=int(4 * S) if border else 0)
    dd.text((2 + pad[0] * S - l, 2 + pad[1] * S - tp), text, font=f, fill=fg)
    return im

def outlined(text, size, fill=WHT, stroke=INK, sw=7):
    f = F(size); l, tp, r, b = _tb(text, f, int(sw * S))
    im = Image.new('RGBA', (r - l + 4, b - tp + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - tp), text, font=f, fill=fill, stroke_width=int(sw * S), stroke_fill=stroke)
    return im

def chip(text, size, col=YEL):
    return pill(text, size, fg=col, bg=(8, 10, 16, 205), pad=(24, 11), border=col + (200,))

FACT_Y = .262
def fact(L, t, text, t0, col=YEL, t1=None, name='fact', y=FACT_Y):
    if t < t0 or (t1 is not None and t > t1): return
    L.sprite(chip(text, 40, col), Wd / 2, y * Ht, pop(t, t0), name=name)

def header(L, t, text, t0, col=YEL):
    L.sprite(pill(text, 40, fg=INK, bg=col + (255,), pad=(24, 12)), Wd / 2, .205 * Ht, pop(t, t0), name='header')

def tag_at(L, c, p, text, t, t0, dy=-90, col=YEL, size=40, name='tag', t1=None):
    if p is None or t < t0 or (t1 is not None and t > t1): return
    q = project(c, p)
    if q is None: return
    sp = chip(text, size, col); cy = q[1] + dy * S; hh = sp.size[1] / 2
    if cy + hh > .655 * Ht and cy - hh < .745 * Ht: cy = .655 * Ht - hh
    L.sprite(sp, q[0], cy, pop(t, t0), name=name)


def wl(word, line, n=1):
    k = 0
    for w in shots.WORDS['words']:
        if w['s'] >= lt(line) - .01 and w['w'].strip('.,?!"').lower() == word.lower():
            k += 1
            if k == n: return w['s']
    raise KeyError((word, line))

# ------------------------------------------------------------------ the strength bar: this episode's clock
def strength(t):
    """the real drain (slow, steady) and, inside each wrong choice, what that choice burns on top of it."""
    real = float(np.interp(t, [1.0, lt(5), lt(8), lt(9), wt('Ten'), lt(12), wt('warm')], [100, 88, 86, 80, 74, 66, 62]))
    extra = 0.0
    if lt(5) <= t < lt(8):
        for i, (a, b, k) in enumerate(((lt(5), lt(6), 30), (lt(6), lt(7), 22), (lt(7), lt(8), 55))):
            if a <= t < b: extra = k * smooth(seg(t, a + .3, b - .2))
        if lt(5) <= t < lt(6):   # each snap takes a bite
            extra = 14 * smooth(seg(t, wt('weight') + .1, wt('weight') + .4)) + 16 * smooth(seg(t, wt('Again') - .1, wt('Again') + .2))
    return real, max(0.0, real - extra)

def draw_strength(L, t, info):
    th = info.get('shot') == 'T0'
    if t < 1.0 and not th: return
    if t > lt(13) + .4: return
    real, shown = (100.0, 66.0) if th else strength(t)
    out = t >= wt('warm') + .2
    burning = shown < real - .5
    col = GRN if out else (RED if burning or shown < 40 or th else WHT)
    w, h = int(430 * S), int(104 * S); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(26 * S), fill=(8, 10, 16, 215), outline=col if col != WHT else (255, 255, 255, 60), width=int(4 * S))
    d.text((int(24 * S), int(14 * S)), 'STRENGTH', font=F(30), fill=col)
    if out: d.text((w - int(24 * S), int(14 * S)), 'OUT', font=F(30), fill=GRN, anchor='ra')
    bx0, by0, bx1, by1 = int(24 * S), int(58 * S), w - int(24 * S), h - int(20 * S)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=int(8 * S), fill=(255, 255, 255, 35))
    fw = lambda pct: bx0 + (bx1 - bx0) * max(pct, 1.5) / 100.0
    if burning: d.rounded_rectangle([bx0, by0, fw(real), by1], radius=int(8 * S), fill=RED + (150,))
    d.rounded_rectangle([bx0, by0, fw(shown), by1], radius=int(8 * S), fill=(GRN if out else YEL) + (255,))
    if info.get('shot') == 'S9' and t > wt('Ten') - .05:      # the ~10 minute mark: where the arms quit
        x = int(fw(18)); d.line([(x, by0 - int(8 * S)), (x, by1 + int(6 * S))], fill=RED, width=int(5 * S))
    L.sprite(im, SAFE[0] * Wd + w / 2, (.72 if th else .125) * Ht, 1.0 if th else pop(t, 1.0), name='strength')
    if info.get('shot') == 'S9' and t > wt('Ten') - .05:
        L.sprite(chip('~10 MIN: ARMS QUIT', 34, RED), SAFE[0] * Wd + w / 2, .125 * Ht + 92 * S, pop(t, wt('Ten') - .05), name='tenmin')

# ------------------------------------------------------------------ cover title (first second)
def cover(L, t, info):
    k = 1.0 if info.get('shot') == 'T0' else 1 - seg(t, .7, 1.0)
    if k <= 0: return
    L.sprite(outlined('THE ICE', 150, sw=10), Wd / 2, .1 * Ht, 1.0, alpha=k, name='cov1')
    L.sprite(outlined('JUST BROKE', 128, fill=ICE, sw=10), Wd / 2, .175 * Ht, 1.0 + .02 * t, alpha=k, name='cov2')

# ------------------------------------------------------------------ cards
CARDS = [('A', 'PULL\nSTRAIGHT UP'), ('B', 'TAKE OFF\nJACKET'), ('C', 'SWIM FOR\nSHORE')]
_card_cache = {}
def card(i, crossed=0.0, hl=False):
    key = (i, round(crossed, 2), hl, S)
    if key in _card_cache: return _card_cache[key]
    w, h = int(300 * S), int(250 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(28 * S), fill=(12, 14, 22, 225), outline=YEL if hl else (255, 255, 255, 70), width=int(5 * S))
    r = int(38 * S); cx = w // 2
    d.ellipse([cx - r, int(26 * S), cx + r, int(26 * S) + 2 * r], fill=YEL)
    d.text((cx, int(26 * S) + r), CARDS[i][0], font=F(50), fill=INK, anchor='mm')
    d.multiline_text((cx, int(178 * S)), CARDS[i][1], font=F(36), fill=WHT, anchor='mm', align='center', spacing=int(4 * S))
    if crossed > 0:
        k = crossed; pad = int(30 * S)
        d.line([pad, pad, pad + (w - 2 * pad) * min(1, k * 2), pad + (h - 2 * pad) * min(1, k * 2)], fill=RED, width=int(16 * S))
        if k > .5:
            k2 = (k - .5) * 2
            d.line([w - pad, pad, w - pad - (w - 2 * pad) * k2, pad + (h - 2 * pad) * k2], fill=RED, width=int(16 * S))
    _card_cache[key] = im
    return im

def draw_cards(L, t, info):
    sh = info['shot']; y = .58 * Ht
    if sh in ('S3', 'S4'):
        apps = [wt('Pull'), wt('Take'), wt('swim')]
        hl_i = 0 if t < apps[1] else 1 if t < apps[2] else 2
        frz = info.get('frozen', 0)
        for i in range(3):
            if t < apps[i] - .05: continue
            sc = pop(t, apps[i] - .05)
            if frz > 0: sc *= 1 + .03 * np.sin(t * 7 + i)
            L.sprite(card(i, hl=(sh == 'S3' and i == hl_i) or frz > 0), Wd / 2 + (i - 1) * 318 * S, y, sc, name=f'card{i}')
        if t > wt('Pick') - .05:
            L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, .69 * Ht, pop(t, wt('Pick') - .05), name='comment')
        c0, c1 = shots.FREEZE
        if c0 <= t < c1:
            u = (t - c0) / (c1 - c0); n = 3 - min(2, int(u * 3)); fu = (u * 3) % 1.0
            L.sprite(outlined(str(n), 220, fill=WHT, sw=12), Wd * .80, .30 * Ht, 1.15 - .15 * ease_out(min(1, fu * 4)),
                     alpha=1 - smooth(seg(fu, .8, 1.0)) * (n == 1), name='count')
    elif sh == 'S8' and t < wt('First') - .05:          # cards leave before "First... breathe" so the close-up stays clean
        ts = [wt('All'), wt('three'), wt('burn')]; ga = 1 - smooth(seg(t, wt('First') - .35, wt('First') - .05))
        for i in range(3):
            L.sprite(card(i, crossed=ease_out(seg(t, ts[i], ts[i] + .3))), Wd / 2 + (i - 1) * 318 * S, y, pop(t, lt(8) - .1 + i * .06), alpha=ga, name=f'xcard{i}')
        if t > wt('running') - .1:
            L.sprite(pill('ALL 3 BURN YOUR STRENGTH', 46, fg=WHT, bg=RED + (240,), pad=(28, 14)), Wd / 2, .69 * Ht, pop(t, wt('running') - .1), alpha=ga, name='burn')

# ------------------------------------------------------------------ drawn explainers
def polyline(L, pts2, k, col=YEL, w=9, closed=False):
    if k <= 0 or not pts2 or any(p is None for p in pts2): return
    q = [tuple(p) for p in pts2] + ([tuple(pts2[0])] if closed else [])
    seglen = [np.hypot(q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1]) for i in range(len(q) - 1)]
    tot = sum(seglen) * min(k, 1.0); path = [q[0]]
    for i, l in enumerate(seglen):
        if tot <= 0: break
        u = min(1.0, tot / max(l, 1e-6)); a, b = np.array(q[i]), np.array(q[i + 1]); path.append(tuple(a + (b - a) * u)); tot -= l
    ww = int(w * S)
    L.d.line(path, fill=(0, 0, 0, 150), width=ww + int(6 * S), joint='curve')
    L.d.line(path, fill=col + (255,), width=ww, joint='curve')

def dashed3d(L, c, pts, k, col=RED, w=8, every=2):
    q = [project(c, p) for p in pts]
    if any(v is None for v in q) or k <= 0: return
    n = len(q) - 1; m = int(n * min(k, 1.0) + .999)
    for i in range(0, m, every):
        a, b = np.array(q[i]), np.array(q[i + 1])
        for col_, ww in (((0, 0, 0, 150), w + 6), (col + (255,), w)):
            L.d.line([tuple(a), tuple(b)], fill=col_, width=int(ww * S))

def arrow2d(L, a, b, k, col=ORG, w=14):
    if k <= 0 or a is None or b is None: return
    a, b = np.array(a, float), np.array(b, float); b = a + (b - a) * min(k, 1.0)
    d = b - a; n = np.linalg.norm(d)
    if n < 4: return
    d /= n; p = np.array([-d[1], d[0]]); hw = 2.3 * w * S; hl = 2.6 * w * S; base = b - d * hl
    for col_, extra in (((0, 0, 0, 150), 6 * S), (col + (255,), 0)):
        L.d.line([tuple(a), tuple(base)], fill=col_, width=int(w * S + extra))
        L.d.polygon([tuple(b + d * extra * .5), tuple(base + p * (hw + extra * .5)), tuple(base - p * (hw + extra * .5))], fill=col_)

def pin(L, q, t, t0, col=YEL):
    if q is None or t < t0: return
    k = pop(t, t0); r = 26 * S * k
    x, y = q
    L.d.polygon([(x, y), (x - r * .75, y - r * 1.5), (x + r * .75, y - r * 1.5)], fill=col + (255,))
    L.d.ellipse([x - r, y - r * 2.6, x + r, y - r * .6], fill=col + (255,), outline=INK, width=int(4 * S))
    L.d.ellipse([x - r * .38, y - r * 1.98, x + r * .38, y - r * 1.22], fill=INK)

def steps(L, t, items, y0=.25):
    for i, (txt, t0, tdone) in enumerate(items):
        if t < t0: continue
        done = tdone is not None and t >= tdone
        im = pill(f'{i + 1}  {txt}', 36, fg=INK if done else WHT, bg=(GRN + (255,)) if done else (12, 14, 22, 220), pad=(22, 10))
        L.sprite(im, SAFE[0] * Wd + im.size[0] / 2 + 6, y0 * Ht + i * 78 * S, pop(t, t0), name=f'step{i}')

def recap(L, t):
    words = [('BREATHE.', wt('Breathe', 2)), ('TURN.', wt('Turn', 2)), ('ROLL.', wt('Roll', 2))]
    for i, (w, t0) in enumerate(words):
        if t < t0: continue
        L.sprite(outlined(w, 130, fill=GRN if i == 2 else WHT, sw=10), Wd / 2, .2 * Ht + i * 150 * S, pop(t, t0, .22), name=f'recap{i}')

# ------------------------------------------------------------------ captions
def chunks():
    W_ = shots.WORDS['words']; out = []; cur = []
    FUNC = {'a', 'the', 'to', 'in', 'of', 'for', 'and', 'with', 'your', 'is', 'it', 'at', 'up', 'on', 'from', 'where'}
    for i, w in enumerate(W_):
        cur.append(w); nxt = W_[i + 1] if i + 1 < len(W_) else None
        chars = sum(len(x['w']) + 1 for x in cur)
        if w['w'][-1] in '.,?!' or w['w'].endswith('...'):
            out.append(cur); cur = []; continue
        if nxt is not None and nxt['w'][-1] in '.,?!' and chars + len(nxt['w']) <= 21 and len(cur) < 4: continue
        if len(cur) >= 3 or chars > 15:
            if cur[-1]['w'].lower() in FUNC and len(cur) > 1: out.append(cur[:-1]); cur = [cur[-1]]
            else: out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CH = None
def no_cap(t): return t < 1.0 or wt('Breathe', 2) - .05 <= t < lt(14) - .05

def draw_captions(L, t, c=None, info=None):
    """Captions sit on the .70 line unless the face is there (engine3d/frame_rules.py, rule from 17 Dec)."""
    global CH
    if CH is None: CH = chunks()
    hi = (info or {}).get('info', info or {})   # the hiker rig's points live in info['info']
    fb = FR.face_box(project, c, [hi.get('eyes'), hi.get('face'), hi.get('mouthPos')], W=Wd, H=Ht) if (c is not None and hi.get('face') is not None) else None
    if FACE[0] is not None: fb = FACE[0]          # beanie included
    if fb is not None: L.reg('face', fb)
    if no_cap(t): return
    cur = None
    for i, c in enumerate(CH):
        s0 = c[0]['s']; e = CH[i + 1][0]['s'] if i + 1 < len(CH) else c[-1]['e'] + .8
        e = min(e, c[-1]['e'] + .5)
        if s0 - .04 <= t < e: cur = c; break
    if cur is None: return
    words = [w['w'].upper().replace('...', '…') for w in cur]
    f = F(80); sw = int(8 * S); gap = int(22 * S)
    ws = [_tb(w, f, sw) for w in words]; widths = [b[2] - b[0] for b in ws]
    tot = sum(widths) + gap * (len(words) - 1); hgt = max(b[3] - b[1] for b in ws)
    scale = min(1.0, .80 * Wd / tot)
    im = Image.new('RGBA', (int(tot) + 8, int(hgt * 1.4) + 8), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); x = 4
    for w, b, wd, wobj in zip(words, ws, widths, cur):
        on = wobj['s'] - .03 <= t
        dd.text((x - b[0], 4 - b[1]), w, font=f, fill=YEL if (on and t < wobj['e'] + .05) else WHT, stroke_width=sw, stroke_fill=INK)
        x += wd + gap
    others = [(b, 20.0 if n == 'strength' else 1.0) for tt, n, b in BOXES if tt == t and n not in ('face', 'caption')]   # cards, chips, facts drawn this frame; never cover the clock
    cy = FR.caption_y(fb, im.size[0] * scale, im.size[1] * scale, Wd, Ht, avoid=others, safe=(SAFE[1], SAFE[3]))
    L.sprite(im, Wd / 2, cy, scale * (.92 + .08 * pop(t, cur[0]['s'] - .04, .18)), name='caption')

FOOT_PICKS = "Going on ice? Carry ice picks."
FOOT_OUT = "Out? Get indoors and warm.\nGet checked by a doctor."
def note(text, size=30):
    f = F(size, False); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, tp, r, b = d.multiline_textbbox((0, 0), text, font=f, spacing=int(6 * S), align='center')
    px, py = int(24 * S), int(12 * S); w, h = int(r - l + 2 * px), int(b - tp + 2 * py)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(20 * S), fill=(8, 10, 16, 200))
    dd.multiline_text((px - l, py - tp), text, font=f, fill=WHT, spacing=int(6 * S), align='center')
    return im

# ------------------------------------------------------------------ compose
FY = .2     # labels sit in the upper band; captions own the lower third (rule 17 keeps both off the face)
def compose(img, t, sc, info):
    L = Layer(t); c = sc['cam']; sh = info['shot']
    hi = info.get('info', {}); FACE[0] = None
    if hi.get('face') is not None and sh != 'T0':
        fb = FR.face_box(project, c, [hi.get('eyes'), hi.get('face'), hi.get('mouthPos')], W=Wd, H=Ht)
        if fb is not None:
            h = fb[3] - fb[1]; FACE[0] = (fb[0] - .15 * h, fb[1] - .75 * h, fb[2] + .15 * h, fb[3])
    cover(L, t, info); draw_strength(L, t, info); draw_cards(L, t, info)
    if sh == 'T0':
        pass
    elif sh == 'S5':
        header(L, t, 'A  ·  PULL STRAIGHT UP', lt(5) - .1)
        fact(L, t, 'WEIGHT ON THE BROKEN EDGE', wt('weight') - .1, col=RED, name='edge', y=.27)
    elif sh == 'S6':
        header(L, t, 'B  ·  TAKE OFF JACKET', lt(6) - .1)
        fact(L, t, 'TRAPPED AIR KEEPS YOU UP', wt('trapping'), col=ICE, t1=wt('Keep') - .05, name='air', y=.27)
        fact(L, t, 'KEEP IT ON', wt('Keep') - .05, col=GRN, name='keep', y=.27)
    elif sh == 'S7':
        header(L, t, 'C  ·  SWIM FOR SHORE', lt(7) - .1)
        fact(L, t, 'YOUR ARMS QUIT FIRST', wt('quit') - .05, col=RED, name='quit', y=.27)
    elif sh == 'S8' and t > wt('breathe', 2) - .1:
        L.sprite(outlined('BREATHE', 150, fill=GRN, sw=12), Wd / 2, .67 * Ht, pop(t, wt('breathe', 2) - .1, .22), name='breathe')
    elif sh == 'S9':
        if t < lt(9) + .9:                    # BREATHE holds a beat into the next line, then fades
            L.sprite(outlined('BREATHE', 150, fill=GRN, sw=12), Wd / 2, .67 * Ht, 1.0, alpha=1 - smooth(seg(t, lt(9) + .5, lt(9) + .9)), name='breathe')
        fact(L, t, 'THE GASP EASES IN ~1 MIN', wt('gasp') - .05, col=GRN, t1=wt('Ten') - .1, name='gasp', y=.27)
    elif sh == 'S10':
        pr = info['prints']; k = seg(t, wt('Turn') + .2, wt('held') + .2)
        pts = [p + np.array([0, .03, 0]) for p in pr[::2]]
        dashed3d(L, c, pts, k, col=GRN, w=8, every=2)
        fact(L, t, 'THE ICE THAT HELD YOU', wt('held') - .05, col=GRN, name='held', y=.27)
    elif sh == 'S11':
        steps(L, t, [('ARMS FLAT', wt('flat') - .05, wt('Kick') - .05), ('KICK LEVEL', wt('Kick') - .05, wt('Slide') - .05),
                     ('SLIDE ON YOUR BELLY', wt('Slide') - .05, le(11))], y0=.42)
        if t > wt('Slide'):
            L.sprite(note(FOOT_PICKS), Wd / 2, .615 * Ht, 1.0, alpha=seg(t, wt('Slide'), wt('Slide') + .3), name='foot')
    elif sh == 'S12':
        fact(L, t, "DON'T STAND", wt("Don't") - .05, col=RED, t1=wt('Roll') - .05, name='stand', y=.27)
        fact(L, t, 'ROLL AWAY FROM THE HOLE', wt('Roll') - .05, col=GRN, name='roll', y=.27)
        if t > wt('warm') - .05:
            L.sprite(note(FOOT_OUT), Wd / 2, .615 * Ht, 1.0, alpha=seg(t, wt('warm') - .05, wt('warm') + .25), name='foot')
    elif sh in ('S13', 'S14'):
        recap(L, t)
        if sh == 'S14': L.sprite(note(FOOT_OUT), Wd / 2, .615 * Ht, 1.0, name='foot')
    draw_captions(L, t, c, info)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
