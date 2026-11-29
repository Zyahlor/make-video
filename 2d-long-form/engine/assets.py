"""SVG/PNG prop asset resolver, viewBox normalizer, and rasterized image cache."""
from __future__ import annotations

import hashlib
import os
import re
import xml.etree.ElementTree as ET

import skia

from .kit import ROOT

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
    root.set("width", str(bucket))
    root.set("height", str(bucket))
    if "viewBox" not in root.attrib:
        root.set("viewBox", f"0 0 {bucket} {bucket}")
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
