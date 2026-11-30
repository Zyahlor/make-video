"""Text and graphic effects: pop labels, stamps, lower thirds, location tags, typed cards, bubbles."""
import math
import skia
from .kit import *


def _to_rgb(color: str | tuple[int, int, int]) -> tuple[int, int, int]:
    if isinstance(color, str):
        return rgb(color)
    return int(color[0]), int(color[1]), int(color[2])


def luminance(color: str | tuple[int, int, int]) -> float:
    """Return WCAG relative luminance in [0, 1] for a hex string, named color, or (r, g, b) tuple."""
    r, g, b = _to_rgb(color)

    def _lin(ch: int) -> float:
        c = max(0.0, min(1.0, ch / 255.0))
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(fg: str | tuple, bg: str | tuple) -> float:
    """Return WCAG contrast ratio (>= 1.0) between foreground and background colors."""
    l1 = luminance(fg)
    l2 = luminance(bg)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def ensure_readable_style(
    fg: str | tuple,
    bg: str | tuple,
    stroke: float = 0.0,
    stroke_col: str | tuple = INK,
) -> tuple[str | tuple, float, str | tuple]:
    """Ensure text achieves >= 4.5:1 WCAG contrast via fill or >= 10 px high-contrast stroke."""
    if contrast_ratio(fg, bg) >= 4.5:
        return fg, stroke, stroke_col
    if stroke >= 10 and contrast_ratio(stroke_col, bg) >= 4.5:
        return fg, stroke, stroke_col

    if luminance(bg) >= 0.45:
        if stroke > 0 and contrast_ratio(fg, INK) >= 3.0 and contrast_ratio(INK, bg) >= 4.5:
            return fg, max(float(stroke), 12.0), INK
        return INK, stroke, stroke_col

    if stroke > 0 and luminance(fg) >= 0.45 and contrast_ratio(INK, bg) >= 4.5:
        return fg, max(float(stroke), 12.0), INK
    if contrast_ratio(CREAM, bg) >= 4.5:
        return CREAM, stroke, stroke_col
    if contrast_ratio(INK, bg) >= 4.5:
        return INK, stroke, stroke_col
    fallback = "#FFFFFF" if contrast_ratio("#FFFFFF", bg) >= contrast_ratio("#000000", bg) else "#000000"
    return fallback, stroke, stroke_col


def _overlap_area(box: tuple[float, float, float, float], forbidden: list[tuple[float, float, float, float]]) -> float:
    ax0, ay0, ax1, ay1 = box
    total = 0.0
    for rx0, ry0, rx1, ry1 in forbidden:
        ix = min(ax1, rx1) - max(ax0, rx0)
        if ix > 0.0:
            iy = min(ay1, ry1) - max(ay0, ry0)
            if iy > 0.0:
                total += ix * iy
    return total


def avoid_boxes(
    x: float,
    y: float,
    w: float,
    h: float,
    forbidden: list[tuple[float, float, float, float]],
    bounds: tuple[float, float, float, float] = (80.0, 70.0, W - 80.0, H - 90.0),
) -> tuple[float, float]:
    """Return closest center (nx, ny) keeping box inside bounds and clear of forbidden rects."""
    bx0, by0, bx1, by1 = bounds
    hw, hh = w * 0.5, h * 0.5
    min_x, max_x = bx0 + hw, bx1 - hw
    min_y, max_y = by0 + hh, by1 - hh

    def _clamp(px: float, py: float) -> tuple[float, float]:
        nx = (bx0 + bx1) * 0.5 if min_x > max_x else max(min_x, min(max_x, float(px)))
        ny = (by0 + by1) * 0.5 if min_y > max_y else max(min_y, min(max_y, float(py)))
        return nx, ny

    cx, cy = _clamp(x, y)
    if not forbidden or _overlap_area((cx - hw, cy - hh, cx + hw, cy + hh), forbidden) == 0.0:
        return cx, cy

    candidates: list[tuple[float, float]] = []
    for d in (80.0, 140.0, 200.0, 280.0, 360.0, 460.0, 580.0, 720.0):
        candidates.extend(((cx, cy - d), (cx, cy + d), (cx - d, cy), (cx + d, cy)))
    for dx in (-420.0, -240.0, 240.0, 420.0):
        for dy in (-220.0, -110.0, 110.0, 220.0):
            candidates.append((cx + dx, cy + dy))
    margin = 16.0
    for rx0, ry0, rx1, ry1 in forbidden:
        candidates.extend((
            (cx, ry0 - hh - margin),
            (cx, ry1 + hh + margin),
            (rx0 - hw - margin, cy),
            (rx1 + hw + margin, cy),
        ))
    for fx in (0.18, 0.35, 0.5, 0.65, 0.82):
        for fy in (0.18, 0.38, 0.62, 0.82):
            candidates.append((lerp(bx0, bx1, fx), lerp(by0, by1, fy)))

    seen: set[tuple[float, float]] = set()
    best_clear: tuple[float, tuple[float, float]] | None = None
    best_overlap: tuple[float, float, tuple[float, float]] | None = None
    for raw_x, raw_y in candidates:
        pt = _clamp(raw_x, raw_y)
        if pt in seen:
            continue
        seen.add(pt)
        nx, ny = pt
        area = _overlap_area((nx - hw, ny - hh, nx + hw, ny + hh), forbidden)
        dist2 = (nx - cx) ** 2 + (ny - cy) ** 2
        if area == 0.0:
            if best_clear is None or dist2 < best_clear[0]:
                best_clear = (dist2, pt)
        elif best_clear is None:
            key = (area, dist2)
            if best_overlap is None or key < (best_overlap[0], best_overlap[1]):
                best_overlap = (area, dist2, pt)

    if best_clear is not None:
        return best_clear[1]
    return best_overlap[2] if best_overlap is not None else (cx, cy)


