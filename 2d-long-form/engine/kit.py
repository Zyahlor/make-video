"""2D Long Form kit: helpers, lighting, grade, puppet characters.
Flat cel-shaded round-head puppets with one uniform ink line, navy night lighting,
bloom, vignette. Everything is drawn with skia-python."""
import math, os, random, unicodedata
import numpy as np, skia

W, H, FPS = 1920, 1080, 30  # design space: everything is drawn in 1920x1080 coordinates
RES = int(os.environ.get("RM_RES", "1080"))  # output height: 1080 (final) or 720 (2.25x faster)
OW, OH = (1280, 720) if RES == 720 else (1920, 1080)
OS = OW / W  # design -> output scale
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.environ.get("RM_FONTS", os.path.join(ROOT, "fonts")) + os.sep


def _font(name):
    tf = skia.Typeface.MakeFromFile(FD + name)
    if tf is None: raise SystemExit(f"font missing: {FD + name}")
    return tf


LANG = os.environ.get("RM_LANG", "en").lower()  # market language: en, vi, fr, de
if LANG == "vi":  # the original hand fonts have no Vietnamese glyphs; these OFL fonts do (same roles)
    FONT_HAND = _font("PatrickHand-Regular.ttf")
    KALAM = _font("Mali-Bold.ttf")
    MARKER = _font("SedgwickAveDisplay-Regular.ttf")
else:  # en, fr, de: the original fonts cover their accents
    FONT_HAND = _font("CaveatBrush-Regular.ttf")
    KALAM = _font("Kalam-Bold.ttf")
    MARKER = _font("PermanentMarker-Regular.ttf")
INK = (24, 22, 27); LW = 6.0
GOLD = '#F2C14E'; RED = '#C8242C'; LIME = '#B8F04A'; CREAM = '#FFF6DC'; SKY = '#7FC8F8'; PINK = '#FF6FA0'
NAMED = dict(lime=LIME, cream=CREAM, red=RED, gold=GOLD, sky=SKY, pink=PINK, white='#FFFFFF', green='#5FCB72', orange='#FF9A3C')


# ---------------------------------------------------------------- colour + easing
def C(rgb, a=255): return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(max(0, min(255, a))))
def hx(h, a=255):
    h = NAMED.get(h, h).lstrip('#'); return C((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)), a)
def col(v, a=255): return hx(v, a) if isinstance(v, str) else C(v, a)
def rgb(h):
    h = NAMED.get(h, h).lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
def shade(h, k):  # k<1 darker, k>1 lighter
    r, g, b = rgb(h)
    if k <= 1: r, g, b = r * k, g * k, b * k
    else: r, g, b = r + (255 - r) * (k - 1), g + (255 - g) * (k - 1), b + (255 - b) * (k - 1)
    return '#%02X%02X%02X' % (int(min(255, r)), int(min(255, g)), int(min(255, b)))
def radial(cx, cy, r, colors, pos=None): return skia.GradientShader.MakeRadial(center=(cx, cy), radius=r, colors=colors, positions=pos)
def linear(x0, y0, x1, y1, colors, pos=None): return skia.GradientShader.MakeLinear(points=[(x0, y0), (x1, y1)], colors=colors, positions=pos)
def ease(u): u = min(max(u, 0), 1); return 0.5 - 0.5 * math.cos(math.pi * u)
def ease_out(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3
def pop(u):  # 0 -> 1.15 -> 1
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return 1.15 * ease_out(u / 0.6) if u < 0.6 else 1.15 - 0.15 * ease((u - 0.6) / 0.4)
def back(u, k=1.9):  # snappy overshoot for pose changes
    u = min(max(u, 0.0), 1.0) - 1; return 1 + (k + 1) * u ** 3 + k * u ** 2
def lerp(a, b, k): return a + (b - a) * k
def K(t, t0, d): return min(max((t - t0) / d, 0.0), 1.0)
def blink(t, period=2.7, phase=0.0): return ((t + phase) % period) < 0.1


# ---------------------------------------------------------------- paints + shapes
def fp(v, a=255, blur=0, blend=None):
    p = skia.Paint(AntiAlias=True, Color=col(v, a))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend: p.setBlendMode(blend)
    return p
def sp(shader, blend=None, blur=0):
    p = skia.Paint(AntiAlias=True); p.setShader(shader)
    if blend: p.setBlendMode(blend)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def ink(w=LW, v=INK, a=255):
    p = skia.Paint(AntiAlias=True, Color=col(v, a)); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w)
    p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join); return p
def shape(c, path, fill, w=LW, v=INK):
    c.drawPath(path, fill if isinstance(fill, skia.Paint) else fp(fill))
    if w: c.drawPath(path, ink(w, v))
def rect(c, x0, y0, x1, y1, fill, w=LW, r=0, v=INK):
    p = skia.Path()
    if r: p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), r, r))
    else: p.addRect(skia.Rect(x0, y0, x1, y1))
    shape(c, p, fill, w, v); return p
def circ(c, x, y, r, fill, w=LW, v=INK): p = skia.Path(); p.addCircle(x, y, r); shape(c, p, fill, w, v); return p
def oval(c, x0, y0, x1, y1, fill, w=LW, v=INK): p = skia.Path(); p.addOval(skia.Rect(x0, y0, x1, y1)); shape(c, p, fill, w, v); return p
def line(c, x0, y0, x1, y1, w=LW, v=INK, a=255): c.drawLine(x0, y0, x1, y1, ink(w, v, a))
def poly(c, pts, fill, w=LW, v=INK):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    p.close(); shape(c, p, fill, w, v); return p
def text_w(s, size, font=None): return skia.Font(font or KALAM, size).measureText(unicodedata.normalize("NFC", s))
def label(c, s, x, y, size, color, font=None, align='left', stroke=0, stroke_col=INK, skew=-0.16, alpha=1.0, rot=0.0):
    s = unicodedata.normalize("NFC", s)  # precomposed accents (Vietnamese, French, German)
    f = skia.Font(font or KALAM, size); w = f.measureText(s)
    ox = -w / 2 if align == 'center' else -w if align == 'right' else 0
    c.save(); c.translate(x, y); c.rotate(rot); c.skew(skew, 0)
    if stroke: c.drawString(s, ox, 0, f, ink(stroke, stroke_col, 255 * alpha))
    c.drawString(s, ox, 0, f, fp(color, 255 * alpha)); c.restore(); return w
def fit_size(s, size, max_w, font=None):
    w = text_w(s, size, font); return size if w <= max_w else size * max_w / w
def wrap(s, size, max_w, font=None):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if cur and text_w(t, size, font) > max_w: lines.append(cur); cur = w_
        else: cur = t
    if cur: lines.append(cur)
    return lines


# ---------------------------------------------------------------- lighting + grade
def night(c, lights, ambient='#4C5CA0'):
    """Multiply darkness over everything drawn so far, with soft holes for lights.
    lights: ('pool',x,y,r,a) | ('oval',x,y,rx,ry,a) | ('path',skia.Path,a,blur)"""
    p = skia.Paint(); p.setBlendMode(skia.BlendMode.kMultiply); c.saveLayer(None, p); c.drawPaint(fp(ambient))
    for L in lights:
        if L[0] == 'pool':
            _, x, y, r, a = L
            c.drawCircle(x, y, r, sp(radial(x, y, r, [C((0, 0, 0), 255 * a), C((0, 0, 0), 255 * a * .75), C((0, 0, 0), 0)], [0, .5, 1]), blend=skia.BlendMode.kDstOut))
        elif L[0] == 'oval':
            _, x, y, rx, ry, a = L; c.save(); c.translate(x, y); c.scale(1, ry / rx)
            c.drawCircle(0, 0, rx, sp(radial(0, 0, rx, [C((0, 0, 0), 255 * a), C((0, 0, 0), 255 * a * .7), C((0, 0, 0), 0)], [0, .55, 1]), blend=skia.BlendMode.kDstOut)); c.restore()
        else:
            _, path, a, blur = L; c.drawPath(path, fp((0, 0, 0), 255 * a, blur=blur, blend=skia.BlendMode.kDstOut))
    c.restore()
def add_light(c, x, y, r, v, a):
    c.drawCircle(x, y, r, sp(radial(x, y, r, [col(v, a), col(v, a * .4), col(v, 0)], [0, .5, 1]), blend=skia.BlendMode.kPlus))
