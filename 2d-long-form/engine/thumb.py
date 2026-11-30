"""High-CTR YouTube thumbnail generator (1280x720) directly from story.json."""
from __future__ import annotations

import json
import math
import os
import skia

from .kit import (
    C,
    FONT_HAND,
    H,
    INK,
    LINEAR,
    MARKER,
    W,
    draw_char,
    fit_size,
    fp,
    hx,
    ink,
    label,
    line,
    linear,
    make_look,
    np_image,
    np_surface,
    sp,
    text_w,
)
from .layers import _blur_rgba_inplace, draw_set_flat
from .modifiers import draw_lighting_mood, draw_shadow_mask
from .sets import SETS
from .shots import EMOTIONS, POSES


def _draw_pill_badge(c: skia.Canvas, text: str, cx: float, cy: float, bg_hex: str, size: float = 64.0) -> None:
    font = MARKER
    sz = fit_size(text, size, 460.0, font)
    tw = text_w(text, sz, font)
    pad_x, pad_y = 38.0, 22.0
    bw, bh = tw + pad_x * 2.0, sz + pad_y * 2.0
    rect = skia.Rect(cx - bw * 0.5, cy - bh * 0.5, cx + bw * 0.5, cy + bh * 0.5)
    rr = skia.RRect.MakeRectXY(rect, 24.0, 24.0)
    # Drop shadow
    c.drawRRect(skia.RRect.MakeRectXY(rect.makeOffset(8, 10), 24.0, 24.0), fp("#000000", 130))
    c.drawRRect(rr, fp(bg_hex))
    c.drawRRect(rr, ink(7.0, INK))
    label(c, text, cx, cy + sz * 0.34, sz, "#FFFFFF", font=font, align="center", stroke=8.0, stroke_col=INK, skew=-0.06)


