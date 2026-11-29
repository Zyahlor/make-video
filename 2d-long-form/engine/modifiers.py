"""Declarative world modifiers: world_tilt, blur-free weather particles, and selective time_fx."""
from __future__ import annotations

import math
import random

import skia

from .kit import H, K, W, circ, ease, fp, lerp, line

WEATHER_MODES = ("rain", "storm", "snow", "fog", "dust", "power_outage")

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

    for key in ("weather", "world_tilt", "time_fx"):
        if key in spec:
            out[key] = spec[key]
    return out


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
