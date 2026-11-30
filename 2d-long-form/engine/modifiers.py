"""Declarative world modifiers: world_tilt, blur-free weather particles, and selective time_fx."""
from __future__ import annotations

import math
import random

import skia

from .kit import H, K, W, circ, ease, fp, hx, lerp, line, linear, radial, sp

WEATHER_MODES = ("rain", "storm", "snow", "fog", "dust", "power_outage")
OUTDOOR_WEATHER_MODES = ("rain", "storm", "snow")
LIGHTING_MOODS = ("exit_green", "emergency_red_pulse", "cold_fluorescent", "amber_alley")
SHADOW_MASKS = ("blinds", "wire_mesh", "bars")

_WORLD_X0 = -460.0
_WORLD_Y0 = -300.0
_WORLD_W = W + 920.0
_WORLD_H = H + 600.0


def resolve_modifiers(story: dict | None, spec: dict | None) -> dict:
    """Resolve effective modifiers for a shot from story defaults and per-shot overrides.

    An explicit ``"modifiers": None`` on ``spec`` clears all inherited story modifiers.
    Shot-level shorthands (``weather``, ``world_tilt``, ``time_fx``) are promoted into
    the returned dict without mutating ``story`` or ``spec``.
    """
    story = story or {}
    spec = spec or {}
    if "modifiers" in spec and spec["modifiers"] is None:
        return {}

    out: dict = {}
    story_mod = story.get("modifiers")
    if isinstance(story_mod, dict):
        out.update(story_mod)
    spec_mod = spec.get("modifiers")
    if isinstance(spec_mod, dict):
        out.update(spec_mod)

    for key in ("weather", "world_tilt", "time_fx", "dof", "lighting_mood", "shadow_mask"):
        if key in spec:
            out[key] = spec[key]
    return out


def resolve_dof(mod: dict | None) -> tuple[float, float, float]:
    """Resolve cached plane DOF sigmas ``(far_blur, mid_blur, fg_blur)`` from modifiers."""
    if not isinstance(mod, dict):
        return (0.0, 0.0, 0.0)
    dof = mod.get("dof")
    if not dof:
        return (0.0, 0.0, 0.0)
    if dof is True:
        return (5.0, 0.0, 7.0)
    if isinstance(dof, (int, float)):
        v = max(0.0, min(24.0, float(dof)))
        return (v, 0.0, v * 1.25)
    if isinstance(dof, dict):
        far_b = max(0.0, min(24.0, float(dof.get("far") or 0.0)))
        mid_b = max(0.0, min(24.0, float(dof.get("mid") or 0.0)))
        fg_b = max(0.0, min(24.0, float(dof.get("fg") or 0.0)))
        return (far_b, mid_b, fg_b)
    return (0.0, 0.0, 0.0)


def effective_time(
    mod: dict | None,
    t: float,
    t0: float,
    entity_id: str | None = None,
) -> float:
    """Compute warped/frozen simulation time for ``entity_id`` under ``time_fx``."""
    t_f = float(t)
    t0_f = float(t0)
    if not isinstance(mod, dict):
        return t_f

    tfx = mod.get("time_fx")
    if isinstance(tfx, str):
        tfx = {"mode": tfx}
    elif not isinstance(tfx, dict):
        return t_f

    raw_except = tfx.get("except")
    exempt = {raw_except} if isinstance(raw_except, str) else set(raw_except or ())
    if entity_id is not None and entity_id in exempt:
        return t_f

    mode = str(tfx.get("mode") or "").strip().lower()
    if mode == "freeze":
        if "freeze_t" in tfx and tfx["freeze_t"] is not None:
            freeze_t = float(tfx["freeze_t"])
        else:
            freeze_t = t0_f + float(tfx.get("freeze_offset", 0.0))
        return min(t_f, freeze_t)
    if mode == "slow_mo":
        rate = float(tfx.get("rate", 0.25))
        return t0_f + (t_f - t0_f) * rate
    if mode == "timelapse":
        rate = float(tfx.get("rate", 4.0))
        return t0_f + (t_f - t0_f) * rate
    return t_f


