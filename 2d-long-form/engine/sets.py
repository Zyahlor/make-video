"""Reusable sets. Each set draws its static background and returns an info dict:
floor (feet y for s=1 characters), lights (for night()), ambient, bulbs (add_light after night)."""
import math, random
import skia
from .kit import *

AMBIENT = dict(night='#4C5CA0', dusk='#9C7FA6', day='#F2EEE8')
_r = random.Random(7)
STARS = [(_r.uniform(-300, W + 300), _r.uniform(-200, 760), _r.choice((1.6, 2.0, 2.6, 3.2)), _r.uniform(0, 6)) for _ in range(130)]
SPECK = [(_r.uniform(-200, W + 200), _r.uniform(-100, H + 100), _r.uniform(1.5, 4.5), _r.uniform(40, 110)) for _ in range(300)]


def sky(c, time, h=860, x0=-2000, x1=W + 2000):
    top, bot = dict(night=('#0A1136', '#24338A'), dusk=('#3A2A6A', '#F09A6A'), day=('#5FB2EE', '#CDEBFA'))[time]
    c.drawRect(skia.Rect(x0, -1500, x1, H + 1500), sp(linear(0, 0, 0, h, [hx(top), hx(bot)])))


def stars(c):
    for (sx, sy, r, ph) in STARS: c.drawCircle(sx, sy, r, fp('#E8ECFF', 150 + 90 * math.sin(ph)))


def moon(c, x, y, r=50):
    for k, a in ((3.0, 16), (2.2, 22), (1.55, 30)): c.drawCircle(x, y, r * k, fp('#C9D4FF', a))
    c.drawCircle(x, y, r, fp('#F3EDD3')); c.drawCircle(x - r * .3, y - r * .25, r * .16, fp('#D9D2B4')); c.drawCircle(x + r * .25, y + r * .3, r * .22, fp('#DDD6B8'))


def sun(c, x, y, r=60):
    for k, a in ((3.2, 20), (2.2, 34), (1.5, 60)): c.drawCircle(x, y, r * k, fp('#FFF3B0', a))
    circ(c, x, y, r, '#FFE27A', LW * .8)


def cloud(c, x, y, s, v='#2C3B80', a=255):
    p = skia.Path()
    for dx, dy, r in ((-70, 8, 34), (-30, -14, 46), (22, -6, 40), (64, 10, 30)): p.addCircle(x + dx * s, y + dy * s, r * s)
    p.addRect(skia.Rect(x - 100 * s, y + 8 * s, x + 92 * s, y + 40 * s)); c.drawPath(p, fp(v, a))


