"""2D overlay: countdown clock, captions, choice cards, 3D-anchored labels. Every box is registered for the safe-area check."""
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from engine3d.mathx import *
import shots
from shots import wt

import os
_FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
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

# ------------------------------------------------------------------ clock
def clock_value(t):
    return 60 - (min(t, shots.CLOCK_STOP) - shots.SPLASH)

def draw_clock(L, t, info):
    if t < shots.SPLASH - .05:
        return
    v = max(0.0, clock_value(t)); secs = int(np.ceil(v - 1e-6))
    done = t >= shots.CLOCK_STOP
    col = GRN if done else (RED if (secs <= 25 or info['shot'] == 'S7') else WHT)
    txt = f'0:{secs:02d}' if secs < 60 else '1:00'
    sc = pop(t, shots.SPLASH) * (1 + .08 * max(0, 1 - ((v % 1.0) / .25)) * (not done))
    if info['shot'] == 'S4' and info.get('frozen', 0) > 0:
        sc *= 1 + .06 * np.sin(t * 9)
    im = pill(txt, 92, fg=col, bg=(8, 10, 16, 215), pad=(38, 12), border=col if (col != WHT) else None)
    L.sprite(im, Wd / 2, 0.135 * Ht, sc, name='clock')
    if done:
        tag = pill('YOU MADE IT OUT', 40, fg=INK, bg=GRN + (255,), pad=(24, 10))
        L.sprite(tag, Wd / 2, 0.205 * Ht, pop(t, shots.CLOCK_STOP + .1), name='made')
    elif t > shots.SPLASH + .3 and t < 7.0:
        tag = pill('BEFORE THE CAR SINKS', 30, fg=WHT, bg=(8, 10, 16, 170), pad=(20, 8))
        L.sprite(tag, Wd / 2, 0.198 * Ht, pop(t, shots.SPLASH + .3), alpha=1 - seg(t, 6.5, 7.0), name='clocktag')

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
NO_CAP = [(0, 1.95), (53.7, 55.3)]   # cover title / recap words carry these lines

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

# ------------------------------------------------------------------ cards
CARDS = [('A', 'OPEN THE\nDOOR'), ('B', 'SMASH THE\nWINDSHIELD'), ('C', 'WAIT IT\nOUT')]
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
        d.line([pad, pad, pad + (w - 2 * pad) * k, pad + (h - 2 * pad) * k], fill=RED, width=int(16 * S))
        if k > .5:
            k2 = (k - .5) * 2
            d.line([w - pad, pad, w - pad - (w - 2 * pad) * k2, pad + (h - 2 * pad) * k2], fill=RED, width=int(16 * S))
    _card_cache[key] = im
    return im

def draw_cards(L, t, info):
    sh = info['shot']
    if sh == 'S4':
        apps = [wt('door'), wt('windshield'), wt('wait')]
        hl_i = 0 if t < apps[1] else 1 if t < apps[2] else 2
        frz = info.get('frozen', 0)
        y = 0.33 * Ht
        for i in range(3):
            sc = pop(t, apps[i] - .05)
            if frz > 0: sc *= 1 + .03 * np.sin(t * 7 + i)
            L.sprite(card(i, hl=(frz <= 0 and t < apps[i] + 1.0 and i == hl_i) or frz > 0), Wd / 2 + (i - 1) * 318 * S, y, sc, name=f'card{i}')
        if t > wt('Pick') - .05:
            L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, 0.45 * Ht, pop(t, wt('Pick') - .05), name='comment')
    elif sh == 'S8':
        y = 0.33 * Ht
        ts = [wt('All'), wt('three') + .1, wt('traps')]
        for i in range(3):
            L.sprite(card(i, crossed=ease_out(seg(t, ts[i], ts[i] + .28))), Wd / 2 + (i - 1) * 318 * S, y, pop(t, 36.62 + i * .06), name=f'xcard{i}')
        if t > wt('traps'):
            L.sprite(pill('ALL 3 ARE TRAPS', 50, fg=WHT, bg=RED + (240,), pad=(28, 14)), Wd / 2, 0.45 * Ht, pop(t, wt('traps')), name='traps')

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

def layers_inset(L, t, t0):
    k = pop(t, t0)
    if k <= 0: return
    w, h = int(520 * S), int(300 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(26 * S), fill=(12, 14, 22, 230))
    d.text((w / 2, int(42 * S)), 'WINDSHIELD = LAMINATED', font=F(32), fill=YEL, anchor='mm')
    rows = [('GLASS', (150, 200, 225)), ('PLASTIC LAYER', YEL), ('GLASS', (150, 200, 225))]
    for i, (txt, cl) in enumerate(rows):
        y0 = int((86 + i * 66) * S); hh = int((40 if i != 1 else 26) * S)
        d.rounded_rectangle([int(36 * S), y0, w - int(36 * S), y0 + hh], radius=int(8 * S), fill=cl)
        d.text((w / 2, y0 + hh / 2), txt, font=F(24 if i != 1 else 20), fill=INK, anchor='mm')
    L.sprite(im, Wd / 2, 0.43 * Ht, k, name='layers')

