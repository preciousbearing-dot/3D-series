"""ep02 overlay: shaking counter, captions, A/B/C cards, stamps, checklist, 3D-anchored labels. Every box is registered for the safe-area check."""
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
NO_CAP = [(0, 1.5), (43.7, 45.2), (45.2, 99)]   # cover title / recap / share pill carry these lines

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


# ------------------------------------------------------------------ ep02 pieces
def shake_clock(t):
    if t < 6.75: return t - 1.9
    if t < 10.95: return 4.85 + (t - 6.75) * .15
    return 4.85 + 4.2 * .15 + (t - 10.95)
T_STOP = wt('stops')

def draw_counter(L, t):
    if t < 1.9 or t >= 39.25: return
    done = t >= T_STOP - .05
    v = shake_clock(min(t, T_STOP)); secs = int(v)
    txt = ('SHAKING STOPPED  ' if done else 'SHAKING  ') + f'0:{secs:02d}'
    col = GRN if done else RED
    pulse = 0 if done else max(0, 1 - (v % 1.0) / .25) * (t > 10.95 or t < 6.75)
    im = pill(txt, 54, fg=WHT if not done else INK, bg=(col + (235,)) if done else (8, 10, 16, 215), pad=(32, 12), border=None if done else col)
    L.sprite(im, Wd / 2, 0.12 * Ht, pop(t, 1.9) * (1 + .05 * pulse) if not done else pop(t, T_STOP - .05), name='counter')

def cover(L, t):
    k = 1 - seg(t, 1.35, 1.6)
    if k <= 0: return
    L.sprite(pill('EARTHQUAKE', 48, fg=WHT, bg=RED + (255,), pad=(28, 12)), Wd / 2, 0.165 * Ht, 1.0, alpha=k, name='cov0')
    L.sprite(outlined("YOU'RE 40", 150, sw=11), Wd / 2, 0.255 * Ht, 1.0 + .02 * t, alpha=k, name='cov1')
    L.sprite(outlined('FLOORS UP', 150, fill=YEL, sw=11), Wd / 2, 0.335 * Ht, 1.0 + .02 * t, alpha=k, name='cov2')
    L.sprite(pill('WHAT DO YOU DO?', 46, fg=INK, bg=YEL + (255,), pad=(26, 12)), Wd / 2, 0.415 * Ht, 1.0, alpha=k, name='cov3')

CARDS = [('A', 'THE\nSTAIRS'), ('B', 'THE\nDOORWAY'), ('C', 'UNDER\nTHE DESK')]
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

def draw_cards(L, t):
    apps = [wt('stairs'), wt('doorway'), wt('desk')]
    hl = 0 if t < apps[1] else 1 if t < apps[2] else 2
    for i in range(3):
        sc = pop(t, apps[i] - .05)
        if t > wt('Pick'): sc *= 1 + .025 * np.sin(t * 7 + i)
        L.sprite(card(i, hl=(t < wt('Pick') and i == hl) or t >= wt('Pick')), Wd / 2 + (i - 1) * 318 * S, 0.33 * Ht, sc, name=f'card{i}')
    if t > wt('Pick') - .05:
        L.sprite(pill('PICK ONE. COMMENT A, B OR C', 40, fg=INK, bg=YEL + (255,), pad=(26, 14)), Wd / 2, 0.45 * Ht, pop(t, wt('Pick') - .05), name='comment')

def warn(L, t, text, t0, t1=None, col=RED, fg=WHT, y=.45, size=44, name='warn'):
    if t < t0 or (t1 is not None and t >= t1): return
    L.sprite(pill(text, size, fg=fg, bg=col + (240,), pad=(24, 12)), Wd / 2, y * Ht, pop(t, t0), name=name)