def block(c, x, w, h, base, seed, time, lit=.4, lw=LW, body=None, roof=None):
    r = random.Random(seed); top = base - h
    pal = dict(night=('#1C2658', '#131A42', '#263272'), dusk=('#5A4070', '#3E2C55', '#6E5288'), day=('#D9C6A5', '#9E6B4A', '#8FB5D0'))[time]
    body = body or [pal[0], '#C7B08F', '#B8C4CF', '#D7A98A'][seed % 4] if time == 'day' else body or pal[0]
    rect(c, x, top, x + w, base + 600, body, lw)
    poly(c, [(x - 8, top), (x + 16, top - 40), (x + w - 16, top - 40), (x + w + 8, top)], roof or pal[1], lw)
    cols = max(2, int((w - 30) // 46)); rows = int((h - 30) // 62); gap = (w - cols * 22) / (cols + 1)
    for j in range(rows):
        for i in range(cols):
            wx, wy = x + gap + i * (22 + gap), top + 26 + j * 62; on = r.random() < lit and time != 'day'
            rect(c, wx, wy, wx + 22, wy + 36, '#F2D88C' if on else pal[2], lw * .5)
            if on: c.drawRect(skia.Rect(wx - 8, wy - 8, wx + 30, wy + 44), fp('#FFD98A', 34, blur=7))


def far_city(c, base, time, seed=3):
    v = dict(night='#1A2560', dusk='#5C4A7E', day='#9DB8D2')[time]; r = random.Random(seed); x = -400
    while x < W + 400:
        w = r.uniform(90, 200); h = r.uniform(120, 260)
        c.drawRect(skia.Rect(x, base - h, x + w, base + 300), fp(v)); c.drawRect(skia.Rect(x + 10, base - h - 26, x + w - 10, base - h), fp(v))
        if time != 'day':
            for j in range(int(h // 50)):
                for i in range(int(w // 40)):
                    if r.random() < .3: c.drawRect(skia.Rect(x + 12 + i * 40, base - h + 16 + j * 50, x + 24 + i * 40, base - h + 36 + j * 50), fp('#E9CF86', 200))
        x += w + r.uniform(-6, 10)


def city_view(c, x0, y0, x1, y1, time, seed=5):
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    sky(c, time, y1, x0, x1)
    if time == 'night': stars(c); moon(c, x0 + 100, y0 + 84, 30)
    elif time == 'day': sun(c, x1 - 120, y0 + 100, 40); cloud(c, x0 + 230, y0 + 150, .7, '#FFFFFF', 230)
    blur_begin(c, 1.6); c.save(); c.translate(x0, y0 + 160); c.scale(.5, .5); far_city(c, 800, time, seed); c.restore(); c.restore()
    w = x1 - x0
    for k, (fx, fw, fh) in enumerate(((.0, .23, .28), (.26, .2, .4), (.62, .22, .33), (.86, .2, .46))):
        block(c, x0 + fx * w, fw * w, fh * (y1 - y0), y1, seed * 10 + k, time, lw=LW * .7)
    for k in (0, 1):
        px = x0 + 100 + k * 150
        c.drawPath(skia.Path.Polygon([(px, y0), (px + 60 - k * 30, y0), (px - 190 + 60 - k * 30, y1), (px - 190, y1)], True), fp('#FFFFFF', 15))
    c.restore()


def window_far(c, x0, y0, x1, y1, time, seed=5, pad=260):
    """Padded exterior sky + city plane drawn behind a cut-out window for camera parallax."""
    px0, py0, px1, py1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    c.save(); c.clipRect(skia.Rect(px0, py0, px1, py1))
    sky(c, time, y1, px0, px1)
    if time == 'night': stars(c); moon(c, x0 + 100, y0 + 84, 30)
    elif time == 'day': sun(c, x1 - 120, y0 + 100, 40); cloud(c, x0 + 230, y0 + 150, .7, '#FFFFFF', 230)
    blur_begin(c, 1.6); c.save(); c.translate(px0, y0 + 160); c.scale(.5, .5); far_city(c, 800, time, seed); c.restore(); c.restore()
    w = x1 - x0
    specs = ((-.26, .22, .34), (.0, .23, .28), (.26, .2, .4), (.62, .22, .33), (.86, .2, .46), (1.08, .24, .36))
    for k, (fx, fw, fh) in enumerate(specs):
        block(c, x0 + fx * w, fw * w, fh * (y1 - y0), y1, seed * 10 + k, time, lw=LW * .7)
    c.restore()


def window(c, x0, y0, x1, y1, time, frame='#3B2416', seed=5, curtains='#93222B', cutout=False):
    if cutout:
        c.drawRect(skia.Rect(x0, y0, x1, y1), fp((0, 0, 0), 0, blend=skia.BlendMode.kClear))
        c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
        for k in (0, 1):
            px = x0 + 100 + k * 150
            c.drawPath(skia.Path.Polygon([(px, y0), (px + 60 - k * 30, y0), (px - 190 + 60 - k * 30, y1), (px - 190, y1)], True), fp('#FFFFFF', 15))
        c.restore()
    else:
        city_view(c, x0, y0, x1, y1, time, seed)
    for (a, b, cc, d) in ((x0 - 22, y0 - 22, x1 + 22, y0), (x0 - 22, y1, x1 + 22, y1 + 22), (x0 - 22, y0, x0, y1), (x1, y0, x1 + 22, y1)):
        rect(c, a, b, cc, d, frame, LW * .8)
    mx = (x0 + x1) / 2; my = y0 + (y1 - y0) * .38
    line(c, mx, y0, mx, y1, 14, INK); line(c, mx, y0, mx, y1, 7, frame); line(c, x0, my, x1, my, 14, INK); line(c, x0, my, x1, my, 7, frame)
    rect(c, x0 - 44, y1 + 22, x1 + 44, y1 + 48, shade(frame, 1.3), LW * .8)
    if curtains:
        line(c, x0 - 110, y0 - 36, x1 + 110, y0 - 36, 12, INK); line(c, x0 - 110, y0 - 36, x1 + 110, y0 - 36, 6, '#C9A04A')
        for (cx0, cx1) in ((x0 - 96, x0 - 14), (x1 + 14, x1 + 96)):
            poly(c, [(cx0, y0 - 36), (cx1, y0 - 36), (cx1 + 8, y1 + 60), (cx0 - 10, y1 + 60)], curtains, LW)
            for k in (1, 2, 3): c.drawLine(cx0 + k * (cx1 - cx0) / 4, y0 - 30, cx0 - 6 + k * (cx1 - cx0 + 14) / 4, y1 + 54, ink(4, shade(curtains, .75)))
    p = skia.Path(); p.addRect(skia.Rect(x0, y0, x1, y1)); return p


def organic_tree(c, x, y, s=1.0, time='day'):
    """Clustered 3-lobe asymmetric canopy tree with cel shading and subtle wood/branch lines."""
    fol_col, fol_sh, fol_hi, trunk_col = dict(
        day=('#4B8B4E', '#35683B', '#72B264', '#6E4A34'),
        dusk=('#43685A', '#2D4A42', '#628A76', '#4E372E'),
        night=('#1E3A4A', '#132734', '#2F5668', '#2B2532'),
    )[time]
    c.drawOval(skia.Rect(x - 54 * s, y - 10 * s, x + 54 * s, y + 12 * s), fp((0, 0, 0), 55))
    # Tapered trunk with fork and subtle bark lines
    trunk = poly(c, [
        (x - 16 * s, y), (x - 10 * s, y - 122 * s),
        (x + 10 * s, y - 122 * s), (x + 16 * s, y),
    ], trunk_col, LW * .85)
    c.save(); c.clipPath(trunk, doAntiAlias=True)
    c.drawRect(skia.Rect(x + 2 * s, y - 130 * s, x + 20 * s, y + 4 * s), fp(shade(trunk_col, .75)))
    c.restore(); c.drawPath(trunk, ink(LW * .85))
    line(c, x - 4 * s, y - 24 * s, x - 3 * s, y - 78 * s, 3.0 * s, shade(trunk_col, .65))
    line(c, x + 3 * s, y - 52 * s, x + 4 * s, y - 105 * s, 2.8 * s, shade(trunk_col, .65))
    # Fork branches reaching up into the canopy
    line(c, x - 3 * s, y - 110 * s, x - 34 * s, y - 150 * s, 7.5 * s, INK)
    line(c, x - 3 * s, y - 110 * s, x - 34 * s, y - 150 * s, 3.8 * s, trunk_col)
    line(c, x + 4 * s, y - 115 * s, x + 36 * s, y - 148 * s, 7.0 * s, INK)
    line(c, x + 4 * s, y - 115 * s, x + 36 * s, y - 148 * s, 3.4 * s, trunk_col)
    # 3-lobe asymmetric clustered canopy
    p1 = skia.Path(); p1.addOval(skia.Rect(x - 102 * s, y - 216 * s, x + 10 * s, y - 112 * s))
    p2 = skia.Path(); p2.addOval(skia.Rect(x - 54 * s, y - 282 * s, x + 76 * s, y - 146 * s))
    p3 = skia.Path(); p3.addOval(skia.Rect(x - 2 * s, y - 208 * s, x + 108 * s, y - 108 * s))
    canopy = skia.Op(skia.Op(p1, p2, skia.PathOp.kUnion_PathOp), p3, skia.PathOp.kUnion_PathOp)
    c.drawPath(canopy, fp(fol_col))
    c.save(); c.clipPath(canopy, doAntiAlias=True)
    # 1 hard cel underside shadow
    sh = skia.Path(canopy); sh.offset(-14 * s, -22 * s)
    c.drawPath(skia.Op(canopy, sh, skia.PathOp.kDifference_PathOp), fp(fol_sh))
    # Crisp upper-left highlight arc
    hi = skia.Path(); hi.addOval(skia.Rect(x - 36 * s, y - 266 * s, x + 32 * s, y - 220 * s))
    c.drawPath(hi, fp(fol_hi, 190))
    # Subtle inner lobe overlap crease
    crease = skia.Path(); crease.moveTo(x - 14 * s, y - 166 * s); crease.quadTo(x + 12 * s, y - 148 * s, x + 40 * s, y - 158 * s)
    c.drawPath(crease, ink(3.5 * s, fol_sh))
    c.restore()
    c.drawPath(canopy, ink(LW * .9))


# ---------------------------------------------------------------- small set dressing
def wall_clock(c, x, y, r=62):
    circ(c, x, y, r, '#F4EFE2', LW); line(c, x, y, x, y - r * .68, LW * .8); line(c, x, y, x + r * .45, y + r * .2, LW * .8); c.drawCircle(x, y, 5, fp(INK))


def calendar(c, x, y, top='MAY', big='12'):
    rect(c, x, y, x + 140, y + 170, '#F7F3E8', LW); rect(c, x, y, x + 140, y + 48, '#C8242C', LW)
    label(c, top, x + 70, y + 38, fit_size(top, 38, 120), CREAM, align='center', skew=-0.1); label(c, big, x + 70, y + 130, fit_size(big, 64, 120), INK, align='center', skew=-0.1)


def frame_pic(c, x, y, w=170, h=210):
    rect(c, x, y, x + w, y + h, '#C39A45', LW); rect(c, x + 18, y + 18, x + w - 18, y + h - 18, '#EFE6CE', LW * .6)
    poly(c, [(x + 26, y + h - 28), (x + 60, y + h - 100), (x + 86, y + h - 60), (x + 114, y + h - 120), (x + w - 26, y + h - 28)], '#9DB7A6', LW * .5)
    c.drawCircle(x + w - 58, y + 54, 13, fp('#E9B44C'))


def banker_lamp(c, x, y):
    oval(c, x - 58, y - 16, x + 58, y + 6, '#D0A548', LW * .8); line(c, x, y - 8, x, y - 118, 12, INK); line(c, x, y - 8, x, y - 118, 6, '#E3BC5C')
    sh = skia.Path(); sh.moveTo(x - 116, y - 112); sh.cubicTo(x - 96, y - 196, x + 96, y - 196, x + 116, y - 112); sh.close(); shape(c, sh, '#2FA25E', LW)
    hl = skia.Path(); hl.moveTo(x - 82, y - 138); hl.quadTo(x - 50, y - 172, x - 4, y - 174); c.drawPath(hl, ink(7, '#8FE0AE'))
    oval(c, x - 104, y - 122, x + 104, y - 100, '#FFF3B8', LW * .7)
    for i in range(6):
        a = math.radians(60 + i * 12); c.drawLine(x + 70 * math.cos(a), y - 96, x + 150 * math.cos(a), y - 96 + 84 * math.sin(a), ink(2.4, '#FFF6D0', 110))


def old_phone(c, x, y):
    oval(c, x - 44, y - 16, x + 44, y + 6, '#1E1E26', LW * .8); line(c, x, y - 8, x, y - 110, 16, INK); line(c, x, y - 8, x, y - 110, 8, '#2C2C38')
    circ(c, x + 4, y - 122, 20, '#2C2C38', LW * .8); circ(c, x + 12, y - 122, 9, '#14141A', LW * .5)
    line(c, x - 6, y - 76, x - 38, y - 86, LW * .8); rect(c, x - 62, y - 128, x - 36, y - 50, '#2C2C38', LW * .8, r=10)


def monitor(c, x, y, glow='#7FD0FF'):
    rect(c, x - 20, y - 70, x + 20, y, '#3A3A46', LW * .8); rect(c, x - 70, y - 10, x + 70, y + 4, '#3A3A46', LW * .8)
    rect(c, x - 170, y - 260, x + 170, y - 60, '#2A2A34', LW, r=10); rect(c, x - 150, y - 244, x + 150, y - 78, glow, LW * .6, r=4)
    for i in range(5): c.drawRect(skia.Rect(x - 130, y - 220 + i * 28, x - 130 + (180 - i * 23) % 240 + 40, y - 208 + i * 28), fp('#FFFFFF', 150))


def plant(c, x, y, s=1.0):
    poly(c, [(x - 46 * s, y - 90 * s), (x + 46 * s, y - 90 * s), (x + 34 * s, y), (x - 34 * s, y)], '#B5653A', LW)
    for a_ in (-70, -35, 0, 30, 60):
        fr = skia.Path(); fr.moveTo(x, y - 90 * s); fr.quadTo(x + a_ * 1.2 * s, y - 250 * s, x + a_ * 2.6 * s, y - (280 - abs(a_)) * s)
        c.drawPath(fr, ink(24 * s, INK)); c.drawPath(fr, ink(13 * s, '#3E9A56'))


def rug(c, x0, y0, x1, y1, v='#7E2A30'):
    oval(c, x0, y0, x1, y1, v, LW * .8); c.drawOval(skia.Rect(x0 + 40, y0 + 14, x1 - 40, y1 - 14), ink(6, '#C39A45'))


def street_lamp(c, x, y_base, y_top):
    line(c, x, y_base, x, y_top, 22, INK); line(c, x, y_base, x, y_top, 11, '#2B2D3C'); rect(c, x - 22, y_base - 26, x + 22, y_base + 4, '#2B2D3C', LW * .8)
    poly(c, [(x - 40, y_top + 4), (x + 40, y_top + 4), (x + 26, y_top - 72), (x - 26, y_top - 72)], '#FFF0B4', LW)
    poly(c, [(x - 48, y_top - 72), (x + 48, y_top - 72), (x, y_top - 112)], '#2B2D3C', LW); line(c, x - 40, y_top + 4, x + 40, y_top + 4, LW)


# ---------------------------------------------------------------- sets
WALLS = dict(green=('#2F5449', '#2A4C42'), blue=('#2E3E66', '#283759'), plum=('#4A2F52', '#412948'), teal=('#22545A', '#1E4A50'),
             sand=('#C9A97A', '#B9986A'), grey=('#4A4E5A', '#41454F'), cream=('#E8DCC0', '#DACDAE'), brick=('#8A4A3A', '#7A3F31'))


def set_office(c, o):
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'green'), WALLS['green'])
    seed = o.get('seed', 5); era = o.get('era', 'modern')
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 62, -600, i * 62, 650, ink(10, stripe))
    c.drawRect(skia.Rect(-900, 650, W + 900, 820), fp('#4E3020'))
    for i in range(-5, 16): rect(c, i * 190 + 24, 676, i * 190 + 170, 796, '#462A1B', LW * .6)
    line(c, -900, 650, W + 900, 650, LW); c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#6A4429'))
    for i in range(1, 9): c.drawLine(-900, 820 + i * i * 6.5, W + 900, 820 + i * i * 6.5, ink(3, '#553520'))
    line(c, -900, 820, W + 900, 820, LW)
    win = window(c, 150, 96, 800, 640, time, seed=seed, cutout=True)
    frame_pic(c, 990, 190); wall_clock(c, 1330, 250)
    def_cal = {'vi': 'TH5 12', 'fr': 'MAI 12', 'de': 'MAI 12'}.get(LANG, 'MAY 12')
    calendar(c, 1500, 170, *(o.get('calendar', def_cal).split(' ', 1) + ['12'])[:2])
    rect(c, 1430, 560, 1610, 800, '#7A2228', LW, r=26)
    plant(c, 60, 1000, .9); rug(c, 560, 930, 1360, 1070)

    def _draw_office_far(fc):
        window_far(fc, 150, 96, 800, 640, time, seed=seed)

    def _draw_office_desk(oc):
        oc.drawOval(skia.Rect(1160, 1030, 1900, 1090), fp((0, 0, 0), 70, blur=14))
        rect(oc, 1230, 800, 1850, 1062, '#6E4426', LW)
        for (dx0, dx1) in ((1262, 1520), (1560, 1818)):
            rect(oc, dx0, 836, dx1, 930, '#7C4E2C', LW * .7); circ(oc, (dx0 + dx1) / 2, 883, 9, '#D0A548', LW * .6)
            rect(oc, dx0, 956, dx1, 1040, '#7C4E2C', LW * .7); circ(oc, (dx0 + dx1) / 2, 998, 9, '#D0A548', LW * .6)
        rect(oc, 1196, 770, 1884, 802, '#8E5C36', LW)
        oc.drawRect(skia.Rect(1234, 804, 1846, 816), fp('#4C2D18', 150))
        oc.drawRect(skia.Rect(1250, 773, 1830, 782), fp('#2F6B45'))
        banker_lamp(oc, 1740, 770)
        if era == 'old': old_phone(oc, 1320, 770)
        else: monitor(oc, 1440, 770)
        for k in range(3): rect(oc, 1260 + k * 5, 752 - k * 6, 1380 + k * 5, 764 - k * 6, '#F7F3E8', LW * .6)

    spill = skia.Path.Polygon([(190, 700), (760, 700), (1040, 1090), (330, 1090)], True)
    return dict(floor=1024, ambient=AMBIENT[time],
                lights=[('pool', 1740, 720, 600, .95), ('pool', 1000, 560, 430, .92), ('oval', 1000, 1000, 380, 110, .7), ('path', win, .82, 10), ('path', spill, .36, 34)],
                bulbs=[(1740, 690, 430, '#FFD98A', 70), (1740, 664, 120, '#FFF3C8', 150)], spots=[(520, 1024), (1000, 1024), (1300, 1024)],
                anchors={'desk': (1480, 770), 'desk_back': (1520, 895), 'window': (475, 420), 'floor_center': (960, 1024)},
                far_fn=_draw_office_far,
                occluders=[(955.0, _draw_office_desk)],
                indoor=True, windows=[(150.0, 96.0, 800.0, 640.0)],
                signs=[(1500.0, 170.0, 1640.0, 340.0)],
                fixtures=[(1624.0, 580.0, 1856.0, 776.0), (1268.0, 188.0, 1392.0, 312.0), (990.0, 190.0, 1160.0, 400.0)])


def set_home(c, o):
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'plum'), WALLS['plum'])
    seed = o.get('seed', 8)
    c.drawRect(skia.Rect(-900, -600, W + 900, 840), fp(wall))
    for i in range(-14, 48):
        for j in range(-6, 14): c.drawCircle(i * 70 + (j % 2) * 35, j * 70, 7, fp(stripe))
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(shade(wall, .7))); line(c, -900, 760, W + 900, 760, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp('#8A5A36'))
    for i in range(-10, 40): c.drawLine(i * 120, 840, i * 120 - 260, H + 300, ink(3, '#764C2C'))
    line(c, -900, 840, W + 900, 840, LW)
    win = window(c, 1180, 130, 1700, 600, time, frame='#E8E0D0', seed=seed, curtains='#3F7A8C', cutout=True)
    # bookshelf
    rect(c, 120, 200, 520, 820, '#6A4428', LW)
    r = random.Random(3)
    for k in range(4):
        y = 230 + k * 150; rect(c, 140, y + 128, 500, y + 142, '#5A3824', LW * .6); x = 152
        while x < 480:
            w = r.uniform(22, 40); h = r.uniform(80, 120); rect(c, x, y + 128 - h, x + w, y + 128, r.choice(['#C8242C', '#2F6B9A', '#D0A548', '#3E9A56', '#E8E0D0', '#7A4A8A']), LW * .5); x += w + 4
    # sofa backrest & seat cushion stay on mid so seated actors rest naturally against it
    c.drawOval(skia.Rect(620, 1020, 1300, 1080), fp((0, 0, 0), 70, blur=14))
    rect(c, 640, 760, 1280, 900, '#C2563A', LW, r=30)
    rect(c, 690, 880, 1230, 1000, '#D8694A', LW, r=20); line(c, 960, 885, 960, 995, LW * .7)
    # floor lamp
    line(c, 1500, 1040, 1500, 640, 14, INK); line(c, 1500, 1040, 1500, 640, 7, '#D0A548'); oval(c, 1440, 1030, 1560, 1052, '#2B2D3C', LW * .7)
    poly(c, [(1430, 640), (1570, 640), (1540, 540), (1460, 540)], '#FFF0C8', LW)
    plant(c, 1800, 1010, 1.0); rug(c, 520, 980, 1420, 1120, '#3F6E8C')

    def _draw_home_far(fc):
        window_far(fc, 1180, 130, 1700, 600, time, seed=seed)

    def _draw_home_fg(oc):
        # Sofa side armrests & low wooden coffee table edge in front of seated/behind actors
        rect(oc, 610, 840, 700, 1040, '#C2563A', LW, r=26)
        rect(oc, 1220, 840, 1310, 1040, '#C2563A', LW, r=26)
        oc.drawOval(skia.Rect(730, 1040, 1190, 1076), fp((0, 0, 0), 58, blur=8))
        rect(oc, 775, 994, 804, 1058, '#5E3A24', LW * .75)
        rect(oc, 1116, 994, 1145, 1058, '#5E3A24', LW * .75)
        rect(oc, 745, 962, 1175, 998, '#8E5B38', LW, r=8)
        oc.drawRect(skia.Rect(755, 966, 1165, 974), fp('#B37A50', 180))
        rect(oc, 840, 932, 878, 962, '#F4EFE2', LW * .55, r=6)

    return dict(floor=1030, ambient=AMBIENT[time],
                lights=[('pool', 1500, 640, 640, .95), ('pool', 960, 640, 520, .8), ('path', win, .8, 10), ('oval', 960, 1030, 520, 120, .6)],
                bulbs=[(1500, 600, 360, '#FFD98A', 80)], spots=[(800, 1030), (1120, 1030), (1450, 1030)],
                anchors={'sofa': (960, 885), 'sofa_left': (800, 885), 'sofa_right': (1120, 885),
                         'sofa_back': (960, 895), 'table_back': (960, 895),
                         'window': (1440, 420), 'floor_center': (960, 1030)},
                far_fn=_draw_home_far,
                occluders=[(960.0, _draw_home_fg)])


def set_street(c, o):
    time = o.get('time', 'night')

    def _draw_street_far(fc):
        sky(fc, time, 760)
        if time == 'night': stars(fc); moon(fc, 1500, 150, 36); cloud(fc, 700, 220, 1.0)
        elif time == 'day': sun(fc, 1560, 160); cloud(fc, 500, 210, 1.2, '#FFFFFF', 235); cloud(fc, 1200, 300, .9, '#FFFFFF', 220)
        else: cloud(fc, 700, 260, 1.1, '#E58A7A')
        blur_begin(fc, 2.0); far_city(fc, 660, time, 8); fc.restore()

    for (x, w, h, sd) in ((-90, 300, 500, 21), (210, 240, 410, 22), (1660, 250, 400, 24), (1900, 260, 470, 25)):
        block(c, x, w, h, 760, sd, time, lit=.34)
    def_shop = {'vi': 'QUÁN NHỎ', 'fr': 'CAFÉ', 'de': 'CAFÉ'}.get(LANG, 'CAFE')
    shop = o.get('shop', def_shop); awn = o.get('awning', '#C8242C')
    rect(c, 1090, 470, 1660, 760, '#4A3550' if time != 'day' else '#B9876A', LW)
    rect(c, 1140, 560, 1380, 720, '#F6DE96' if time != 'day' else '#BFE3F2', LW); line(c, 1260, 560, 1260, 720, LW * .7)
    rect(c, 1440, 540, 1580, 760, '#6A4428', LW); circ(c, 1558, 660, 7, '#D0A548', LW * .5)
    aw = poly(c, [(1070, 470), (1680, 470), (1710, 540), (1040, 540)], awn, LW)
    c.save(); c.clipPath(aw, doAntiAlias=True)
    for i in range(0, 14, 2): c.drawPath(skia.Path.Polygon([(1070 + i * 46, 470), (1116 + i * 46, 470), (1092 + i * 48, 540), (1044 + i * 48, 540)], True), fp('#F4EFE2'))
    c.restore(); c.drawPath(aw, ink(LW)); label(c, shop, 1375, 452, fit_size(shop, 60, 520), '#F6DE96', align='center', stroke=8, skew=-0.1)
    pav, road = ('#444B70', '#30365A') if time != 'day' else ('#B8B2A8', '#8C8A90')
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(pav)); line(c, -900, 760, W + 900, 760, LW); line(c, -900, 840, W + 900, 840, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp(road)); r = random.Random(4)
    for row in range(7):
        yy = 856 + row * 36 + row * row * 1.5; wd = 84 + row * 8
        for kx in range(-6, 32):
            xx = kx * (wd + 10) + (row % 2) * wd / 2 - 100
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx, yy, xx + wd, yy + 24 + row * 2), 10, 10), fp(shade(road, 1.12) if r.random() < .7 else shade(road, 1.25)))
    organic_tree(c, 880, 772, 0.92, time)
    street_lamp(c, 560, 842, 330); cone = cone_path(560, 300, 80, 760, 780, lean=110)
    return dict(floor=1000, ambient=dict(night='#5A69B6', dusk=AMBIENT['dusk'], day=AMBIENT['day'])[time],
                lights=[('path', cone, .92, 24), ('oval', 690, 1000, 520, 120, .85), ('pool', 1260, 640, 380, .9), ('pool', 960, 560, 420, .5)],
                bulbs=[(560, 290, 130, '#FFF0B4', 170), (1260, 640, 360, '#FFD98A', 44)], cone=cone, spots=[(400, 1000), (860, 1000), (1300, 1000)],
                anchors={'sidewalk': (1340, 845), 'curb': (680, 845), 'shop_door': (1510, 760)},
                far_fn=_draw_street_far,
                signs=[(1095.0, 390.0, 1655.0, 466.0)],
                fixtures=[(512.0, 218.0, 608.0, 846.0)])