def poplabel(c, s, x, y, u, size=120, v=LIME, rot=-5, font=None, stroke=15, max_w=900, bg=None):
    """u = seconds since the label's cue (<=0 hidden)."""
    if u <= 0: return
    size = fit_size(s, size, max_w, font); pu = pop(min(u / .3, 1))
    st = stroke if font is None else 0
    scol = INK
    if bg is not None:
        v, st, scol = ensure_readable_style(v, bg, stroke=st, stroke_col=scol)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(pu, pu)
    label(c, s, 0, 0, size, v, font=font, align='center', stroke=st, stroke_col=scol, skew=-0.14 if font is None else 0); c.restore()


def stamp(c, txt, x, y, u, rot=-10, size=150, v=RED, max_w=1100):
    """u = seconds since the stamp's cue / 0.9."""
    if u <= 0: return
    size = fit_size(txt, size, max_w, MARKER)
    sc = 2.6 - 1.6 * ease_out(min(u * 5, 1)); a = min(u * 8, 1); w = text_w(txt, size, MARKER)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(sc, sc)
    for inset, wd in ((0, 13), (18, 5)):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2 - 50 + inset, -size * .98 + inset, w / 2 + 50 - inset, size * .36 - inset), 16, 16), ink(wd, v, 255 * a))
    label(c, txt, 0, 0, size, v, font=MARKER, align='center', skew=0, alpha=a); c.restore()


def tag(c, s, u, x=70, y=H - 86):
    a = ease_out(u * 3)
    if a <= 0: return
    w = text_w(s, 44); c.save(); c.translate(-50 * (1 - a), 0)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x, y - 52, x + w + 64, y + 18), 10, 10), fp((10, 12, 26), 205 * a))
    c.drawRect(skia.Rect(x, y - 52, x + 10, y + 18), fp(GOLD, 255 * a)); label(c, s, x + 34, y, 44, CREAM, alpha=a, skew=-0.12); c.restore()


def lower_third(c, name, sub, u, x=90, y=930):
    if u <= 0: return
    a = back(min(u * 2.6, 1), 1.4); w = max(text_w(name, 76), text_w(sub or '', 40), 380)
    c.save(); c.translate(x, y); c.scale(a, a); rect(c, 0, -74, w + 84, 74, (12, 14, 28), LW * .8)
    c.drawRect(skia.Rect(3, -71, 19, 71), fp(GOLD)); label(c, name, 44, 4, 76, CREAM, skew=-0.12)
    if sub: label(c, sub, 46, 54, 40, GOLD, skew=-0.12)
    c.restore()


def typed(c, text, t, t0, dur, size=140, color='#FFFFFF', y=None, max_w=1640, font=None):
    """White handwriting typed word by word between t0 and t0+dur, centred, wraps to 2-3 lines."""
    font = font or FONT_HAND; lines = wrap(text, size, max_w, font)
    while len(lines) > 3 and size > 60: size *= .88; lines = wrap(text, size, max_w, font)
    words = text.split(); tot = sum(len(w) + 1 for w in words); acc = 0; k = 0
    for w in words:
        if t >= t0 + dur * acc / tot - .04: k += 1
        acc += len(w) + 1
    f = skia.Font(font, size); lh = size * 1.12; y0 = (H / 2 if y is None else y) - lh * (len(lines) - 1) / 2 + size * .32; shown = 0
    for i, ln in enumerate(lines):
        lw_ = ln.split(); n = max(0, min(len(lw_), k - shown)); shown += len(lw_)
        if n: c.drawString(" ".join(lw_[:n]), W / 2 - f.measureText(ln) / 2, y0 + i * lh, f, fp(color))