def tilt_camera_adjust(
    mod: dict | None,
    u: float,
    z: float,
    rot: float,
    padx: float = 420.0,
    pady: float = 260.0,
) -> tuple[float, float]:
    """Adjust camera ``(z, rot)`` for ``world_tilt`` with analytical corner-safe zoom compensation."""
    z_f = float(z)
    rot_f = float(rot)
    if not isinstance(mod, dict):
        return z_f, rot_f

    wt = mod.get("world_tilt")
    if wt is None or wt is False:
        return z_f, rot_f

    if wt is True:
        deg = 15.0
        ramp = False
    elif isinstance(wt, (int, float)):
        deg = float(wt)
        ramp = False
    elif isinstance(wt, dict):
        deg = float(wt.get("deg", 15.0))
        ramp = bool(wt.get("ramp", False))
    else:
        return z_f, rot_f

    deg = max(-35.0, min(35.0, deg))
    tilt_deg = deg * ease(min(max(float(u), 0.0) * 2.5, 1.0)) if ramp else deg
    rot_out = rot_f + tilt_deg

    rad = math.radians(abs(rot_out))
    avail_w = max(1.0, W + 2.0 * float(padx) - 48.0)
    avail_h = max(1.0, H + 2.0 * float(pady) - 36.0)
    min_z = max(
        (W * math.cos(rad) + H * math.sin(rad)) / avail_w,
        (W * math.sin(rad) + H * math.cos(rad)) / avail_h,
        1.0,
    )
    return max(z_f, min_z), rot_out


def slide_offset(mod: dict | None, t: float, slide_t: float) -> tuple[float, float]:
    """Return accelerated ``(dx, dy)`` prop slide displacement under tilted gravity."""
    if not isinstance(mod, dict):
        return (0.0, 0.0)
    wt = mod.get("world_tilt")
    if not isinstance(wt, dict) or not wt.get("slide_props"):
        return (0.0, 0.0)

    dt = float(t) - float(slide_t)
    if dt <= 0.0:
        return (0.0, 0.0)

    deg = max(-35.0, min(35.0, float(wt.get("deg", 15.0))))
    if abs(deg) < 1e-4:
        return (0.0, 0.0)

    rad = math.radians(abs(deg))
    sgn = 1.0 if deg > 0.0 else -1.0
    accel = float(wt.get("slide_accel", 520.0)) * max(0.25, math.sin(rad))
    cap = float(wt.get("slide_max", 460.0))
    dist = min(cap, 0.5 * accel * dt * dt)
    return (sgn * dist, dist * 0.12 * math.sin(rad))