def set_skyline(c, o):
    time = o.get('time', 'night'); sky(c, time, 900)
    if time == 'night': stars(c); moon(c, 1570, 190)
    elif time == 'day': sun(c, 1560, 180, 70)
    for (x, y, s_) in ((380, 250, 1.5), (1250, 360, 1.1), (1760, 470, .9)):
        cloud(c, x, y, s_, dict(night='#2C3B80', dusk='#E58A7A', day='#FFFFFF')[time], 230)
    blur_begin(c, 2.2); far_city(c, 800, time, o.get('seed', 3)); c.restore()
    for (x, w, h, sd) in ((-60, 250, 300, 1), (190, 210, 380, 2), (400, 250, 250, 3), (650, 170, 460, 9), (840, 230, 560, 6), (1090, 190, 420, 7),
                          (1330, 190, 260, 8), (1500, 240, 330, 4), (1740, 230, 400, 5)):
        block(c, x, w, h, 866, sd, time)
    water = dict(night=('#16215A', '#0A1034'), dusk=('#6A4A7A', '#3A2A55'), day=('#7FB8DA', '#4F8FB8'))[time]
    c.drawRect(skia.Rect(-900, 866, W + 900, H + 500), sp(linear(0, 866, 0, 1080, [hx(water[0]), hx(water[1])]))); c.drawLine(-900, 866, W + 900, 866, ink(LW))
    for i in range(30):
        yy = 884 + i * 7.5 + (i % 3) * 2; xx = (i * 211) % (W + 500) - 250
        c.drawLine(xx, yy, xx + 50 + (i % 4) * 26, yy, ink(3.5, '#F2D88C' if time != 'day' else '#FFFFFF', 120 - i * 2))
    return dict(floor=1000, ambient=AMBIENT[time] if time != 'night' else '#6A78C0',
                lights=[('pool', 960, 600, 900, .55)], bulbs=[], spots=[(960, 1000)])


def set_board(c, o):
    time = o.get('time', 'day'); wall, stripe = WALLS.get(o.get('wall', 'cream'), WALLS['cream'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 900), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 62, -600, i * 62, 900, ink(8, stripe))
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#7A5236')); line(c, -900, 900, W + 900, 900, LW)
    kind = o.get('board', 'chalk'); bc = '#2F5A46' if kind == 'chalk' else '#F8F8F2'
    rect(c, 240, 110, 1680, 800, '#8E5C36', LW, r=8); rect(c, 270, 140, 1650, 770, bc, LW * .7)
    if kind == 'chalk':
        r = random.Random(2)
        for _ in range(40): c.drawCircle(r.uniform(290, 1630), r.uniform(160, 750), r.uniform(20, 70), fp('#FFFFFF', 6))
    rect(c, 300, 800, 1620, 824, '#A87A50', LW * .7)
    return dict(floor=1060, ambient=AMBIENT[time], lights=[('pool', 960, 460, 1100, .9)], bulbs=[], board=(270, 140, 1650, 770),
                chalk=(kind == 'chalk'), spots=[(160, 1060), (1780, 1060)])


def set_table(c, o):
    paper = o.get('paper', '#F6EED4'); felt = o.get('felt', '#2F6B45')
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1300, [hx(paper), hx(shade(paper, .94)), hx(shade(paper, .84))], [0, .6, 1])))
    for (sx, sy, r, a) in SPECK: c.drawCircle(sx, sy, r, fp('#9A8F6E', a))
    for (ya, yb) in ((-700, 64), (1016, H + 700)): c.drawRect(skia.Rect(-900, ya, W + 900, yb), fp(felt))
    for yy in (64, 1016): line(c, -900, yy, W + 900, yy, LW)
    return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_void(c, o):
    v = o.get('color', '#F3E6C8'); c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1400, [hx(shade(v, 1.08)), hx(v), hx(shade(v, .8))], [0, .55, 1])))
    for (sx, sy, r, a) in SPECK[::2]: c.drawCircle(sx, sy, r, fp(shade(v, .7), a * .6))
    if o.get('floor', True):
        c.drawRect(skia.Rect(-900, 1010, W + 900, H + 700), fp(shade(v, .82))); line(c, -900, 1010, W + 900, 1010, LW)
    return dict(floor=1010, ambient=None, lights=[], bulbs=[], spots=[(560, 1010), (960, 1010), (1360, 1010)])


def set_black(c, o):
    c.drawRect(skia.Rect(-W, -H, 2 * W, 2 * H), fp(o.get('color', '#000000'))); return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_factory(c, o):
    """A small apparel workshop floor for export / production scenes."""
    time = o.get('time', 'day')
    wall = '#C5D1C9' if time == 'day' else '#35474A'
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    # tall factory windows and steel uprights
    for x in (100, 610, 1120, 1630):
        rect(c, x, 110, x + 390, 620, '#D8E7E4', LW * .8)
        for xx in (x + 130, x + 260): c.drawLine(xx, 110, xx, 620, ink(7, '#60777A'))
        for yy in (280, 450): c.drawLine(x, yy, x + 390, yy, ink(7, '#60777A'))
    for x in (40, 540, 1040, 1540, 2040): c.drawLine(x, -100, x, 820, ink(18, '#7A8580'))
    # concrete floor and marked work area
    c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#736B57'))
    for i in range(-5, 17): c.drawLine(i * 170, 820, i * 170 - 150, H + 260, ink(3, '#91866D'))
    line(c, -900, 820, W + 900, 820, LW)
    # cutting table, fabric rolls and two sewing stations
    rect(c, 260, 700, 1040, 760, '#9C744B', LW)
    for x in (320, 970): c.drawLine(x, 760, x, 1000, ink(18, '#41454A'))
    rect(c, 400, 600, 900, 696, '#E9E2D4', LW * .7)
    for x, col in ((1200, '#4B8891'), (1450, '#B85D4B'), (1700, '#D0A548')):
        rect(c, x, 725, x + 145, 825, col, LW * .7, r=10)
        circ(c, x + 72, 725, 48, shade(col, 1.18), LW * .7)
    for x in (1110, 1510):
        rect(c, x, 846, x + 240, 875, '#C6C6BA', LW * .7)
        for lx in (x + 34, x + 204): c.drawLine(lx, 875, lx, 1010, ink(14, '#42464A'))
        rect(c, x + 72, 760, x + 150, 842, '#D9D8CD', LW * .6)
        c.drawLine(x + 112, 760, x + 112, 710, ink(8, '#42464A'))
    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('pool', 600, 400, 640, .7), ('pool', 1460, 410, 700, .74)],
                bulbs=[(600, 130, 340, '#FFF3C8', 100), (1460, 130, 340, '#FFF3C8', 100)],
                spots=[(600, 1010), (1260, 1010), (1640, 1010)])


def set_port(c, o):
    """Quayside with containers and crane for export / shipping scenes."""
    time = o.get('time', 'day')
    sky(c, time, 690)
    if time == 'night': stars(c); moon(c, 1540, 150, 38)
    else: cloud(c, 520, 190, 1.0, '#FFFFFF', 210)
    c.drawRect(skia.Rect(-900, 700, W + 900, 900), fp('#497F91'))
    for y in (742, 790, 840): c.drawLine(-900, y, W + 900, y, ink(4, '#82B2B9'))
    # container stacks and an overhead gantry
    for x, y, w, h, col in ((-40, 500, 440, 220, '#B84D42'), (390, 535, 420, 185, '#D0A548'),
                             (1250, 500, 420, 220, '#426F8C'), (1660, 535, 410, 185, '#65875B')):
        rect(c, x, y, x + w, y + h, col, LW * .8)
        for xx in range(x + 34, x + w, 58): c.drawLine(xx, y + 10, xx, y + h - 10, ink(3, shade(col, .82)))
    c.drawLine(1020, 80, 1020, 690, ink(22, '#4A5256')); c.drawLine(990, 115, 1780, 115, ink(22, '#4A5256'))
    c.drawLine(1740, 115, 1740, 690, ink(16, '#4A5256')); c.drawLine(1120, 130, 1120, 430, ink(10, '#4A5256'))
    rect(c, 1030, 425, 1210, 575, '#B84D42', LW * .8)
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#66645A'))
    line(c, -900, 900, W + 900, 900, LW)
    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('pool', 1020, 180, 800, .58)],
                bulbs=[(1020, 140, 380, '#FFF3C8', 90)], spots=[(420, 1010), (980, 1010), (1520, 1010)])


def set_cafe(c, o):
    """Cafe interior with a street view, counter, tables and warm practical lights."""
    time = o.get('time', 'day'); seed = o.get('seed', 11)
    wall = '#D7C5A4' if time == 'day' else '#554A52'
    c.drawRect(skia.Rect(-900, -600, W + 900, 800), fp(wall))
    for x in range(-400, 2400, 160): line(c, x, 0, x, 800, 3, shade(wall, .87))
    win = window(c, 160, 130, 800, 690, time, frame='#5A3D2D', seed=seed, curtains=None, cutout=True)
    # Menu board safe-zone: (1000, 210, 1770, 700)
    rect(c, 1000, 210, 1770, 700, '#6E4936', LW)
    for x in (1070, 1320, 1570):
        rect(c, x, 300, x + 145, 520, '#D0B48A', LW * .6)
        for yy in (350, 430): line(c, x + 16, yy, x + 130, yy, 4, '#765039')
    def_menu = {'vi': 'CÀ PHÊ', 'fr': 'CAFÉ', 'de': 'CAFÉ'}.get(LANG, 'CAFE')
    label(c, o.get('menu', def_menu), 1385, 275, fit_size(o.get('menu', def_menu), 54, 690), CREAM, align='center')
    c.drawRect(skia.Rect(-900, 800, W + 900, H + 600), fp('#8B694F')); line(c, -900, 800, W + 900, 800, LW)
    for x in range(-400, 2400, 250): line(c, x, 800, x - 230, H + 450, 3, '#72533E')
    for x in (500, 760):
        oval(c, x - 145, 960, x + 145, 1000, '#5B3C2F', LW)
        line(c, x, 975, x, 1070, 16, '#4B3730')
        for dx in (-105, 105): rect(c, x + dx - 34, 920, x + dx + 34, 1005, '#874D3D', LW * .7, r=10)
    # Hanging pendant lamps placed strictly clear of the menu board (1000, 210, 1770, 700)
    lamp_specs = ((480, 155, 235), (1385, 80, 160))
    fixtures = []
    for lx, y_top, y_bot in lamp_specs:
        line(c, lx, -150, lx, y_top + 4, 8, '#3B3431')
        poly(c, [(lx - 70, y_top), (lx + 70, y_top), (lx + 46, y_bot), (lx - 46, y_bot)], '#D0A548', LW)
        c.drawLine(lx - 40, y_bot - 10, lx + 40, y_bot - 10, ink(4, '#FFF2BE'))
        fixtures.append((float(lx - 70), -150.0, float(lx + 70), float(y_bot)))

    def _draw_cafe_far(fc):
        window_far(fc, 160, 130, 800, 690, time, seed=seed)

    def _draw_cafe_counter(oc):
        rect(oc, 1000, 800, 1790, 1020, '#74503C', LW)
        oc.drawRect(skia.Rect(1004, 808, 1786, 824), fp('#4C3124', 160))
        for px in (1200, 1400, 1600): line(oc, px, 824, px, 1016, 4, '#5A3D2E')
        rect(oc, 970, 720, 1830, 810, '#A86C47', LW)
        oc.drawRect(skia.Rect(980, 725, 1820, 738), fp('#C98A5E', 175))
        for x in (1110, 1370, 1630):
            rect(oc, x, 705, x + 65, 745, '#F4EFE2', LW * .6, r=8)
            oc.drawOval(skia.Rect(x + 48, 710, x + 85, 737), ink(5, '#F4EFE2'))

    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('path', win, .72, 12), ('pool', 480, 320, 560, .9), ('pool', 1385, 320, 700, .9)],
                bulbs=[(480, 235, 300, '#FFD98A', 65), (1385, 165, 340, '#FFD98A', 65)], spots=[(500, 1010), (850, 1010), (1450, 1010)],
                anchors={'counter': (1370, 720), 'counter_back': (1400, 885), 'table_left': (500, 960), 'table_right': (760, 960)},
                far_fn=_draw_cafe_far,
                occluders=[(950.0, _draw_cafe_counter)],
                indoor=True, windows=[(160.0, 130.0, 800.0, 690.0)],
                signs=[(1000.0, 210.0, 1770.0, 700.0)],
                fixtures=fixtures)