def ring(c, x, y, rx, ry, u, v=RED, w=14):
    if u <= 0: return
    p = skia.Path(); p.addArc(skia.Rect(x - rx, y - ry, x + rx, y + ry), -110, 352 * ease(min(u, 1))); c.drawPath(p, ink(w, v))


def bubble(c, x, y, w, h, u, text=None, icon=None, tail=(0, 0), t=0.0, thought=True, project_dir=None):
    """Thought/speech bubble centred at x,y; tail points to (tail) in absolute coords."""
    if u <= 0: return
    from .props import draw_prop
    k = back(min(u / .35, 1), 1.5); c.save(); c.translate(x, y); c.scale(k, k)
    if thought:
        for i, r_ in enumerate((14, 22)):
            tx = lerp(tail[0] - x, -w * .2, .35 + i * .3); ty = lerp(tail[1] - y, h * .4, .35 + i * .3); circ(c, tx, ty, r_, '#FFFFFF', LW * .7)
        p = skia.Path()
        for i in range(10):
            a = i * math.pi / 5; p.addOval(skia.Rect(math.cos(a) * w * .42 - w * .18, math.sin(a) * h * .38 - h * .2, math.cos(a) * w * .42 + w * .18, math.sin(a) * h * .38 + h * .2))
        p.addOval(skia.Rect(-w * .44, -h * .4, w * .44, h * .4)); p = skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp)
    else:
        p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), 40, 40))
        tl = skia.Path(); tl.moveTo(-30, h / 2 - 10); tl.lineTo(tail[0] - x, tail[1] - y); tl.lineTo(30, h / 2 - 10); tl.close(); p = skia.Op(p, tl, skia.PathOp.kUnion_PathOp)
    shape(c, p, '#FFFFFF', LW)
    if icon: draw_prop(c, icon, 0, -10, min(w, h) / 520, t, project_dir=project_dir)
    elif text:
        size = 64; lines = wrap(text, size, w * .72)
        while len(lines) > 3 and size > 34: size *= .88; lines = wrap(text, size, w * .72)
        for i, ln in enumerate(lines): label(c, ln, 0, (i - (len(lines) - 1) / 2) * size * 1.1 + size * .32, size, INK, align='center', skew=-0.08)
    c.restore()


def number_badge(c, n, x, y, u, v=GOLD):
    if u <= 0: return
    k = back(min(u / .35, 1), 1.6); c.save(); c.translate(x, y); c.scale(k, k); c.rotate(-6)
    circ(c, 0, 0, 120, v, LW * 1.2); label(c, f"#{n}", 0, 40, 120, INK, font=MARKER, align='center', skew=0); c.restore()


def draw_corner_hud(c, hud, t=0.0):
    """Draw a sleek diegetic top-right HUD pill (clock + optional survival status subline)."""
    if not hud:
        return
    if isinstance(hud, str):
        clock_txt = hud
        sub_txt = ""
        accent = "#28FF9A"
    elif isinstance(hud, dict):
        clock_txt = str(hud.get("clock") or hud.get("text") or "").strip()
        sub_txt = str(hud.get("sub") or "").strip()
        accent = str(hud.get("accent") or "#28FF9A")
    else:
        return
    if not clock_txt and not sub_txt:
        return

    c_sz = 44.0
    s_sz = 26.0
    tw_c = text_w(clock_txt, c_sz) if clock_txt else 0.0
    tw_s = text_w(sub_txt, s_sz) if sub_txt else 0.0
    bw = max(180.0, max(tw_c, tw_s) + 64.0)
    bh = 104.0 if (clock_txt and sub_txt) else 72.0
    x1 = W - 56.0
    x0 = x1 - bw
    y0 = 46.0
    y1 = y0 + bh

    rr = skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), 12.0, 12.0)
    c.drawRRect(rr, fp("#0B101C", 205))
    c.drawRRect(rr, ink(2.5, accent, 175))
    # Pulsing live status dot
    pulse_a = int(170 + 80 * (0.5 + 0.5 * math.sin(float(t) * 4.5)))
    c.drawCircle(x0 + 24.0, y0 + 34.0, 7.0, fp(accent, pulse_a))
    if clock_txt and sub_txt:
        label(c, clock_txt, x0 + 44.0, y0 + 46.0, c_sz, "#FFFFFF", align="left", skew=0)
        label(c, sub_txt, x0 + 44.0, y0 + 84.0, s_sz, accent, align="left", skew=0)
    elif clock_txt:
        label(c, clock_txt, x0 + 44.0, y0 + 50.0, c_sz, "#FFFFFF", align="left", skew=0)
    else:
        label(c, sub_txt, x0 + 44.0, y0 + 46.0, s_sz + 4, accent, align="left", skew=0)