def draw_weather(c: skia.Canvas, mod: dict | None, t: float, seed: int = 1) -> None:
    """Render deterministic, blur-free vector weather overlay (<= 140 primitives/frame)."""
    if not isinstance(mod, dict):
        return
    w = mod.get("weather")
    if not w:
        return

    if isinstance(w, str):
        mode = w.strip().lower()
        intensity = 1.0
    elif isinstance(w, dict):
        mode = str(w.get("mode") or "").strip().lower()
        intensity = float(w["intensity"]) if w.get("intensity") is not None else 1.0
    else:
        return

    if mode not in WEATHER_MODES:
        return

    intensity = max(0.1, min(1.5, intensity))
    t_f = float(t)
    rng = random.Random(int(seed) * 1009 + WEATHER_MODES.index(mode) * 37)

    if mode == "rain":
        count = min(135, max(16, int(round(95 * intensity))))
        vx, vy = -260.0, 1180.0
        inv_len = 1.0 / math.hypot(vx, vy)
        ux, uy = vx * inv_len, vy * inv_len
        for _ in range(count):
            bx = rng.uniform(0.0, _WORLD_W)
            by = rng.uniform(0.0, _WORLD_H)
            spd = rng.uniform(0.8, 1.35)
            seg_len = rng.uniform(34.0, 68.0) * (0.85 + 0.25 * intensity)
            sw = rng.uniform(1.8, 3.2)
            alpha = int(min(220, rng.uniform(85.0, 165.0) * min(1.2, intensity)))
            x = _WORLD_X0 + ((bx + vx * spd * t_f) % _WORLD_W)
            y = _WORLD_Y0 + ((by + vy * spd * t_f) % _WORLD_H)
            line(c, x, y, x + ux * seg_len, y + uy * seg_len, w=sw, v="#D4E8FF", a=alpha)
        return

    if mode == "storm":
        c.drawRect(
            skia.Rect(_WORLD_X0, _WORLD_Y0, _WORLD_X0 + _WORLD_W, _WORLD_Y0 + _WORLD_H),
            fp("#0B1324", int(38 * min(1.1, intensity))),
        )
        count = min(135, max(24, int(round(120 * intensity))))
        vx, vy = -520.0, 1520.0
        inv_len = 1.0 / math.hypot(vx, vy)
        ux, uy = vx * inv_len, vy * inv_len
        for _ in range(count):
            bx = rng.uniform(0.0, _WORLD_W)
            by = rng.uniform(0.0, _WORLD_H)
            spd = rng.uniform(0.85, 1.45)
            seg_len = rng.uniform(46.0, 90.0) * (0.85 + 0.25 * intensity)
            sw = rng.uniform(2.2, 3.8)
            alpha = int(min(235, rng.uniform(110.0, 195.0) * min(1.2, intensity)))
            x = _WORLD_X0 + ((bx + vx * spd * t_f) % _WORLD_W)
            y = _WORLD_Y0 + ((by + vy * spd * t_f) % _WORLD_H)
            line(c, x, y, x + ux * seg_len, y + uy * seg_len, w=sw, v="#DCEBFF", a=alpha)

        # Periodic brief lightning flash veil (zero blur)
        phase = (t_f + (int(seed) % 5) * 0.43) % 3.7
        flash = 0.0
        if phase < 0.14:
            flash = (1.0 - K(phase, 0.0, 0.14)) ** 2
        elif 0.19 <= phase < 0.28:
            flash = 0.6 * (1.0 - K(phase, 0.19, 0.09)) ** 2
        if flash > 0.01:
            c.drawRect(
                skia.Rect(_WORLD_X0, _WORLD_Y0, _WORLD_X0 + _WORLD_W, _WORLD_Y0 + _WORLD_H),
                fp("#EEF6FF", int(115 * flash * min(1.1, intensity))),
            )
        return

    if mode == "snow":
        count = min(135, max(16, int(round(90 * intensity))))
        for _ in range(count):
            bx = rng.uniform(0.0, _WORLD_W)
            by = rng.uniform(0.0, _WORLD_H)
            vy = rng.uniform(55.0, 135.0)
            vx = rng.uniform(14.0, 42.0)
            sway_amp = rng.uniform(20.0, 52.0)
            sway_freq = rng.uniform(1.1, 2.5)
            phase = rng.uniform(0.0, math.tau)
            rad = rng.uniform(3.0, 8.2)
            alpha = int(min(235, rng.uniform(135.0, 225.0) * min(1.15, intensity)))
            x = _WORLD_X0 + ((bx + vx * t_f + sway_amp * math.sin(t_f * sway_freq + phase)) % _WORLD_W)
            y = _WORLD_Y0 + ((by + vy * t_f) % _WORLD_H)
            circ(c, x, y, rad, fp("#FFFFFF", alpha), w=0)
        return

    if mode == "fog":
        # 6 layered translucent horizontal drifting mist bands (zero blur)
        for i in range(6):
            frac = i / 5.0
            y_center = lerp(180.0, H - 60.0, frac) + 18.0 * math.sin(t_f * (0.45 + 0.08 * i) + i * 1.3)
            band_h = lerp(150.0, 240.0, frac)
            drift_x = 260.0 * math.sin(t_f * (0.28 + 0.06 * i) + rng.uniform(0.0, math.tau))
            alpha = int(min(130, lerp(34.0, 62.0, frac) * min(1.3, intensity)))
            rrect = skia.RRect.MakeRectXY(
                skia.Rect(
                    _WORLD_X0 - 320.0 + drift_x,
                    y_center - band_h * 0.5,
                    _WORLD_X0 + _WORLD_W + 320.0 + drift_x,
                    y_center + band_h * 0.5,
                ),
                band_h * 0.45,
                band_h * 0.45,
            )
            c.drawRRect(rrect, fp("#DCE6F0", alpha))
        return

    if mode == "dust":
        count = min(130, max(16, int(round(65 * intensity))))
        for _ in range(count):
            bx = rng.uniform(0.0, _WORLD_W)
            by = rng.uniform(0.0, _WORLD_H)
            vx = rng.uniform(-22.0, 24.0)
            vy = rng.uniform(-24.0, -7.0)
            phase = rng.uniform(0.0, math.tau)
            sway = rng.uniform(12.0, 32.0)
            rad = rng.uniform(2.2, 6.2)
            base_a = rng.uniform(75.0, 155.0) * min(1.2, intensity)
            alpha = int(min(210, base_a * (0.65 + 0.35 * math.sin(t_f * 1.7 + phase))))
            x = _WORLD_X0 + ((bx + vx * t_f + sway * math.sin(t_f * 0.7 + phase)) % _WORLD_W)
            y = _WORLD_Y0 + ((by + vy * t_f + 10.0 * math.cos(t_f * 0.6 + phase)) % _WORLD_H)
            circ(c, x, y, rad, fp("#F5E2B8", alpha), w=0)
        return

    if mode == "power_outage":
        base_alpha = max(60.0, min(210.0, 130.0 * intensity))
        phase = (t_f + (int(seed) % 7) * 0.31) % 2.9
        if phase < 0.08 or (0.14 <= phase < 0.19):
            alpha = int(base_alpha * 0.48)
        else:
            alpha = int(base_alpha)
        c.drawRect(
            skia.Rect(_WORLD_X0, _WORLD_Y0, _WORLD_X0 + _WORLD_W, _WORLD_Y0 + _WORLD_H),
            fp("#080B18", alpha),
        )