def cone_path(x, y, top_w, bot_w, length, lean=0):
    p = skia.Path(); p.moveTo(x - top_w / 2, y); p.lineTo(x + top_w / 2, y); p.lineTo(x + lean + bot_w / 2, y + length); p.lineTo(x + lean - bot_w / 2, y + length); p.close(); return p
def blur_begin(c, sigma):  # depth blur for everything until c.restore()
    p = skia.Paint(); p.setImageFilter(skia.ImageFilters.Blur(sigma, sigma)); c.saveLayer(None, p)
def vignette(c, strength=0.64, inner=.42):
    if strength <= 0: return
    c.drawRect(skia.Rect(0, 0, W, H), sp(radial(W / 2, H / 2, W * .74, [C((0, 0, 0), 0), C((0, 0, 0), 0), C((2, 3, 12), 255 * strength)], [0, inner, 1])))
def _sat(s, contrast, lift):
    lr, lg, lb = 0.2126, 0.7152, 0.0722
    m = [lr * (1 - s) + s, lg * (1 - s), lb * (1 - s), lr * (1 - s), lg * (1 - s) + s, lb * (1 - s), lr * (1 - s), lg * (1 - s), lb * (1 - s) + s]
    out = []
    for r in range(3): out += [m[r * 3 + i] * contrast for i in range(3)] + [0, lift]
    return out + [0, 0, 0, 1, 0]
# ---------------------------------------------------------------- frame buffers + numpy post (fast on every platform)
# Full-screen gradients, blend modes and colour filters are very slow in CPU skia on some builds, so every
# full-frame pass (lighting multiply, glow add, grade, bloom, vignette, whip blur) runs in numpy instead.
# Surfaces are premultiplied native-format (N32) numpy buffers: drawing is zero-copy and image blits stay fast.
N32 = skia.kN32_ColorType
BGR = N32 == skia.kBGRA_8888_ColorType
PIX_FMT = 'bgra' if BGR else 'rgba'
LUM = np.array([0.0722, 0.7152, 0.2126] if BGR else [0.2126, 0.7152, 0.0722], np.float32)
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear)


def np_surface(w=None, h=None):
    w = OW if w is None else w; h = OH if h is None else h
    a = np.zeros((h, w, 4), np.uint8); return a, skia.Surface(a, colorType=N32, alphaType=skia.kPremul_AlphaType)


def np_image(a): return skia.Image.fromarray(np.ascontiguousarray(a), colorType=N32, alphaType=skia.kPremul_AlphaType)


def multiply_into(buf, m):
    x = buf[..., :3].astype(np.uint16); x *= m[..., :3]; x += 127; x //= 255; buf[..., :3] = x


def add_into(buf, g):
    x = buf[..., :3].astype(np.uint16); x += g[..., :3]; np.minimum(x, 255, out=x); buf[..., :3] = x


_VIG = {}


def _vig_map(strength, inner=.42):
    k = (round(strength, 3), inner)
    if k not in _VIG:
        yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32); r = np.hypot(xx - OW / 2, yy - OH / 2) / (OW * .74)
        _VIG[k] = (strength * np.clip((r - inner) / (1 - inner), 0, 1))[..., None].astype(np.float32)
    return _VIG[k]


VCOL = (np.array([12, 3, 2] if BGR else [2, 3, 12], np.float32) / 255)
_POST = {}


_LUT = {}


def _lut(contrast, lift):
    k = (contrast, lift)
    if k not in _LUT: _LUT[k] = np.clip((np.arange(256) / 255 * contrast + lift) * 255 + .5, 0, 255).astype(np.uint8)
    return _LUT[k]


def _vig16(strength):
    k = ('v16', round(strength, 3))
    if k not in _VIG: _VIG[k] = np.round((1 - _vig_map(strength)) * 256).astype(np.uint16)
    return _VIG[k]