def set_lab(c, o):
    """Research room with sample shelves, instruments and an experiment bench."""
    time = o.get('time', 'day'); wall = '#B9CFCC' if time == 'day' else '#344D55'
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    for x in (80, 650, 1220, 1790): line(c, x, -200, x, 820, 8, shade(wall, .8))
    rect(c, 110, 160, 870, 640, '#E7EDE3', LW)
    for x in (145, 500):
        for y in (205, 370, 535):
            rect(c, x, y, x + 270, y + 110, '#7495A0', LW * .7)
            for k in range(4):
                bx = x + 24 + k * 58; rect(c, bx, y + 30, bx + 35, y + 95, ['#82B3A6', '#D5B479', '#B589A2'][k % 3], LW * .4, r=6)
    rect(c, 1080, 180, 1760, 600, '#344D55', LW)
    for i in range(5): line(c, 1130, 250 + i * 60, 1670 - i * 42, 250 + i * 60, 5, '#83B6BC')
    for x in (1300, 1540): circ(c, x, 380, 38, '#D6E1D9', LW * .7)
    c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#889A95')); line(c, -900, 820, W + 900, 820, LW)
    rect(c, 100, 795, 1800, 850, '#E2E2D6', LW); rect(c, 160, 850, 1740, 1010, '#C3CFC9', LW)
    for x in (330, 950, 1530):
        oval(c, x - 90, 770, x + 90, 810, '#D7E7DF', LW * .7)
        poly(c, [(x - 38, 760), (x + 38, 760), (x + 60, 610), (x - 60, 610)], '#85B9B8', LW * .7)
        line(c, x - 60, 650, x + 60, 650, 5, '#D8E9E1')
    return dict(floor=1010, ambient=AMBIENT[time], lights=[('pool', 450, 340, 620, .8), ('pool', 1420, 400, 700, .85)],
                bulbs=[(460, 110, 320, '#D9F2F2', 55), (1450, 110, 320, '#D9F2F2', 55)], spots=[(400, 1010), (960, 1010), (1500, 1010)])


def set_station(c, o):
    """Train platform with tracks, timetable, canopy and receding architecture."""
    time = o.get('time', 'day'); seed = o.get('seed', 15)

    def _draw_station_far(fc):
        sky(fc, time, 700)
        if time == 'night': stars(fc); moon(fc, 1530, 150, 38)
        elif time == 'day': cloud(fc, 1400, 180, 1.2, '#FFFFFF', 220)
        blur_begin(fc, 2); far_city(fc, 720, time, seed); fc.restore()

    fixtures = []
    # Columns positioned strictly clear of the station sign safe-zone (190, 280, 870, 485)
    for x in (-100, 120, 920, 1430, 1940):
        rect(c, x, 130, x + 42, 865, '#53626A', LW)
        rect(c, x - 34, 170, x + 76, 195, '#41535B', LW * .7)
        fixtures.append((float(x), 130.0, float(x + 42), 865.0))
        fixtures.append((float(x - 34), 170.0, float(x + 76), 195.0))
    poly(c, [(-900, -200), (W + 900, -200), (W + 900, 115), (-900, 115)], '#526875', LW)
    for x in range(-500, 2600, 185): line(c, x, 110, x + 70, 170, 5, '#33434C')
    # Canopy platform lamps cleanly above the sign board (y <= 205 < 280) and between columns
    for lx in (530, 1200):
        line(c, lx, 115, lx, 155, 7, '#33434C')
        poly(c, [(lx - 52, 155), (lx + 52, 155), (lx + 36, 205), (lx - 36, 205)], '#E9D38A', LW * .8)
        fixtures.append((float(lx - 52), 115.0, float(lx + 52), 205.0))
    # Sign mount rods from canopy to top of sign board
    for rx in (300, 760): line(c, rx, 115, rx, 280, 8, '#33434C')
    rect(c, 190, 280, 870, 485, '#243B49', LW, r=10)
    def_sign = {'vi': 'GA TÀU', 'fr': 'QUAI 1', 'de': 'GLEIS 1'}.get(LANG, 'PLATFORM 1')
    sign = o.get('sign', def_sign)
    label(c, sign, 530, 360, fit_size(sign, 75, 610), CREAM, align='center')
    for x in (250, 540):
        rect(c, x, 395, x + 210, 440, '#41616A', LW * .5)
        for j in range(3): line(c, x + 20, 404 + j * 11, x + 160, 404 + j * 11, 3, '#B8D0C4')
    c.drawRect(skia.Rect(-900, 790, W + 900, 1010), fp('#A6A397')); line(c, -900, 790, W + 900, 790, LW)
    for y in (850, 920, 985): line(c, -900, y, W + 900, y, 4, '#8A8E86')
    rect(c, -900, 1000, W + 900, H + 600, '#484D51', LW)
    line(c, -900, 1020, W + 900, 1020, 12, '#D3B85C')
    return dict(floor=980, ambient=AMBIENT[time], lights=[('pool', 530, 390, 640, .8), ('pool', 1200, 470, 700, .75)],
                bulbs=[(530, 210, 320, '#FFF3C8', 55), (1200, 210, 320, '#FFF3C8', 55)], spots=[(450, 980), (960, 980), (1500, 980)],
                anchors={'bench': (960, 980), 'sign': (530, 380)},
                far_fn=_draw_station_far,
                signs=[(190.0, 280.0, 870.0, 485.0)],
                fixtures=fixtures)


def set_hospital(c, o):
    """Clinic room: curtains, monitor, bed and rolling equipment."""
    time = o.get('time', 'day'); wall = '#D5E3DF' if time == 'day' else '#40545C'
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    for x in range(-300, 2400, 240): line(c, x, -100, x, 820, 3, shade(wall, .88))
    win = window(c, 140, 150, 740, 610, time, frame='#E5EBE7', seed=o.get('seed', 17), curtains=None)
    rect(c, 980, 210, 1450, 660, '#EDF1EA', LW)
    rect(c, 1040, 260, 1390, 540, '#1E3940', LW * .7)
    p = skia.Path(); p.moveTo(1060, 405)
    for x, y in ((1120, 405), (1150, 345), (1180, 465), (1210, 385), (1250, 405), (1370, 405)): p.lineTo(x, y)
    c.drawPath(p, ink(7, '#8DE5B3'))
    rect(c, 1510, 250, 1710, 460, '#F4F5EE', LW)
    line(c, 1610, 280, 1610, 430, 12, '#B95755'); line(c, 1540, 355, 1680, 355, 12, '#B95755')
    c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#A7B9B5')); line(c, -900, 820, W + 900, 820, LW)
    # Bed mattress/pillow stays on mid; foreground frame, wheels and safety rail live on occluder plane
    rect(c, 170, 670, 820, 775, '#E5ECE7', LW, r=22)
    poly(c, [(880, 200), (980, 200), (940, 800), (840, 800)], '#BFD7CF', LW * .7)
    rect(c, 1540, 800, 1740, 870, '#E8ECE7', LW); line(c, 1640, 870, 1640, 1000, 12, '#65777D')
    for x in (1580, 1700): circ(c, x, 1005, 21, '#46545B', LW * .7)

    def _draw_hospital_bed_fg(oc):
        rect(oc, 125, 765, 875, 890, '#95B3B8', LW, r=20)
        for x in (230, 760): circ(oc, x, 930, 33, '#46545B', LW)
        line(oc, 116, 780, 116, 660, 14, '#697D83'); line(oc, 885, 780, 885, 660, 14, '#697D83')
        # Front bed safety rail
        line(oc, 185, 742, 815, 742, 11, INK); line(oc, 185, 742, 815, 742, 5, '#CFD8DC')
        for rx in (240, 500, 760):
            line(oc, rx, 742, rx, 792, 9, INK); line(oc, rx, 742, rx, 792, 4, '#CFD8DC')

    return dict(floor=1010, ambient=AMBIENT[time], lights=[('path', win, .7, 10), ('pool', 560, 450, 650, .83), ('pool', 1300, 460, 700, .78)],
                bulbs=[(1210, 220, 380, '#D4F2EC', 50)], spots=[(550, 1010), (1080, 1010), (1570, 1010)],
                anchors={'bed': (500, 765), 'bed_back': (500, 815), 'table_back': (500, 815),
                         'window': (440, 380), 'floor_center': (1080, 1010)},
                occluders=[(955.0, _draw_hospital_bed_fg)])


def set_market(c, o):
    """Outdoor market with striped stalls, produce and a pedestrian lane."""
    time = o.get('time', 'day'); sky(c, time, 770)
    if time == 'night': stars(c); moon(c, 1580, 150, 35)
    elif time == 'day': sun(c, 1550, 150, 55); cloud(c, 570, 190, 1.0, '#FFFFFF', 210)
    blur_begin(c, 2); far_city(c, 730, time, o.get('seed', 19)); c.restore()
    for x, color in ((80, '#C76B50'), (1130, '#4A8791')):
        rect(c, x, 420, x + 700, 800, '#B69C75', LW)
        aw = poly(c, [(x - 35, 410), (x + 735, 410), (x + 775, 520), (x - 75, 520)], color, LW)
        c.save(); c.clipPath(aw, doAntiAlias=True)
        for i in range(8):
            xx = x - 70 + i * 112
            poly(c, [(xx, 410), (xx + 55, 410), (xx + 100, 520), (xx + 45, 520)], '#F5E8CF', 0)
        c.restore(); c.drawPath(aw, ink(LW))
        for xx in (x + 30, x + 640): line(c, xx, 520, xx, 820, 12, '#614936')
    c.drawRect(skia.Rect(-900, 810, W + 900, H + 600), fp('#AA9D84'))
    for x in range(-200, 2400, 220): line(c, x, 820, x - 150, H + 320, 3, '#857D6B')
    line(c, -900, 810, W + 900, 810, LW)

    def _draw_market_stalls_fg(oc):
        for x in (80, 1130):
            rect(oc, x + 20, 690, x + 680, 820, '#7B543C', LW)
            rect(oc, x + 12, 682, x + 688, 718, '#A0704E', LW)
            for k in range(7):
                xx = x + 80 + k * 82
                circ(oc, xx, 686 - (k % 2) * 18, 30, ['#CB624D', '#D5B75F', '#78A777'][k % 3], LW * .5)

    return dict(floor=1010, ambient=AMBIENT[time], lights=[('pool', 460, 550, 680, .8), ('pool', 1480, 550, 700, .8)],
                bulbs=[(500, 500, 340, '#FFD98A', 40), (1500, 500, 340, '#FFD98A', 40)], spots=[(430, 1010), (960, 1010), (1500, 1010)],
                anchors={'stall_left': (430, 690), 'stall_right': (1480, 690),
                         'counter_back': (430, 705), 'stall_left_back': (430, 705), 'stall_right_back': (1480, 705),
                         'floor_center': (960, 1010)},
                occluders=[(950.0, _draw_market_stalls_fg)])


def set_rooftop(c, o):
    """Open roof with a city horizon, safety rail and rooftop utilities."""
    time = o.get('time', 'dusk'); sky(c, time, 800)
    if time == 'night': stars(c); moon(c, 1500, 170, 45)
    elif time == 'day': sun(c, 1490, 160, 60); cloud(c, 450, 240, 1.2, '#FFFFFF', 230)
    else: sun(c, 1490, 340, 48); cloud(c, 450, 240, 1.0, '#C88C91', 210)
    blur_begin(c, 2); far_city(c, 820, time, o.get('seed', 23)); c.restore()
    for x, w, h, sd in ((-160, 280, 450, 31), (200, 220, 350, 32), (1550, 230, 390, 33), (1800, 260, 480, 34)):
        block(c, x, w, h, 930, sd, time, lit=.25)
    c.drawRect(skia.Rect(-900, 880, W + 900, H + 600), fp('#777981')); line(c, -900, 880, W + 900, 880, LW)
    for x in range(-200, 2400, 150): line(c, x, 880, x - 70, H + 250, 3, '#5E626D')
    for x in range(-300, 2400, 250): line(c, x, 620, x, 900, 12, '#3D4850')
    for y in (650, 790): line(c, -900, y, W + 900, y, 11, '#3D4850')
    rect(c, 120, 760, 430, 880, '#8B9A9D', LW); rect(c, 190, 650, 360, 760, '#8B9A9D', LW)
    for x in (250, 300): line(c, x, 650, x, 600, 8, '#56666B')
    rect(c, 1510, 730, 1740, 880, '#65737A', LW)
    for x in (1550, 1620, 1690): line(c, x, 740, x, 870, 5, '#A2B2AF')
    return dict(floor=1010, ambient=AMBIENT[time], lights=[('pool', 960, 560, 1050, .72)], bulbs=[], spots=[(450, 1010), (960, 1010), (1490, 1010)])