def stamp(L, t, t0, text='MYTH', y=.40):
    if t < t0: return
    f = F(130); d = ImageDraw.Draw(Image.new('RGBA', (1, 1))); l, tp, r, b = d.textbbox((0, 0), text, font=f)
    pw, ph_ = int(40 * S), int(22 * S); w, h = r - l + 2 * pw, b - tp + 2 * ph_
    im = Image.new('RGBA', (w + 10, h + 10), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([5, 5, w + 4, h + 4], radius=int(18 * S), outline=RED, width=int(12 * S), fill=(10, 12, 18, 150))
    dd.text((5 + pw - l, 5 + ph_ - tp), text, font=f, fill=RED)
    im = im.rotate(10, resample=Image.BICUBIC, expand=True)
    k = seg(t, t0, t0 + .16); sc = 1.6 - .6 * ease_out(k)
    L.sprite(im, Wd / 2, y * Ht, sc, alpha=min(1, k * 2), name='stamp')

def tick(L, cx, cy, t, t0, size=150, name='tick'):
    k = ease_out(seg(t, t0, t0 + .25))
    if k <= 0: return
    sz = int(size * S); im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(24 * S)
    d.ellipse([0, 0, sz - 1, sz - 1], fill=GRN + (240,))
    d.line([(sz * .27, sz * .53), (sz * .44, sz * .70), (sz * .75, sz * .34)], fill=WHT, width=w, joint='curve')
    L.sprite(im, cx, cy, .6 + .4 * k, alpha=k, name=name)

def checklist(L, t):
    steps = [('DROP', wt('Drop'), wt('Crawl')), ('COVER', wt('Cover'), wt('grab')), ('HOLD ON', wt('hold'), wt('it', 4) + .1)]
    for i, (txt, t0, tdone) in enumerate(steps):
        if t < t0: continue
        done = t >= tdone
        im = pill(f'{i + 1}  {txt}', 40, fg=INK if done else WHT, bg=(GRN + (255,)) if done else (12, 14, 22, 220), pad=(22, 10))
        L.sprite(im, SAFE[0] * Wd + im.size[0] / 2 + 6, 0.21 * Ht + i * 82 * S, pop(t, t0), name=f'step{i}')

def recap(L, t):
    words = [('DROP', wt('Drop', 2)), ('COVER', wt('Cover', 2)), ('HOLD ON', wt('Hold', 2))]
    for i, (w, t0) in enumerate(words):
        if t < t0: continue
        im = outlined(f'{i + 1}. {w}', 130, fill=YEL if i == 2 else WHT, sw=10)
        L.sprite(im, Wd / 2, 0.28 * Ht + i * 160 * S, pop(t, t0, .22), name=f'recap{i}')

def share(L, t):
    t0 = wt('Send')
    if t < t0: return
    L.sprite(outlined('SEND THIS TO SOMEONE', 62, sw=7), Wd / 2, 0.30 * Ht, pop(t, t0), name='share1')
    L.sprite(outlined('WHO WORKS UP HIGH', 76, fill=YEL, sw=8), Wd / 2, 0.37 * Ht, pop(t, t0 + .5), name='share2')

def head_of(info):
    R = info.get('hero')
    return None if R is None else (R[:3, 3] + np.array([0, .75, 0]))

def in_view(q, m=.12):
    return q is not None and m * Wd < q[0] < (1 - m) * Wd and .15 * Ht < q[1] < .62 * Ht

# ------------------------------------------------------------------ compose
def compose(img, t, sc, info):
    L = Layer(t); c = sc['cam']; sh = info['shot']
    cover(L, t)
    draw_counter(L, t)
    if sh == 'S2':
        warn(L, t, 'THIS IS HOW PEOPLE GET HURT', wt('hurt') - .05)
    elif sh == 'S3':
        draw_cards(L, t)
    elif sh == 'S4':
        header(L, t, 'A  ·  RUN FOR THE STAIRS', 11.0)
        warn(L, t, "YOU CAN'T STAY STANDING", wt('stand'), 14.45)
        warn(L, t, 'GLASS RAINING DOWN', wt('glass'), 15.9, name='glass')
        if t > 15.95: big_x(L, Wd / 2, .36 * Ht, t, 15.95, 260)
    elif sh == 'S5':
        header(L, t, 'B  ·  STAND IN A DOORWAY', 16.5)
        if t < wt('falling'): stamp(L, t, wt('myth'))
        warn(L, t, 'NO STRONGER THAN ANY WALL', wt('stronger'), wt('stop'), y=.50)
        if t > wt('falling'): big_x(L, Wd / 2, .40 * Ht, t, wt('falling'), 260)
    elif sh == 'S6':
        header(L, t, 'C  ·  UNDER THE DESK', wt('desk', 2) - .05, col=GRN)
        if t < wt('wrong'): tick(L, Wd / 2, .32 * Ht, t, wt('Good'))
        else: warn(L, t, 'NOT HOLDING ON', wt('wrong') - .05)
    elif sh in ('S7', 'S8'):
        checklist(L, t)
        if sh == 'S8': warn(L, t, 'GO WITH IT', wt('you', 4) - .05, col=YEL, fg=INK)
    elif sh == 'S9':
        checklist(L, t)
        warn(L, t, 'ALL NORMAL', wt('All') - .05, col=GRN, fg=INK, y=.40)
        warn(L, t, 'STAY PUT', wt('Stay') - .05, col=YEL, fg=INK, y=.48, name='stay')
    elif sh == 'S10a':
        warn(L, t, 'TAKE THE STAIRS', wt('stairs', 3) - .05, col=GRN, fg=INK, y=.22)
        if t > wt('Never') - .05:
            q = project(c, np.array([-2.85, 1.2, .4]))
            if not in_view(q): q = np.array([Wd * .3, .40 * Ht])
            big_x(L, q[0], q[1], t, wt('Never') - .05, 240)
            warn(L, t, 'NEVER THE ELEVATOR', wt('Never') - .05, y=.50, name='lift')
    elif sh == 'S10b':
        g = info.get('glass')
        if g is not None and t > wt('glass', 2) - .1:
            tag_at(L, c, g, 'WATCH FOR GLASS', t, wt('glass', 2) - .1, dy=-60)
    elif sh == 'S11':
        recap(L, t)
    elif sh == 'S12':
        share(L, t)
    draw_captions(L, t)
    base = img.convert('RGBA'); base.alpha_composite(L.im)
    return base.convert('RGB')