def finish(buf, bloom=0.40, vig=0.64, contrast=0.97, lift=0.012):
    """Grade (contrast/lift LUT) + quarter-res bloom (screen blend) + vignette, in place, integer math (~90 ms at 1080p)."""
    from scipy.ndimage import gaussian_filter
    if 'small' not in _POST: _POST['small'] = np_surface(OW // 4, OH // 4); _POST['up'] = np_surface(OW, OH)
    if bloom > 0:
        sa, ss = _POST['small']; sc_ = ss.getCanvas(); sc_.save(); sc_.scale(.25, .25); sc_.drawImage(np_image(buf), 0, 0, LINEAR); sc_.restore()
        s = sa[..., :3].astype(np.float32) * (1.7 / 255) - .78; np.clip(s, 0, 1, out=s); s = gaussian_filter(s, (5 * OS, 5 * OS, 0))
        sa[..., :3] = (s * (255 * bloom)).astype(np.uint8); sa[..., 3] = 255
        ua, us = _POST['up']; uc = us.getCanvas(); uc.save(); uc.scale(4, 4); uc.drawImage(np_image(sa), 0, 0, LINEAR); uc.restore()
    x = _lut(contrast, lift)[buf[..., :3]].astype(np.uint16)
    if bloom > 0:
        b = ua[..., :3].astype(np.uint16); xb = x * b; xb += 255; xb >>= 8; x += b; x -= xb  # screen: x + b - x*b/255
    if vig > 0: x *= _vig16(vig); x >>= 8
    np.minimum(x, 255, out=x); buf[..., :3] = x


def hblur(buf, sig):
    """Fast horizontal motion blur for whip pans (box blur ~ gaussian sigma)."""
    k = max(1, int(sig * 1.2 * OS)); x = buf[..., :3].astype(np.float32); w = buf.shape[1]
    pad = np.concatenate([np.repeat(x[:, :1], k + 1, 1), x, np.repeat(x[:, -1:], k, 1)], 1)
    cs = np.cumsum(pad, axis=1); out = (cs[:, 2 * k + 1:] - cs[:, :-2 * k - 1]) / (2 * k + 1)
    buf[..., :3] = np.clip(out[:, :w], 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- puppet character
BODY_TOP, BODY_BOT, HEAD_R = -345, -128, 100
HEAD_CY = BODY_TOP - 74
SHOULDER = (-56, BODY_TOP + 54)
ARM = {  # left arm: (elbow, hand, show_hand); the right arm is mirrored
    'down': ((-90, -235), (-96, -168), True), 'pocket': ((-96, -232), (-70, -176), False),
    'hip': ((-128, -238), (-84, -190), True), 'present': ((-128, -306), (-208, -338), True),
    'gesture': ((-136, -262), (-152, -352), True), 'chin': ((-128, -262), (-62, -322), True),
    'hat': ((-140, -400), (-104, -482), True), 'hold': ((-96, -236), (-44, -214), True),
    'push': ((-120, -270), (-190, -262), True), 'up': ((-138, -392), (-150, -500), True),
    'shrug': ((-132, -246), (-184, -312), True), 'cross': ((-70, -236), (40, -262), True),
    'wave': ((-150, -330), (-176, -446), True), 'head': ((-150, -380), (-86, -470), True),
    'point': ((-150, -300), (-236, -306), True)}
POSES = dict(idle=('down', 'down'), present=('down', 'present'), explain=('gesture', 'down'), think=('down', 'chin'),
             pockets=('pocket', 'pocket'), celebrate=('up', 'up'), shrug=('shrug', 'shrug'), point=('down', 'point'),
             hips=('hip', 'hip'), hold=('hold', 'hold'), tiphat=('down', 'hat'), wave=('down', 'wave'), arms_crossed=('cross', 'cross'),
             facepalm=('down', 'head'), stressed=('head', 'head'), push=('down', 'push'), present_left=('present', 'down'))
EMOTIONS = {  # eyes, mouth, brow, brow_tilt, extras
    'neutral': ('dot', 'smile', 0.0, 0.0, {}),
    'calm': ('dot', 'gentle', 0.0, 0.0, {}),
    'happy': ('happy', 'grin', 0.35, 0.0, {'blush': True}),
    'smile': ('dot', 'smile', 0.25, 0.0, {'blush': True}),
    'smug': ('half', 'smirk', 0.85, 0.2, {}),
    'shocked': ('wide', 'gasp', 1.15, -0.35, {'shock': True}),
    'nervous': ('wide', 'wavy', 0.9, -0.85, {'sweat': True, 'blush': True}),
    'sad': ('sad', 'frown', -0.1, -1.0, {'tear': True}),
    'angry': ('angry', 'grit', 0.15, 1.15, {'vein': True}),
    'thinking': ('dot', 'hmm', 0.45, -0.35, {'pupil': -0.85, 'pupil_y': -0.7, 'asym_brow': True}),
    'excited': ('wide', 'grin', 1.0, 0.0, {'sparkle': True, 'blush': True}),
    'tired': ('half', 'frown', -0.25, -0.65, {'bags': True}),
    'confident': ('half', 'smirk', 0.55, 0.15, {}),
    'worried': ('wide', 'wavy', 0.85, -0.95, {'sweat': True}),
    'embarrassed': ('happy', 'wavy', 0.1, -0.85, {'sweat': True, 'blush': True}),
    'greedy': ('half', 'grin', 0.9, 0.4, {'sparkle': True}),
    'stressed': ('wide', 'grit', 0.85, -1.05, {'sweat': True, 'bags': True, 'tremble': True}),
    'confused': ('dot', 'wavy', 0.55, -0.45, {'asym_brow': True, 'pupil': 0.75}),
    'determined': ('angry', 'flat', 0.1, 0.85, {}),
    'scared': ('wide', 'gasp', 1.2, -1.0, {'sweat': True, 'tremble': True}),
    'crying': ('closed', 'frown', 0.0, -1.1, {'tear': True, 'blush': True}),
    'relieved': ('happy', 'smile', 0.2, -0.3, {'sweat': True, 'blush': True}),
}
SKINS = dict(light=('#F1CFA8', '#D6AE84'), fair=('#EBC79C', '#CFA677'), tan=('#E6BE8E', '#C99F70'),
             olive=('#C99C6E', '#A97E52'), brown=('#A8754D', '#8A5C38'), dark=('#7A4E32', '#603B24'))


def make_look(d):
    """Fill a cast look with defaults. Keys: skin (preset or hex), outfit suit|hoodie|tshirt|dress|sweater,
    color, shirt, tie, bowtie, hair slick|short|bun|long|curly|bald|none, hair_col, glasses, moustache,
    beard, hat fedora|cap|none, hat_col."""
    d = dict(d or {}); sk = d.get('skin', 'tan')
    if sk in SKINS:
        d.setdefault('skin_d', SKINS[sk][1]); d['skin'] = SKINS[sk][0]
    else:
        d['skin'] = sk; d.setdefault('skin_d', shade(sk, .84))
    d.setdefault('outfit', 'suit'); d.setdefault('color', d.get('suit', '#3B4660'))
    d['suit'] = d['color']; d.setdefault('suit_d', shade(d['color'], .74))
    d.setdefault('shirt', '#F4EFE2'); d.setdefault('tie', '#A8232B'); d.setdefault('hair', 'short')
    d.setdefault('hair_col', '#1C1B22'); d.setdefault('hat_col', '#2E2E38'); d.setdefault('hat_band', '#7E1C24')
    if d.get('hat') is True: d['hat'] = 'fedora'
    return d


def _arm(spec):  # 'name', ('from', 'to', k), or ((ex, ey), (hx, hy), show[, 'joint'])
    if isinstance(spec, str): return (*ARM[spec], 'curve')
    if len(spec) >= 3 and isinstance(spec[0], (tuple, list)):
        return spec[0], spec[1], spec[2], (spec[3] if len(spec) > 3 else 'curve')
    a, b, k = spec; k = back(k, 1.6); ea, ha, sa = ARM[a]; eb, hb, sb = ARM[b]
    return (lerp(ea[0], eb[0], k), lerp(ea[1], eb[1], k)), (lerp(ha[0], hb[0], k), lerp(ha[1], hb[1], k)), (sb if k > .5 else sa), 'curve'


def _hair_cap(c, R, face, colr, lw, fringe=-62):
    fs = face * 14; hp = skia.Path(); hp.moveTo(-R - 4, -14)
    hp.arcTo(skia.Rect(-R - 4, -R - 6, R + 4, R + 4), 188, 164, False)
    hp.cubicTo(R - 8, -44, 46 + fs, fringe - 8, fs, fringe); hp.cubicTo(-44 + fs, fringe + 4, -R + 6, -40, -R - 4, -14); hp.close()
    shape(c, hp, colr, lw); return hp


def draw_stick(c, x, y, s, spec, face=0, eyes='dot', mouth='smile', brow=0, brow_tilt=0,
               arms=('down', 'down'), tilt=0, bob=0, squash=0, legs=None, pupil=0, posture='stand', view='front', **kwargs):
    """Expressive ink-line figure; shares poses, walking and mouth cues with the original puppet."""
    lw = max(5.2, 4.0 / s); scarf = spec.get('scarf', '#D56842')
    drop = 64 if posture == 'sit' else 90 if posture == 'kneel' else 0
    d_dir = 1 if face >= 0 else -1
    c.save(); c.translate(x, y); c.scale(s, s); c.translate(0, -bob); c.scale(1 + squash * .4, 1 - squash)
    if not spec.get('hide_legs'):
        if posture == 'sit':
            for ox in (-14, 16):
                p = skia.Path(); p.moveTo(ox, BODY_BOT - 12 + drop); p.lineTo(ox + d_dir * 46, BODY_BOT - 12 + drop + 8); p.lineTo(ox + d_dir * 52, 0)
                c.drawPath(p, ink(lw * 1.2))
        elif posture == 'kneel':
            # Natural one-knee kneel facing d_dir: back knee rests on floor, front foot planted
            p1 = skia.Path(); p1.moveTo(-10 * d_dir, BODY_BOT - 12 + drop)
            p1.lineTo(-14 * d_dir, -4); p1.lineTo(-54 * d_dir, -4)
            c.drawPath(p1, ink(lw * 1.2))
            p2 = skia.Path(); p2.moveTo(16 * d_dir, BODY_BOT - 12 + drop)
            p2.lineTo(44 * d_dir, BODY_BOT + 18 + drop); p2.lineTo(42 * d_dir, 0)
            c.drawPath(p2, ink(lw * 1.2))
        else:
            for hx, fx, lift in (legs or ((-20, -28, 0), (20, 28, 0))):
                path = skia.Path(); path.moveTo(0, BODY_BOT - 12); path.quadTo(hx + fx * .35, -75, hx + fx, -lift)
                c.drawPath(path, ink(lw * 1.2))
    c.translate(0, drop)
    c.drawLine(0, BODY_TOP + 20, 0, BODY_BOT - 12, ink(lw * 1.3))
    for side, arm in ((-1, arms[0]), (1, arms[1])):
        if side == -1 and spec.get('hide_left_arm'): continue
        if side == 1 and spec.get('hide_right_arm'): continue
        e, h, show, _ = _arm(arm); m = 1 if side < 0 else -1
        ex, ey, hx, hy = e[0] * m, e[1], h[0] * m, h[1]
        path = skia.Path(); path.moveTo(0, BODY_TOP + 52); path.quadTo(ex, ey, hx, hy); c.drawPath(path, ink(lw * 1.15))
        if show: circ(c, hx, hy, 8, '#FFF9EB', lw * .7)
    # Scarf is a distinctive silhouette and can be recoloured per character.
    poly(c, [(-14, BODY_TOP + 3), (-85, BODY_TOP + 34), (-115, BODY_TOP + 13), (-28, BODY_TOP - 13)], scarf, lw * .65)
    poly(c, [(-12, BODY_TOP + 8), (-52, BODY_TOP + 62), (-82, BODY_TOP + 53), (-26, BODY_TOP - 7)], scarf, lw * .65)
    oval(c, -27, BODY_TOP - 22, 27, BODY_TOP + 18, scarf, lw * .7)
    c.save(); c.translate(0, HEAD_CY); c.rotate(tilt)
    circ(c, 0, 0, HEAD_R, '#FFF9EB', lw)
    if view != 'back':
        for x0 in (-30, 30):
            ex = x0 + face * 25
            if eyes == 'closed':
                p = skia.Path(); p.moveTo(ex - 10, -2); p.quadTo(ex, 7, ex + 10, -2); c.drawPath(p, ink(lw * .8))
            elif eyes == 'wide':
                oval(c, ex - 11, -14, ex + 11, 10, '#FFFFFF', lw * .6); c.drawCircle(ex + pupil * 3, -1, 4.5, fp(INK))
            else: c.drawOval(skia.Rect(ex - 5, -11, ex + 5, 7), fp(INK))
            c.drawLine(ex - 12, -28 - brow * 5 - brow_tilt * (5 if x0 < 0 else -5), ex + 12, -28 - brow * 5, ink(lw * .7))
        mx, my = face * 22, 37
        if mouth in ('open', 'o', 'mid'):
            w = 19 if mouth == 'open' else 10; h = 27 if mouth == 'open' else 14
            oval(c, mx - w, my - 5, mx + w, my + h, '#562830', lw * .65)
        else:
            p = skia.Path(); p.moveTo(mx - 18, my); p.quadTo(mx, my + (14 if mouth in ('smile', 'smirk') else 0), mx + 18, my); c.drawPath(p, ink(lw * .85))
        for sx in (-1, 1): c.drawOval(skia.Rect(sx * 57 - 11, 20, sx * 57 + 11, 29), fp('#E99172', 150))
    for x0, dx in ((-16, -24), (0, 0), (14, 27)):
        p = skia.Path(); p.moveTo(x0, -HEAD_R + 4); p.quadTo(x0 + dx * .4, -HEAD_R - 32, x0 + dx, -HEAD_R - 45); c.drawPath(p, ink(lw * .65))
    c.restore(); c.restore()


def _draw_shoe(c, cx, cy, d_dir, shoe_col, lw):
    """Grounded cel-shaded shoe with rounded toe cap, dark sole strip and crisp toe highlight."""
    c.save(); c.translate(cx, cy); c.scale(d_dir, 1)
    p = skia.Path()
    p.moveTo(-7, 6.5)
    p.lineTo(23.5, 6.5)
    p.cubicTo(27.5, 6.5, 27.5, -2.5, 21.0, -5.5)
    p.cubicTo(14.5, -8.5, 4.5, -9.0, -5.0, -8.0)
    p.cubicTo(-8.5, -7.5, -9.0, 2.5, -7, 6.5)
    p.close()
    c.drawPath(p, fp(shoe_col))
    c.save(); c.clipPath(p, doAntiAlias=True)
    # Dark grounded sole strip
    c.drawRect(skia.Rect(-10, 2.6, 29, 8.0), fp('#1B1920'))
    # Crisp cel highlight along upper toe cap
    hi = skia.Path(); hi.moveTo(4.0, -5.6); hi.quadTo(14.5, -6.2, 20.5, -2.4)
    c.drawPath(hi, ink(max(2.2, lw * .36), shade(shoe_col, 1.42), 205))
    c.restore()
    c.drawPath(p, ink(lw * .72))
    c.restore()


def _draw_hand(c, hx_, hy_, side, skin, skin_d, lw, light=-1):
    """Warm cel-shaded rounded mitten/palm with subtle thumb contour and hard underside shade."""
    c.save(); c.translate(hx_, hy_)
    palm = skia.Path(); palm.addOval(skia.Rect(-11.5, -12.5, 11.5, 12.5))
    thumb = skia.Path(); thumb.addCircle(-side * 9.5, -5.5, 6.2)
    hand = skia.Op(palm, thumb, skia.PathOp.kUnion_PathOp)
    c.drawPath(hand, fp(skin))
    c.save(); c.clipPath(hand, doAntiAlias=True)
    lit = skia.Path(hand); lit.offset(light * 4.2, -4.8)
    c.drawPath(skia.Op(hand, lit, skia.PathOp.kDifference_PathOp), fp(skin_d))
    hi = skia.Path(); hi.addArc(skia.Rect(-8.0, -9.5, 8.0, 6.5), 210 if light < 0 else 280, 55)
    c.drawPath(hi, ink(max(2.0, lw * .32), shade(skin, 1.15), 175))
    c.restore()
    c.drawPath(hand, ink(lw * .8))
    # Subtle thumb-base crease inside palm
    cr = skia.Path()
    cr.moveTo(-side * 5.8, -1.2); cr.quadTo(-side * 2.4, -3.5, -side * 1.4, -6.2)
    c.drawPath(cr, ink(max(1.8, lw * .38)))
    c.restore()


def draw_minimal_glow(c, x, y, s, spec, face=0.0, eyes='dot', mouth='smile', brow=0.0, brow_tilt=0.0,
                      arms=('down', 'down'), tilt=0.0, bob=0.0, squash=0.0, sweat=-1.0, light=-1, rim=None,
                      legs=None, pupil=0.0, posture='stand', view='front', lean=0.0, extras=None, **kwargs):
    """Minimalist dark-sphere mascot with glowing white geometric eyes, rim light, and sleek hoodie/suit body."""
    lw = max(2.6, 2.2 / s); R = HEAD_R; d_dir = 1 if face >= 0 else -1
    ex_flags = extras or {}
    suit_col = spec.get('suit', '#252B3B')
    suit_d = spec.get('suit_d', shade(suit_col, 0.72))
    outfit = spec.get('outfit', 'hoodie')
    drop = 64 if posture == 'sit' else 90 if posture == 'kneel' else 108 if posture == 'crouch' else 96 if posture == 'slump' else 0

    c.save(); c.translate(x, y); c.scale(s, s)
    if posture == 'lie':
        c.translate(0, -92); c.rotate(-84.0 * d_dir); c.translate(0, 220)
    elif posture == 'slump':
        c.rotate(18.0 * d_dir)

    if not spec.get('hide_legs'):
        if posture == 'crouch':
            for ox in (-24, 24):
                p = skia.Path(); p.moveTo(ox, BODY_BOT - 10 + drop)
                p.lineTo(ox + d_dir * 42, BODY_BOT + 36 + drop)
                p.lineTo(ox + d_dir * 12, -4)
                c.drawPath(p, ink(lw * 2.1, '#12151E'))
        elif posture == 'sit':
            for ox in (-20, 20):
                p = skia.Path(); p.moveTo(ox, BODY_BOT - 10 + drop)
                p.lineTo(ox + d_dir * 46, BODY_BOT - 6 + drop)
                p.lineTo(ox + d_dir * 52, -4)
                c.drawPath(p, ink(lw * 2.1, '#12151E'))
        elif posture == 'kneel':
            p1 = skia.Path(); p1.moveTo(-12 * d_dir, BODY_BOT - 10 + drop); p1.lineTo(-16 * d_dir, -4); p1.lineTo(-54 * d_dir, -4)
            c.drawPath(p1, ink(lw * 2.1, '#12151E'))
            p2 = skia.Path(); p2.moveTo(16 * d_dir, BODY_BOT - 10 + drop); p2.lineTo(44 * d_dir, BODY_BOT + 20 + drop); p2.lineTo(42 * d_dir, -4)
            c.drawPath(p2, ink(lw * 2.1, '#12151E'))
        else:
            for hx0, fx0, lift in (legs or ((-22, -24, 0), (22, 24, 0))):
                p = skia.Path(); p.moveTo(hx0, BODY_BOT - 10); p.quadTo(hx0 + (fx0 - hx0) * 0.4, -68, fx0, -lift)
                c.drawPath(p, ink(lw * 2.1, '#12151E'))

    c.translate(0, -bob + drop); c.scale(1 + squash * 0.35, 1 - squash)
    if lean:
        c.rotate(lean * 0.6)

    # Rounded torso (sleek gradient, soft outline)
    torso = skia.RRect.MakeRectXY(skia.Rect(-68, BODY_TOP + 8, 68, BODY_BOT + 6), 44, 44)
    c.drawRRect(torso, sp(linear(-68, BODY_TOP, 68, BODY_BOT, [hx(suit_col), hx(suit_d)])))
    c.drawRRect(torso, ink(lw, '#0C0F16', 180))
    if outfit == 'suit':
        poly(c, [(-22, BODY_TOP + 8), (0, BODY_TOP + 76), (22, BODY_TOP + 8)], spec.get('shirt', '#E6E2D8'), lw * 0.6, v='#0C0F16')
        if spec.get('tie', '#C9382B') != 'none':
            poly(c, [(-7, BODY_TOP + 24), (7, BODY_TOP + 24), (10, BODY_TOP + 92), (0, BODY_TOP + 108), (-10, BODY_TOP + 92)], spec.get('tie', '#C9382B'), 0)
    elif outfit == 'hoodie':
        c.drawLine(-16, BODY_TOP + 22, -16, BODY_TOP + 76, ink(lw * 0.9, '#E6ECF5', 175))
        c.drawLine(16, BODY_TOP + 22, 16, BODY_TOP + 76, ink(lw * 0.9, '#E6ECF5', 175))

    # Slender expressive limbs
    for side, arm in ((-1, arms[0]), (1, arms[1])):
        if side == -1 and spec.get('hide_left_arm'): continue
        if side == 1 and spec.get('hide_right_arm'): continue
        e, h, show, _ = _arm(arm); m = 1 if side < 0 else -1
        sx0 = -56 * m
        ex_, ey_, hx_, hy_ = e[0] * m, e[1], h[0] * m, h[1]
        p = skia.Path(); p.moveTo(sx0, BODY_TOP + 54); p.quadTo(ex_, ey_, hx_, hy_)
        c.drawPath(p, ink(lw * 2.1, '#12151E'))
        if show:
            c.drawCircle(hx_, hy_, 9.0, fp('#1C2130'))

    # Spherical near-black head with radial falloff + rim light + signature top tuft
    c.save(); c.translate(0, HEAD_CY); c.rotate(tilt + (14.0 * d_dir if posture == 'slump' else 0.0))
    head_sh = radial(-24 * light, -28, R * 1.45, [hx('#2A3246'), hx('#111520'), hx('#07090F')], [0.0, 0.55, 1.0])
    c.drawCircle(0, 0, R, sp(head_sh))
    # Signature top hair tuft / antenna
    if spec.get('tuft', True):
        tuft = skia.Path(); tuft.moveTo(-10, -R + 6); tuft.quadTo(-4, -R - 26, 12, -R - 32); tuft.quadTo(6, -R - 8, 12, -R + 6); tuft.close()
        c.drawPath(tuft, fp('#111520'))
    # Directional rim light arc along lit edge
    rim_col = rim or '#CBE8FF'
    rim_arc = skia.Path()
    if light < 0:
        rim_arc.addArc(skia.Rect(-R + 2, -R + 2, R - 2, R - 2), 130, 105)
    else:
        rim_arc.addArc(skia.Rect(-R + 2, -R + 2, R - 2, R - 2), -55, 105)
    c.drawPath(rim_arc, ink(5.5, rim_col, 175))

    if view != 'back':
        # Glowing white geometric eyes
        for side_i, x0 in enumerate((-30.0, 30.0)):
            ex = x0 + face * 24.0
            ey = -4.0
            if eyes == 'happy':
                # ^ ^ happy arcs
                p = skia.Path(); p.moveTo(ex - 16, ey + 6); p.quadTo(ex, ey - 16, ex + 16, ey + 6)
                c.drawPath(p, ink(7.5, '#FFFFFF', 245))
            elif eyes == 'closed' or eyes == 'half':
                # - - tired/pragmatic slits
                c.drawLine(ex - 16, ey + 2, ex + 16, ey + 2, ink(7.0, '#FFFFFF', 235))
            elif eyes == 'angry' or ex_flags.get('tremble'):
                # > < intense / pain chevrons
                p = skia.Path()
                if side_i == 0:
                    p.moveTo(ex - 14, ey - 10); p.lineTo(ex + 10, ey); p.lineTo(ex - 14, ey + 10)
                else:
                    p.moveTo(ex + 14, ey - 10); p.lineTo(ex - 10, ey); p.lineTo(ex + 14, ey + 10)
                c.drawPath(p, ink(7.5, '#FFFFFF', 245))
            elif eyes == 'wide':
                # Wide glowing shocked ovals + subtle glow halo
                c.drawOval(skia.Rect(ex - 18, ey - 20, ex + 18, ey + 20), fp('#A8D8FF', 65))
                c.drawOval(skia.Rect(ex - 13, ey - 15, ex + 13, ey + 15), fp('#FFFFFF', 250))
            else:
                # Default glowing white oval eyes
                c.drawOval(skia.Rect(ex - 14, ey - 16, ex + 14, ey + 16), fp('#A8D8FF', 55))
                c.drawOval(skia.Rect(ex - 9.5, ey - 12.5, ex + 9.5, ey + 12.5), fp('#FFFFFF', 248))
        # Optional glowing rectangular glasses (professor look!)
        if spec.get('glasses'):
            for x0 in (-30.0, 30.0):
                gx = x0 + face * 24.0
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(gx - 24, -22, gx + 24, 14), 5, 5), ink(4.5, '#FFFFFF', 225))
            c.drawLine(-6 + face * 24.0, -4, 6 + face * 24.0, -4, ink(4.0, '#FFFFFF', 225))
        # Sweat drop on stress/shock
        if sweat >= 0:
            sy = -42 + (sweat % 1.0) * 28
            sd = skia.Path(); sd.moveTo(64, sy - 16); sd.quadTo(76, sy + 6, 64, sy + 14); sd.quadTo(52, sy + 6, 64, sy - 16); sd.close()
            c.drawPath(sd, fp('#8CE2FF', 225))
    c.restore()
    c.restore()