def set_map(c, o):
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#0E1840'))
    for i in range(-8, 30): c.drawLine(i * 120, -700, i * 120, H + 700, ink(2, '#1A2658')); c.drawLine(-900, i * 120, W + 900, i * 120, ink(2, '#1A2658'))
    r = random.Random(o.get('seed', 1))

    def blob(cx, cy, rx, ry, n=14, jag=.22):
        p = skia.Path(); pts = []
        for i in range(n):
            a = i * 2 * math.pi / n; k = 1 + r.uniform(-jag, jag); pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
        p.moveTo((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]; p.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        p.close(); return p
    for (cx, cy, rx, ry) in ((380, 640, 620, 520), (1560, 560, 560, 480), (1000, 120, 300, 140)):
        land = blob(cx, cy, rx, ry); c.drawPath(land, fp('#2A3A80')); c.drawPath(land, ink(LW))
        c.save(); c.clipPath(land, doAntiAlias=True)
        for i in range(-6, 26): c.drawLine(i * 120, -700, i * 120, H + 700, ink(2, '#34468E'))
        c.restore()
    for _ in range(4):
        x, y = r.uniform(700, 1250), r.uniform(700, 1000); isl = blob(x, y, r.uniform(30, 70), r.uniform(20, 45), 8); shape(c, isl, '#2A3A80', LW * .7)
    for k in range(18):  # waves
        x, y = r.uniform(820, 1150), r.uniform(250, 1000); w = skia.Path(); w.moveTo(x, y); w.quadTo(x + 14, y - 10, x + 28, y); w.quadTo(x + 42, y + 10, x + 56, y); c.drawPath(w, ink(3, '#2C3C86'))
    return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_ocean(c, o):
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#176482'))
    c.drawRect(skia.Rect(-900, -700, W + 900, 80), fp('#9CDCE4'))
    for x in (90, 650, 1380, 1830):
        poly(c, [(x - 150, 1010), (x - 20, 780), (x + 125, 1010)], '#235C70', 0)
    for i in range(18):
        x = 100 + (i * 283) % 1800; y = 180 + (i * 151) % 700
        c.drawCircle(x, y, 8 + i % 4 * 3, ink(3, '#A9E8EB'))
    c.drawRect(skia.Rect(-900, 1010, W + 900, H + 700), fp('#D5C495'))
    for x in (190, 390, 1550, 1740):
        for offset in (-28, 0, 28):
            p = skia.Path(); p.moveTo(x, 1010); p.quadTo(x + offset * 2, 885, x + offset, 820)
            c.drawPath(p, ink(5, '#4D9B83'))
    for x, y in ((120, 960), (1120, 985), (1850, 940)):
        oval(c, x - 60, y - 22, x + 60, y + 22, '#B7A77B', 3)
    return dict(floor=1010, ambient=None, lights=[], bulbs=[])


def set_space(c, o):
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#111934'))
    c.drawCircle(1550, 320, 235, fp('#263B68'))
    c.drawCircle(1515, 275, 205, fp('#405A88'))
    c.drawOval(skia.Rect(1200, 240, 1890, 390), ink(7, '#9FAFC9', 115))
    for i in range(90):
        x = (i * 233) % 2000; y = (i * 137) % 1000
        c.drawCircle(x, y, 2 + i % 3, fp('#E7EBE9'))
    for x, y in ((220, 220), (620, 810), (1850, 770)):
        c.drawCircle(x, y, 30, fp('#E9DEAF', 28, blur=24))
        c.drawCircle(x, y, 5, fp('#FFF3D4'))
    return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_sketch(c, o):
    """Light paper sets matched to the ink-line puppet."""
    scene = o.get('set', 'sketch_ocean')
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#F8F1E2'))
    if scene == 'sketch_ocean':
        for x in (130, 560, 1370, 1800):
            for offset in (-25, 0, 25):
                p = skia.Path(); p.moveTo(x, 1018); p.quadTo(x + offset * 2, 875, x + offset, 795)
                c.drawPath(p, ink(3, '#8BAD9B', 160))
        for y in (155, 190, 225):
            for x in range(-300, 2200, 180):
                p = skia.Path(); p.moveTo(x, y); p.quadTo(x + 45, y - 18, x + 90, y); p.quadTo(x + 135, y + 18, x + 180, y); c.drawPath(p, ink(4, '#7DAEB1'))
        for x,y in ((300,420),(1530,390),(450,720),(1500,730)):
            c.drawOval(skia.Rect(x-55,y-22,x+40,y+22), ink(4,'#799FA0'))
            line(c,x-55,y,x-85,y-25,4,'#799FA0'); line(c,x-55,y,x-85,y+25,4,'#799FA0')
        line(c,-900,1020,W+900,1020,5,'#A5957C')
    elif scene == 'sketch_space':
        c.drawOval(skia.Rect(250, 470, 1030, 670), ink(3, '#D2BFA7', 140))
        c.drawCircle(640, 570, 48, ink(4, '#99ABB0'))
        for i in range(45):
            x = (i * 347) % 2000; y = (i * 191) % 900
            c.drawCircle(x, y, 3 + i % 3, fp('#AAB9BB'))
        c.drawCircle(1500,300,145,ink(5,'#99ABB0'))
        c.drawOval(skia.Rect(1280,240,1720,360),ink(4,'#C37B5A'))
        line(c,-900,1020,W+900,1020,4,'#D9CBB5')
    else:
        rect(c, 300, 180, 1620, 790, '#F8F1E2', 5)
        for x in (620,960,1300): line(c,x,180,x,790,4,'#B0B8AB')
        line(c,300,470,1620,470,4,'#B0B8AB')
        for x, y in ((460, 320), (790, 320), (1130, 320), (460, 620), (790, 620), (1130, 620)):
            c.drawCircle(x, y, 28, ink(3, '#91AAA8'))
            line(c, x + 42, y + 8, x + 110, y + 8, 3, '#91AAA8')
            line(c, x + 42, y + 29, x + 95, y + 29, 3, '#C4B8A6')
        line(c,-900,1020,W+900,1020,5,'#A5957C')
    return dict(floor=1020, ambient=None, lights=[], bulbs=[])


def set_corridor(c, o):
    """Apartment corridor with the recurring door and threshold."""
    time = o.get('time', 'day'); wet = o.get('wet', False)
    rect(c, -900, -600, W + 900, 800, '#A9B5BA' if time == 'day' else '#4B5968', 0)
    for x in range(-800, 2800, 170): line(c, x, -600, x, 790, 3, '#809199')
    rect(c, -900, 800, W + 900, H + 600, '#77898D' if time == 'day' else '#3B4F5E', 0)
    for y in (835, 930, 1040): line(c, -900, y, W + 900, y, 3, '#536C70')
    for x in range(-700, 2700, 240): line(c, x, 800, x - 55, H + 200, 3, '#536C70')
    rect(c, 570, 90, 1180, 805, '#48606B', LW)
    rect(c, 615, 130, 1135, 805, '#7D6150' if not o.get('open') else '#263C48', LW)
    rect(c, 760, 170, 995, 245, '#D9C6A5', LW * .7)
    label(c, '402', 878, 224, 55, INK, align='center', skew=0)
    rect(c, 935, 340, 1060, 415, '#F4EEE0', LW * .5)
    for j in range(2): line(c, 950, 360 + j * 22, 1040, 360 + j * 22, 3, '#586875')
    circ(c, 1070, 510, 16, '#D7B35A', LW * .7)
    if wet:
        oval(c, 680, 788, 1110, 860, '#75A9B8', 2)
        oval(c, 750, 820, 1330, 910, '#75A9B8', 2)
        for x, y in ((1000, 860), (1200, 875), (1380, 922)):
            line(c, x, y, x + 85, y + 5, 3, '#C9E6E8')
    rect(c, 1530, 470, 1840, 820, '#61777A', LW)
    label(c, 'THANG BỘ', 1685, 530, 34, '#E5E3D6', align='center', skew=0)
    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('pool', 880, 430, 700, .85), ('pool', 1600, 650, 500, .65)], bulbs=[], spots=[(480, 1010), (1300, 1010)])


def set_studio(c, o):
    """Linh's drawing room: table, paper box and the damp common wall."""
    time = o.get('time', 'day'); wet = o.get('wet', False)
    rect(c, -900, -600, W + 900, 820, '#D9D3C3', 0)
    rect(c, -900, 820, W + 900, H + 600, '#937D67', 0)
    for x in range(-700, 2800, 150): line(c, x, 820, x - 80, H + 300, 3, '#746452')
    win = window(c, 1250, 120, 1770, 600, time, frame='#E8E0D0', curtains=None)
    rect(c, 200, 610, 1050, 650, '#8E6448', LW)
    for x in (265, 980): rect(c, x, 650, x + 38, 985, '#745039', LW * .6)
    for k in range(3):
        rect(c, 380 + k * 8, 585 - k * 12, 750 + k * 8, 610 - k * 12, '#F8F4E9', LW * .5)
    rect(c, 740, 678, 1000, 880, '#B78F62', LW)
    line(c, 740, 722, 1000, 722, 4, '#7B5B3F')
    rect(c, 250, 160, 490, 430, '#F8F4E9', LW)
    circ(c, 340, 260, 40, '#E7BF70', LW * .5)
    if wet:
        for x, y in ((1050, 420), (1110, 550), (1070, 690)):
            oval(c, x, y, x + 70, y + 115, '#ABC3C4', 2)
        oval(c, 920, 820, 1280, 910, '#81B4C1', 2)
    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('path', win, .8, 10), ('pool', 680, 500, 750, .7)], bulbs=[], spots=[(450, 1010), (1350, 1010)])


def set_downstairs(c, o):
    """Hoa's living room with the threatened guitar and ceiling stain."""
    time = o.get('time', 'day'); wet = o.get('wet', False)
    rect(c, -900, -600, W + 900, 820, '#B7B9A8', 0)
    rect(c, -900, 820, W + 900, H + 600, '#8E7560', 0)
    line(c, -900, 820, W + 900, 820, LW)
    rect(c, 280, 630, 1100, 675, '#7A5340', LW)
    for x in (340, 1030): rect(c, x, 675, x + 40, 990, '#684537', LW * .7)
    rect(c, 1250, 450, 1530, 890, '#9A7759', LW)
    oval(c, 1320, 605, 1480, 785, '#BF874B', LW)
    circ(c, 1400, 688, 31, '#594132', LW * .6)
    rect(c, 1372, 395, 1428, 625, '#B88955', LW * .7)
    for x in (1380, 1392, 1404, 1416): line(c, x, 425, x, 690, 2, '#EAD5A8')
    if wet:
        oval(c, 480, 30, 1060, 145, '#7B9999', 2)
        for x, y in ((620, 180), (740, 235), (890, 170)):
            line(c, x, y, x - 8, y + 110, 5, '#7B9999')
        for x in (540, 690, 810): rect(c, x, 930, x + 135, 1000, '#E0D7C7', LW * .5)
    return dict(floor=1010, ambient=AMBIENT[time], lights=[('pool', 900, 500, 900, .82)], bulbs=[], spots=[(450, 1010), (1060, 1010)])


def set_guard(c, o):
    """Small management desk and key board, including the empty hook."""
    time = o.get('time', 'day')
    rect(c, -900, -600, W + 900, 820, '#B9B6A2', 0)
    rect(c, -900, 820, W + 900, H + 600, '#746D5E', 0)
    rect(c, 930, 155, 1700, 690, '#69584B', LW)
    for row in range(3):
        for col in range(5):
            x, y = 1010 + col * 140, 245 + row * 130
            circ(c, x, y, 8, '#D3B276', LW * .5)
            if not (row == 1 and col == 2 and o.get('empty_hook')):
                line(c, x, y + 10, x - 8, y + 55, 5, '#D3B276')
                circ(c, x - 8, y + 55, 14, '#A9ADB1', 4)
    rect(c, 150, 730, 900, 1040, '#77563E', LW)
    rect(c, 130, 705, 940, 750, '#906B4A', LW)
    for k in range(3): rect(c, 245 + k * 15, 683 - k * 12, 510 + k * 15, 706 - k * 12, '#EEE6D3', LW * .5)
    return dict(floor=1010, ambient=AMBIENT[time], lights=[('pool', 550, 620, 780, .8), ('pool', 1300, 420, 650, .7)], bulbs=[], spots=[(450, 1010), (1050, 1010)])


def set_bus(c, o):
    """Intercity bus interior for Linh's phone call."""
    time = o.get('time', 'day')
    rect(c, -900, -600, W + 900, 820, '#768A95', 0)
    rect(c, -900, 820, W + 900, H + 600, '#52636A', 0)
    for k in range(3):
        x0 = 140 + 560 * k
        rect(c, x0, 120, x0 + 450, 620, '#B4D6E3', LW)
        c.save(); c.clipRect(skia.Rect(x0 + 6, 126, x0 + 444, 614))
        sky(c, time, 610, x0, x0 + 450)
        poly(c, [(x0, 600), (x0 + 140, 430), (x0 + 280, 540), (x0 + 450, 380), (x0 + 450, 620)], '#789486', LW * .5)
        c.restore()
        line(c, x0 + 225, 120, x0 + 225, 620, LW, '#52636A')
    for x in (50, 1050, 1710):
        rect(c, x, 690, x + 180, 1030, '#485D75', LW, r=26)
        rect(c, x - 20, 730, x + 200, 840, '#607B94', LW, r=22)
    line(c, -900, 680, W + 900, 680, 18, '#CFD4C5')
    return dict(floor=1010, ambient=AMBIENT[time], lights=[('pool', 950, 480, 900, .9)], bulbs=[], spots=[(650, 1010), (1150, 1010)])


def set_lighthouse(c, o):
    """Coastal headland with a tall striped lighthouse, keeper's cottage and open sea."""
    time = o.get('time', 'dusk'); lit = o.get('lit', time == 'night')
    sky(c, time, 680)
    if time == 'night': stars(c); moon(c, 340, 170, 42)
    elif time == 'day': sun(c, 360, 160, 56); cloud(c, 780, 220, 1.1, '#FFFFFF', 230)
    else: cloud(c, 460, 210, 1.2, '#E58A7A', 210); cloud(c, 980, 280, .9, '#D8847B', 190)
    # distant headland
    poly(c, [(-900, 670), (-180, 560), (420, 610), (780, 670), (-900, 670)], '#3C4E68' if time != 'day' else '#8DA8B8', 0)
    # sea
    sea = ('#243E5C', '#182C46') if time == 'night' else ('#436682', '#2E4C66') if time == 'dusk' else ('#64A2C2', '#447F9F')
    c.drawRect(skia.Rect(-900, 660, W + 900, 920), sp(linear(0, 660, 0, 920, [hx(sea[0]), hx(sea[1])])))
    line(c, -900, 660, W + 900, 660, LW)
    for yy in (705, 755, 810): line(c, -500, yy, W + 500, yy, 4, '#92BAC8', 110 if time != 'day' else 150)
    # misty ribbon
    c.drawRect(skia.Rect(-900, 620, W + 900, 700), fp('#DCE4EC', 28 if time != 'day' else 40))
    # rocky headland on right
    poly(c, [(1020, 920), (1180, 770), (1440, 740), (1740, 760), (W + 900, 820), (W + 900, H + 600), (960, H + 600)],
         '#5A5854' if time != 'day' else '#8F8A7C', LW)
    # lighthouse tower centred at x=1470
    if lit:
        for dx_ in (-1, 1):
            beam = skia.Path(); beam.moveTo(1470, 206); beam.lineTo(1470 + dx_ * 920, 90); beam.lineTo(1470 + dx_ * 920, 340); beam.close()
            c.drawPath(beam, fp('#FFF0B4', 44))
    tower = poly(c, [(1360, 760), (1402, 260), (1538, 260), (1580, 760)], '#F2EBD8', LW)
    c.save(); c.clipPath(tower, doAntiAlias=True)
    poly(c, [(1366, 620), (1574, 620), (1564, 505), (1376, 505)], '#C24640', 0)
    poly(c, [(1384, 405), (1556, 405), (1548, 315), (1392, 315)], '#C24640', 0)
    c.restore(); c.drawPath(tower, ink(LW))
    rect(c, 1446, 675, 1494, 760, '#564234', LW * .7, r=14)
    for wy in (442, 552): rect(c, 1456, wy, 1484, wy + 34, '#394858', LW * .6, r=8)
    rect(c, 1378, 240, 1562, 268, '#394858', LW * .8, r=6)
    rect(c, 1410, 175, 1530, 240, '#FFF2B0' if lit else '#2D3A46', LW * .8)
    for mx in (1446, 1494): line(c, mx, 175, mx, 240, 4, '#24303C')
    poly(c, [(1384, 175), (1470, 112), (1556, 175)], '#8E3539', LW)
    line(c, 1470, 112, 1470, 82, LW * .8)
    # keeper's cottage at base
    rect(c, 1595, 650, 1875, 770, '#DFD2B8', LW)
    poly(c, [(1572, 650), (1735, 575), (1898, 650)], '#7D4648', LW)
    rect(c, 1635, 682, 1705, 734, '#FFE294' if time != 'day' else '#BFE3F2', LW * .7)
    rect(c, 1768, 680, 1824, 770, '#5A4234', LW * .7)
    # foreground coastal road & low rail
    for rx in range(-300, 980, 140): line(c, rx, 812, rx, 882, 10, '#4E433A')
    line(c, -400, 824, 960, 824, 9, '#5E5044')
    c.drawRect(skia.Rect(-900, 875, W + 900, H + 600), fp('#54524E' if time != 'day' else '#9C9482'))
    line(c, -900, 875, W + 900, 875, LW)
    for rx, ry, rw in ((120, 930, 90), (480, 960, 110), (940, 935, 85), (1380, 950, 120)):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(rx, ry, rx + rw, ry + 20), 8, 8), fp('#6B6862' if time != 'day' else '#B4AB98'))
    lights = [('pool', 640, 740, 740, .82), ('pool', 1670, 708, 360, .75)]
    bulbs = [(1670, 708, 220, '#FFD98A', 48)] if time != 'day' else []
    if lit:
        lights.append(('pool', 1470, 210, 620, .95))
        bulbs.append((1470, 210, 320, '#FFF0B4', 110))
    return dict(floor=1010, ambient=AMBIENT[time], lights=lights, bulbs=bulbs, spots=[(420, 1010), (780, 1010), (1120, 1010)],
                anchors={'lookout': (680, 1010), 'cottage_door': (1796, 770)})


