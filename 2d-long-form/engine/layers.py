"""2.5D multi-plane scene layer cache, Z-sorted occluder compositor, and camera parallax."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import skia

from .interactions import draw_interactions
from .kit import C, H, LINEAR, W, np_image, np_surface


def _blur_rgba_inplace(buf: np.ndarray, sig: float) -> None:
    """Fast 2-pass separable box blur on premultiplied RGBA buffer (called once per cached plane)."""
    r = max(1, int(round(float(sig))))
    if r <= 0 or buf.size == 0:
        return
    x = buf.astype(np.float32)
    h, w, _ = x.shape
    for _ in range(2):
        # Horizontal pass
        pad_x = np.concatenate([np.repeat(x[:, :1, :], r + 1, axis=1), x, np.repeat(x[:, -1:, :], r, axis=1)], axis=1)
        cs_x = np.cumsum(pad_x, axis=1)
        x = (cs_x[:, 2 * r + 1:, :] - cs_x[:, :-2 * r - 1, :]) / float(2 * r + 1)
        # Vertical pass
        pad_y = np.concatenate([np.repeat(x[:1, :, :], r + 1, axis=0), x, np.repeat(x[-1:, :, :], r, axis=0)], axis=0)
        cs_y = np.cumsum(pad_y, axis=0)
        x = (cs_y[2 * r + 1:, :, :] - cs_y[:-2 * r - 1, :, :]) / float(2 * r + 1)
    buf[...] = np.clip(x[:h, :w, :], 0, 255).astype(np.uint8)

BEHIND_SEATS = frozenset((
    "counter_back",
    "barista",
    "desk_back",
    "table_back",
    "booth_back",
    "bench_back",
    "sofa_back",
    "bed_back",
    "stall_left_back",
    "stall_right_back",
))


def is_behind_seat(seat: str | None) -> bool:
    """Return True if ``seat`` places an actor behind a foreground furniture occluder."""
    return bool(seat and (seat in BEHIND_SEATS or seat.endswith("_back")))


@dataclass
class SceneLayers:
    far: skia.Image | None
    mid: skia.Image
    occluders: list[tuple[float, skia.Image]]
    fg: skia.Image | None
    signs: list[tuple[float, float, float, float]]


def build_scene_layers(
    build_mid_fn: Callable[[skia.Canvas], dict | None],
    pw: int,
    ph: int,
    padx: int,
    pady: int,
    far_blur: float = 0.0,
    mid_blur: float = 0.0,
    fg_blur: float = 0.0,
) -> tuple[SceneLayers, dict]:
    """Rasterize static scene planes once into premultiplied Skia images.

    Legacy sets without ``far_fn``, ``occluders``, or ``fg_fn`` allocate only the
    ``mid`` surface (zero extra Skia surfaces). Optional ``far_blur`` / ``mid_blur`` /
    ``fg_blur`` apply cached 2D Depth-of-Field blur once at prepare time (0 ms/frame).
    """
    mid_buf, mid_surf = np_surface(pw, ph)
    mc = mid_surf.getCanvas()
    mc.clear(C((0, 0, 0), 0))
    mc.save()
    mc.translate(padx, pady)
    info = build_mid_fn(mc)
    mc.restore()
    if mid_blur and mid_blur > 0.0:
        _blur_rgba_inplace(mid_buf, mid_blur)
    mid = np_image(mid_buf)

    if info is None:
        info = {}

    far: skia.Image | None = None
    far_fn = info.get("far_fn")
    if callable(far_fn):
        far_buf, far_surf = np_surface(pw, ph)
        fc = far_surf.getCanvas()
        fc.clear(C((0, 0, 0)))
        fc.save()
        fc.translate(padx, pady)
        far_fn(fc)
        fc.restore()
        if far_blur and far_blur > 0.0:
            _blur_rgba_inplace(far_buf, far_blur)
        far = np_image(far_buf)

    occluders: list[tuple[float, skia.Image]] = []
    for z_y, draw_fn in info.get("occluders") or []:
        obuf, osurf = np_surface(pw, ph)
        oc = osurf.getCanvas()
        oc.clear(C((0, 0, 0), 0))
        oc.save()
        oc.translate(padx, pady)
        draw_fn(oc)
        oc.restore()
        occluders.append((float(z_y), np_image(obuf)))
    occluders.sort(key=lambda item: item[0])

    fg: skia.Image | None = None
    fg_fn = info.get("fg_fn")
    if callable(fg_fn):
        fg_buf, fg_surf = np_surface(pw, ph)
        fgc = fg_surf.getCanvas()
        fgc.clear(C((0, 0, 0), 0))
        fgc.save()
        fgc.translate(padx, pady)
        fg_fn(fgc)
        fgc.restore()
        if fg_blur and fg_blur > 0.0:
            _blur_rgba_inplace(fg_buf, fg_blur)
        fg = np_image(fg_buf)

    signs = list(info.get("signs") or [])
    return SceneLayers(far=far, mid=mid, occluders=occluders, fg=fg, signs=signs), info


def draw_set_flat(c: skia.Canvas, set_fn, spec: dict) -> dict:
    """Render all planes of a set (far -> mid -> sorted occluders -> fg) flat onto ``c``.

    Returns a shallow copy of ``info`` with ``far_fn``, ``occluders``, and ``fg_fn``
    stripped so zoomed/blurred shots (``Medium``/``Closeup``) never leak unscaled
    layers or blank sky cutouts.
    """
    rec = skia.PictureRecorder()
    mc = rec.beginRecording(skia.Rect(-2000, -1500, W + 2000, H + 1500))
    info = set_fn(mc, spec)
    mid_pic = rec.finishRecordingAsPicture()
    if info is None:
        info = {}

    far_fn = info.get("far_fn")
    if callable(far_fn):
        far_fn(c)
        c.saveLayer(None, None)
        c.drawPicture(mid_pic)
        c.restore()
    else:
        c.drawPicture(mid_pic)

    occluders = info.get("occluders") or []
    for _, draw_fn in sorted(occluders, key=lambda item: float(item[0])):
        draw_fn(c)

    fg_fn = info.get("fg_fn")
    if callable(fg_fn):
        fg_fn(c)

    flat_info = dict(info)
    flat_info["far_fn"] = None
    flat_info["occluders"] = []
    flat_info["fg_fn"] = None
    return flat_info


def actor_sort_y(actor) -> float:
    """Compute depth sort coordinate for an actor based on its depth layer."""
    if getattr(actor, "d", {}).get("z_y") is not None:
        return float(actor.d["z_y"])
    layer = getattr(actor, "layer", "mid")
    if layer in ("behind", "behind_counter", "back"):
        return float(actor.y) - 220.0
    if layer == "fore":
        return float(actor.y) + 220.0
    return float(actor.y)


def composite_world(
    c: skia.Canvas,
    shot,
    t: float,
    cam_dx: float = 0.0,
    cam_dy: float = 0.0,
    extra_items: list[tuple[float, int, Callable]] | None = None,
    actor_time_fn: Callable[[object], float] | None = None,
    prop_time: float | None = None,
) -> None:
    """Composite far, mid, Z-sorted actors/extras/occluders, props, interactions, and fg."""
    from .shots import PADX, PADY

    padx, pady = PADX, PADY
    layers = getattr(shot, "layers", None)
    if layers is not None:
        if layers.far is not None:
            c.drawImage(layers.far, -padx + cam_dx * 0.18, -pady + cam_dy * 0.10, LINEAR)
        c.drawImage(layers.mid, -padx, -pady, LINEAR)
    else:
        shot.draw_bg(c)

    items: list[tuple[float, int, Callable[[], None]]] = [
        (actor_sort_y(a), 1, (lambda a_=a, at_=(actor_time_fn(a) if actor_time_fn else t): a_.draw(c, at_)))
        for a in shot.actors
    ]
    pt = t if prop_time is None else prop_time
    depth_props, legacy_props = [], []
    for p in shot.spec.get("props") or []:
        if p.get("z_y") is not None or p.get("layer"):
            depth_props.append(p)
            py = float(p["z_y"] if p.get("z_y") is not None else p.get("y", 760))
            if p.get("z_y") is None:
                py += -220 if p.get("layer") in ("behind", "behind_counter", "back") else 220 if p.get("layer") == "fore" else 0
            items.append((py, 1, lambda p_=p: shot.world_props(c, pt, [p_])))
        else:
            legacy_props.append(p)
    if extra_items:
        items.extend(extra_items)
    if layers is not None and layers.occluders:
        items.extend(
            (oz, 2, (lambda img_=oimg: c.drawImage(img_, -padx, -pady, LINEAR)))
            for oz, oimg in layers.occluders
        )

    for _, _, draw_fn in sorted(items, key=lambda it: (it[0], it[1])):
        draw_fn()

    if depth_props:
        shot.world_props(c, pt, legacy_props)
    else:
        shot.world_props(c, pt)
    draw_interactions(c, shot, pt)

    if layers is not None and layers.fg is not None:
        c.drawImage(layers.fg, -padx - cam_dx * 0.12, -pady - cam_dy * 0.06, LINEAR)