def _draw_tally_marks(c: skia.Canvas, x0: float, y0: float, count: int = 24) -> None:
    groups = max(1, min(8, count // 5))
    gx, gy = x0, y0
    for g in range(groups):
        for i in range(4):
            lx = gx + i * 16.0
            line(c, lx, gy, lx - 3.0, gy + 54.0, w=5.0, v="#E8E4D8", a=165)
        line(c, gx - 8.0, gy + 46.0, gx + 58.0, gy + 8.0, w=5.5, v="#E8E4D8", a=175)
        gx += 86.0
        if g == 2:
            gx = x0
            gy += 74.0


def _draw_cracks(c: skia.Canvas, ox: float, oy: float) -> None:
    branches = [
        [(0, 0), (-110, 85), (-230, 140), (-340, 240)],
        [(0, 0), (-75, 160), (-135, 310), (-90, 440)],
        [(0, 0), (-190, 35), (-350, 15)],
        [(-110, 85), (-180, 195), (-250, 270)],
        [(-75, 160), (-20, 260), (20, 360)],
    ]
    for pts in branches:
        for i in range(len(pts) - 1):
            x1, y1 = ox + pts[i][0], oy + pts[i][1]
            x2, y2 = ox + pts[i + 1][0], oy + pts[i + 1][1]
            line(c, x1 + 2, y1 + 2, x2 + 2, y2 + 2, w=4.5, v="#0A0E18", a=175)
            line(c, x1, y1, x2, y2, w=2.5, v="#E4F2FF", a=185)


def _draw_danger_silhouettes(c: skia.Canvas) -> None:
    # Subtle looming dark figures with glowing eyes in the right-side background
    for sx, sy, sc in ((1670.0, 760.0, 0.82), (1815.0, 810.0, 0.92)):
        p = skia.Path()
        p.addCircle(sx, sy - 270.0 * sc, 72.0 * sc)
        c.drawPath(p, fp("#070912", 215))
        body = skia.RRect.MakeRectXY(
            skia.Rect(sx - 82.0 * sc, sy - 205.0 * sc, sx + 82.0 * sc, sy + 120.0 * sc),
            44.0 * sc,
            44.0 * sc,
        )
        c.drawRRect(body, fp("#070912", 215))
        # Eerie glowing eyes
        for ex in (-22.0, 22.0):
            c.drawOval(
                skia.Rect(sx + (ex - 11) * sc, sy - 278 * sc, sx + (ex + 11) * sc, sy - 262 * sc),
                fp("#FFE8A3", 230),
            )


def _lightning_points() -> list[tuple[float, float]]:
    return [
        (985.0, -20.0),
        (925.0, 230.0),
        (1005.0, 295.0),
        (910.0, 560.0),
        (995.0, 625.0),
        (915.0, 880.0),
        (975.0, 1100.0),
    ]


def _render_set_bg(set_name: str, time_of_day: str, blur_sig: float = 4.0, spec_extra: dict | None = None) -> skia.Image:
    buf, surf = np_surface(W, H)
    c = surf.getCanvas()
    c.clear(C((12, 16, 28)))
    set_fn = SETS.get(set_name, SETS["office"])
    spec = dict(spec_extra or {})
    spec["time"] = time_of_day
    draw_set_flat(c, set_fn, spec)
    if blur_sig > 0:
        _blur_rgba_inplace(buf, blur_sig)
    return np_image(buf)


def _draw_actor_pose(c: skia.Canvas, look: dict, x: float, y: float, scale: float, face: float, emotion: str, pose: str, rim: str | None = None, sweat: float = -1.0) -> None:
    eyes, mouth, brow, btilt, ex = EMOTIONS.get(emotion, EMOTIONS["neutral"])
    arms = POSES.get(pose, POSES["idle"])
    draw_char(
        c, x, y, scale, look,
        face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=btilt,
        arms=arms, sweat=sweat if (sweat >= 0 or ex.get("sweat")) else -1.0,
        light=1 if face < 0 else -1, rim=rim, extras=ex, t=0.5,
    )


def render_thumbnail(project_dir: str, out_path: str | None = None) -> str:
    """Render a 1280x720 YouTube thumbnail from ``<project_dir>/story.json``."""
    story_path = os.path.join(project_dir, "story.json")
    with open(story_path, encoding="utf-8") as fh:
        story = json.load(fh)

    cfg = story.get("thumbnail") if isinstance(story.get("thumbnail"), dict) else {}
    layout = str(cfg.get("layout") or "split_lightning").strip().lower()
    cast_raw = story.get("cast") or {}
    who_id = cfg.get("who") or (next(iter(cast_raw.keys())) if cast_raw else None)
    look = make_look(cast_raw.get(who_id, {})) if who_id else make_look({"outfit": "hoodie", "color": "#D9A441"})

    # Infer default set from first world shot
    default_set = "office"
    for sh in story.get("shots") or []:
        if sh.get("set") in SETS and sh.get("set") not in ("void", "black", "board", "table", "map"):
            default_set = sh["set"]
            break
    set_name = str(cfg.get("set") or default_set)
    if set_name not in SETS:
        set_name = default_set

    buf, surf = np_surface(W, H)
    c = surf.getCanvas()
    c.clear(C((10, 14, 24)))

    if layout == "dramatic_single":
        bg_img = _render_set_bg(set_name, str(cfg.get("time") or "night"), blur_sig=float(cfg.get("blur", 5.0)))
        c.drawImage(bg_img, 0, 0, LINEAR)
        c.drawRect(skia.Rect(0, 0, W, H), fp("#080C18", 95))
        draw_shadow_mask(c, {"shadow_mask": cfg.get("shadow_mask", "blinds")}, 0.5)
        draw_lighting_mood(c, {"lighting_mood": cfg.get("lighting_mood", "emergency_red_pulse")}, 0.5)
        if cfg.get("tally"):
            _draw_tally_marks(c, 120.0, 210.0, int(cfg.get("tally", 20)))
        if cfg.get("danger_silhouettes"):
            _draw_danger_silhouettes(c)
        _draw_actor_pose(
            c, look,
            x=float(cfg.get("actor_x", 560.0)), y=float(cfg.get("actor_y", 1180.0)),
            scale=float(cfg.get("actor_scale", 1.78)), face=0.55,
            emotion=str(cfg.get("emotion") or "shocked"),
            pose=str(cfg.get("pose") or "stressed"),
            rim="#FF8A80", sweat=0.6,
        )
        if cfg.get("badge"):
            _draw_pill_badge(c, str(cfg["badge"]), 1520.0, 150.0, str(cfg.get("badge_color") or "#E53935"), size=72.0)
        headline = str(cfg.get("headline") or story.get("title") or "").upper()
        if headline:
            sz = fit_size(headline, 148.0, 1020.0, MARKER)
            label(c, headline, 1420.0, 620.0, sz, "#FFE24A", font=MARKER, align="center", stroke=16.0, stroke_col=INK, skew=-0.08)
    else:
        # Default: proven split_lightning Before/After layout (DAY 1 vs DAY 30)
        pts = _lightning_points()
        left_poly = skia.Path()
        left_poly.moveTo(0, 0)
        for px, py in pts:
            left_poly.lineTo(px, py)
        left_poly.lineTo(0, H)
        left_poly.close()

        right_poly = skia.Path()
        right_poly.moveTo(W, 0)
        for px, py in pts:
            right_poly.lineTo(px, py)
        right_poly.lineTo(W, H)
        right_poly.close()

        # Left half: bright, calm Day 1
        c.save()
        c.clipPath(left_poly, doAntiAlias=True)
        bg_left = _render_set_bg(str(cfg.get("left_set") or set_name), "day", blur_sig=3.5)
        c.drawImage(bg_left, 0, 0, LINEAR)
        _draw_actor_pose(
            c, look,
            x=470.0, y=1160.0, scale=1.72, face=0.45,
            emotion=str(cfg.get("left_emotion") or "happy"),
            pose=str(cfg.get("left_pose") or "present"),
            rim=None, sweat=-1.0,
        )
        _draw_pill_badge(c, str(cfg.get("left_badge") or "NGÀY 1"), 300.0, 125.0, str(cfg.get("left_color") or "#1FA866"), size=68.0)
        c.restore()

        # Right half: dark, emergency Day 30
        c.save()
        c.clipPath(right_poly, doAntiAlias=True)
        bg_right = _render_set_bg(str(cfg.get("right_set") or set_name), "night", blur_sig=4.5)
        c.drawImage(bg_right, 0, 0, LINEAR)
        c.drawRect(skia.Rect(0, 0, W, H), fp("#060A16", 120))
        right_mood = str(cfg.get("right_mood") or "emergency_red_pulse")
        draw_lighting_mood(c, {"lighting_mood": {"mode": right_mood, "intensity": 1.25}}, 0.3)
        if cfg.get("tally", 20):
            _draw_tally_marks(c, 1060.0, 250.0, int(cfg.get("tally", 20)))
        if cfg.get("danger_silhouettes", True):
            _draw_danger_silhouettes(c)
        if cfg.get("cracks", True):
            _draw_cracks(c, 1900.0, 30.0)
        _draw_actor_pose(
            c, look,
            x=1430.0, y=1160.0, scale=1.72, face=-0.45,
            emotion=str(cfg.get("right_emotion") or "shocked"),
            pose=str(cfg.get("right_pose") or "stressed"),
            rim="#FF6E6E" if "red" in right_mood else "#5CFFAC",
            sweat=0.65,
        )
        _draw_pill_badge(c, str(cfg.get("right_badge") or "NGÀY 30"), 1610.0, 125.0, str(cfg.get("right_color") or "#E53935"), size=68.0)
        c.restore()

        # Jagged white lightning divider
        bolt = skia.Path()
        bolt.moveTo(pts[0][0], pts[0][1])
        for px, py in pts[1:]:
            bolt.lineTo(px, py)
        c.drawPath(bolt, ink(30.0, "#70E1FF", 95))
        c.drawPath(bolt, ink(18.0, "#0A0E18", 210))
        c.drawPath(bolt, ink(11.0, "#FFFFFF", 255))

        headline = str(cfg.get("headline") or "").strip().upper()
        if headline:
            bar = linear(0, H - 270, 0, H, [hx("#000000", 0), hx("#05070E", 215)], [0.0, 1.0])
            c.drawRect(skia.Rect(0, H - 270, W, H), sp(bar))
            sz = fit_size(headline, 118.0, W - 160.0, MARKER)
            label(c, headline, W * 0.5, H - 62.0, sz, "#FFE24A", font=MARKER, align="center", stroke=16.0, stroke_col=INK, skew=-0.06)

    # Downsample cleanly to YouTube standard 1280x720
    full_img = np_image(buf)
    out_w, out_h = 1280, 720
    out_surf = skia.Surface(out_w, out_h)
    oc = out_surf.getCanvas()
    oc.drawImageRect(full_img, skia.Rect(0, 0, out_w, out_h), LINEAR)

    if out_path is None:
        out_dir = os.path.join(project_dir, "out")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "thumbnail.jpg")
    else:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    encoded = out_surf.makeImageSnapshot().encodeToData(skia.kJPEG, 92)
    with open(out_path, "wb") as fh:
        fh.write(bytes(encoded))
    return out_path