def draw_char(c, x, y, s, spec, face=0.0, eyes='dot', mouth='smile', brow=0.0, brow_tilt=0.0, arms=('down', 'down'),
              tilt=0.0, bob=0.0, squash=0.0, sweat=-1.0, light=-1, rim=None, hat=None, legs=None, pupil=0.0, sparkle=0.0,
              posture='stand', view='front', pupil_y=0.0, lean=0.0, arm_d=((0.0, 0.0), (0.0, 0.0)), extras=None, t=0.0):
    """x,y = feet. s=1 -> head radius 100 px (s=1 wide shot, s~2.15 close-up with feet at y~1390).
    face -1..1 = 3/4 turn. posture: stand|sit|kneel|crouch|slump|lie. view: front|back."""
    style = spec.get('style', 'original')
    if style == 'stick':
        return draw_stick(c, x, y, s, spec, face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=brow_tilt, arms=arms,
                          tilt=tilt, bob=bob, squash=squash, legs=legs, pupil=pupil, posture=posture, view=view)
    if style == 'minimal_glow':
        return draw_minimal_glow(c, x, y, s, spec, face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=brow_tilt, arms=arms,
                                 tilt=tilt, bob=bob, squash=squash, sweat=sweat, light=light, rim=rim, legs=legs,
                                 pupil=pupil, posture=posture, view=view, lean=lean, extras=extras)
    lw = max(5.2, 4.0 / s); R = HEAD_R; outfit = spec.get('outfit', 'suit')
    hat = spec.get('hat') if hat is None else hat
    drop = 64 if posture == 'sit' else 90 if posture == 'kneel' else 108 if posture == 'crouch' else 96 if posture == 'slump' else 0
    d_dir = 1 if face >= 0 else -1
    ex_flags = extras or {}
    shoe_col = shade(spec.get('suit', '#3B4660'), 0.45)
    c.save(); c.translate(x, y); c.scale(s, s)
    if posture == 'lie':
        c.translate(0, -92); c.rotate(-84.0 * d_dir); c.translate(0, 220)
    elif posture == 'slump':
        c.rotate(18.0 * d_dir)
    if not spec.get('hide_legs'):
        if posture == 'sit':
            for hx0 in (-22, 22):
                p = skia.Path(); p.moveTo(hx0, BODY_BOT - 12 + drop)
                p.lineTo(hx0 + d_dir * 48, BODY_BOT - 6 + drop)
                p.lineTo(hx0 + d_dir * 52, -4)
                c.drawPath(p, ink(lw))
                fx_ = hx0 + d_dir * 52
                _draw_shoe(c, fx_, -4, d_dir, shoe_col, lw)
        elif posture == 'kneel':
            # Natural one-knee kneel facing d_dir: back knee rests on floor, front foot planted
            p1 = skia.Path(); p1.moveTo(-12 * d_dir, BODY_BOT - 12 + drop)
            p1.lineTo(-16 * d_dir, -4); p1.lineTo(-56 * d_dir, -4)
            c.drawPath(p1, ink(lw))
            p2 = skia.Path(); p2.moveTo(16 * d_dir, BODY_BOT - 12 + drop)
            p2.lineTo(46 * d_dir, BODY_BOT + 18 + drop); p2.lineTo(44 * d_dir, -4)
            c.drawPath(p2, ink(lw))
            fx_ = 44 * d_dir
            _draw_shoe(c, fx_, -4, d_dir, shoe_col, lw)
        else:
            for (hx0, fx, lift) in (legs or ((-24, 0, 0), (24, 0, 0))):
                hip_y = BODY_BOT - 8
                foot_x, foot_y = hx0 + fx, -4 - lift
                # Articulated knee bends slightly forward when stepping or lifting
                knee_bend = d_dir * (10 + lift * 0.65 + abs(fx) * 0.14) if (lift > 0.5 or abs(fx) > 2) else d_dir * 3
                kx = (hx0 + foot_x) * 0.5 + knee_bend
                ky = (hip_y + foot_y) * 0.5 - lift * 0.25
                lp_ = skia.Path(); lp_.moveTo(hx0, hip_y); lp_.quadTo(kx, ky, foot_x, foot_y)
                c.drawPath(lp_, ink(lw))
                c.save(); c.translate(foot_x, foot_y)
                if lift > 1.0: c.rotate(-d_dir * min(18.0, lift * 0.65))
                _draw_shoe(c, 0, 0, d_dir, shoe_col, lw)
                c.restore()
    c.translate(0, drop - bob); c.scale(1 + squash * .6, 1 - squash)
    if abs(lean) > 0.01:
        c.translate(0, BODY_BOT); c.rotate(lean); c.translate(0, -BODY_BOT)
    if outfit == 'dress':
        sk = skia.Path(); sk.moveTo(-70, BODY_BOT - 70); sk.lineTo(70, BODY_BOT - 70); sk.lineTo(104, BODY_BOT + 30); sk.quadTo(0, BODY_BOT + 46, -104, BODY_BOT + 30); sk.close()
        shape(c, sk, spec['suit'], lw)
    if spec.get('hair') == 'long':
        lh = skia.Path(); lh.addRRect(skia.RRect.MakeRectXY(skia.Rect(-R - 14, HEAD_CY - 40, R + 14, HEAD_CY + 150), 60, 60)); shape(c, lh, spec['hair_col'], lw)
    body = skia.Path(); body.addRRect(skia.RRect.MakeRectXY(skia.Rect(-84, BODY_TOP, 84, BODY_BOT), 66, 72))
    c.drawPath(body, fp(spec['suit'])); c.save(); c.clipPath(body, doAntiAlias=True)
    sh = skia.Path(body); sh.offset(light * 16, -5); c.drawPath(skia.Op(body, sh, skia.PathOp.kDifference_PathOp), fp(spec['suit_d']))
    if view == 'back':
        if outfit == 'hoodie':
            hood = skia.Path(); hood.moveTo(-62, BODY_TOP - 2); hood.quadTo(0, BODY_TOP + 62, 62, BODY_TOP - 2); c.drawPath(hood, ink(lw * .8))
        elif outfit == 'sweater':
            c.drawLine(-84, BODY_BOT - 22, 84, BODY_BOT - 22, ink(lw * .6))
    elif outfit == 'suit':
        v = skia.Path(); v.moveTo(-34, BODY_TOP - 4); v.lineTo(0, BODY_TOP + 96); v.lineTo(34, BODY_TOP - 4); v.close(); c.drawPath(v, fp(spec['shirt']))
        if spec.get('bowtie'):
            by = BODY_TOP + 40; bt = skia.Path(); bt.moveTo(0, by); bt.lineTo(-24, by - 14); bt.lineTo(-24, by + 14); bt.close()
            bt.moveTo(0, by); bt.lineTo(24, by - 14); bt.lineTo(24, by + 14); bt.close(); shape(c, bt, spec['tie'], lw * .75); circ(c, 0, by, 5, spec['tie'], lw * .7)
        elif spec.get('tie') not in (None, 'none'):
            poly(c, [(-9, BODY_TOP + 24), (9, BODY_TOP + 24), (13, BODY_TOP + 82), (0, BODY_TOP + 98), (-13, BODY_TOP + 82)], spec['tie'], lw * .75)
        for sx in (-1, 1):
            lp = skia.Path(); lp.moveTo(sx * 36, BODY_TOP - 2); lp.lineTo(sx * 2, BODY_TOP + 98); lp.lineTo(sx * 2, BODY_BOT); c.drawPath(lp, ink(lw * .75))
            c.drawLine(sx * 22, BODY_TOP + 58, sx * 40, BODY_TOP + 44, ink(lw * .6))
    elif outfit == 'hoodie':
        hood = skia.Path(); hood.moveTo(-60, BODY_TOP - 2); hood.quadTo(0, BODY_TOP + 44, 60, BODY_TOP - 2); c.drawPath(hood, ink(lw * .8))
        for sx in (-1, 1): c.drawLine(sx * 16, BODY_TOP + 20, sx * 18, BODY_TOP + 84, ink(lw * .55, spec['shirt']))
        pk = skia.Path(); pk.moveTo(-48, BODY_BOT - 6); pk.lineTo(-38, BODY_BOT - 66); pk.lineTo(38, BODY_BOT - 66); pk.lineTo(48, BODY_BOT - 6); c.drawPath(pk, ink(lw * .6))
    elif outfit in ('tshirt', 'dress', 'sweater'):
        nk = skia.Path(); nk.addArc(skia.Rect(-34, BODY_TOP - 30, 34, BODY_TOP + 26), 20, 140); c.drawPath(nk, ink(lw * .7))
        if outfit == 'sweater':
            for yy in (BODY_BOT - 22,): c.drawLine(-84, yy, 84, yy, ink(lw * .6))
    if view != 'back' and spec.get('hanky'): poly(c, [(30, BODY_TOP + 96), (52, BODY_TOP + 92), (48, BODY_TOP + 76), (40, BODY_TOP + 86), (33, BODY_TOP + 76)], spec['hanky'], lw * .55)
    c.restore(); c.drawPath(body, ink(lw))
    for idx_, (side, a) in enumerate(((-1, arms[0]), (1, arms[1]))):
        if side == -1 and spec.get('hide_left_arm'): continue
        if side == 1 and spec.get('hide_right_arm'): continue
        e, h, show, mode = _arm(a); m = 1 if side < 0 else -1
        adx, ady = arm_d[idx_] if idx_ < len(arm_d) else (0.0, 0.0)
        sx, sy = SHOULDER[0] * m, SHOULDER[1]
        ex, ey = e[0] * m + adx * 0.45, e[1] + ady * 0.45
        hx_, hy_ = h[0] * m + adx, h[1] + ady
        ap = skia.Path(); ap.moveTo(sx, sy)
        if mode == 'joint':
            ap.lineTo(ex, ey); ap.lineTo(hx_, hy_)
        else:
            ap.quadTo(1.35 * ex - .175 * (sx + hx_), 1.35 * ey - .175 * (sy + hy_), hx_, hy_)
        c.drawPath(ap, ink(lw))
        if show: _draw_hand(c, hx_, hy_, side, spec['skin'], spec['skin_d'], lw, light=light)
    c.save(); c.translate(0, HEAD_CY); c.rotate(tilt)
    head = skia.Path(); head.addCircle(0, 0, R); hair = spec.get('hair', 'short')
    if hair == 'bald':
        for sx in (-1, 1):
            tf = skia.Path(); tf.moveTo(sx * 84, -44)
            for (px, py) in ((112, -34), (98, -18), (118, -4), (100, 10), (112, 26), (86, 34)): tf.lineTo(sx * px, py)
            tf.close(); shape(c, tf, spec.get('hair_col', '#8A8A92'), lw * .8)
    if hair == 'curly':
        for i in range(11):
            a = math.radians(165 + i * 21); circ(c, (R + 4) * math.cos(a), (R + 4) * math.sin(a) + 6, 34, spec['hair_col'], lw * .8)
    if hair == 'bun': circ(c, 0, -R - 26, 44, spec['hair_col'], lw)
    c.drawPath(head, fp(spec['skin'])); c.save(); c.clipPath(head, doAntiAlias=True)
    lit = skia.Path(head); lit.offset(light * 7, -17); c.drawPath(skia.Op(head, lit, skia.PathOp.kDifference_PathOp), fp(spec['skin_d']))
    if rim: rm = skia.Path(head); rm.offset(-light * 11, 4); c.drawPath(skia.Op(head, rm, skia.PathOp.kDifference_PathOp), fp(rim, 215))
    if view == 'back':
        if hair in ('short', 'slick', 'bun', 'long', 'curly'):
            c.drawRect(skia.Rect(-R - 8, -R - 8, R + 8, 52), fp(spec['hair_col']))
            c.drawOval(skia.Rect(-R - 6, 22, R + 6, 76), fp(spec['hair_col']))
        elif hair == 'bald':
            c.drawRect(skia.Rect(-R - 8, 12, R + 8, 54), fp(spec.get('hair_col', '#8A8A92')))
    c.restore()
    if view != 'back':
        if hair == 'slick':
            hp = skia.Path(); hp.moveTo(-R - 4, -4); hp.arcTo(skia.Rect(-R - 4, -R - 5, R + 4, R + 3), 181, 178, False); fs = face * 14
            hp.cubicTo(R - 6, -40, 56 + fs, -70, 4 + fs, -62); hp.cubicTo(-36 + fs, -58, -78, -44, -R - 4, -4); hp.close()
            shape(c, hp, spec['hair_col'], lw)
            shn = skia.Path(); shn.addArc(skia.Rect(-R + 20, -R + 14, R - 20, R - 14), 208 if light < 0 else 282, 50); c.drawPath(shn, ink(lw * 1.3, (92, 96, 122)))
        elif hair in ('short', 'bun', 'long', 'curly'):
            _hair_cap(c, R, face, spec['hair_col'], lw, -58 if hair != 'curly' else -66)
    c.drawPath(head, ink(lw))
    if hat == 'fedora':
        crown = skia.Path(); crown.moveTo(-R + 6, -56); crown.cubicTo(-R - 2, -R - 82, R + 2, -R - 82, R - 6, -56); crown.close()
        shape(c, crown, spec['hat_col'], lw); c.save(); c.clipPath(crown, doAntiAlias=True)
        c.drawRect(skia.Rect(-R, -86, R, -56), fp(spec['hat_band'])); c.drawLine(-R, -86, R, -86, ink(lw * .7)); c.restore()
        c.drawPath(crown, ink(lw)); oval(c, -R - 40, -70, R + 40, -40, spec['hat_col'], lw)
    elif hat == 'cap':
        cp = skia.Path(); cp.moveTo(-R - 2, -40); cp.arcTo(skia.Rect(-R - 2, -R - 10, R + 2, R), 182, 176, False); cp.close(); shape(c, cp, spec['hat_col'], lw)
        if view != 'back':
            d = 1 if face >= 0 else -1; br = skia.Path(); br.moveTo(d * 10, -44); br.quadTo(d * (R + 70), -52, d * (R + 76), -30); br.lineTo(d * 10, -34); br.close(); shape(c, br, spec['hat_col'], lw)
    if view == 'back':
        c.restore(); c.restore(); return
    fx = face * 40; eyy = -6
    # Subtle warm rosy blush under cheeks for happy/smile/nervous/embarrassed
    if ex_flags.get('blush'):
        for ex0 in (-44, 44):
            bx_ = ex0 + fx * 0.92
            c.drawOval(skia.Rect(bx_ - 14, eyy + 18, bx_ + 14, eyy + 30), fp('#E87D72', 110))
    for ex0 in (-30, 30):
        ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
        px_off = pupil * 5.5 * sq; py_off = pupil_y * 4.5
        if eyes == 'wide':
            oval(c, ex - 18 * sq, eyy - 18, ex + 18 * sq, eyy + 18, '#FBFBF7', lw * .72)
            c.drawOval(skia.Rect(ex - 5.5 * sq + px_off, eyy - 5.5 + py_off, ex + 5.5 * sq + px_off, eyy + 5.5 + py_off), fp(INK))
            c.drawCircle(ex + 2.0 * sq + px_off, eyy - 2.2 + py_off, 2.0, fp((255, 255, 255), 235))
        elif eyes == 'closed':
            e = skia.Path(); e.moveTo(ex - 12 * sq, eyy + 1); e.quadTo(ex, eyy + 10, ex + 12 * sq, eyy + 1); c.drawPath(e, ink(lw * .82))
        elif eyes == 'happy':
            e = skia.Path(); e.moveTo(ex - 13 * sq, eyy + 5); e.quadTo(ex, eyy - 11, ex + 13 * sq, eyy + 5); c.drawPath(e, ink(lw * .85))
        elif eyes == 'half':
            c.save(); c.clipRect(skia.Rect(ex - 20, eyy - 3, ex + 20, eyy + 20))
            c.drawOval(skia.Rect(ex - 7 * sq + px_off * .5, eyy - 9 + py_off * .4, ex + 7 * sq + px_off * .5, eyy + 10 + py_off * .4), fp(INK))
            c.drawCircle(ex + 2.0 * sq + px_off * .5, eyy + 1.0, 1.8, fp((255, 255, 255), 210))
            c.restore()
            c.drawLine(ex - 14 * sq, eyy - 3, ex + 14 * sq, eyy - 3, ink(lw * .82))
        elif eyes == 'sad':
            c.save(); c.clipRect(skia.Rect(ex - 20, eyy - 6, ex + 20, eyy + 20))
            c.drawOval(skia.Rect(ex - 6.5 * sq + px_off * .4, eyy - 9, ex + 6.5 * sq + px_off * .4, eyy + 10), fp(INK))
            c.drawCircle(ex + 1.8 * sq, eyy - 1.5, 2.2, fp((255, 255, 255), 230))
            c.restore()
            inner_s = 1 if ex0 < 0 else -1
            c.drawLine(ex - 14 * sq, eyy - (8 if inner_s < 0 else 1), ex + 14 * sq, eyy - (8 if inner_s > 0 else 1), ink(lw * .82))
        elif eyes == 'angry':
            oval(c, ex - 13 * sq, eyy - 11, ex + 13 * sq, eyy + 11, '#FBFBF7', lw * .65)
            c.drawOval(skia.Rect(ex - 5 * sq + px_off * .5, eyy - 5 + py_off * .4, ex + 5 * sq + px_off * .5, eyy + 5 + py_off * .4), fp(INK))
            inner_s = 1 if ex0 < 0 else -1
            lid = skia.Path(); lid.moveTo(ex - 15 * sq, eyy - (3 if inner_s < 0 else 12)); lid.lineTo(ex + 15 * sq, eyy - (3 if inner_s > 0 else 12))
            c.drawPath(lid, ink(lw * .9))
        else:
            c.drawOval(skia.Rect(ex - 6.0 * sq + px_off * .6, eyy - 9.0 + py_off * .6, ex + 6.0 * sq + px_off * .6, eyy + 9.0 + py_off * .6), fp(INK))
            c.drawCircle(ex + 2.0 * sq + px_off * .6, eyy - 3.2 + py_off * .6, 2.1, fp((255, 255, 255), 235))
        if ex_flags.get('bags'):
            bg_ = skia.Path(); bg_.moveTo(ex - 12 * sq, eyy + 15); bg_.quadTo(ex, eyy + 22, ex + 12 * sq, eyy + 15)
            c.drawPath(bg_, ink(lw * .45, (110, 82, 96), 175))
        if ex_flags.get('tear') and ((face >= 0 and ex0 < 0) or (face < 0 and ex0 > 0)):
            ty_ = eyy + 16 + 8 * ((t * 1.3) % 1.0)
            td = skia.Path(); td.moveTo(ex, ty_ - 8); td.cubicTo(ex + 6, ty_, ex + 5, ty_ + 7, ex, ty_ + 7); td.cubicTo(ex - 5, ty_ + 7, ex - 6, ty_, ex, ty_ - 8); td.close()
            shape(c, td, '#9AD4F5', lw * .45)
        # Expressive curved eyebrows
        inner = 1 if ex0 < 0 else -1
        asym = (5.0 if ex0 < 0 else -7.0) if ex_flags.get('asym_brow') else 0.0
        by = eyy - 29 - brow * 9 + asym
        ly0 = by + (brow_tilt * 8 if inner < 0 else -brow_tilt * 8)
        ry0 = by + (brow_tilt * 8 if inner > 0 else -brow_tilt * 8)
        arch = -5.5 if brow > 0.25 else (3.0 if brow_tilt > 0.5 else -2.0)
        bp = skia.Path(); bp.moveTo(ex - 14 * sq, ly0); bp.quadTo(ex, (ly0 + ry0) * 0.5 + arch, ex + 14 * sq, ry0)
        c.drawPath(bp, ink(lw * .82))
    if spec.get('glasses'):
        for ex0 in (-30, 30):
            ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
            g = skia.Path(); g.addOval(skia.Rect(ex - 24 * sq, eyy - 24, ex + 24 * sq, eyy + 24)); c.drawPath(g, fp((225, 240, 255), 55)); c.drawPath(g, ink(lw * .7))
        c.drawLine(fx - 7, eyy - 3, fx + 7, eyy - 3, ink(lw * .7))
    mx, my = face * 34, 42
    if spec.get('beard'):
        bd = skia.Path(); bd.moveTo(-R + 6, 6); bd.quadTo(-R + 4, R - 4, mx, R + 18); bd.quadTo(R - 4, R - 4, R - 6, 6)
        bd.quadTo(R * .5, 40, mx + 26, 30); bd.quadTo(mx, 22, mx - 26, 30); bd.quadTo(-R * .5, 40, -R + 6, 6); bd.close()
        shape(c, bd, spec['hair_col'], lw * .8)
    if spec.get('moustache'):
        mu = skia.Path(); mu.moveTo(mx, my - 20)
        mu.cubicTo(mx - 12, my - 28, mx - 30, my - 22, mx - 40, my - 30); mu.cubicTo(mx - 30, my - 10, mx - 12, my - 12, mx, my - 15)
        mu.cubicTo(mx + 12, my - 12, mx + 30, my - 10, mx + 40, my - 30); mu.cubicTo(mx + 30, my - 22, mx + 12, my - 28, mx, my - 20); mu.close()
        c.drawPath(mu, fp(spec['hair_col']))
    if mouth == 'smile':
        m = skia.Path(); m.moveTo(mx - 19, my - 3); m.quadTo(mx, my + 16, mx + 19, my - 3); c.drawPath(m, ink(lw * .82))
    elif mouth == 'gentle':
        m = skia.Path(); m.moveTo(mx - 14, my); m.quadTo(mx, my + 8, mx + 14, my); c.drawPath(m, ink(lw * .78))
    elif mouth == 'smirk':
        d = 1 if face >= 0 else -1; m = skia.Path(); m.moveTo(mx - 15 * d, my + 3); m.quadTo(mx + 4 * d, my + 13, mx + 22 * d, my - 7); c.drawPath(m, ink(lw * .82))
    elif mouth == 'flat':
        c.drawLine(mx - 13, my + 2, mx + 13, my + 2, ink(lw * .8))
    elif mouth == 'hmm':
        d = 1 if face >= 0 else -1
        m = skia.Path(); m.moveTo(mx - 8 * d, my + 4); m.quadTo(mx + 4 * d, my - 2, mx + 14 * d, my + 3); c.drawPath(m, ink(lw * .8))
    elif mouth == 'frown':
        m = skia.Path(); m.moveTo(mx - 18, my + 11); m.quadTo(mx, my - 9, mx + 18, my + 11); c.drawPath(m, ink(lw * .84))
    elif mouth == 'wavy':
        m = skia.Path(); m.moveTo(mx - 18, my + 4)
        m.cubicTo(mx - 10, my - 6, mx - 4, my + 12, mx, my + 3)
        m.cubicTo(mx + 4, my - 6, mx + 10, my + 12, mx + 18, my + 4)
        c.drawPath(m, ink(lw * .82))
    elif mouth == 'grit':
        rect(c, mx - 20, my - 7, mx + 20, my + 11, '#FAFAF4', lw * .72, r=6)
        c.drawLine(mx - 18, my + 2, mx + 18, my + 2, ink(lw * .42))
        for tx_ in (-10, 0, 10): c.drawLine(mx + tx_, my - 6, mx + tx_, my + 10, ink(lw * .38))
    elif mouth == 'gasp':
        mp = skia.Path(); mp.addOval(skia.Rect(mx - 15, my - 13, mx + 15, my + 19))
        c.drawPath(mp, fp('#5A1A1E')); c.save(); c.clipPath(mp, doAntiAlias=True)
        c.drawOval(skia.Rect(mx - 10, my + 7, mx + 10, my + 24), fp('#D05860')); c.restore()
        c.drawPath(mp, ink(lw * .75))
    elif mouth == 'o':
        oval(c, mx - 9, my - 10, mx + 9, my + 12, '#5A1A1E', lw * .72)
    elif mouth == 'mid':
        oval(c, mx - 13, my - 4, mx + 13, my + 11, '#5A1A1E', lw * .72)
    elif mouth in ('open', 'grin'):
        w_m = 25 if mouth == 'grin' else 20; h_m = 28 if mouth == 'grin' else 24
        mp = skia.Path(); mp.moveTo(mx - w_m, my - 6); mp.lineTo(mx + w_m, my - 6); mp.cubicTo(mx + w_m - 1, my + h_m, mx - w_m + 1, my + h_m, mx - w_m, my - 6); mp.close()
        c.drawPath(mp, fp('#5A1A1E')); c.save(); c.clipPath(mp, doAntiAlias=True)
        c.drawRect(skia.Rect(mx - w_m - 2, my - 7, mx + w_m + 2, my + 3), fp('#FAFAF4')); c.drawOval(skia.Rect(mx - 13, my + 10, mx + 13, my + h_m + 4), fp('#D05860')); c.restore()
        c.drawPath(mp, ink(lw * .72))
    if ex_flags.get('vein'):
        vx_, vy_ = (-1 if face > 0 else 1) * 58, -54
        for ang in (0, 90, 180, 270):
            c.save(); c.translate(vx_, vy_); c.rotate(ang)
            vp = skia.Path(); vp.moveTo(-11, -3); vp.quadTo(-4, -4, -3, -11); c.drawPath(vp, ink(lw * .55, RED)); c.restore()
    if ex_flags.get('shock'):
        sd = -1 if face > 0 else 1
        for a_deg in (-55, -35, -15):
            ar = math.radians(a_deg if sd > 0 else 180 - a_deg)
            c.drawLine(math.cos(ar) * (R + 14), math.sin(ar) * (R + 14), math.cos(ar) * (R + 36), math.sin(ar) * (R + 36), ink(lw * .65, '#FFE07A'))
    if sparkle > 0:
        k = pop(sparkle) * (1 if sparkle < 1 else max(0, 2 - sparkle)); sx_, sy_ = mx + 26 * (1 if face >= 0 else -1), my - 8; st = skia.Path()
        for i in range(8):
            r_ = (20 if i % 2 == 0 else 5) * k; a = i * math.pi / 4; (st.moveTo if i == 0 else st.lineTo)(sx_ + r_ * math.cos(a), sy_ + r_ * math.sin(a))
        st.close(); c.drawPath(st, fp('#FFFFFF'))
    if sweat >= 0:
        sx0, sy0 = (-1 if face > 0 else 1) * 62, -66 + 30 * (sweat % 1.0)
        d = skia.Path(); d.moveTo(sx0, sy0 - 19); d.cubicTo(sx0 + 12, sy0 - 3, sx0 + 11, sy0 + 10, sx0, sy0 + 10); d.cubicTo(sx0 - 11, sy0 + 10, sx0 - 12, sy0 - 3, sx0, sy0 - 19); d.close()
        shape(c, d, '#8FC8EE', lw * .7)
    c.restore(); c.restore()


