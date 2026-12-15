"""ep03 overlay (from ep02): shaking counter, captions, A/B/C cards, stamps, checklist, 3D-anchored labels. Every box is registered for the safe-area check."""
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from engine3d.mathx import *
import shots
from shots import wt

FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FD = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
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
NO_CAP = [(0, 1.45), (51.4, 99)]   # cover title / recap / share carry these lines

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
CARDS = [('A', 'KEEP\nWALKING'), ('B', 'FOLLOW THE\nSTREAM'), ('C', 'STOP\nRIGHT HERE')]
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

# ------------------------------------------------------------------ ep03 pieces
BLUE = (110, 170, 255)

def cover(L, t):
    k = 1 - seg(t, 1.2, 1.45)
    if k <= 0: return
    L.sprite(pill('9% BATTERY', 46, fg=WHT, bg=RED + (255,), pad=(28, 12)), Wd / 2, 0.165 * Ht, 1.0, alpha=k, name='cov0')
    L.sprite(outlined('LOST IN THE', 120, sw=10), Wd / 2, 0.245 * Ht, 1.0 + .015 * t, alpha=k, name='cov1')
    L.sprite(outlined('FOREST', 170, fill=YEL, sw=12), Wd / 2, 0.325 * Ht, 1.0 + .015 * t, alpha=k, name='cov2')
    L.sprite(outlined('AT NIGHT', 120, sw=10), Wd / 2, 0.405 * Ht, 1.0 + .015 * t, alpha=k, name='cov3')
    L.sprite(pill('WHAT DO YOU DO?', 46, fg=INK, bg=YEL + (255,), pad=(26, 12)), Wd / 2, 0.48 * Ht, 1.0, alpha=k, name='cov4')

def draw_cards(L, t):
    apps = [wt('Keep'), wt('Follow'), wt('stop')]
    hl = 0 if t < apps[1] else 1 if t < apps[2] else 2
    for i in range(3):
        sc = pop(t, apps[i] - .05)
        if t > wt('Pick'): sc *= 1 + .025 * np.sin(t * 7 + i)
        L.sprite(card(i, hl=(t < wt('Pick') and i == hl) or t >= wt('Pick')), Wd / 2 + (i - 1) * 318 * S, 0.33 * Ht, sc, name=f'card{i}')
    if t > wt('Pick') - .05:
        L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, 0.45 * Ht, pop(t, wt('Pick') - .05), name='comment')