def checklist(L, t):
    steps = [('SEATBELT OFF', wt('Seatbelt'), wt('off') + .1), ('WINDOW DOWN', wt('Window', 2), wt('down') + .1),
             ('OR BREAK THE GLASS', wt('Hit'), wt('breaker') - .2), ('OUT & SWIM', wt('Then'), wt('swim'))]
    for i, (txt, t0, tdone) in enumerate(steps):
        if t < t0: continue
        done = t >= tdone
        im = pill(('✓ ' if done else f'{i + 1}  ') + txt if False else f'{i + 1}  {txt}', 36, fg=INK if done else WHT,
                  bg=(GRN + (255,)) if done else (12, 14, 22, 220), pad=(22, 10))
        x = SAFE[0] * Wd + im.size[0] / 2 + 6
        L.sprite(im, x, 0.25 * Ht + i * 78 * S, pop(t, t0), name=f'step{i}')

def dashed(L, a, b, col=(120, 220, 255, 255), w=6, dash=22):
    if a is None or b is None: return
    a, b = np.array(a), np.array(b); n = int(np.linalg.norm(b - a) / (dash * S))
    for i in range(0, n, 2):
        p = a + (b - a) * i / n; q = a + (b - a) * min(i + 1, n) / n
        L.d.line([tuple(p), tuple(q)], fill=col, width=int(w * S))

def cover(L, t):
    k = 1 - seg(t, 1.75, 2.05)
    if k <= 0: return
    t1 = outlined('YOUR CAR JUST WENT', 74, sw=8); t2 = outlined('OFF A BRIDGE', 118, fill=YEL, sw=10)
    L.sprite(t1, Wd / 2, 0.21 * Ht, 1.0, alpha=k, name='cov1'); L.sprite(t2, Wd / 2, 0.275 * Ht, 1.0 + .03 * t, alpha=k, name='cov2')
    t3 = pill('YOU HAVE 60 SECONDS', 46, fg=INK, bg=YEL + (255,), pad=(26, 12))
    L.sprite(t3, Wd / 2, 0.36 * Ht, 1.0, alpha=k, name='cov3')

def recap(L, t):
    words = [('SEATBELT', wt('Seatbelt', 2)), ('WINDOW', wt('Window', 3)), ('OUT', wt('Out'))]
    for i, (w, t0) in enumerate(words):
        if t < t0: continue
        im = outlined(f'{i + 1}. {w}', 120 if i < 2 else 130, fill=YEL if i == 2 else WHT, sw=10)
        L.sprite(im, Wd / 2, 0.30 * Ht + i * 150 * S, pop(t, t0, .22), name=f'recap{i}')

# ------------------------------------------------------------------ drawn (2D) explainers
def outline(L, c, pts, k, col=YEL, w=9):
    """hand-drawn style outline around a 3D polygon; k 0..1 draws it on progressively."""
    if k <= 0: return
    q = [project(c, p) for p in pts]
    if any(v is None for v in q): return
    q = [tuple(v) for v in q] + [tuple(q[0])]
    seglen = [np.hypot(q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1]) for i in range(len(q) - 1)]
    tot = sum(seglen) * min(k, 1.0); path = [q[0]]
    for i, l in enumerate(seglen):
        if tot <= 0: break
        u = min(1.0, tot / max(l, 1e-6)); a, b = np.array(q[i]), np.array(q[i + 1]); path.append(tuple(a + (b - a) * u)); tot -= l
    ww = int(w * S)
    L.d.line(path, fill=(0, 0, 0, 150), width=ww + int(6 * S), joint='curve')
    L.d.line(path, fill=col + (255,), width=ww, joint='curve')
    for p in path: L.d.ellipse([p[0] - ww / 2, p[1] - ww / 2, p[0] + ww / 2, p[1] + ww / 2], fill=col + (255,))

