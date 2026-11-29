"""Rule-of-Thirds actor composition solver and bounded camera angle grammar."""
from __future__ import annotations

import math

from .kit import W, H

ANGLES = ("eye", "low", "high", "dutch", "wide_establish", "top_down")


def solve_actor_layout(
    chars: list[dict], prop_x: float | None = None, shot_index: int = 0
) -> list[tuple[float, float]]:
    """Compute default Rule-of-Thirds (x, face) pairs without mutating actor dicts."""
    n = len(chars)
    if n == 0:
        return []

    if n == 1:
        if prop_x is not None:
            default_xs = [640.0 if prop_x >= 960.0 else 1280.0]
        else:
            default_xs = [640.0 if shot_index % 2 == 0 else 1280.0]
    elif n == 2:
        default_xs = [620.0, 1300.0]
    elif n == 3:
        default_xs = [480.0, 960.0, 1440.0]
    else:
        step = (1620.0 - 300.0) / (n - 1)
        default_xs = [300.0 + i * step for i in range(n)]

    out: list[tuple[float, float]] = []
    for i, d in enumerate(chars):
        x = float(d["x"]) if ("x" in d and d["x"] is not None) else default_xs[i]
        if "face" in d and d["face"] is not None:
            face = float(d["face"])
        elif n == 1:
            if prop_x is not None:
                face = 0.65 if prop_x > x else -0.65
            else:
                face = 0.55 if x < 960.0 else -0.55
        else:
            face = 0.7 if x < 960.0 else -0.7
        out.append((x, face))
    return out


def apply_angle_offset(
    angle: str | None,
    z: float,
    fx: float,
    fy: float,
    rot: float,
    padx: float = 420.0,
    pady: float = 260.0,
) -> tuple[float, float, float, float]:
    """Apply a named camera angle preset and clamp (z, fx, fy, rot) inside padded bounds."""
    norm = (angle or "eye").strip().lower()
    if norm not in ANGLES:
        raise ValueError(f"unknown camera angle {angle!r}. Options: {', '.join(ANGLES)}")

    z = float(z)
    fx = float(fx)
    fy = float(fy)
    rot = float(rot)

    if norm == "low":
        fy -= 78.0
        z = max(z, 1.12)
    elif norm == "high":
        fy += 72.0
        z = max(z, 1.12)
    elif norm == "top_down":
        fy += 140.0
        z = max(z, 1.3)
    elif norm == "dutch":
        rot = rot if abs(rot) > 1e-4 else -4.2
        z = max(z, 1.14)
    elif norm == "wide_establish":
        z = max(1.0, min(z, 1.04))

    rad = math.radians(rot)
    ca = abs(math.cos(rad))
    sa = abs(math.sin(rad))
    span_x = W * ca + H * sa
    span_y = W * sa + H * ca

    avail_w = max(1.0, W + 2.0 * padx - 48.0)
    avail_h = max(1.0, H + 2.0 * pady - 36.0)
    z = max(1.0, z, span_x / avail_w, span_y / avail_h)

    hw = span_x / (2.0 * z)
    hh = span_y / (2.0 * z)

    min_x = hw - padx + 24.0
    max_x = W + padx - hw - 24.0
    min_y = hh - pady + 18.0
    max_y = H + pady - hh - 18.0
    if min_x > max_x:
        min_x = max_x = W * 0.5
    if min_y > max_y:
        min_y = max_y = H * 0.5

    fx = max(min_x, min(max_x, fx))
    fy = max(min_y, min(max_y, fy))
    return z, fx, fy, rot


_VARIETY_KINDS = frozenset(("wide", "dialogue", "walk", "medium", "closeup", "skyline", "crowd"))
_DEFAULT_VARIETY_SET = {
    "wide": "office",
    "dialogue": "office",
    "walk": "street",
    "medium": "office",
    "closeup": "office",
    "skyline": "skyline",
    "crowd": "void",
}


def check_framing_variety(tl) -> None:
    """Append a warning when 4+ consecutive framed world shots share the exact same (set, angle)."""
    streak = 0
    prev_key: tuple[str, str] | None = None
    for s in tl.shots:
        spec = s["spec"]
        kind = spec.get("kind", "wide")
        if kind not in _VARIETY_KINDS:
            streak = 0
            prev_key = None
            continue
        cur_set = spec.get("set") or _DEFAULT_VARIETY_SET.get(kind, "office")
        cam = spec.get("cam")
        raw_angle = spec.get("angle")
        if raw_angle is None and isinstance(cam, dict):
            raw_angle = cam.get("angle")
        cur_angle = (raw_angle or "eye").strip().lower()
        key = (cur_set, cur_angle)
        if key == prev_key:
            streak += 1
        else:
            prev_key = key
            streak = 1
        if streak >= 4:
            tl.warn.append(
                f"shot {s['k']}: four consecutive shots share identical set '{cur_set}' "
                f"and angle '{cur_angle}'; vary camera angle or cut to ots/pov/insert"
            )