def set_coast(c, o):
    """Open sea promenade; supports storm=True for stormy flashback with broken pier and tilted postbox."""
    time = o.get('time', 'dusk'); storm = bool(o.get('storm', False))
    if storm:
        c.drawRect(skia.Rect(-900, -1500, W + 900, H + 1500), sp(linear(0, 0, 0, 720, [hx('#182334'), hx('#3B4E64')])))
        for cx, cy, cs in ((340, 170, 1.8), (940, 140, 2.0), (1540, 190, 1.7)): cloud(c, cx, cy, cs, '#222F42', 240)
    else:
        sky(c, time, 680)
        if time == 'night': stars(c); moon(c, 1480, 160, 42)
        elif time == 'day': sun(c, 1520, 160, 56); cloud(c, 520, 210, 1.1, '#FFFFFF', 230)
        else: cloud(c, 620, 220, 1.2, '#E58A7A', 210); cloud(c, 1380, 280, .9, '#D8847B', 190)
    # distant island silhouette
    poly(c, [(1260, 620), (1440, 540), (1680, 565), (1860, 620)], '#2E4054' if (storm or time != 'day') else '#8BA5B6', 0)
    # sea
    sea = ('#1E3446', '#142434') if storm else ('#243E5C', '#182C46') if time == 'night' else ('#446884', '#2F4D68') if time == 'dusk' else ('#64A2C2', '#447F9F')
    c.drawRect(skia.Rect(-900, 620, W + 900, 880), sp(linear(0, 620, 0, 880, [hx(sea[0]), hx(sea[1])])))
    line(c, -900, 620, W + 900, 620, LW)
    for yy in (675, 735, 795):
        line(c, -500, yy, W + 500, yy, 5 if storm else 4, '#8BB4C4', 125)
    if storm:
        # broken wooden bridge / pier swept by waves
        poly(c, [(-200, 710), (740, 720), (720, 770), (-200, 780)], '#4C3A30', LW)
        poly(c, [(980, 755), (1760, 735), (1760, 785), (960, 805)], '#4C3A30', LW)
        for px in (120, 440, 680, 1080, 1380): line(c, px, 760, px + 14, 920, 14, '#3D2E26')
        # tilted red postbox swept toward the water
        c.save(); c.translate(1480, 805); c.rotate(28)
        rect(c, -46, -110, 46, 85, '#B8343C', LW * .8, r=16)
        rect(c, -58, -120, 58, -96, '#D04A4E', LW * .7, r=8)
        rect(c, -32, -68, 32, -52, '#242028', LW * .5)
        c.restore()
        # heavy slanted rain
        for xx in range(-300, W + 600, 70):
            line(c, xx, -100, xx - 260, 980, 3.5, '#B4CEDC', 115)
        c.drawRect(skia.Rect(-900, 880, W + 900, H + 600), fp('#3F444A'))
        line(c, -900, 880, W + 900, 880, LW)
        return dict(floor=1010, ambient='#586B86', lights=[('pool', 960, 540, 960, .65)], bulbs=[], spots=[(560, 1010), (1180, 1010)],
                    anchors={'rail': (960, 782), 'walkway': (960, 1010)})
    # peaceful coastal promenade
    for rx in range(-300, W + 400, 160): line(c, rx, 770, rx, 860, 10, '#4E443B')
    line(c, -400, 782, W + 400, 782, 10, '#625448')
    line(c, -400, 822, W + 400, 822, 6, '#625448')
    c.drawRect(skia.Rect(-900, 855, W + 900, H + 600), fp('#585858' if time != 'day' else '#A8A090'))
    line(c, -900, 855, W + 900, 855, LW)
    for row in range(4):
        yy = 885 + row * 48
        for kx in range(-4, 24):
            xx = kx * 110 + (row % 2) * 55 - 80
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx, yy, xx + 92, yy + 28), 8, 8), fp('#66676A' if time != 'day' else '#BCB4A4', 120))
    street_lamp(c, 360, 858, 320); cone = cone_path(360, 300, 80, 680, 760, lean=90)
    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('path', cone, .86, 24), ('pool', 960, 640, 760, .75)],
                bulbs=[(360, 290, 140, '#FFF0B4', 140)] if time != 'day' else [],
                spots=[(560, 1010), (960, 1010), (1320, 1010)],
                anchors={'rail': (960, 782), 'walkway': (960, 1010)})


def set_workshop(c, o):
    """Craftsman / watchmaker interior with workbench, tools, window and wooden drawer cabinet."""
    time = o.get('time', 'dusk')
    wall = '#B9A489' if time == 'day' else '#68594A'
    c.drawRect(skia.Rect(-900, -600, W + 900, 825), fp(wall))
    for x in range(-400, 2400, 140): line(c, x, -200, x, 825, 3, shade(wall, .9))
    c.drawRect(skia.Rect(-900, 710, W + 900, 825), fp('#5E4634')); line(c, -900, 710, W + 900, 710, LW)
    c.drawRect(skia.Rect(-900, 825, W + 900, H + 600), fp('#7B634B'))
    for x in range(-600, 2600, 170): line(c, x, 825, x - 210, H + 300, 3, '#634E3A')
    line(c, -900, 825, W + 900, 825, LW)
    win = window(c, 110, 130, 560, 520, time, frame='#4E3A2B', seed=o.get('seed', 13), curtains=None)
    # tool pegboard & hanging wall clocks
    rect(c, 640, 210, 1000, 440, '#775F48', LW, r=8)
    for cx, cr in ((730, 46), (865, 38), (945, 28)):
        circ(c, cx, 300, cr, '#E7D8B6', LW * .65); line(c, cx, 300, cx, 300 - cr * .6, 4); line(c, cx, 300, cx + cr * .45, 300 + 6, 4)
    for tx in (690, 740, 790, 840): line(c, tx, 370, tx, 422, 6, '#3B342E')
    # overhead warm lamp (hung cleanly between window and cabinet)
    line(c, 820, -140, 820, 115, 7, '#342D2A'); poly(c, [(745, 115), (895, 115), (868, 178), (772, 178)], '#C89B42', LW)
    # 3-drawer wooden cabinet on right
    rect(c, 1120, 480, 1640, 935, '#7A5238', LW); rect(c, 1100, 460, 1660, 490, '#9E734D', LW)
    for yy in (512, 638, 764):
        rect(c, 1150, yy, 1610, yy + 106, '#966C49', LW * .75)
        circ(c, 1380, yy + 53, 10, '#D4B06A', LW * .55)

    def _draw_workshop_bench(oc):
        rect(oc, 125, 690, 160, 980, '#6B452E', LW * .8); rect(oc, 685, 690, 720, 980, '#6B452E', LW * .8)
        rect(oc, 90, 645, 760, 690, '#8A5B3C', LW)
        oc.drawRect(skia.Rect(100, 650, 750, 660), fp('#AE7954', 175))
        rect(oc, 170, 598, 390, 645, '#6C735B', LW * .6)
        circ(oc, 265, 588, 52, '#C8AE74', LW * .7); circ(oc, 265, 588, 38, '#F2E5C6', LW * .5); line(oc, 265, 588, 282, 566, 3.5)
        circ(oc, 610, 592, 26, '#A4B5AE', LW * .6); line(oc, 630, 612, 665, 642, 8, '#4E3E30')

    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('path', win, .72, 12), ('pool', 820, 380, 660, .92), ('pool', 1360, 680, 640, .8)],
                bulbs=[(820, 168, 340, '#FFD98A', 75)] if time != 'day' else [],
                spots=[(760, 1010), (1050, 1010)],
                anchors={'bench': (430, 645), 'bench_back': (430, 855), 'cabinet': (1380, 480), 'drawer': (1380, 825), 'window': (335, 325), 'floor_center': (920, 1010)},
                occluders=[(955.0, _draw_workshop_bench)])


def set_post_counter(c, o):
    """Post office / service counter interior with wall map and parcel pigeonholes."""
    time = o.get('time', 'day')
    wall = '#C4CBB8' if time == 'day' else '#44544D'
    c.drawRect(skia.Rect(-900, -600, W + 900, 830), fp(wall))
    for x in range(-400, 2400, 160): line(c, x, -200, x, 830, 3, shade(wall, .91))
    c.drawRect(skia.Rect(-900, 700, W + 900, 830), fp('#6E4E37')); line(c, -900, 700, W + 900, 700, LW)
    c.drawRect(skia.Rect(-900, 830, W + 900, H + 600), fp('#8C745B'))
    for x in range(-500, 2500, 180): line(c, x, 830, x - 180, H + 300, 3, '#725D48')
    line(c, -900, 830, W + 900, 830, LW)
    # vintage wall map on left
    rect(c, 165, 145, 895, 565, '#6A472F', LW, r=8); rect(c, 195, 175, 865, 535, '#89AFC0', LW * .6)
    poly(c, [(220, 230), (410, 210), (500, 340), (350, 470), (220, 410)], '#C7BC9A', LW * .5)
    poly(c, [(580, 210), (810, 240), (835, 420), (650, 480), (560, 340)], '#C7BC9A', LW * .5)
    for dx in range(0, 260, 32): circ(c, 390 + dx, 340 - 28 * math.sin(dx / 85), 5, RED, 0)
    # pigeonhole mail shelves on right
    def_sign = {'vi': 'BƯU ĐIỆN', 'fr': 'LA POSTE', 'de': 'POST'}.get(LANG, 'POST OFFICE')
    sign = o.get('sign', def_sign)
    rect(c, 1080, 155, 1770, 235, '#3E4C52', LW, r=8)
    label(c, sign, 1425, 214, fit_size(sign, 48, 620), CREAM, align='center', skew=0)
    rect(c, 1080, 250, 1770, 565, '#7A543A', LW)
    for row in range(3):
        for col_i in range(4):
            px, py = 1104 + col_i * 162, 272 + row * 94
            rect(c, px, py, px + 144, py + 76, '#5A3D29', LW * .45)
            if (row + col_i) % 2 == 0:
                rect(c, px + 16, py + 36, px + 124, py + 72, '#EADEC0', LW * .4)
    # pendant lamp (cleanly above the sign: y <= 126 < 155)
    line(c, 1425, -140, 1425, 72, 7, '#342D2A'); poly(c, [(1355, 72), (1495, 72), (1470, 126), (1380, 126)], '#D4A84E', LW * .8)

    def _draw_post_counter_fg(oc):
        rect(oc, 950, 805, 1840, 1020, '#724D34', LW)
        oc.drawRect(skia.Rect(954, 809, 1836, 823), fp('#4C3120', 150))
        for gx in (1160, 1420, 1680): line(oc, gx, 805, gx, 1020, 4, '#5A3C28')
        rect(oc, 920, 755, 1870, 805, '#A0704A', LW)
        oc.drawRect(skia.Rect(930, 760, 1860, 770), fp('#C28D62', 175))

    return dict(floor=1015, ambient=AMBIENT[time],
                lights=[('pool', 620, 420, 680, .82), ('pool', 1360, 480, 740, .92)],
                bulbs=[(1425, 118, 320, '#FFF0B4', 60)] if time != 'day' else [],
                spots=[(640, 1015), (1260, 1015)],
                anchors={'counter': (1260, 755), 'counter_back': (1360, 895), 'map_wall': (530, 355), 'shelves': (1425, 365), 'floor_center': (760, 1015)},
                occluders=[(950.0, _draw_post_counter_fg)],
                signs=[(1080.0, 155.0, 1770.0, 235.0)],
                fixtures=[(1355.0, -140.0, 1495.0, 126.0)])


