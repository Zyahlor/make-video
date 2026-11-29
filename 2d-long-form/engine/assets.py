"""SVG/PNG prop asset resolver, viewBox normalizer, rasterized image cache, and QA sheet."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import xml.etree.ElementTree as ET

import skia

from .kit import INK, KALAM, LW, RED, ROOT, fit_size, fp, ink, label, rect, wrap

SAFE_PROP_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
CORE_PROPS_DIR = os.path.join(ROOT, "assets", "props")

_BUCKETS = (256, 384, 512, 768)
_RASTER_CACHE: dict[tuple[str, int, int], skia.Image] = {}

ET.register_namespace("", "http://www.w3.org/2000/svg")
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def resolve_prop_source(name: str, project_dir: str | None = None) -> tuple[str, str | None]:
    """Validate prop slug and resolve it across project, core, smart, and legacy sources."""
    if not isinstance(name, str) or not SAFE_PROP_RE.match(name):
        raise ValueError(f"invalid prop name: {name!r}")

    if project_dir:
        proj_props = os.path.join(project_dir, "assets", "props")
        svg_path = os.path.join(proj_props, f"{name}.svg")
        if os.path.isfile(svg_path):
            return ("project_svg", svg_path)
        for ext in (".png", ".webp"):
            img_path = os.path.join(proj_props, f"{name}{ext}")
            if os.path.isfile(img_path):
                return ("project_png", img_path)

    core_svg = os.path.join(CORE_PROPS_DIR, f"{name}.svg")
    if os.path.isfile(core_svg):
        return ("core_svg", core_svg)

    try:
        from .smart_props import SMART_PROPS
    except ImportError:
        SMART_PROPS = {}
    if name in SMART_PROPS:
        return ("smart", name)

    from .props import ICONS
    if name in ICONS:
        return ("legacy", name)

    return ("missing", None)


def _quantize_bucket(target_px: int) -> int:
    return min(_BUCKETS, key=lambda b: (abs(b - target_px), b))


def _normalize_svg_bytes(svg_bytes: bytes, bucket: int) -> bytes:
    """Normalize root <svg> dimensions to bucket while preserving or adding viewBox."""
    root = ET.fromstring(svg_bytes)
    if root.tag != "svg" and not root.tag.endswith("}svg"):
        raise ValueError(f"expected <svg> root element, got {root.tag!r}")
    if "viewBox" not in root.attrib:
        try:
            width, height = float(root.get("width", "")), float(root.get("height", ""))
            if not (math.isfinite(width) and math.isfinite(height) and width > 0 and height > 0):
                raise ValueError("invalid dimensions")
            root.set("viewBox", f"0 0 {width:g} {height:g}")
        except ValueError:
            root.set("viewBox", f"0 0 {bucket} {bucket}")
    root.set("width", str(bucket))
    root.set("height", str(bucket))
    return ET.tostring(root, encoding="utf-8")


def load_raster_prop(kind: str, path: str | None, target_px: int = 360) -> skia.Image:
    """Load and cache a rasterized SVG or decoded PNG/WebP prop as a skia.Image."""
    if kind not in ("project_png", "project_svg", "core_svg"):
        raise ValueError(f"unsupported raster prop kind: {kind!r}")
    if not path:
        raise ValueError(f"missing path for raster prop kind: {kind!r}")

    norm_path = os.path.abspath(path)
    mtime_ns = os.stat(norm_path).st_mtime_ns

    if kind == "project_png":
        key = (norm_path, mtime_ns, 0)
        cached = _RASTER_CACHE.get(key)
        if cached is not None:
            return cached
        img = skia.Image.open(norm_path)
        if img is None:
            raise ValueError(f"failed to load raster prop: {norm_path}")
        _RASTER_CACHE[key] = img
        return img

    bucket = _quantize_bucket(target_px)
    key = (norm_path, mtime_ns, bucket)
    cached = _RASTER_CACHE.get(key)
    if cached is not None:
        return cached
    with open(norm_path, "rb") as f:
        raw = f.read()
    norm_bytes = _normalize_svg_bytes(raw, bucket)
    dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream(norm_bytes))
    if dom is None:
        raise ValueError(f"failed to parse SVG prop: {norm_path}")
    dom.setContainerSize(skia.Size(bucket, bucket))
    surf = skia.Surface(bucket, bucket)
    canvas = surf.getCanvas()
    canvas.clear(skia.ColorTRANSPARENT)
    dom.render(canvas)
    img = surf.makeImageSnapshot()
    _RASTER_CACHE[key] = img
    return img


def project_assets_digest(project_dir: str | None) -> str:
    """Return a deterministic 16-char hex digest of core and project prop assets."""
    h = hashlib.sha256()
    roots: list[tuple[str, str]] = [("core", CORE_PROPS_DIR)]
    if project_dir:
        roots.append(("project", os.path.join(project_dir, "assets", "props")))

    for scope, root_dir in roots:
        if not os.path.isdir(root_dir):
            continue
        rel_files: list[str] = []
        for dirpath, _, filenames in os.walk(root_dir):
            for fname in filenames:
                full = os.path.join(dirpath, fname)
                rel = os.path.relpath(full, root_dir).replace(os.sep, "/")
                rel_files.append(rel)
        for rel in sorted(rel_files):
            full = os.path.join(root_dir, *rel.split("/"))
            h.update(f"{scope}:{rel}\0".encode("utf-8"))
            with open(full, "rb") as f:
                data = f.read()
            h.update(f"{len(data)}\0".encode("utf-8"))
            h.update(data)

    return h.hexdigest()[:16]


_PROP_LAYOUT_KEYS = frozenset(("icon", "x", "y", "s", "at", "rot", "on", "dx", "dy", "project_dir", "pinned", "layer", "z_y"))
_ICON_LAYOUT_KEYS = frozenset(("name", "x", "y", "s", "at", "t", "label", "project_dir"))
_LEGACY_INSERT_ACTIONS = frozenset((
    "drawer_pull",
    "envelope",
    "note_read",
    "hand_write",
    "slot_drop",
    "counter_item",
    "bench_work",
    "window_travel",
))
_LEGACY_INSERT_INTERNAL_ITEMS = frozenset(("photo", "key", "box"))


def _shot_sentence_range(sh: dict) -> tuple[int, int] | None:
    s = sh.get("s")
    if s is None:
        return None
    if isinstance(s, int):
        return (s, s)
    if isinstance(s, (list, tuple)) and s:
        return (s[0], s[-1])
    return None


def _shot_context(sh: dict, sent_map: dict[int, str]) -> str:
    r = _shot_sentence_range(sh)
    if r is None or not sent_map:
        return ""
    for si in range(r[0], r[1] + 1):
        txt = sent_map.get(si, "").strip()
        if txt:
            return txt
    return ""


def _iter_shot_prop_refs(sh: dict):
    """Yield (name, opts) pairs referenced across a shot's prop/icon/bubble/item fields."""
    if sh.get("kind") == "split":
        for key in ("left", "right", "top", "bottom"):
            if isinstance(sh.get(key), dict):
                yield from _iter_shot_prop_refs(sh[key])
    for p in sh.get("props") or []:
        if isinstance(p, dict) and isinstance(p.get("icon"), str) and p["icon"]:
            opts = {k: v for k, v in p.items() if k not in _PROP_LAYOUT_KEYS}
            yield p["icon"], opts

    for d in sh.get("icons") or []:
        if isinstance(d, dict) and isinstance(d.get("name"), str) and d["name"]:
            opts = {k: v for k, v in d.items() if k not in _ICON_LAYOUT_KEYS}
            yield d["name"], opts

    icon = sh.get("icon")
    if isinstance(icon, str) and icon:
        yield icon, {}

    cmp_ = sh.get("compare")
    if isinstance(cmp_, dict):
        cmp_icon = cmp_.get("icon")
        if isinstance(cmp_icon, str) and cmp_icon:
            yield cmp_icon, {}

    bubble = sh.get("bubble")
    if isinstance(bubble, dict):
        bubble_icon = bubble.get("icon")
        if isinstance(bubble_icon, str) and bubble_icon:
            yield bubble_icon, {}

    for inter in sh.get("interactions") or []:
        name = inter.get("tool") if inter.get("kind") == "work" else (inter.get("item") or "envelope") if inter.get("kind") in ("place", "handover") else None
        if name and name not in ("photo", "key", "screwdriver", "cloth", "pen"):
            yield name, dict(inter.get("item_opts") or {})

    is_legacy_insert = sh.get("kind") == "insert" and sh.get("action") in _LEGACY_INSERT_ACTIONS
    from .inserts import UNIVERSAL_ACTIONS
    if sh.get("kind") == "insert" and sh.get("action") in UNIVERSAL_ACTIONS:
        item = sh.get("item") or sh.get("prop") or "coffee_mug"
        names = (sh.get("left_item") or item, sh.get("right_item") or item) if sh["action"] == "measure_compare" else (item,)
        for name in names:
            yield name, dict(sh.get("item_opts") or {})
        return
    for key in ("item", "left_item", "right_item"):
        val = sh.get(key)
        if isinstance(val, str) and val:
            if is_legacy_insert and val in _LEGACY_INSERT_INTERNAL_ITEMS:
                continue
            yield val, dict(sh.get("item_opts") or {})


