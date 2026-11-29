"""Smart parametric stateful props drawn with skia-python in the ink style.

All props render centered around (0, 0) at roughly 300px wide so draw_prop() can
position, scale, and rotate them uniformly alongside SVG and legacy icon props.
"""
from __future__ import annotations

import math
import re
from typing import Callable

import skia

from .kit import (
    FONT_HAND,
    GOLD,
    INK,
    KALAM,
    LW,
    RED,
    circ,
    fit_size,
    fp,
    ink,
    label,
    line,
    poly,
    rect,
    rgb,
    shade,
    shape,
    wrap,
)

STATEFUL_KEYS = frozenset((
    "start",
    "rate",
    "speed_min_per_sec",
    "style",
    "fill",
    "liquid",
    "tilt_deg",
    "steam",
    "device",
    "lines",
    "title",
    "screen_bg",
    "speed",
    "slope_deg",
    "vehicle_kind",
))

_CLOCK_RE = re.compile(r"^\s*(\d{1,2})\s*:\s*(\d{2})(?:\s*:\s*(\d{2}))?\s*(am|pm)?\s*$", re.IGNORECASE)


def _safe_float(val, default: float) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        out = float(val)
    except (TypeError, ValueError):
        return default
    return out if math.isfinite(out) else default


def parse_clock_minutes(val: str | float | None, default: float = 420.0) -> float:
    """Parse 'HH:MM' (24h or 12h with optional AM/PM) or numeric minutes into minutes from 00:00."""
    if val is None or isinstance(val, bool):
        return float(default)
    if isinstance(val, (int, float)):
        out = float(val)
        return out if math.isfinite(out) else float(default)
    if not isinstance(val, str):
        return float(default)

    m = _CLOCK_RE.match(val)
    if not m:
        return float(default)

    hour = int(m.group(1))
    minute = int(m.group(2))
    second = int(m.group(3)) if m.group(3) is not None else 0
    ampm = m.group(4).lower() if m.group(4) else None

    if minute > 59 or second > 59:
        return float(default)

    if ampm:
        if hour < 1 or hour > 12:
            return float(default)
        if ampm == "am":
            hour = 0 if hour == 12 else hour
        else:
            hour = 12 if hour == 12 else hour + 12
    else:
        if hour > 23:
            return float(default)

    return hour * 60.0 + minute + second / 60.0


def _draw_analog_face(
    c: skia.Canvas,
    radius: float,
    mins: float,
    dial_col: str = "#FAF4E4",
    shadow_col: str = "#E6DCC2",
) -> None:
    """Draw a cel-shaded analog clock dial, ticks, hands, and glass highlight."""
    dial = skia.Path()
    dial.addCircle(0, 0, radius)
    c.drawPath(dial, fp(dial_col))

    # Hard inner crescent shadow on lower-right
    c.save()
    c.clipPath(dial, doAntiAlias=True)
    lit = skia.Path(dial)
    lit.offset(-radius * 0.10, -radius * 0.12)
    c.drawPath(skia.Op(dial, lit, skia.PathOp.kDifference_PathOp), fp(shadow_col))
    c.restore()
    c.drawPath(dial, ink(LW * 0.85))

    # 12 crisp hour markers
    for i in range(12):
        ang = i * math.tau / 12.0
        major = (i % 3 == 0)
        r_in = radius * (0.74 if major else 0.82)
        r_out = radius * 0.92
        line(
            c,
            r_in * math.sin(ang),
            -r_in * math.cos(ang),
            r_out * math.sin(ang),
            -r_out * math.cos(ang),
            LW * (0.85 if major else 0.5),
            INK,
        )

    # Hands strictly driven by mins (stationary when rate == 0.0)
    min_ang = (mins % 60.0) / 60.0 * math.tau
    hour_ang = ((mins / 60.0) % 12.0) / 12.0 * math.tau
    sec_ang = ((mins * 60.0) % 60.0) / 60.0 * math.tau

    line(c, 0, 0, radius * 0.50 * math.sin(hour_ang), -radius * 0.50 * math.cos(hour_ang), LW * 1.4, INK)
    line(c, 0, 0, radius * 0.76 * math.sin(min_ang), -radius * 0.76 * math.cos(min_ang), LW * 0.95, INK)
    line(
        c,
        -radius * 0.16 * math.sin(sec_ang),
        radius * 0.16 * math.cos(sec_ang),
        radius * 0.80 * math.sin(sec_ang),
        -radius * 0.80 * math.cos(sec_ang),
        LW * 0.45,
        RED,
    )
    circ(c, 0, 0, max(6.0, radius * 0.075), GOLD, LW * 0.65)

    # Small crisp specular highlight arc on upper-left
    hi = skia.Path()
    hi_r = radius * 0.72
    hi.addArc(skia.Rect(-hi_r, -hi_r, hi_r, hi_r), 208, 36)
    c.drawPath(hi, ink(LW * 0.7, "#FFFFFF", 200))