def set_station_room(c, o):
    """Mountain train station mail room with snow-track window, sorting desk and wooden bench."""
    time = o.get('time', 'night')
    wall = '#8D9AA3' if time == 'day' else '#3B4A58'
    c.drawRect(skia.Rect(-900, -600, W + 900, 830), fp(wall))
    c.drawRect(skia.Rect(-900, 720, W + 900, 830), fp('#4C3D34')); line(c, -900, 720, W + 900, 720, LW)
    c.drawRect(skia.Rect(-900, 830, W + 900, H + 600), fp('#66584B'))
    for x in range(-500, 2500, 160): line(c, x, 830, x - 190, H + 300, 3, '#52463B')
    line(c, -900, 830, W + 900, 830, LW)
    # wide snow-tracks window on right
    x0, y0, x1, y1 = 1040, 140, 1810, 570
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    sky(c, time, y1, x0, x1)
    if time == 'night': stars(c); moon(c, 1680, 220, 30)
    poly(c, [(x0, 430), (1220, 260), (1440, 390), (1640, 240), (x1, 410), (x1, y1), (x0, y1)], '#B7C4CE' if time == 'day' else '#4A5E73', 0)
    c.drawRect(skia.Rect(x0, 415, x1, y1), fp('#DDE5EC' if time == 'day' else '#8EA0B2'))
    # receding railway tracks disappearing into snow
    line(c, 1180, y1, 1430, 420, 6, '#38444F'); line(c, 1520, y1, 1465, 420, 6, '#38444F')
    for k in range(6):
        f = k / 5.0; ty = lerp(y1 - 15, 435, f)
        line(c, lerp(1160, 1425, f), ty, lerp(1540, 1470, f), ty, 4, '#4C5A66')
    # snowflakes
    r = random.Random(19)
    for _ in range(38): c.drawCircle(r.uniform(x0 + 10, x1 - 10), r.uniform(y0 + 10, y1 - 10), r.uniform(2.5, 5.5), fp('#FFFFFF', 190))
    c.restore()
    c.drawRect(skia.Rect(x0, y0, x1, y1), ink(LW, '#3C322C'))
    line(c, (x0 + x1) / 2, y0, (x0 + x1) / 2, y1, LW * .8, '#3C322C')
    line(c, x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, LW * .6, '#3C322C')
    win = skia.Path(); win.addRect(skia.Rect(x0, y0, x1, y1))
    # mail sorting cubbies on left
    rect(c, 140, 280, 820, 560, '#6B4A34', LW)
    for row in range(2):
        for col_i in range(4):
            px, py = 166 + col_i * 158, 308 + row * 116
            rect(c, px, py, px + 140, py + 92, '#4E3525', LW * .5)
            rect(c, px + 14, py + 52, px + 122, py + 86, '#EADDC0', LW * .4)
    # wooden bench in center-right
    rect(c, 840, 890, 1260, 932, '#8A5C3B', LW * .85)
    for bx in (880, 1210): rect(c, bx, 932, bx + 24, 1010, '#68442C', LW * .6)

    def _draw_station_desk(oc):
        rect(oc, 160, 790, 194, 1005, '#6B452E', LW * .7); rect(oc, 775, 790, 810, 1005, '#6B452E', LW * .7)
        rect(oc, 120, 745, 850, 790, '#8E5E3D', LW)
        oc.drawRect(skia.Rect(130, 750, 840, 759), fp('#B27D56', 175))
        banker_lamp(oc, 730, 745)

    return dict(floor=1010, ambient=AMBIENT[time],
                lights=[('pool', 730, 680, 620, .92), ('path', win, .78, 12), ('pool', 1050, 620, 560, .7)],
                bulbs=[(730, 660, 320, '#FFD98A', 75)] if time != 'day' else [],
                spots=[(640, 1010), (1180, 1010)],
                anchors={'desk': (490, 745), 'desk_back': (490, 880), 'window': (1425, 355), 'bench': (1050, 890), 'floor_center': (960, 1010)},
                occluders=[(955.0, _draw_station_desk)])


def set_keeper_house(c, o):
    """Coastal keeper's cottage interior with sea-view window, wooden repair table and chair."""
    time = o.get('time', 'night')
    wall = '#B9A185' if time == 'day' else '#4B3E36'
    c.drawRect(skia.Rect(-900, -600, W + 900, 835), fp(wall))
    for y in range(-200, 840, 96): line(c, -900, y, W + 900, y, 3, shade(wall, .88))
    c.drawRect(skia.Rect(-900, 835, W + 900, H + 600), fp('#745740'))
    for x in range(-500, 2500, 170): line(c, x, 835, x - 190, H + 300, 3, '#5C4432')
    line(c, -900, 835, W + 900, 835, LW)
    # sea-view window on right (ocean horizon, no city skyscrapers)
    x0, y0, x1, y1 = 1160, 145, 1735, 555
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    sky(c, time, 420, x0, x1)
    if time == 'night': stars(c); moon(c, 1300, 225, 32)
    elif time == 'day': sun(c, 1590, 225, 38)
    c.drawRect(skia.Rect(x0, 405, x1, y1), fp('#203854' if time == 'night' else '#3B5C78' if time == 'dusk' else '#5B98B8'))
    for wy in (442, 482, 522): line(c, x0, wy, x1, wy, 3.5, '#8EB6C6', 120)
    c.restore()
    c.drawRect(skia.Rect(x0, y0, x1, y1), ink(LW, '#3D2E25'))
    line(c, (x0 + x1) / 2, y0, (x0 + x1) / 2, y1, LW * .75, '#3D2E25')
    line(c, x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, LW * .6, '#3D2E25')
    win = skia.Path(); win.addRect(skia.Rect(x0, y0, x1, y1))
    # rustic shelf on left
    rect(c, 150, 360, 560, 388, '#6B4830', LW * .8)
    rect(c, 200, 255, 290, 360, '#E8DCC0', LW * .6); rect(c, 340, 290, 415, 360, '#8BAAB5', LW * .6, r=10)
    # wooden chair near table
    rect(c, 695, 710, 725, 995, '#6C4932', LW * .75); rect(c, 695, 885, 865, 918, '#8A5D3E', LW * .75); rect(c, 835, 918, 862, 1005, '#6C4932', LW * .7)

    def _draw_keeper_table(oc):
        rect(oc, 960, 798, 996, 1010, '#6B452E', LW * .75); rect(oc, 1485, 798, 1520, 1010, '#6B452E', LW * .75)
        rect(oc, 920, 755, 1560, 798, '#8E5E3E', LW)
        oc.drawRect(skia.Rect(930, 760, 1550, 769), fp('#B37E58', 175))
        line(oc, 1465, 755, 1465, 625, 10, '#3D342E'); poly(oc, [(1415, 625), (1515, 625), (1492, 555), (1438, 555)], '#F8E7B4', LW * .8)

    return dict(floor=1015, ambient=AMBIENT[time],
                lights=[('pool', 1465, 610, 620, .95), ('pool', 980, 680, 640, .82), ('path', win, .72, 12)],
                bulbs=[(1465, 595, 340, '#FFD98A', 85)] if time != 'day' else [],
                spots=[(600, 1015), (960, 1015)],
                anchors={'table': (1180, 755), 'table_back': (1240, 885), 'chair': (770, 885), 'window': (1445, 355), 'floor_center': (620, 1015)},
                occluders=[(955.0, _draw_keeper_table)])


def set_convenience_store(c, o):
    """24H urban convenience store with panoramic glass storefront, cooler fridge, shelves, and glass_state."""
    time = o.get('time', 'night'); seed = o.get('seed', 24)
    glass_state = str(o.get('glass_state') or 'clean').lower()
    sign_txt = o.get('sign', '24H TIỆN LỢI')

    # Back/side tiled interior wall & bright linoleum floor
    wall_col = '#E6E9EC' if time == 'day' else '#273142'
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall_col))
    # Overhead red-orange convenience store fascia banner
    rect(c, -200, -40, W + 200, 122, '#C9382B', LW)
    c.drawRect(skia.Rect(-200, 96, W + 200, 118), fp('#F29F3D'))
    label(c, sign_txt, 660, 82, fit_size(sign_txt, 58, 960), '#FFFFFF', align='center', stroke=4, stroke_col='#421210')

    # Panoramic storefront glass cutout (x=110..1210, y=145..760)
    gx0, gy0, gx1, gy1 = 110.0, 145.0, 1210.0, 760.0
    clear_p = skia.Paint(BlendMode=skia.BlendMode.kClear)
    c.drawRect(skia.Rect(gx0, gy0, gx1, gy1), clear_p)
    # Glass reflection sheen or taped cardboard or cracks
    if glass_state == 'taped':
        for bx in (150, 440, 730, 980):
            rect(c, bx, 210, bx + 225, 710, '#8E6B47', LW * 0.7, r=6)
            line(c, bx - 10, 250, bx + 60, 230, 10, '#C8BA98')
            line(c, bx + 165, 670, bx + 235, 650, 10, '#C8BA98')
    else:
        sheen = skia.Path.Polygon([(gx0 + 40, gy0), (gx0 + 260, gy0), (gx0 + 90, gy1), (gx0, gy1)], True)
        c.drawPath(sheen, fp('#FFFFFF', 28))
        c.drawRect(skia.Rect(gx0, gy0, gx1, gy1), fp('#A8D8FF', 22 if time == 'day' else 18))
        if glass_state == 'cracked':
            for dx, dy in ((-140, 120), (160, 180), (-210, -80), (180, -110), (40, 260)):
                line(c, 740, 380, 740 + dx, 380 + dy, 3.5, '#DCEEFF', 195)
    # Storefront aluminum mullions (stroke only so far_fn street shows cleanly through glass)
    for mx in (gx0, 475, 845, gx1):
        line(c, mx, gy0, mx, gy1, 10, '#364152')
    c.drawRect(skia.Rect(gx0, gy0, gx1, gy1), ink(10, '#2B3442'))

    # Right-side illuminated drink cooler fridge
    rect(c, 1280, 165, 1820, 810, '#1B2A3B', LW, r=10)
    rect(c, 1306, 195, 1794, 740, '#B9E8FF' if time == 'day' else '#3B6E8C', LW * 0.7, r=6)
    bottle_cols = ('#E5484D', '#35A854', '#F5B82E', '#3A86FF', '#F26B3A')
    for row_i, sy in enumerate((295, 415, 535, 655)):
        line(c, 1310, sy, 1790, sy, 6, '#233547')
        for bi in range(8):
            bx = 1328 + bi * 56
            rect(c, bx, sy - 64, bx + 34, sy - 4, bottle_cols[(bi + row_i) % len(bottle_cols)], 3, r=6)

    # Tiled floor
    c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#D5DCE2' if time == 'day' else '#2F3847'))
    line(c, -900, 820, W + 900, 820, LW)
    for tx in range(-400, 2400, 220):
        line(c, tx, 820, tx - 180, H + 400, 3, '#9BA6B2' if time == 'day' else '#1E2531')

    # Ceiling fluorescent light bars
    for lx in (340, 960, 1520):
        rect(c, lx - 140, 124, lx + 140, 140, '#F5FBFF', 3, r=4)

    def _draw_store_far(fc):
        window_far(fc, gx0, gy0, gx1, gy1, time, seed=seed)

    def _draw_store_counter(oc):
        # Low checkout counter on left-center + instant noodle shelf on right
        rect(oc, 180, 815, 860, 1030, '#D9643A', LW, r=6)
        rect(oc, 160, 790, 880, 824, '#F4F6F8', LW)
        # POS cash register screen
        rect(oc, 260, 705, 410, 790, '#222834', LW * 0.7, r=6)
        rect(oc, 274, 718, 396, 772, '#4CD99B', 0, r=3)

    win_path = skia.Path(); win_path.addRect(skia.Rect(gx0, gy0, gx1, gy1))
    return dict(
        floor=1015, ambient=AMBIENT[time],
        lights=[('path', win_path, .78, 12), ('pool', 1550, 480, 560, .92), ('pool', 660, 320, 720, .88)],
        bulbs=[(1550, 460, 420, '#8EE2FF', 75), (660, 145, 520, '#E8F7FF', 70)],
        spots=[(520, 1015), (1050, 1015), (1400, 1015)],
        anchors={'counter': (560, 790), 'counter_back': (560, 900), 'cooler': (1550, 820), 'floor_center': (1020, 1015)},
        far_fn=_draw_store_far,
        occluders=[(960.0, _draw_store_counter)],
        indoor=True, windows=[(gx0, gy0, gx1, gy1)],
        signs=[(240.0, 0.0, 1080.0, 120.0)],
    )


def set_cybercafe(c, o):
    """Dark acoustic-foam 24H Vietnamese cybercafe with glowing PC monitors, RGB strips, and EXIT door."""
    time = o.get('time', 'night')
    # Dark charcoal acoustic panel wall
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp('#171B26'))
    for gx in range(-300, 2200, 140):
        for gy in range(0, 780, 140):
            rect(c, gx + 8, gy + 8, gx + 132, gy + 132, '#1E2332', 2, r=8, v='#10131C')

    # Framed COMBO poster on left wall
    rect(c, 110, 170, 450, 560, '#2B1822', LW, r=8)
    rect(c, 130, 190, 430, 540, '#3D1E2E', 3, r=4)
    label(c, 'COMBO ĐÊM', 280, 285, 42, '#FFE066', align='center')
    label(c, '22:00 - 06:00', 280, 345, 34, '#70E1FF', align='center')
    label(c, 'MÌ TRỨNG + STING', 280, 440, 28, '#FFFFFF', align='center')

    # Glowing green EXIT sign & steel door on right
    rect(c, 1460, 230, 1760, 820, '#252B3B', LW)
    rect(c, 1495, 275, 1725, 510, '#1B202D', 4)
    circ(c, 1510, 565, 12, '#A0AAB8', 3)
    rect(c, 1515, 130, 1705, 205, '#0F3D29', LW * 0.8, r=8)
    label(c, 'EXIT', 1610, 184, 46, '#3DFF9A', align='center', stroke=3, stroke_col='#072015')

    # Dark floor
    c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#141720'))
    line(c, -900, 820, W + 900, 820, LW)

    def _draw_pc_row(oc):
        # Long dark gaming desk with 3 glowing PC monitors
        rect(oc, 120, 790, 1380, 1020, '#1F2433', LW)
        rect(oc, 100, 765, 1400, 796, '#2D3448', LW)
        # RGB edge strip
        oc.drawRect(skia.Rect(110, 796, 1390, 804), fp('#38E8FF', 210))
        screen_cols = ('#28B8FF', '#8B5CF6', '#22D399')
        for idx, mx in enumerate((270, 680, 1090)):
            rect(oc, mx - 135, 575, mx + 135, 735, '#12151E', LW * 0.8, r=10)
            rect(oc, mx - 122, 588, mx + 122, 722, screen_cols[idx], 0, r=4)
            # Stand
            rect(oc, mx - 16, 735, mx + 16, 765, '#181C26', 3)
            # Energy drink can
            rect(oc, mx + 150, 725, mx + 178, 765, '#E53935', 3, r=4)

    return dict(
        floor=1015, ambient='#2C3658' if time != 'day' else None,
        lights=[('pool', 1610, 190, 480, .95), ('pool', 680, 660, 720, .88), ('pool', 1090, 660, 520, .82)],
        bulbs=[(1610, 170, 340, '#28FF9A', 95), (270, 650, 260, '#38C8FF', 65), (680, 650, 280, '#9B6BFF', 65), (1090, 650, 260, '#28FF9A', 60)],
        spots=[(520, 1015), (960, 1015), (1380, 1015)],
        anchors={'desk': (680, 765), 'desk_back': (680, 895), 'door': (1610, 820), 'floor_center': (960, 1015)},
        occluders=[(965.0, _draw_pc_row)],
        indoor=True, windows=[],
        signs=[(1515.0, 130.0, 1705.0, 205.0), (110.0, 170.0, 450.0, 560.0)],
    )


