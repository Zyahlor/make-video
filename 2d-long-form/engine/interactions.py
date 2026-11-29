"""Bounded 2-bone arm reach, set anchor grounding, and physical stage interactions."""
from __future__ import annotations
import math
import skia
from .kit import SHOULDER, LW, INK, RED, GOLD, line, circ, rect, poly, lerp, ease, K


def compute_elbow(
    sx: float, sy: float, tx: float, ty: float, bone: float = 112.0, bend: int = 1
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Compute a 2-bone elbow and clamped target so reach never exceeds 2 * bone."""
    dx, dy = tx - sx, ty - sy
    d = max(1e-4, math.hypot(dx, dy))
    max_reach = 2.0 * bone
    if d > max_reach:
        scale = max_reach / d
        tx, ty = sx + dx * scale, sy + dy * scale
        dx, dy = tx - sx, ty - sy
        d = max_reach
    h = math.sqrt(max(0.0, bone * bone - (d * d) / 4.0))
    mx = (sx + tx) / 2.0 - (dy / d) * h * bend
    my = (sy + ty) / 2.0 + (dx / d) * h * bend
    return (mx, my), (tx, ty)


def reach_arm(
    c, sx: float, sy: float, tx: float, ty: float, skin_col: str,
    s: float = 1.0, lw: float = LW, bone: float = 112.0, bend: int = 1
) -> tuple[float, float]:
    """Draw a puppet-style bent ink arm from shoulder (sx, sy) toward (tx, ty); returns clamped hand (cx, cy)."""
    (mx, my), (cx, cy) = compute_elbow(sx, sy, tx, ty, bone=bone * s, bend=bend)
    p = skia.Path()
    p.moveTo(sx, sy)
    p.quadTo(mx, my, cx, cy)
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(*INK, 255), Style=skia.Paint.kStroke_Style,
                             StrokeWidth=max(5.2, lw) * s, StrokeCap=skia.Paint.kRound_Cap))
    circ(c, cx, cy, 13 * s, skin_col, max(4.0, lw * .8) * s)
    return cx, cy


def actor_shoulder(actor, side: int) -> tuple[float, float]:
    """World (x, y) of an actor's left (side=-1) or right (side=1) shoulder."""
    posture = getattr(actor, "cur_posture", actor.base.get("posture", "stand"))
    drop = 64 if posture == "sit" else 90 if posture == "kneel" else 0
    m = 1 if side < 0 else -1
    return actor.x + SHOULDER[0] * m * actor.s, actor.y + (SHOULDER[1] + drop) * actor.s


def anchor_xy(shot, name: str, fallback: tuple[float, float] = (960.0, 820.0)) -> tuple[float, float]:
    """Look up a named physical surface anchor on shot.info['anchors']; warn and fall back if missing."""
    anchors = (shot.info or {}).get("anchors") or {}
    if name in anchors:
        ax, ay = anchors[name]
        return float(ax), float(ay)
    msg = f"shot {shot.sh['k']}: unknown anchor '{name}' on set '{shot.setname}'"
    if msg not in shot.tl.warn:
        shot.tl.warn.append(msg)
    return fallback


def draw_small_item(c, kind: str, x: float, y: float, s: float = 1.0, rot: float = 0.0, flat: bool = False) -> None:
    """Draw a compact held or surface-placed story prop at (x, y). flat=True lays it flat on a horizontal surface."""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    if flat and kind in ("envelope", "photo", "book"):
        c.drawOval(skia.Rect(-52, 2, 52, 16), skia.Paint(AntiAlias=True, Color=skia.Color(20, 16, 12, 85)))
        if kind == "envelope":
            poly(c, [(-46, 6), (-32, -16), (48, -16), (34, 6)], '#EFE3C2', 4)
            line(c, -30, -14, 4, -2, 2.5, '#9A8766'); line(c, 46, -14, 4, -2, 2.5, '#9A8766')
            poly(c, [(22, -13), (38, -13), (34, -5), (18, -5)], '#C83A40', 1.5)
        elif kind == "photo":
            poly(c, [(-38, 8), (-26, -18), (40, -18), (28, 8)], '#FBFAF2', 4)
            poly(c, [(-28, 2), (-20, -13), (30, -13), (22, 2)], '#7DA8C4', 2)
        else:
            poly(c, [(-42, 8), (-30, -14), (44, -14), (32, 8)], '#8B4A3A', 4)
        c.restore(); return
    if kind == "envelope":
        rect(c, -48, -30, 48, 30, '#EFE3C2', 4, r=4)
        line(c, -46, -28, 0, 4, 3, '#9A8766'); line(c, 46, -28, 0, 4, 3, '#9A8766')
        rect(c, 22, -22, 40, -6, '#C83A40', 2)
    elif kind == "photo":
        rect(c, -38, -44, 38, 44, '#FBFAF2', 4); rect(c, -30, -36, 30, 22, '#7DA8C4', 2)
    elif kind == "key":
        circ(c, -22, 0, 14, GOLD, 4); line(c, -8, 0, 34, 0, 5, GOLD); line(c, 22, 0, 22, 12, 4, GOLD); line(c, 32, 0, 32, 10, 4, GOLD)
    elif kind == "screwdriver":
        rect(c, -10, -28, 10, 8, '#C8483E', 4, r=4); line(c, 0, 8, 0, 44, 5, '#B8C0C8')
    elif kind == "cloth":
        poly(c, [(-28, -14), (24, -18), (32, 16), (-22, 20)], '#E8DFC8', 4)
    elif kind == "pen":
        line(c, -18, -22, 20, 26, 6, '#2E3B4E')
    elif kind == "book":
        rect(c, -34, -26, 34, 26, '#8B4A3A', 4, r=4); line(c, 0, -26, 0, 26, 3, '#F4EFE2')
    else:
        rect(c, -32, -24, 32, 24, '#E8DCC0', 4, r=4)
    c.restore()


def prepare_interactions(shot) -> None:
    """Hide native puppet arms that are driven by explicit interactions so actors never draw 3 arms."""
    for inter in shot.spec.get("interactions", []):
        kind = inter.get("kind")
        if kind in ("work", "place"):
            a = shot.actor(inter.get("who"))
            if a:
                tx = anchor_xy(shot, inter["anchor"])[0] if inter.get("anchor") else inter.get("x", a.x + 120)
                key = "hide_right_arm" if tx >= a.x else "hide_left_arm"
                a.look = dict(a.look, **{key: True})
        elif kind == "handover":
            a = shot.actor(inter.get("from")); b = shot.actor(inter.get("to"))
            if a and b:
                a.look = dict(a.look, **{"hide_right_arm" if b.x >= a.x else "hide_left_arm": True})
                b.look = dict(b.look, **{"hide_left_arm" if b.x >= a.x else "hide_right_arm": True})
        elif kind == "shoulder_touch":
            a = shot.actor(inter.get("from")); b = shot.actor(inter.get("to"))
            if a and b:
                a.look = dict(a.look, **{"hide_right_arm" if b.x >= a.x else "hide_left_arm": True})


def _interaction_item(c, shot, inter, name, x, y, t, s=1.0, rot=0.0, flat=False):
    from .assets import resolve_prop_source
    from .props import draw_prop
    source, _ = resolve_prop_source(name, shot.tl.project_dir)
    local = name in ("envelope", "photo", "key", "screwdriver", "cloth", "pen", "book")
    if local and source not in ("project_svg", "project_png") and not inter.get("item_opts"):
        draw_small_item(c, name, x, y, s, rot, flat)
        return
    opts = dict(inter.get("item_opts") or {})
    opts.setdefault("rot", rot)
    opts.setdefault("shadow", False)
    opts.pop("project_dir", None)
    draw_prop(c, name, x, y, float(inter.get("item_scale", .28)) * s, t,
              project_dir=shot.tl.project_dir, **opts)


def draw_interactions(c, shot, t: float) -> None:
    """Draw active physical interactions (work, handover, place, shoulder_touch) on top of actors."""
    for inter in shot.spec.get("interactions", []):
        kind = inter.get("kind")
        if kind == "work":
            a = shot.actor(inter.get("who"))
            if not a: continue
            tx, ty = anchor_xy(shot, inter["anchor"]) if inter.get("anchor") else (inter.get("x", a.x + 140), inter.get("y", a.y - 220))
            side = 1 if tx >= a.x else -1
            sx, sy = actor_shoulder(a, side)
            stop_t = shot.cue(inter.get("stop_at"), 1e9) if inter.get("stop_at") is not None else 1e9
            wob = 0.0 if t >= stop_t else 10.0 * math.sin(t * 7.0)
            hx, hy = reach_arm(c, sx, sy, tx, ty - 28 + wob, a.look["skin"], s=a.s, bend=side)
            if inter.get("tool"):
                _interaction_item(c, shot, inter, inter["tool"], hx + side * 12, hy + 8, t, s=a.s, rot=side * 25)
        elif kind == "handover":
            a = shot.actor(inter.get("from")); b = shot.actor(inter.get("to"))
            if not (a and b): continue
            at_t = shot.cue(inter.get("at"), 0.25)
            u = ease(K(t, at_t, 0.85))
            side_a = 1 if b.x >= a.x else -1
            sx_a, sy_a = actor_shoulder(a, side_a)
            sx_b, sy_b = actor_shoulder(b, -side_a)
            mid_x = (a.x + b.x) / 2.0
            mid_y = (sy_a + sy_b) / 2.0 + 18 * a.s
            ix = lerp(sx_a + side_a * 85 * a.s, mid_x + side_a * 35 * b.s, u)
            iy = lerp(sy_a + 32 * a.s, mid_y, u)
            hx_a, hy_a = reach_arm(c, sx_a, sy_a, ix, iy, a.look["skin"], s=a.s, bend=side_a)
            hx_b, hy_b = reach_arm(c, sx_b, sy_b, lerp(sx_b - side_a * 40 * b.s, ix, u), lerp(sy_b + 55 * b.s, iy, u), b.look["skin"], s=b.s, bend=-side_a)
            px = lerp(hx_a, hx_b, u); py = lerp(hy_a, hy_b, u)
            _interaction_item(c, shot, inter, inter.get("item", "envelope"), px, py, t, s=(a.s + b.s) * 0.5, rot=-6 * (1 - u))
        elif kind == "place":
            a = shot.actor(inter.get("who"))
            tx, ty = anchor_xy(shot, inter["anchor"]) if inter.get("anchor") else (inter.get("x", 960), inter.get("y", 760))
            at_t = shot.cue(inter.get("at"), 0.0) if inter.get("at") is not None else shot.t0
            vanish_t = shot.cue(inter.get("vanish_at"), 1e9) if inter.get("vanish_at") is not None else 1e9
            u = ease(K(t, at_t, 0.55))
            placed_x, placed_y = tx, ty - 6
            if a:
                side = 1 if tx >= a.x else -1
                sx, sy = actor_shoulder(a, side)
                # clamp placed position within realistic reach if actor is placing it
                _, (cx_max, cy_max) = compute_elbow(sx, sy, tx, ty - 6, bone=125.0 * a.s, bend=side)
                if math.hypot(tx - sx, (ty - 6) - sy) > 250.0 * a.s:
                    placed_x, placed_y = cx_max, ty - 6
                reach_u = u if t < at_t + 0.9 else max(0.35, 1.0 - K(t, at_t + 0.9, 0.45))
                rx = lerp(sx + side * 60 * a.s, placed_x, reach_u)
                ry = lerp(sy + 48 * a.s, placed_y, reach_u)
                hx, hy = reach_arm(c, sx, sy, rx, ry, a.look["skin"], s=a.s, bone=125.0, bend=side)
            else:
                hx, hy = placed_x, placed_y
            if t < vanish_t:
                on_surface = u >= 0.92
                ix = placed_x if on_surface else lerp(hx, placed_x, u)
                iy = placed_y if on_surface else lerp(hy, placed_y, u)
                _interaction_item(c, shot, inter, inter.get("item", "envelope"), ix, iy, t, s=1.0, rot=0 if on_surface else -6, flat=on_surface)
        elif kind == "shoulder_touch":
            a = shot.actor(inter.get("from")); b = shot.actor(inter.get("to"))
            if not (a and b): continue
            at_t = shot.cue(inter.get("at"), 0.2)
            u = ease(K(t, at_t, 0.55))
            side_a = 1 if b.x >= a.x else -1
            sx_a, sy_a = actor_shoulder(a, side_a)
            tgt_x, tgt_y = actor_shoulder(b, -side_a)
            rx = lerp(sx_a + side_a * 48 * a.s, tgt_x, u)
            ry = lerp(sy_a + 68 * a.s, tgt_y - 6 * b.s, u)
            reach_arm(c, sx_a, sy_a, rx, ry, a.look["skin"], s=a.s, bone=135.0, bend=side_a)