def smart_clock(c: skia.Canvas, t: float, o: dict) -> None:
    """Render a parametric clock ('wall', 'wrist', 'pocket', or 'digital') around (0, 0)."""
    start_mins = parse_clock_minutes(o.get("start", "07:00"))
    speed = _safe_float(o.get("speed_min_per_sec", 1.0), 1.0)
    rate = _safe_float(o.get("rate", 1.0), 1.0)
    mins = start_mins + _safe_float(t, 0.0) * speed * rate
    style = str(o.get("style", "wall") or "wall").lower()

    if style == "wrist":
        strap_col = o.get("strap_color", "#6E442A")
        strap_dark = shade(strap_col, 0.74)
        case_col = o.get("color", "#C6CED8")
        # Top and bottom leather straps
        for y0, y1 in ((-166, -86), (86, 166)):
            p = rect(c, -46, y0, 46, y1, strap_col, 0, r=14)
            c.save()
            c.clipPath(p, doAntiAlias=True)
            c.drawRect(skia.Rect(16, y0, 50, y1), fp(strap_dark))
            c.restore()
            c.drawPath(p, ink(LW))
            # Subtle stitching
            for sx in (-30, 30):
                line(c, sx, y0 + 14, sx, y1 - 14, LW * 0.35, "#D9B890")
        # Top buckle & bottom strap holes
        rect(c, -52, -162, 52, -142, "#B0B9C6", LW * 0.8, r=6)
        for hy in (116, 138):
            circ(c, 0, hy, 4.5, INK, 0)
        # Crown on right
        rect(c, 92, -14, 118, 14, "#B0B9C6", LW * 0.85, r=6)
        # Circular metallic case with cel shadow
        case_p = skia.Path()
        case_p.addCircle(0, 0, 104)
        c.drawPath(case_p, fp(case_col))
        c.save()
        c.clipPath(case_p, doAntiAlias=True)
        sh = skia.Path(case_p)
        sh.offset(-14, -12)
        c.drawPath(skia.Op(case_p, sh, skia.PathOp.kDifference_PathOp), fp(shade(case_col, 0.78)))
        c.restore()
        c.drawPath(case_p, ink(LW))
        _draw_analog_face(c, 84.0, mins)
        return

    if style == "pocket":
        gold_col = o.get("color", "#E6B44C")
        gold_dark = shade(gold_col, 0.76)
        # Top bow ring
        bow = skia.Path()
        bow.addOval(skia.Rect(-36, -166, 36, -110))
        c.drawPath(bow, ink(LW * 1.9, INK))
        c.drawPath(bow, ink(LW * 0.95, gold_col))
        # Neck + fluted crown
        rect(c, -16, -124, 16, -96, gold_col, LW * 0.85, r=4)
        rect(c, -26, -138, 26, -116, gold_col, LW * 0.85, r=8)
        # Round gold case
        case_p = skia.Path()
        case_p.addCircle(0, 16, 118)
        c.drawPath(case_p, fp(gold_col))
        c.save()
        c.clipPath(case_p, doAntiAlias=True)
        sh = skia.Path(case_p)
        sh.offset(-16, -14)
        c.drawPath(skia.Op(case_p, sh, skia.PathOp.kDifference_PathOp), fp(gold_dark))
        c.restore()
        c.drawPath(case_p, ink(LW))
        c.save()
        c.translate(0, 16)
        _draw_analog_face(c, 96.0, mins, dial_col="#FDF6E3", shadow_col="#EAE0C5")
        c.restore()
        return

    if style == "digital":
        body_col = o.get("color", "#2E3442")
        screen_bg = o.get("screen_bg", "#132226")
        digit_col = o.get("digit_color", "#7CF0A0")
        # Top snooze button and bottom feet
        rect(c, -52, -108, 52, -82, RED, LW * 0.9, r=8)
        rect(c, -124, 82, -78, 108, "#1F232E", LW * 0.85, r=8)
        rect(c, 78, 82, 124, 108, "#1F232E", LW * 0.85, r=8)
        # Housing with hard right shadow
        body = rect(c, -152, -88, 152, 92, body_col, 0, r=24)
        c.save()
        c.clipPath(body, doAntiAlias=True)
        c.drawRect(skia.Rect(112, -92, 158, 96), fp(shade(body_col, 0.72)))
        c.drawRect(skia.Rect(-156, 68, 158, 96), fp(shade(body_col, 0.72)))
        c.drawLine(-132, -74, 96, -74, ink(LW * 0.65, "#5A6275"))
        c.restore()
        c.drawPath(body, ink(LW))
        # Recessed screen
        rect(c, -128, -62, 128, 66, screen_bg, LW * 0.85, r=12)
        total_m = int(math.floor(mins)) % 1440
        hh, mm = divmod(total_m, 60)
        txt = f"{hh:02d}:{mm:02d}"
        fs = fit_size(txt, 88, 224, KALAM)
        label(c, txt, 0, 30, fs, digit_col, font=KALAM, align="center", skew=0)
        return

    # Default: 'wall' clock
    bezel_col = o.get("color", "#D29B44")
    bezel_dark = shade(bezel_col, 0.76)
    bezel = skia.Path()
    bezel.addCircle(0, 0, 142)
    c.drawPath(bezel, fp(bezel_col))
    c.save()
    c.clipPath(bezel, doAntiAlias=True)
    sh = skia.Path(bezel)
    sh.offset(-18, -16)
    c.drawPath(skia.Op(bezel, sh, skia.PathOp.kDifference_PathOp), fp(bezel_dark))
    c.restore()
    c.drawPath(bezel, ink(LW))
    _draw_analog_face(c, 118.0, mins)