def battery(L, t, t0, y=.30, name='battery'):
    if t < t0: return
    w, h = int(170 * S), int(84 * S); im = Image.new('RGBA', (w + int(16 * S), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = int(7 * S)
    d.rounded_rectangle([lw, lw, w - lw, h - lw], radius=int(14 * S), outline=WHT, width=lw, fill=(10, 12, 18, 200))
    d.rounded_rectangle([w - lw + 2, h * .32, w + int(12 * S), h * .68], radius=int(4 * S), fill=WHT)
    blink = 1.0 if (t * 2.2) % 1.0 < .6 else .35
    d.rounded_rectangle([lw * 2.6, lw * 2.6, lw * 2.6 + (w - lw * 5.2) * .12, h - lw * 2.6], radius=int(5 * S), fill=RED + (int(255 * blink),))
    d.text((w * .58, h / 2), '9%', font=F(42), fill=WHT, anchor='mm')
    L.sprite(im, Wd / 2, y * Ht, pop(t, t0), name=name)

def ring(L, c, center, r, t, t0, label):
    """search area: a circle on the ground, drawn in perspective; clipped to the safe area"""
    k = pop(t, t0, .3)
    if k <= 0: return
    x0, y0, x1, y1 = int(SAFE[0] * Wd), int(SAFE[1] * Ht), int(SAFE[2] * Wd), int(.655 * Ht)
    for _ in range(40):      # shrink until the whole circle sits inside the frame (no open arc at the edges)
        pts = [project(c, center + np.array([r * np.cos(a), .05, r * np.sin(a)])) for a in np.linspace(0, 2 * np.pi, 97)]
        if any(p is None for p in pts): return
        if min(p[0] for p in pts) >= x0 + 8 and max(p[0] for p in pts) <= x1 - 8 and min(p[1] for p in pts) >= y0 + 70 * S and max(p[1] for p in pts) <= y1 - 8: break
        r *= .94
    lay = Image.new('RGBA', (Wd, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line([tuple(p) for p in pts], fill=YEL + (int(230 * min(k, 1)),), width=max(2, int(9 * S)), joint='curve')
    x0, y0, x1, y1 = int(SAFE[0] * Wd), int(SAFE[1] * Ht), int(SAFE[2] * Wd), int(.655 * Ht)
    box = lay.crop((x0, y0, x1, y1)); L.im.alpha_composite(box, (x0, y0))
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    L.reg('ring', (max(x0, min(xs)), max(y0, min(ys)), min(x1, max(xs)), min(y1, max(ys))))
    top = min(pts, key=lambda p: p[1])
    sp = pill(label, 40, fg=INK, bg=YEL + (255,), pad=(22, 11))
    L.sprite(sp, top[0], top[1] - 50 * S, pop(t, t0), name='ringlabel')

def checklist(L, t):
    steps = [('OFF THE GROUND', wt('Get'), wt('Sit')), ('SIT ON YOUR BAG', wt('Sit'), wt('Pile')), ('PILE UP LEAVES', wt('Pile'), wt('ground', 2) - .1)]
    for i, (txt, t0, tdone) in enumerate(steps):
        if t < t0: continue
        done = t >= tdone
        im = pill(f'{i + 1}  {txt}', 40, fg=INK if done else WHT, bg=(GRN + (255,)) if done else (12, 14, 22, 220), pad=(22, 10))
        L.sprite(im, SAFE[0] * Wd + im.size[0] / 2 + 6, 0.21 * Ht + i * 82 * S, pop(t, t0), name=f'step{i}')

def whistle(L, t, blasts):
    t0 = blasts[0] - .1
    if t < t0: return
    r = int(30 * S); gap = int(26 * S); w = 3 * 2 * r + 2 * gap + int(60 * S); h = 2 * r + int(40 * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(10, 12, 18, 215))
    for i, b in enumerate(blasts):
        on = t >= b; flash = np.exp(-max(0, t - b) / .25) if on else 0
        cx = int(30 * S) + r + i * (2 * r + gap); cy = h // 2
        rr = r * (1 + .25 * flash)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=YEL if on else (70, 74, 86), outline=WHT if flash > .3 else None, width=int(4 * S))
    L.sprite(im, Wd / 2, .52 * Ht, pop(t, t0), name='whistle')
    if t >= wt('Three', 3) - .05:
        warn(L, t, '3 BLASTS = HELP', wt('Three', 3) - .05, col=YEL, fg=INK, y=.595, size=52, name='help')

def recap(L, t):
    words = [('STOP', wt('Stop')), ('STAY', wt('Stay')), ('SIGNAL', wt('Signal'))]
    for i, (w, t0) in enumerate(words):
        if t < t0 - .04: continue
        im = outlined(f'{i + 1}. {w}', 140, fill=YEL if i == 2 else WHT, sw=10)
        L.sprite(im, Wd / 2, 0.24 * Ht + i * 165 * S, pop(t, t0 - .04, .22), name=f'recap{i}')

def share(L, t):
    t0 = wt('Send', 2) - .04
    if t < t0: return
    L.sprite(outlined('SEND THIS TO SOMEONE', 62, sw=7), Wd / 2, 0.56 * Ht, pop(t, t0), name='share1')
    L.sprite(outlined('WHO HIKES', 96, fill=YEL, sw=9), Wd / 2, 0.635 * Ht, pop(t, wt('hikes') - .04), name='share2')

def in_view(q, m=.12):
    return q is not None and m * Wd < q[0] < (1 - m) * Wd and .15 * Ht < q[1] < .62 * Ht

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    L = Layer(t); c = sc['cam']; sh = info['shot']
    cover(L, t)
    if sh == 'S2':
        if t > wt('moved') - .05:
            q = project(c, info['eyes'])
            if in_view(q, .08): tag_at(L, c, info['eyes'], 'WHAT WAS THAT?', t, wt('moved') - .05, dy=-80)
    elif sh == 'S3':
        draw_cards(L, t)
    elif sh in ('S4', 'S4b', 'S4c'):
        header(L, t, 'A  ·  KEEP WALKING', 10.95)
        warn(L, t, 'ROOTS · HOLES · DROPS', wt('roots') - .05, 15.0, col=YEL, fg=INK)
        if t > wt('hurt') - .05: big_x(L, Wd / 2, .38 * Ht, t, wt('hurt') - .05, 260)
    elif sh in ('S5', 'S5b'):
        header(L, t, 'B  ·  FOLLOW THE STREAM', 16.85)
        if sh == 'S5b':
            warn(L, t, 'CLIFFS · WATERFALLS', wt('Cliffs') - .05, wt('edge') - .05, col=YEL, fg=INK, y=.30)
            tag_at(L, c, info['edge'], 'THE EDGE', t, wt('edge') - .1, dy=-70, col=RED, fg=WHT)
        if t > wt('edge') + .15: big_x(L, Wd / 2, .38 * Ht, t, wt('edge') + .15, 260)
    elif sh == 'S6':
        header(L, t, 'C  ·  STOP', wt('Stopping') - .05, col=GRN)
        tick(L, .76 * Wd, .31 * Ht, t, wt('found') - .05)
    elif sh == 'S6b':
        if t < wt('every') - .1: header(L, t, 'C  ·  STOP', 21.6, col=GRN)
        if t < wt('every'):
            tag_at(L, c, info['seat'], 'LAST SEEN', t, wt('last') - .05, dy=-70, col=GRN)
        else:
            u = ease_io(seg(t, wt('every'), wt('bigger') + .1))
            ring(L, c, info['seat'], .7 + 1.3 * u, t, wt('every') - .05, 'SEARCH AREA')
    elif sh in ('S7', 'S7a'):
        warn(L, t, 'KILL THE LIGHT', wt('kill') - .05, col=YEL, fg=INK, y=.24, size=54)
        warn(L, t, 'EYES ADJUST IN ~20 MIN', wt('twenty') - .05, col=(18, 22, 34), fg=WHT, y=.32, name='adjust')
        battery(L, t, wt('battery') - .05, y=.42)
    elif sh == 'S7b':
        warn(L, t, 'EYES ADJUST IN ~20 MIN', 0, col=(18, 22, 34), fg=WHT, y=.24, name='adjust')
        battery(L, t, 0, y=.33)
    elif sh == 'S8':
        warn(L, t, 'SEND YOUR LOCATION', wt('Send') - .05, wt('text') - .05, col=YEL, fg=INK, y=.22)
        warn(L, t, 'TEXT  >  CALL', wt('text') - .05, col=GRN, fg=INK, y=.22, size=56, name='textcall')
    elif sh == 'S9':
        checklist(L, t)
        warn(L, t, 'THE GROUND STEALS HEAT', wt('pulls') - .05, col=BLUE, fg=INK, y=.50, name='heat')
    elif sh == 'S10':
        if t > wt('scared') - .05: warn(L, t, "IT'S MORE SCARED OF YOU", wt('scared') - .05, col=GRN, fg=INK, y=.24)
    elif sh == 'S11':
        whistle(L, t, info['blasts'])
    elif sh == 'S12':
        recap(L, t)
        share(L, t)
    draw_captions(L, t)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