def set_classroom(c, o):
    """University classroom (Room 401) with dynamic chalkboard state, side window, WC doorway, and DOF foreground desks."""
    time = o.get('time', 'night'); seed = o.get('seed', 401)
    board_lines = o.get('board_lines') or ['ĐẾM NGƯỢC NGÀY 30', 'NƯỚC: 38 L · MÌ: 12 GÓI', 'NGÀY 19']
    wall = '#D4D0C2' if time == 'day' else '#3B424D'
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    # Lower dado wall
    c.drawRect(skia.Rect(-900, 660, W + 900, 820), fp('#A6A090' if time == 'day' else '#2B313B'))
    line(c, -900, 660, W + 900, 660, 4, '#242933')

    # Left-side tall classroom window (x=60..390, y=145..660)
    wx0, wy0, wx1, wy1 = 60.0, 145.0, 390.0, 660.0
    win = window(c, wx0, wy0, wx1, wy1, time, frame='#44352A', seed=seed, curtains=None, cutout=True)

    # Center green chalkboard with dynamic survival state
    rect(c, 500, 165, 1460, 620, '#6B4830', LW, r=8)
    rect(c, 524, 189, 1436, 596, '#1F4232', 4, r=4)
    # Chalk tray
    rect(c, 500, 616, 1460, 636, '#875B3D', 4)
    for idx, txt in enumerate(board_lines[:4]):
        sz = fit_size(str(txt), 52 if idx == 0 else 42, 860)
        col_txt = '#FFE88A' if idx == 0 else '#EFF6EE'
        label(c, str(txt), 980, 275 + idx * 82, sz, col_txt, align='center')

    # Right wall: analog clock & NỘI QUY poster + WC sign near far right
    wall_clock(c, 1650, 235)
    rect(c, 1555, 345, 1755, 575, '#EAE3D2', LW * 0.7, r=4)
    label(c, 'NỘI QUY', 1655, 405, 32, '#2B2B32', align='center')
    for ly in (445, 480, 515, 545):
        line(c, 1585, ly, 1725, ly, 4, '#6A655C')

    # Floor
    c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#8C877B' if time == 'day' else '#242830'))
    line(c, -900, 820, W + 900, 820, LW)

    def _draw_class_far(fc):
        window_far(fc, wx0, wy0, wx1, wy1, time, seed=seed)

    def _draw_class_fg(fgc):
        # Foreground student desk backs at bottom corners (softly blurred when DOF enabled)
        rect(fgc, -40, 895, 560, 1140, '#4E3423', LW, r=12)
        rect(fgc, 1360, 895, 1960, 1140, '#4E3423', LW, r=12)

    return dict(
        floor=1015, ambient=AMBIENT[time],
        lights=[('path', win, .82, 12), ('pool', 980, 420, 680, .86)],
        bulbs=[(980, 155, 460, '#FFF1CC', 65)],
        spots=[(640, 1015), (980, 1015), (1320, 1015)],
        anchors={'board': (980, 620), 'window': (225, 440), 'floor_center': (980, 1015)},
        far_fn=_draw_class_far,
        fg_fn=_draw_class_fg,
        indoor=True, windows=[(wx0, wy0, wx1, wy1)],
        signs=[(500.0, 165.0, 1460.0, 620.0)],
    )


def set_alley_door(c, o):
    """Rear urban alley at night/dusk with heavy steel back door, red alarm beacon, amber wall bulb, and starry sky."""
    time = o.get('time', 'night')
    sky(c, time)
    # Rear building brick/concrete facade + alley side wall
    wall_col = '#2E323D' if time != 'day' else '#8C8B84'
    c.drawRect(skia.Rect(140, 120, W - 140, 860), fp(wall_col))
    for gy in range(180, 850, 56):
        line(c, 140, gy, W - 140, gy, 2, shade(wall_col, 0.82))
    # Left & right dark alley perspective walls
    poly(c, [(-200, -100), (150, 120), (150, 860), (-200, 1080)], shade(wall_col, 0.65), LW)
    poly(c, [(W + 200, -100), (W - 150, 120), (W - 150, 860), (W + 200, 1080)], shade(wall_col, 0.65), LW)
    # Heavy steel rear door centered
    rect(c, 740, 310, 1180, 860, '#3C4654', LW, r=6)
    rect(c, 772, 345, 1148, 565, '#303946', 4, r=4)
    rect(c, 772, 600, 1148, 825, '#303946', 4, r=4)
    rect(c, 1105, 595, 1142, 632, '#B6C0CC', 3, r=4)  # steel handle
    # Warm amber wall sconce above door + red emergency alarm strobe
    circ(c, 960, 228, 22, '#FFE29A', 4)
    rect(c, 1220, 235, 1275, 295, '#B81D24', 4, r=10)
    circ(c, 1248, 265, 14, '#FF4D57', 0)
    # Utility pipes & metal trash bin on left
    for px in (250, 295):
        line(c, px, 120, px, 860, 12, '#4A5260')
    rect(c, 340, 695, 535, 865, '#2A4038', LW, r=8)
    rect(c, 326, 675, 549, 704, '#365248', LW, r=6)
    # Wet asphalt alley ground
    c.drawRect(skia.Rect(-900, 860, W + 900, H + 600), fp('#1B202B' if time != 'day' else '#686D76'))
    line(c, -900, 860, W + 900, 860, LW)
    return dict(
        floor=1015, ambient='#202840' if time != 'day' else None,
        lights=[('pool', 960, 240, 680, .95), ('pool', 1248, 270, 340, .82)],
        bulbs=[(960, 228, 420, '#FFB84D', 105), (1248, 265, 260, '#FF3B47', 95)],
        spots=[(620, 1015), (960, 1015), (1300, 1015)],
        anchors={'door': (960, 860), 'floor_center': (960, 1015)},
        indoor=False,
    )


def set_gas_station(c, o):
    """Vietnamese urban 24H petrol station with iconic blue-orange canopy, illuminated fuel pumps, and night sky."""
    time = o.get('time', 'night'); seed = o.get('seed', 95)
    sign_txt = o.get('sign', 'CÂY XĂNG 24H')
    sky(c, time)
    # Distant urban skyline silhouette behind forecourt
    b_col = '#161D2E' if time != 'day' else '#8C9AB0'
    for bx, bw, bh in ((-60, 220, 320), (190, 180, 410), (410, 240, 270), (700, 190, 360), (960, 230, 300), (1260, 210, 390), (1520, 260, 330), (1800, 220, 380)):
        rect(c, bx, 740 - bh, bx + bw, 740, b_col, 3)
        if time != 'day':
            for wy in range(740 - bh + 28, 710, 46):
                for wx in range(bx + 24, bx + bw - 32, 42):
                    if (wx + wy) % 3 != 0:
                        c.drawRect(skia.Rect(wx, wy, wx + 18, wy + 22), fp('#FFD878', 150))
    # Asphalt forecourt
    c.drawRect(skia.Rect(-900, 740, W + 900, H + 600), fp('#232834' if time != 'day' else '#646A74'))
    line(c, -900, 740, W + 900, 740, LW)
    # Canopy columns
    for cx in (320, 1600):
        rect(c, cx - 28, 260, cx + 28, 860, '#DCE3EC', LW)
    # Iconic blue-orange canopy roof
    rect(c, 80, 90, W - 80, 260, '#0E4C92', LW, r=10)
    c.drawRect(skia.Rect(84, 212, W - 84, 256), fp('#F26B21'))
    label(c, sign_txt, W * 0.5, 182, fit_size(sign_txt, 62, 1200), '#FFFFFF', align='center', stroke=5, stroke_col='#08284E')
    # Recessed canopy LED strips
    for lx in (560, 960, 1360):
        rect(c, lx - 95, 260, lx + 95, 276, '#F2FAFF', 2, r=4)
    # Two illuminated fuel pump islands (A95 & DO)
    for px, fuel_lbl, accent in ((640, 'A95', '#F26B21'), (1280, 'DO', '#1F9D55')):
        rect(c, px - 130, 835, px + 130, 880, '#8E98A6', LW, r=12)  # concrete island
        rect(c, px - 72, 470, px + 72, 838, '#E8EEF4', LW, r=10)
        rect(c, px - 72, 470, px + 72, 536, accent, LW, r=8)
        label(c, fuel_lbl, px, 518, 36, '#FFFFFF', align='center')
        rect(c, px - 52, 560, px + 52, 645, '#13202E', 4, r=6)
        label(c, '00.00', px, 616, 30, '#3DFF9A', align='center')
        # Fuel hose curve
        hose = skia.Path(); hose.moveTo(px + 72, 595); hose.quadTo(px + 126, 700, px + 72, 770)
        c.drawPath(hose, ink(9, '#1A1E28'))
    return dict(
        floor=1015, ambient='#1E2A44' if time != 'day' else None,
        lights=[('pool', 640, 480, 560, .92), ('pool', 1280, 480, 560, .92), ('pool', 960, 290, 720, .88)],
        bulbs=[(560, 276, 360, '#E8F6FF', 80), (960, 276, 420, '#E8F6FF', 85), (1360, 276, 360, '#E8F6FF', 80)],
        spots=[(420, 1015), (960, 1015), (1500, 1015)],
        anchors={'pump_left': (640, 838), 'pump_right': (1280, 838), 'floor_center': (960, 1015)},
        indoor=False,
        signs=[(280.0, 90.0, 1640.0, 260.0)],
    )


def set_bunker(c, o):
    """Underground concrete nuclear/survival bunker with circular steel blast door, pipes, crates, and status panel."""
    # Raw concrete walls & ceiling structural ribs
    c.drawRect(skia.Rect(-900, -600, W + 900, 840), fp('#353B45'))
    for rx in (120, 520, 1400, 1800):
        rect(c, rx - 32, -100, rx + 32, 840, '#2A3039', 4)
    # Overhead industrial pipes
    for py, pcol in ((92, '#5E6875'), (138, '#7A4B38')):
        line(c, -200, py, W + 200, py, 18, pcol)
    # Heavy circular steel blast door centered
    circ(c, 960, 515, 295, '#4A5564', LW * 1.3)
    circ(c, 960, 515, 245, '#3A4350', 6)
    circ(c, 960, 515, 68, '#28303B', 6)
    for ang in range(0, 360, 60):
        rad = math.radians(ang)
        line(c, 960, 515, 960 + math.cos(rad) * 66, 515 + math.sin(rad) * 66, 9, '#C0CAD6')
    # Right status panel (O2 & Power)
    rect(c, 1465, 290, 1775, 560, '#18202B', LW, r=10)
    label(c, 'TẦNG -2', 1620, 355, 34, '#FFE26A', align='center')
    label(c, 'O2: 94%', 1620, 430, 38, '#3DFF9A', align='center')
    label(c, 'PIN: 62%', 1620, 500, 36, '#70E1FF', align='center')
    # Left stacked supply crates
    rect(c, 150, 665, 440, 845, '#685942', LW, r=6)
    rect(c, 195, 515, 415, 668, '#7B694E', LW, r=6)
    label(c, 'LƯƠNG THỰC', 305, 608, 28, '#F2E7CF', align='center')
    # Concrete floor
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp('#252A33'))
    line(c, -900, 840, W + 900, 840, LW)
    return dict(
        floor=1015, ambient='#222A3A',
        lights=[('pool', 960, 480, 660, .88), ('pool', 1620, 420, 360, .85)],
        bulbs=[(960, 175, 380, '#FFD485', 80), (1620, 425, 240, '#28FF9A', 65)],
        spots=[(580, 1015), (960, 1015), (1340, 1015)],
        anchors={'door': (960, 840), 'crates': (305, 515), 'floor_center': (960, 1015)},
        indoor=True, windows=[],
        signs=[(1465.0, 290.0, 1775.0, 560.0)],
    )


SETS = dict(corridor=set_corridor, studio=set_studio, downstairs=set_downstairs, guard=set_guard, bus=set_bus,
            lighthouse=set_lighthouse, coast=set_coast,
            workshop=set_workshop, post_counter=set_post_counter, station_room=set_station_room, keeper_house=set_keeper_house,
            convenience_store=set_convenience_store, cybercafe=set_cybercafe, classroom=set_classroom,
            alley_door=set_alley_door, gas_station=set_gas_station, bunker=set_bunker,
            office=set_office, home=set_home, street=set_street, skyline=set_skyline, board=set_board, table=set_table,
            sketch_ocean=set_sketch, sketch_space=set_sketch, sketch_lab=set_sketch,
            ocean=set_ocean, space=set_space,
            factory=set_factory, port=set_port, cafe=set_cafe, lab=set_lab, station=set_station,
            hospital=set_hospital, market=set_market, rooftop=set_rooftop,
            void=set_void, black=set_black, map=set_map)


def _with_depth(draw):
    """Add a quiet foreground plane while the static set is being cached."""
    def wrapped(c, o):
        info = draw(c, o)
        floor = info.get('floor')
        if floor is not None:
            night_scene = o.get('time', 'day') == 'night'
            color = (8, 13, 34) if night_scene else (44, 35, 29)
            y0 = floor - 165
            c.drawRect(skia.Rect(-900, y0, W + 900, H + 700),
                       sp(linear(0, y0, 0, H + 250,
                                 [C(color, 0), C(color, 12 if night_scene else 8), C(color, 39 if night_scene else 29)],
                                 [0, .4, 1])))
            # The wide corner shadows frame actors without covering the centre of the stage.
            c.drawOval(skia.Rect(-800, floor - 10, 370, floor + 180), fp(color, 24))
            c.drawOval(skia.Rect(W - 370, floor - 10, W + 800, floor + 180), fp(color, 24))
        return info
    return wrapped


for _name in tuple(SETS):
    if _name not in {'board', 'table', 'void', 'black', 'map', 'sketch_ocean', 'sketch_space', 'sketch_lab'}:
        SETS[_name] = _with_depth(SETS[_name])