def smart_mug(c: skia.Canvas, t: float, o: dict) -> None:
    """Render a ceramic mug around (0, 0) with fill level, tilt, spill droplets, and steam."""
    fill = max(0.0, min(1.0, _safe_float(o.get("fill", 0.8), 0.8)))
    liquid = o.get("liquid", "#4A2A18")
    tilt_deg = max(-60.0, min(60.0, _safe_float(o.get("tilt_deg", 0.0), 0.0)))
    steam = bool(o.get("steam", True))
    body_col = o.get("color", "#F4EFE2")
    body_shadow = shade(body_col, 0.82)
    inner_col = shade(body_col, 0.72)
    t_val = _safe_float(t, 0.0)

    # Rising steam wisps in world space above rim
    if steam and fill > 0.05:
        rad = math.radians(tilt_deg)
        rim_cx = -8.0 * math.cos(rad) + 86.0 * math.sin(rad)
        rim_cy = -8.0 * math.sin(rad) - 86.0 * math.cos(rad)
        for idx, ox in enumerate((-38.0, 0.0, 38.0)):
            phase = t_val * 2.6 + idx * 1.9
            wisp = skia.Path()
            x0 = rim_cx + ox
            y0 = rim_cy - 18.0
            wisp.moveTo(x0, y0)
            wisp.cubicTo(
                x0 - 16.0 * math.sin(phase),
                y0 - 22.0,
                x0 + 18.0 * math.cos(phase),
                y0 - 44.0,
                x0 + 6.0 * math.sin(phase + 0.8),
                y0 - 66.0,
            )
            c.drawPath(wisp, ink(LW * 0.8, "#CEC4B0", 190))

    # Mug body rotated around (0, 10)
    c.save()
    c.translate(0, 10)
    c.rotate(tilt_deg)
    c.translate(0, -10)

    # Ceramic D-handle on the right (drawn with outer fill + inner cutout stroke)
    handle = skia.Path()
    handle.moveTo(68, -48)
    handle.cubicTo(148, -54, 152, 54, 66, 54)
    c.drawPath(handle, ink(LW * 4.4, INK))
    c.drawPath(handle, ink(LW * 2.4, body_col))
    # Subtle inner shadow along lower curve of handle
    handle_sh = skia.Path()
    handle_sh.moveTo(122, 10)
    handle_sh.cubicTo(116, 42, 92, 52, 68, 52)
    c.drawPath(handle_sh, ink(LW * 0.9, body_shadow))

    # Slightly tapered ceramic cylinder body
    body = skia.Path()
    body.moveTo(-98, -80)
    body.lineTo(78, -80)
    body.lineTo(72, 92)
    body.cubicTo(70, 122, 26, 130, -10, 130)
    body.cubicTo(-46, 130, -90, 122, -92, 92)
    body.close()

    c.drawPath(body, fp(body_col))
    c.save()
    c.clipPath(body, doAntiAlias=True)
    # 1 hard cel shadow on right side
    c.drawRect(skia.Rect(24, -84, 86, 136), fp(body_shadow))
    # Crisp vertical specular highlight on left
    rect(c, -76, -42, -62, 82, "#FFFFFF", 0, r=7)
    c.restore()
    c.drawPath(body, ink(LW))

    # Rim opening & responsive liquid surface
    rim_rect = skia.Rect(-98, -106, 78, -54)
    rim = skia.Path()
    rim.addOval(rim_rect)
    c.drawPath(rim, fp(inner_col))

    if fill > 0.01:
        c.save()
        c.clipPath(rim, doAntiAlias=True)
        # Liquid rises toward rim top as fill increases and leans toward the tilt side
        drop_y = (1.0 - fill) * 34.0
        lean_x = max(-1.0, min(1.0, tilt_deg / 45.0)) * 26.0
        c.save()
        c.translate(-10.0 + lean_x, -76.0 + drop_y)
        c.rotate(-tilt_deg * 0.65)
        c.drawOval(skia.Rect(-108, -28, 108, 42), fp(liquid))
        # Subtle warm highlight crescent on coffee surface
        hi_arc = skia.Path()
        hi_arc.addArc(skia.Rect(-68, -18, 48, 12), 195, 58)
        c.drawPath(hi_arc, ink(LW * 0.55, shade(liquid, 1.38), 190))
        c.restore()
        c.restore()

    c.drawPath(rim, ink(LW))
    c.restore()

    # Spill stream and droplets when tilted steeply (abs(tilt_deg) >= 38)
    if abs(tilt_deg) >= 38.0 and fill > 0.05:
        sign = 1.0 if tilt_deg >= 0.0 else -1.0
        lip_local_x = 76.0 if sign > 0 else -96.0
        lip_local_y = -80.0
        rad = math.radians(tilt_deg)
        dx = lip_local_x
        dy = lip_local_y - 10.0
        lip_x = dx * math.cos(rad) - dy * math.sin(rad)
        lip_y = 10.0 + dx * math.sin(rad) + dy * math.cos(rad)

        # Pouring arc from the rim lip curving downward
        stream = skia.Path()
        stream.moveTo(lip_x, lip_y)
        stream.quadTo(lip_x + sign * 28.0, lip_y + 22.0, lip_x + sign * 36.0, lip_y + 82.0)
        c.drawPath(stream, ink(LW * 2.2, INK))
        c.drawPath(stream, ink(LW * 1.15, liquid))

        # 3 falling cel-shaded droplets below stream
        for i in range(3):
            u = (t_val * 1.4 + i * 0.33) % 1.0
            px = lip_x + sign * (34.0 + i * 9.0)
            py = lip_y + 76.0 + u * 64.0
            r_drop = 9.0 - i * 1.2
            dp = skia.Path()
            dp.moveTo(px, py - r_drop * 1.5)
            dp.cubicTo(px + r_drop, py - r_drop * 0.2, px + r_drop, py + r_drop, px, py + r_drop)
            dp.cubicTo(px - r_drop, py + r_drop, px - r_drop, py - r_drop * 0.2, px, py - r_drop * 1.5)
            dp.close()
            shape(c, dp, liquid, LW * 0.65)
            c.drawCircle(px - r_drop * 0.28, py + r_drop * 0.1, 2.2, fp("#FFFFFF", 210))