def collect_story_props(story: dict, timing: dict | None = None) -> list[dict]:
    """Collect unique (name, opts) prop references from story.json with shot indices and script context."""
    sent_map: dict[int, str] = {}
    if isinstance(timing, dict):
        for s in timing.get("sentences") or []:
            if isinstance(s, dict) and "i" in s:
                sent_map[s["i"]] = str(s.get("text", ""))

    grouped: dict[tuple[str, str], dict] = {}
    for k, sh in enumerate(story.get("shots") or []):
        if not isinstance(sh, dict):
            continue
        ctx = _shot_context(sh, sent_map)
        for name, opts in _iter_shot_prop_refs(sh):
            opts_key = json.dumps(opts, sort_keys=True, default=str)
            key = (name, opts_key)
            entry = grouped.get(key)
            if entry is None:
                grouped[key] = {
                    "name": name,
                    "opts": dict(opts),
                    "shots": [k],
                    "context": ctx,
                }
            else:
                if k not in entry["shots"]:
                    entry["shots"].append(k)
                if not entry["context"] and ctx:
                    entry["context"] = ctx

    return list(grouped.values())


def validate_story_props(tl, project_dir: str | None = None) -> None:
    """Append Timeline warnings for any prop referenced in tl.story that fails resolution."""
    for entry in collect_story_props(tl.story, tl.T):
        name = entry["name"]
        try:
            kind, _ = resolve_prop_source(name, project_dir)
        except ValueError:
            kind = "missing"
        if kind == "missing":
            tl.warn.append(
                f"shot {entry['shots'][0]}: unknown prop '{name}' "
                f"(add assets/props/{name}.svg or use a registered prop)"
            )