def draw_weather_scoped(
    c: skia.Canvas,
    mod: dict | None,
    t: float,
    seed: int = 1,
    info: dict | None = None,
) -> None:
    """Draw weather respecting indoor sets: outdoor precipitation (rain/storm/snow) is clipped strictly to window openings."""
    if not isinstance(mod, dict) or not mod.get("weather"):
        return
    w = mod.get("weather")
    mode = w.strip().lower() if isinstance(w, str) else (str(w.get("mode") or "").strip().lower() if isinstance(w, dict) else "")
    if mode in OUTDOOR_WEATHER_MODES and isinstance(info, dict) and info.get("indoor"):
        wins = info.get("windows") or []
        if not wins:
            return
        clip_path = skia.Path()
        for x0, y0, x1, y1 in wins:
            clip_path.addRect(skia.Rect(float(x0), float(y0), float(x1), float(y1)))
        c.save()
        c.clipPath(clip_path, doAntiAlias=True)
        draw_weather(c, mod, t, seed=seed)
        c.restore()
        return
    draw_weather(c, mod, t, seed=seed)


def draw_lighting_mood(c: skia.Canvas, mod: dict | None, t: float) -> None:
    """Render stylized atmospheric lighting moods (exit_green, emergency_red_pulse, cold_fluorescent, amber_alley)."""
    if not isinstance(mod, dict):
        return
    lm = mod.get("lighting_mood")
    if not lm:
        return
    if isinstance(lm, str):
        mode = lm.strip().lower()
        intensity = 1.0
        pulse_hz = 0.85
        pos = None
    elif isinstance(lm, dict):
        mode = str(lm.get("mode") or "").strip().lower()
        intensity = float(lm["intensity"]) if lm.get("intensity") is not None else 1.0
        pulse_hz = float(lm.get("pulse_hz") or 0.85)
        pos = lm.get("pos")
    else:
        return

    if mode not in LIGHTING_MOODS:
        return

    intensity = max(0.1, min(1.5, intensity))
    t_f = float(t)
    full = skia.Rect(_WORLD_X0, _WORLD_Y0, _WORLD_X0 + _WORLD_W, _WORLD_Y0 + _WORLD_H)

    if mode == "exit_green":
        # Moody emerald wash + glowing overhead EXIT beacon
        c.drawRect(full, fp("#07261C", int(min(130, 58 * intensity))))
        gx, gy = (float(pos[0]), float(pos[1])) if isinstance(pos, (list, tuple)) and len(pos) >= 2 else (W * 0.78, 120.0)
        flicker = 0.92 + 0.08 * math.sin(t_f * 11.0)
        rad = 920.0 * (0.9 + 0.15 * intensity)
        sh = radial(gx, gy, rad, [hx("#28FF9A", int(min(175, 115 * intensity * flicker))), hx("#0E6E46", int(min(90, 42 * intensity))), hx("#000000", 0)], [0.0, 0.48, 1.0])
        c.drawRect(full, sp(sh))
        return

    if mode == "emergency_red_pulse":
        pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t_f * math.tau * max(0.1, pulse_hz)))
        c.drawRect(full, fp("#3B060C", int(min(145, 72 * intensity * pulse))))
        gx, gy = (float(pos[0]), float(pos[1])) if isinstance(pos, (list, tuple)) and len(pos) >= 2 else (W * 0.5, 95.0)
        sh = radial(gx, gy, 980.0, [hx("#FF2E3B", int(min(185, 130 * intensity * pulse))), hx("#8A0D18", int(min(95, 50 * intensity * pulse))), hx("#000000", 0)], [0.0, 0.45, 1.0])
        c.drawRect(full, sp(sh))
        return

    if mode == "cold_fluorescent":
        # Clinical harsh cyan-white top light (convenience store / hospital / lab feel)
        flicker = 0.75 if (t_f % 4.3) < 0.07 else 1.0
        sh = linear(0.0, _WORLD_Y0, 0.0, H * 0.85, [hx("#E8F8FF", int(min(135, 86 * intensity * flicker))), hx("#8CC8E8", int(min(65, 32 * intensity))), hx("#0D1C2E", int(min(70, 28 * intensity)))], [0.0, 0.45, 1.0])
        c.drawRect(full, sp(sh))
        return

    if mode == "amber_alley":
        c.drawRect(full, fp("#0A1024", int(min(115, 52 * intensity))))
        gx, gy = (float(pos[0]), float(pos[1])) if isinstance(pos, (list, tuple)) and len(pos) >= 2 else (W * 0.52, 165.0)
        sh = radial(gx, gy, 880.0, [hx("#FFB84D", int(min(170, 115 * intensity))), hx("#995218", int(min(85, 42 * intensity))), hx("#000000", 0)], [0.0, 0.48, 1.0])
        c.drawRect(full, sp(sh))