def _contrast_palette(bg_hex: str) -> tuple[str, str, str]:
    """Choose high-contrast title, body, and divider colors for a given screen background."""
    try:
        r, g, b = rgb(bg_hex)
    except Exception:
        r, g, b = (244, 247, 251)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if lum < 128.0:
        return ("#FFF8E3", "#E8F2F6", "#78A092")
    return ("#18161B", "#2E2C36", "#C4CEDB")


def smart_screen(c: skia.Canvas, t: float, o: dict) -> None:
    """Render a phone, laptop, monitor, or board with wrapped, high-contrast title & lines."""
    device = str(o.get("device", "phone") or "phone").lower()
    if device not in ("phone", "laptop", "monitor", "board"):
        device = "phone"

    default_bg = "#244A3A" if device == "board" else "#F4F7FB"
    screen_bg = o.get("screen_bg") or default_bg
    title_col, body_col, rule_col = _contrast_palette(screen_bg)

    if device == "phone":
        frame = rect(c, -106, -166, 106, 166, "#2A2D38", 0, r=28)
        c.save()
        c.clipPath(frame, doAntiAlias=True)
        c.drawRect(skia.Rect(78, -170, 112, 170), fp("#1C1E26"))
        c.restore()
        c.drawPath(frame, ink(LW))
        sx0, sy0, sx1, sy1 = -88.0, -134.0, 88.0, 134.0
        rect(c, sx0, sy0, sx1, sy1, screen_bg, LW * 0.75, r=12)
        rect(c, -26, -154, 26, -145, "#4E5366", 0, r=4)
        rect(c, -30, 146, 30, 154, "#5A6074", 0, r=4)
    elif device == "laptop":
        lid = rect(c, -164, -136, 164, 66, "#2B2F3B", 0, r=14)
        c.save()
        c.clipPath(lid, doAntiAlias=True)
        c.drawRect(skia.Rect(136, -140, 170, 70), fp("#1C1E27"))
        c.restore()
        c.drawPath(lid, ink(LW))
        sx0, sy0, sx1, sy1 = -146.0, -118.0, 146.0, 48.0
        rect(c, sx0, sy0, sx1, sy1, screen_bg, LW * 0.75, r=6)
        base = poly(c, [(-198, 66), (198, 66), (222, 112), (-222, 112)], "#C8CFD9", LW)
        c.save()
        c.clipPath(base, doAntiAlias=True)
        c.drawRect(skia.Rect(-226, 94, 226, 116), fp("#9BA3B3"))
        c.restore()
        c.drawPath(base, ink(LW))
        rect(c, -36, 68, 36, 78, "#8A92A2", 0, r=4)
    elif device == "monitor":
        # Stand neck and base behind monitor
        rect(c, -26, 60, 26, 114, "#9BA3B3", LW * 0.9)
        rect(c, -84, 108, 84, 130, "#C4CBD6", LW, r=8)
        frame = rect(c, -174, -142, 174, 66, "#2B2F3B", 0, r=14)
        c.save()
        c.clipPath(frame, doAntiAlias=True)
        c.drawRect(skia.Rect(146, -146, 180, 70), fp("#1C1E27"))
        c.restore()
        c.drawPath(frame, ink(LW))
        sx0, sy0, sx1, sy1 = -156.0, -124.0, 156.0, 40.0
        rect(c, sx0, sy0, sx1, sy1, screen_bg, LW * 0.75, r=6)
        circ(c, 0, 53, 5, "#64D97B", 0)
    else:  # board
        frame = rect(c, -178, -132, 178, 114, "#9C653A", 0, r=12)
        c.save()
        c.clipPath(frame, doAntiAlias=True)
        c.drawRect(skia.Rect(148, -136, 184, 118), fp("#764A28"))
        c.restore()
        c.drawPath(frame, ink(LW))
        sx0, sy0, sx1, sy1 = -158.0, -112.0, 158.0, 92.0
        rect(c, sx0, sy0, sx1, sy1, screen_bg, LW * 0.75, r=4)
        # Chalk tray ledge + chalk + eraser
        rect(c, -188, 106, 188, 128, "#84522C", LW * 0.95, r=6)
        rect(c, -108, 96, -54, 106, "#FAF7EE", LW * 0.55, r=3)
        rect(c, 58, 92, 114, 106, "#D46E54", LW * 0.55, r=3)

    # Render title & wrapped lines clipped inside screen bounds
    title = str(o.get("title", "") or "").strip()
    raw_lines = o.get("lines")
    if raw_lines is None:
        fallback = o.get("text")
        lines_in = [str(fallback)] if fallback else []
    elif isinstance(raw_lines, str):
        lines_in = [raw_lines]
    else:
        lines_in = [str(item) for item in raw_lines if item is not None and str(item).strip()]

    pad_x = 14.0
    pad_y = 14.0
    inner_w = max(40.0, (sx1 - sx0) - pad_x * 2.0)
    cx = (sx0 + sx1) * 0.5

    c.save()
    c.clipRect(skia.Rect(sx0 + 3, sy0 + 3, sx1 - 3, sy1 - 3))

    # Subtle diagonal specular glare on electronic screens
    if device != "board":
        glare = skia.Path()
        glare.moveTo(sx0 + 18, sy0)
        glare.lineTo(sx0 + 52, sy0)
        glare.lineTo(sx0, sy0 + 52)
        glare.lineTo(sx0, sy0 + 18)
        glare.close()
        c.drawPath(glare, fp("#FFFFFF", 55))

    cur_y = sy0 + pad_y
    if title:
        base_title_sz = 28.0 if device == "phone" else 34.0
        tsz = fit_size(title, base_title_sz, inner_w, KALAM)
        cur_y += tsz * 0.92
        label(c, title, cx, cur_y, tsz, title_col, font=KALAM, align="center", skew=0)
        cur_y += 10.0
        line(c, sx0 + pad_x, cur_y, sx1 - pad_x, cur_y, 2.5, rule_col)
        cur_y += 12.0

    if lines_in:
        avail_h = max(24.0, (sy1 - pad_y) - cur_y)
        body_sz = 26.0 if device == "phone" else 30.0
        wrapped: list[str] = []
        # Shrink font size until all wrapped lines fit cleanly inside screen height
        for _ in range(6):
            wrapped = []
            for ln in lines_in:
                wrapped.extend(wrap(ln, body_sz, inner_w, FONT_HAND) or [ln])
            line_h = body_sz * 1.24
            if len(wrapped) * line_h <= avail_h or body_sz <= 14.0:
                break
            body_sz = max(14.0, body_sz * 0.84)

        line_h = body_sz * 1.24
        max_rows = max(1, int(avail_h // line_h))
        for row_idx, ln in enumerate(wrapped[:max_rows]):
            fs = fit_size(ln, body_sz, inner_w, FONT_HAND)
            y_pos = cur_y + (row_idx + 1) * line_h - body_sz * 0.22
            label(c, ln, sx0 + pad_x, y_pos, fs, body_col, font=FONT_HAND, align="left", skew=0)

    c.restore()


def _draw_spoked_wheel(
    c: skia.Canvas,
    cx: float,
    cy: float,
    radius: float,
    angle_rad: float,
    spokes: int = 6,
    rim_col: str = "#D5DCE4",
    hub_col: str = "#F2C14E",
) -> None:
    """Draw a cel-shaded wheel with rotating spokes driven by angle_rad."""
    circ(c, cx, cy, radius, "#2A2B34", LW)
    inner_r = radius * 0.62
    circ(c, cx, cy, inner_r, rim_col, LW * 0.7)
    for i in range(spokes):
        a = angle_rad + i * math.tau / spokes
        line(
            c,
            cx,
            cy,
            cx + inner_r * 0.92 * math.cos(a),
            cy + inner_r * 0.92 * math.sin(a),
            LW * 0.55,
            INK,
        )
    circ(c, cx, cy, max(5.0, radius * 0.20), hub_col, LW * 0.55)


def smart_vehicle(c: skia.Canvas, t: float, o: dict) -> None:
    """Render a vehicle ('bus', 'car', 'cart', or 'bicycle') with rotating wheels and slope tilt."""
    vkind = str(o.get("vehicle_kind") or o.get("kind") or "bus").lower()
    if vkind not in ("bus", "car", "cart", "bicycle"):
        vkind = "car"
    speed = _safe_float(o.get("speed", 1.0), 1.0)
    slope_deg = _safe_float(o.get("slope_deg", 0.0), 0.0)
    wheel_ang = speed * _safe_float(t, 0.0) * 3.0

    c.save()
    c.rotate(-slope_deg)

    if vkind == "bus":
        body_col = o.get("color", "#EAA938")
        body_dark = shade(body_col, 0.80)
        body = rect(c, -162, -96, 162, 62, body_col, 0, r=20)
        c.save()
        c.clipPath(body, doAntiAlias=True)
        # Hard cel shadow along lower belt and rear
        c.drawRect(skia.Rect(-166, 22, 166, 66), fp(body_dark))
        c.drawRect(skia.Rect(-166, -100, -136, 66), fp(body_dark))
        # Subtle cream racing stripe
        c.drawRect(skia.Rect(-166, 8, 166, 22), fp("#FAF3E0"))
        c.restore()
        c.drawPath(body, ink(LW))
        # Destination header & row of 4 cel-shaded windows
        rect(c, 74, -84, 144, -64, "#2B3240", LW * 0.55, r=4)
        for wx0 in (-136, -68, 0, 68):
            wx1 = wx0 + 56 if wx0 < 68 else 144
            rect(c, wx0, -56, wx1, 0, "#B8E1F2", LW * 0.75, r=6)
            line(c, wx0 + 10, -48, wx0 + 24, -12, LW * 0.5, "#FFFFFF", 180)
        # Headlight, taillight, bumpers
        rect(c, 144, 18, 162, 42, "#FFE57F", LW * 0.65, r=4)
        rect(c, -162, 22, -148, 44, RED, LW * 0.65, r=4)
        rect(c, -172, 48, -138, 62, "#8F98A6", LW * 0.7, r=4)
        rect(c, 138, 48, 172, 62, "#8F98A6", LW * 0.7, r=4)
        _draw_spoked_wheel(c, -94, 66, 36, wheel_ang, spokes=6)
        _draw_spoked_wheel(c, 94, 66, 36, wheel_ang, spokes=6)
    elif vkind == "car":
        body_col = o.get("color", "#D14646")
        body_dark = shade(body_col, 0.78)
        body = skia.Path()
        body.moveTo(-162, 54)
        body.lineTo(-154, -4)
        body.lineTo(-92, -14)
        body.lineTo(-48, -86)
        body.lineTo(72, -86)
        body.lineTo(118, -14)
        body.lineTo(162, 0)
        body.lineTo(162, 54)
        body.close()
        c.drawPath(body, fp(body_col))
        c.save()
        c.clipPath(body, doAntiAlias=True)
        c.drawRect(skia.Rect(-168, 26, 168, 58), fp(body_dark))
        c.restore()
        c.drawPath(body, ink(LW))
        # Cabin windows
        poly(c, [(-38, -72), (10, -72), (10, -18), (-76, -18)], "#B8E1F2", LW * 0.75)
        poly(c, [(24, -72), (66, -72), (102, -18), (24, -18)], "#B8E1F2", LW * 0.75)
        line(c, -26, -64, -46, -26, LW * 0.5, "#FFFFFF", 180)
        # Headlight & taillight
        rect(c, 144, 6, 162, 26, "#FFE57F", LW * 0.6, r=4)
        rect(c, -158, 6, -144, 26, "#FF8A65", LW * 0.6, r=4)
        _draw_spoked_wheel(c, -94, 58, 38, wheel_ang, spokes=6)
        _draw_spoked_wheel(c, 94, 58, 38, wheel_ang, spokes=6)
    elif vkind == "cart":
        metal = o.get("color", "#D2DAE2")
        # Push handle + red grip
        line(c, -150, -98, -110, -98, LW * 1.6, RED)
        line(c, -116, -98, -84, 52, LW * 1.1, INK)
        # Angled wire basket
        basket = poly(c, [(-106, -68), (134, -56), (102, 34), (-84, 34)], metal, LW)
        c.save()
        c.clipPath(basket, doAntiAlias=True)
        c.drawRect(skia.Rect(-110, 10, 140, 40), fp("#A9B5C2"))
        c.restore()
        c.drawPath(basket, ink(LW))
        for gx in (-54, -8, 38, 84):
            line(c, gx, -62, gx - 10, 34, LW * 0.65, INK)
        for gy in (-32, 2):
            line(c, -98, gy, 122, gy + 4, LW * 0.65, INK)
        # Lower chassis bar
        line(c, -84, 56, 98, 56, LW * 1.1, INK)
        line(c, 86, 34, 98, 56, LW * 1.0, INK)
        _draw_spoked_wheel(c, -70, 78, 26, wheel_ang, spokes=4, rim_col="#E4E9EF")
        _draw_spoked_wheel(c, 84, 78, 26, wheel_ang, spokes=4, rim_col="#E4E9EF")
    else:  # bicycle
        frame_col = o.get("color", "#C83A40")
        _draw_spoked_wheel(c, -106, 46, 56, wheel_ang, spokes=8, rim_col="#E9F0F2")
        _draw_spoked_wheel(c, 106, 46, 56, wheel_ang, spokes=8, rim_col="#E9F0F2")
        # Classic diamond tubular frame with crisp ink outline
        segs = (
            (-106, 46, -42, -46),
            (-42, -46, 10, 46),
            (10, 46, -106, 46),
            (-42, -46, 70, -46),
            (70, -46, 106, 46),
            (70, -46, 10, 46),
            (-42, -46, -50, -68),
            (70, -46, 62, -88),
        )
        for x0, y0, x1, y1 in segs:
            line(c, x0, y0, x1, y1, LW * 2.1, INK)
        for x0, y0, x1, y1 in segs:
            line(c, x0, y0, x1, y1, LW * 0.95, frame_col)
        # Saddle + handlebars + crank
        rect(c, -76, -78, -24, -64, "#5E3B26", LW * 0.8, r=7)
        line(c, 62, -88, 96, -88, LW * 1.25, INK)
        line(c, 96, -88, 104, -74, LW * 1.15, INK)
        circ(c, 10, 46, 14, "#B8C0CC", LW * 0.8)

    c.restore()


SMART_PROPS: dict[str, Callable] = {
    "smart_clock": smart_clock,
    "clock": smart_clock,
    "wristwatch": lambda c, t, o: smart_clock(c, t, {**o, "style": o.get("style", "wrist")}),
    "pocket_watch": lambda c, t, o: smart_clock(c, t, {**o, "style": o.get("style", "pocket")}),
    "mug": smart_mug,
    "coffee_mug": smart_mug,
    "screen": smart_screen,
    "vehicle": smart_vehicle,
}