def walk_legs(phase, stride=54, lift=26):  # legs=walk_legs((t-t0)*10.5) with bob=9*abs(sin(phase))
    a = math.sin(phase)
    return ((-12, a * stride, max(0, math.cos(phase)) * lift), (12, -a * stride, max(0, -math.cos(phase)) * lift))


def walk_arms(phase, d_dir=1, amp=1.0):
    """2-bone forward-kinematics walking arms taking smooth turns one at a time:
    Arm 1 swings forward and returns to rest while Arm 2 rests still, then Arm 2 swings while Arm 1 rests."""
    L1, L2 = 68.0, 66.0
    d = 1 if d_dir >= 0 else -1
    raw = math.sin(phase)
    # Smooth half-wave turns: only one arm moves at a time, smoothly easing out and back to rest
    uL = max(0.0, -d * raw)
    uR = max(0.0, d * raw)
    uL = uL * uL * (3.0 - 2.0 * uL) * amp
    uR = uR * uR * (3.0 - 2.0 * uR) * amp

    def _fk(sx, sy, u):
        swing = u * 0.24  # gentle forward swing (0..~14 deg)
        bend = 0.14 + u * 0.28  # natural forward elbow bend (~8..24 deg)
        ex = sx + L1 * d * math.sin(swing)
        ey = sy + L1 * math.cos(swing)
        hx = ex + L2 * d * math.sin(swing + bend)
        hy = ey + L2 * math.cos(swing + bend)
        return (ex, ey), (hx, hy)

    eL, hL = _fk(SHOULDER[0], SHOULDER[1], uL)
    eR, hR = _fk(-SHOULDER[0], SHOULDER[1], uR)
    l_arm = (eL, hL, True, 'joint')
    r_arm = ((-eR[0], eR[1]), (-hR[0], hR[1]), True, 'joint')
    return l_arm, r_arm