def draw_shadow_mask(c: skia.Canvas, mod: dict | None, t: float) -> None:
    """Render fast vector gobo/foreground shadow masks (blinds, wire_mesh, bars)."""
    if not isinstance(mod, dict):
        return
    sm = mod.get("shadow_mask")
    if not sm:
        return
    if isinstance(sm, str):
        mode = sm.strip().lower()
        alpha = None
        angle = None
    elif isinstance(sm, dict):
        mode = str(sm.get("mode") or "").strip().lower()
        alpha = float(sm["alpha"]) if sm.get("alpha") is not None else None
        angle = float(sm["angle"]) if sm.get("angle") is not None else None
    else:
        return

    if mode not in SHADOW_MASKS:
        return

    if mode == "blinds":
        # Diagonal Venetian-blind shadow bands slicing across the frame
        a = int(max(20, min(220, (alpha if alpha is not None else 0.42) * 255)))
        ang = angle if angle is not None else -24.0
        c.save()
        c.translate(W * 0.5, H * 0.5)
        c.rotate(ang)
        band_h = 62.0
        gap_h = 74.0
        step = band_h + gap_h
        y = -H * 1.15
        while y < H * 1.15:
            c.drawRect(skia.Rect(-W * 1.2, y, W * 1.2, y + band_h), fp("#080B16", a))
            y += step
        c.restore()
        return

    if mode == "wire_mesh":
        # Diagonal diamond wire-mesh glass pattern (supply cutaway / security window)
        a = int(max(25, min(220, (alpha if alpha is not None else 0.34) * 255)))
        spacing = 128.0
        x0, y0, x1, y1 = _WORLD_X0, _WORLD_Y0, _WORLD_X0 + _WORLD_W, _WORLD_Y0 + _WORLD_H
        span = _WORLD_H
        # Forward diagonals
        x = x0 - span
        while x < x1 + span:
            line(c, x, y0, x + span * 0.55, y1, w=2.6, v="#D8E2EE", a=a)
            line(c, x + 2.0, y0, x + span * 0.55 + 2.0, y1, w=1.4, v="#0B0F18", a=int(a * 0.7))
            x += spacing
        # Backward diagonals
        x = x0 - span
        while x < x1 + span:
            line(c, x + span * 0.55, y0, x, y1, w=2.6, v="#D8E2EE", a=a)
            line(c, x + span * 0.55 + 2.0, y0, x + 2.0, y1, w=1.4, v="#0B0F18", a=int(a * 0.7))
            x += spacing
        return

    if mode == "bars":
        # Vertical shadow/security bars
        a = int(max(25, min(230, (alpha if alpha is not None else 0.52) * 255)))
        bar_w = 46.0
        spacing = 240.0
        x = _WORLD_X0 + 80.0
        while x < _WORLD_X0 + _WORLD_W:
            c.drawRect(skia.Rect(x, _WORLD_Y0, x + bar_w, _WORLD_Y0 + _WORLD_H), fp("#090C16", a))
            x += spacing