def arrow2d(L, a, b, k, col=(255, 140, 40), w=14):
    if k <= 0 or a is None or b is None: return
    a, b = np.array(a, float), np.array(b, float); b = a + (b - a) * min(k, 1.0)
    d = b - a; n = np.linalg.norm(d)
    if n < 4: return
    d /= n; p = np.array([-d[1], d[0]]); hw = 2.3 * w * S; hl = 2.6 * w * S
    base = b - d * hl
    for col_, extra in (((0, 0, 0, 150), 6 * S), (col + (255,), 0)):
        L.d.line([tuple(a), tuple(base)], fill=col_, width=int(w * S + extra))
        L.d.polygon([tuple(b + d * extra * .5), tuple(base + p * (hw + extra * .5)), tuple(base - p * (hw + extra * .5))], fill=col_)

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    L = Layer(t); c = sc['cam']; sh = info['shot']; P = info.get('P')
    cover(L, t)
    draw_clock(L, t, info)
    draw_cards(L, t, info)
    if sh == 'S4':
        outline(L, c, info['door_poly'], info['door_k'] * 1.6); outline(L, c, info['ws_poly'], info['ws_k'] * 1.6)
    if sh == 'S5b' and info.get('k', 0) > 0:
        for i, (a3, b3) in enumerate(info['arrow_pairs']):
            arrow2d(L, project(c, a3), project(c, b3), info['k'] * 1.4 - i * .04, w=11)
    if sh == 'S9':
        outline(L, c, info['win_poly'], info['win_k'] * 1.4, col=GRN, w=10)
    if sh == 'S3':
        q = project(c, info['phone'])
        tag_at(L, c, info['phone'], 'CALLING 911…', t, 7.95, dy=-110, col=(60, 200, 120))
        if q is not None and t < 9.15: big_x(L, q[0], q[1], t, wt("Don't"), t1=8.9)   # gone before the phone drops
        if t > wt('No'): L.sprite(pill('NO ONE ARRIVES IN 60 s', 40, fg=WHT, bg=RED + (235,), pad=(22, 11)), Wd / 2, 0.45 * Ht, pop(t, wt('No')), name='norescue')
    elif sh == 'S5a':
        header(L, t, 'A  ·  OPEN THE DOOR', 18.62)
        if t > wt('sink'): L.sprite(pill('SINKS FASTER', 44, fg=WHT, bg=RED + (240,), pad=(24, 12)), Wd / 2, 0.45 * Ht, pop(t, wt('sink')), name='sinks')
    elif sh == 'S5b':
        header(L, t, 'A  ·  OPEN THE DOOR', 22.45 - 1)
        tag_at(L, c, info['arrows'], 'WATER PRESSURE', t, wt('pins'), dy=-120, col=(255, 140, 40))
        if t > wt('weight'): L.sprite(pill('≈ 1 TONNE ON THE DOOR', 44, fg=INK, bg=YEL + (255,), pad=(24, 12)), Wd / 2, 0.47 * Ht, pop(t, wt('weight')), name='tonne')
    elif sh == 'S6':
        header(L, t, 'B  ·  SMASH THE WINDSHIELD', 26.17)
        if wt('laminated') < t < wt('crack') - .1: layers_inset(L, t, wt('laminated'))
        if t > wt("won't"):
            q = project(c, info['ws']); big_x(L, q[0], q[1], t, wt("won't"), 260)
    elif sh == 'S7':
        header(L, t, 'C  ·  WAIT IT OUT', 31.87)
        if t > wt('two'): L.sprite(pill('UP TO 2 MIN TO FILL', 46, fg=WHT, bg=RED + (240,), pad=(24, 12)), Wd / 2, 0.45 * Ht, pop(t, wt('two')), name='twomin')
    elif sh == 'S9':
        tag_at(L, c, info['win'], 'YOUR WAY OUT', t, wt('window', 1), dy=-150)
        if t > wt('water', 2) - .2:
            P_ = info['P']
            a = project(c, shots.W(P_, (.93, .0, -.4)) * [1, 0, 1]); b = project(c, shots.W(P_, (.93, .0, 1.3)) * [1, 0, 1])
            k = seg(t, wt('water', 2) - .2, wt('water', 2) + .3)
            if a is not None and b is not None: dashed(L, a, a + (b - a) * k)
            tag_at(L, c, shots.W(P_, (.93, .0, .9)) * [1, 0, 1], 'WATER STILL BELOW IT', t, wt('water', 2), dy=90, col=(120, 220, 255))
    elif sh in ('S10', 'S10x'):
        checklist(L, t)
        if sh == 'S10' and wt('glass', 2) - .15 < t < wt('breaker') + .6:
            tag_at(L, c, info['tool'], 'WINDOW BREAKER', t, wt('glass', 2) - .15, dy=-170, col=(255, 140, 40))
        if sh == 'S10' and wt('Electric') < t < wt('No', 2):
            L.sprite(pill('POWER WINDOWS OFTEN STILL WORK', 34, fg=WHT, bg=(12, 14, 22, 220), pad=(20, 10)), Wd / 2, 0.47 * Ht, pop(t, wt('Electric')), name='power')
        if sh == 'S10' and wt('No', 2) < t < wt('Hit') + .6:
            L.sprite(pill('NO POWER?', 50, fg=WHT, bg=RED + (240,), pad=(24, 12)), Wd / 2, 0.47 * Ht, pop(t, wt('No', 2)), name='nopower')
    elif sh == 'S11':
        recap(L, t)
    draw_captions(L, t)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