def _prop_tier_badge(name: str, opts: dict, project_dir: str | None) -> tuple[str, bool]:
    """Return (tier_name, is_resolved) matching draw_prop's dispatch priority."""
    try:
        kind, _ = resolve_prop_source(name, project_dir)
    except ValueError:
        return ("MISSING", False)

    if kind in ("project_svg", "project_png"):
        return (kind, True)

    from .smart_props import SMART_PROPS, STATEFUL_KEYS

    if name in SMART_PROPS and (any(k in STATEFUL_KEYS for k in opts) or kind == "smart"):
        return ("smart", True)
    if kind in ("core_svg", "legacy"):
        return (kind, True)
    return ("MISSING", False)


def render_props_sheet(project_dir: str, out_path: str | None = None) -> str:
    """Render a 3-column JPEG contact sheet auditing all props referenced by story.json."""
    from .props import draw_prop

    story_path = os.path.join(project_dir, "story.json")
    with open(story_path, "r", encoding="utf-8") as f:
        story = json.load(f)

    timing_path = os.path.join(project_dir, "timing.json")
    timing = None
    if os.path.isfile(timing_path):
        with open(timing_path, "r", encoding="utf-8") as f:
            timing = json.load(f)

    if out_path is None:
        out_path = os.path.join(project_dir, "work", "props_sheet.jpg")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    entries = collect_story_props(story, timing)
    card_w, card_h = 440, 360

    if not entries:
        surf = skia.Surface(card_w, card_h)
        c = surf.getCanvas()
        c.clear(skia.Color(24, 24, 30, 255))
        rect(c, 12, 12, card_w - 12, card_h - 12, "#F3E6C8", 3, r=10, v=INK)
        label(c, "No props referenced in story.json", card_w / 2, card_h / 2 + 8, 22, INK, font=KALAM, align="center", skew=0)
        surf.makeImageSnapshot().save(out_path, skia.kJPEG)
        return out_path

    cols = 3
    rows = math.ceil(len(entries) / cols)
    surf = skia.Surface(cols * card_w, rows * card_h)
    c = surf.getCanvas()
    c.clear(skia.Color(24, 24, 30, 255))

    for idx, entry in enumerate(entries):
        col_i = idx % cols
        row_i = idx // cols
        x0, y0 = col_i * card_w, row_i * card_h
        name = entry["name"]
        opts = entry["opts"]
        tier, valid = _prop_tier_badge(name, opts, project_dir)

        # Header strip
        c.drawRect(skia.Rect(x0 + 6, y0 + 6, x0 + card_w - 6, y0 + 62), fp("#23232C"))
        badge_txt = f"[{tier}]"
        badge_col = "#FF5A5F" if not valid else ("#D8C89E" if tier == "legacy" else "#8FD694")
        label(c, name, x0 + 16, y0 + 30, fit_size(name, 22, 235, KALAM), "#FFF6DC", font=KALAM, skew=0)
        label(c, badge_txt, x0 + card_w - 16, y0 + 29, 16, badge_col, font=KALAM, align="right", skew=0)

        shots_list = entry["shots"]
        shots_txt = " ".join(f"#{k}" for k in shots_list[:6]) + (" …" if len(shots_list) > 6 else "")
        shots_line = f"shots: {shots_txt}"
        label(c, shots_line, x0 + 16, y0 + 52, fit_size(shots_line, 14, card_w - 32, KALAM), "#B6BCCA", font=KALAM, skew=0)

        # Cream preview box
        c.drawRect(skia.Rect(x0 + 6, y0 + 62, x0 + card_w - 6, y0 + 286), fp("#F3E6C8"))
        c.save()
        c.clipRect(skia.Rect(x0 + 8, y0 + 64, x0 + card_w - 8, y0 + 284))
        cx, cy = x0 + card_w * 0.5, y0 + 174
        try:
            draw_prop(c, name, cx, cy, 0.65, t=1.0, project_dir=project_dir, **opts)
        except (ValueError, ET.ParseError):
            rect(c, cx - 110, cy - 45, cx + 110, cy + 45, "#FFF2F0", LW, r=10, v=RED)
            label(c, "INVALID PROP", cx, cy + 8, 22, RED, font=KALAM, align="center", skew=0)
        c.restore()

        # Footer strip with 1-2 wrapped lines of script context
        c.drawRect(skia.Rect(x0 + 6, y0 + 286, x0 + card_w - 6, y0 + card_h - 6), fp("#23232C"))
        ctx = entry.get("context", "").strip()
        if ctx:
            lines = wrap(ctx, 15, card_w - 36, KALAM)
            if len(lines) > 2:
                lines = [lines[0], lines[1].rstrip(" .,:;") + "…"]
            for li, ln in enumerate(lines[:2]):
                label(c, ln, x0 + 16, y0 + 312 + li * 22, fit_size(ln, 15, card_w - 36, KALAM), "#E6DFCE", font=KALAM, skew=0)
        else:
            label(c, "(no timing.json context)", x0 + 16, y0 + 322, 14, "#888E9C", font=KALAM, skew=0)

        c.drawRect(skia.Rect(x0 + 6, y0 + 6, x0 + card_w - 6, y0 + card_h - 6), ink(2, "#3A3D4A"))

    surf.makeImageSnapshot().save(out_path, skia.kJPEG)
    return out_path
