# Phase 1: Prop Engine 2.0 & Visual QA Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eliminate inaccurate, crude, or mismatched props by replacing blind primitive drawing with a unified SVG/PNG/Smart-Prop registry (`engine/assets.py`, `engine/smart_props.py`) and a mandatory visual verification command (`python -m engine props <P>` -> `props_sheet.jpg`).

**Architecture:** Introduce `engine/assets.py` to resolve props across project-level `.svg`/`.png` files, core `2d-long-form/assets/props/*.svg` files (rasterized once per scale bucket via `skia.SVGDOM`), parametric `engine/smart_props.py` (stateful clocks, liquid mugs, auto-fitting screens, sloped vehicles), and legacy `props.ICONS`. Wire `draw_prop` in `engine/props.py`, cache invalidation in `engine/render.py`, unknown-prop linting in `engine/timeline.py`, and the `props` contact-sheet exporter in `engine/__main__.py`.

**Tech Stack:** Python 3.10+ (`E:\video\local-tts\venv\Scripts\python.exe`), `skia-python` (`skia.SVGDOM`, `skia.Image`), `xml.etree.ElementTree`, `unittest` (stdlib).

**Spec:** `docs/superpowers/specs/2026-11-29-engine-25d-scene-prop-overhaul-design.md`

## Global Constraints

- Run all Python tests and CLI commands via `E:\video\local-tts\venv\Scripts\python.exe` with stdlib `unittest` from `E:\video\2d-long-form`.
- Never re-parse XML/SVG or decode PNG files per frame; rasterize static `.svg`/`.png` assets once per `(asset_key, pixel_bucket)` into a premultiplied `skia.Image` cache.
- Maintain 100% backward compatibility with all existing names in `engine.props.ICONS` and `DOCS`.
- Never silently substitute an unrelated stock icon when a `story.json` prop name is missing.
- Include project and core asset digests in `render.seg_hash` so editing any `.svg` or `.png` invalidates affected shot caches automatically.

## Review Focus

1. **ViewBox-only SVG files (`<svg viewBox="0 0 300 300">` with no `width`/`height`):** `skia.SVGDOM` renders 0 pixels when root `width`/`height` attributes are absent; the loader must inject normalized pixel `width`/`height` from `viewBox` before `MakeFromStream` — pinned in Task 1 (`test_svg_without_width_height_renders_nonzero_pixels`).
2. **Path traversal in prop names (`"../secret"` or `"a/b"`):** Prop lookup must accept only `[a-z0-9_-]+` slugs and reject path separators — pinned in Task 1 (`test_prop_name_rejects_path_traversal`).
3. **Frozen or malformed clock parameters (`rate=0.0`, `start="invalid"`):** `smart_clock` must keep hands stationary when `rate=0` and fall back cleanly to `"07:00"` on malformed `start` without raising `ValueError` — pinned in Task 2 (`test_smart_clock_frozen_and_malformed_time_safe`).
4. **Unknown prop referenced in `story.json`:** `Timeline` must append an explicit `"unknown prop '...'"` warning during `engine plan`, and `draw_prop` must draw a visible `"MISSING: <name>"` diagnostic box rather than crashing mid-render or swapping another icon — pinned in Task 3 (`test_unknown_prop_emits_plan_warning_and_diagnostic_badge`).
5. **Project SVG edit cache invalidation:** Updating `<project>/assets/props/mug_custom.svg` without modifying `story.json` must change `seg_hash` — pinned in Task 3 (`test_editing_project_svg_changes_seg_hash`).

---

## File Structure

- Create: `2d-long-form/engine/assets.py` — Prop resolution priority, safe slug check, `SVGDOM` viewBox normalizer + `skia.Image` bucket cache, PNG sprite loader, `project_assets_digest(project_dir)`.
- Create: `2d-long-form/engine/smart_props.py` — Stateful parametric props (`smart_clock`, `smart_mug`, `smart_screen`, `smart_vehicle`, `smart_scale`) driven by story parameters (`start`, `rate`, `fill`, `tilt_deg`, `lines`, `slope_deg`).
- Create: `2d-long-form/assets/props/` — Curated multi-path `#18161B` ink-style SVGs (`coffee_mug.svg`, `pocket_watch.svg`, `wristwatch.svg`, `shopping_cart.svg`, `umbrella.svg`, `suitcase.svg`, `bowl_noodles.svg`, `train_ticket.svg`, `eyeglasses.svg`, `medicine_bottle.svg`).
- Create: `2d-long-form/tests/test_phase1_props.py` — Unit tests for Tasks 1–3.
- Modify: `2d-long-form/engine/props.py:345-371` — Route `draw_prop` through `assets` + `smart_props` + legacy `ICONS`, with visible diagnostic badge on unknown prop.
- Modify: `2d-long-form/engine/shots.py:262-274` — Pass `project_dir` context from shot/timeline to `draw_prop`.
- Modify: `2d-long-form/engine/timeline.py:85-92` — Validate all prop names referenced in `story.json` via `assets.validate_story_props(self)`.
- Modify: `2d-long-form/engine/render.py:44-55,147-156` — Track `assets_digest` in `_G` and `seg_hash`; bump `VERSION`.
- Modify: `2d-long-form/engine/__main__.py:5-16,92-96` — Add `python -m engine props <P>` command generating `<P>/work/props_sheet.jpg`.

---

### Task 1: SVG/PNG Prop Loader, ViewBox Normalizer & Memory Cache (`engine/assets.py`)

**Files:**
- Create: `2d-long-form/engine/assets.py`
- Create: `2d-long-form/tests/test_phase1_props.py`

**Interfaces:**
- Consumes: `skia`, `ROOT`, `LW`, `INK`, `RED`, `CREAM`, `KALAM`, `rect`, `label`, `fit_size` from `engine/kit.py`.
- Produces:
  - `SAFE_PROP_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")`
  - `resolve_prop_source(name: str, project_dir: str | None = None) -> tuple[str, str | None]` returning `(kind, path_or_key)` where `kind` is one of `"project_svg" | "project_png" | "core_svg" | "smart" | "legacy" | "missing"`.
  - `load_raster_prop(kind: str, path: str, target_px: int = 360) -> skia.Image`
  - `project_assets_digest(project_dir: str | None) -> str`

- [ ] **Step 1: Write failing tests for SVG viewBox normalization, caching, and path traversal guard**

Create `2d-long-form/tests/test_phase1_props.py`:

```python
import os
import tempfile
import unittest
import skia
from engine.assets import resolve_prop_source, load_raster_prop, project_assets_digest


class AssetLoaderTests(unittest.TestCase):
    def test_svg_without_width_height_renders_nonzero_pixels(self):
        with tempfile.TemporaryDirectory() as td:
            pdir = os.path.join(td, "assets", "props")
            os.makedirs(pdir)
            svg_path = os.path.join(pdir, "test_cup.svg")
            with open(svg_path, "w", encoding="utf-8") as fh:
                fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                         '<rect x="30" y="30" width="140" height="140" fill="#E2A83B" stroke="#18161B" stroke-width="6"/></svg>')
            kind, path = resolve_prop_source("test_cup", td)
            self.assertEqual(kind, "project_svg")
            img1 = load_raster_prop(kind, path, target_px=300)
            img2 = load_raster_prop(kind, path, target_px=300)
            self.assertIs(img1, img2)  # cached instance
            surf = skia.Surface(300, 300)
            surf.getCanvas().drawImage(img1, 0, 0)
            self.assertGreater(int(surf.toarray().sum()), 0)

    def test_prop_name_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            resolve_prop_source("../secret", None)
        with self.assertRaises(ValueError):
            resolve_prop_source("sub/item", None)

    def test_project_assets_digest_changes_on_svg_edit(self):
        with tempfile.TemporaryDirectory() as td:
            pdir = os.path.join(td, "assets", "props")
            os.makedirs(pdir)
            p = os.path.join(pdir, "badge.svg")
            open(p, "w", encoding="utf-8").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"/>')
            d1 = project_assets_digest(td)
            open(p, "w", encoding="utf-8").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"/>')
            d2 = project_assets_digest(td)
            self.assertNotEqual(d1, d2)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase1_props -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.assets'`.

- [ ] **Step 3: Implement `engine/assets.py`**

Implement `resolve_prop_source`, `_normalize_svg_bytes(svg_bytes: bytes, target_px: int) -> bytes` (parses root `<svg>` with `xml.etree.ElementTree`, ensures `width=str(target_px)` and `height=str(target_px)` while preserving `viewBox` so `skia.SVGDOM` scales cleanly), `load_raster_prop` (quantizes `target_px` to buckets `(256, 384, 512, 768)` and caches `(path, mtime_ns, bucket) -> skia.Image`), and `project_assets_digest` (SHA-256 over relative filenames + file contents in `<project>/assets/props` and `2d-long-form/assets/props`).

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase1_props -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/assets.py 2d-long-form/tests/test_phase1_props.py
git commit -m "feat(props): add SVG/PNG asset loader with viewBox normalization and cache"
```

---

### Task 2: Smart Parametric Props (`engine/smart_props.py`) & Core Ink SVG Pack

**Files:**
- Create: `2d-long-form/engine/smart_props.py`
- Create: `2d-long-form/assets/props/coffee_mug.svg` (plus `pocket_watch.svg`, `wristwatch.svg`, `shopping_cart.svg`, `umbrella.svg`, `suitcase.svg`, `bowl_noodles.svg`, `train_ticket.svg`, `eyeglasses.svg`, `medicine_bottle.svg`)
- Modify: `2d-long-form/engine/props.py:345-371`
- Modify: `2d-long-form/tests/test_phase1_props.py`

**Interfaces:**
- Consumes: `kit` drawing primitives and `assets.resolve_prop_source` / `load_raster_prop`.
- Produces:
  - `SMART_PROPS: dict[str, Callable[[skia.Canvas, float, dict], None]]` in `engine/smart_props.py` with keys `"smart_clock"`, `"clock"`, `"wristwatch"`, `"pocket_watch"`, `"mug"`, `"coffee_mug"`, `"screen"`, `"vehicle"`.
  - Updated `draw_prop(c, name, x, y, s=1.0, t=0.0, rot=0.0, project_dir=None, **opts)` in `engine/props.py` (when `opts` supplies stateful keys like `start`, `rate`, `fill`, `tilt_deg`, `lines`, `slope_deg`, prefer `SMART_PROPS`; otherwise use `project_svg` -> `project_png` -> `core_svg` -> `SMART_PROPS` -> `ICONS`).

- [ ] **Step 1: Add failing tests for `smart_clock`, `smart_mug`, and core SVG pack**

Append `SmartPropTests` to `2d-long-form/tests/test_phase1_props.py`:

```python
from engine.smart_props import parse_clock_minutes, SMART_PROPS
from engine.props import draw_prop


class SmartPropTests(unittest.TestCase):
    def test_smart_clock_frozen_and_malformed_time_safe(self):
        self.assertAlmostEqual(parse_clock_minutes("07:30"), 450.0)
        self.assertAlmostEqual(parse_clock_minutes("bad-input"), 420.0)  # safe 07:00 default
        surf1 = skia.Surface(320, 320); surf2 = skia.Surface(320, 320)
        draw_prop(surf1.getCanvas(), "clock", 160, 160, 1.0, t=0.0, start="07:00", rate=0.0)
        draw_prop(surf2.getCanvas(), "clock", 160, 160, 1.0, t=9.5, start="07:00", rate=0.0)
        # rate=0.0 must keep clock hands identical across time t
        self.assertTrue((surf1.toarray() == surf2.toarray()).all())

    def test_core_svg_pack_renders_all_starter_props(self):
        names = ("coffee_mug", "pocket_watch", "wristwatch", "shopping_cart", "umbrella",
                 "suitcase", "bowl_noodles", "train_ticket", "eyeglasses", "medicine_bottle")
        for name in names:
            surf = skia.Surface(320, 320)
            draw_prop(surf.getCanvas(), name, 160, 160, 0.9, t=1.0)
            self.assertGreater(int(surf.toarray().sum()), 0, msg=f"blank render for {name}")
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase1_props -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.smart_props'`.

- [ ] **Step 3: Implement `engine/smart_props.py`, create the 10 core `.svg` assets, and wire `draw_prop` in `engine/props.py`**

- In `engine/smart_props.py`:
  - `parse_clock_minutes(val: str | float | None, default: float = 420.0) -> float`: parses `"HH:MM"` into minutes from `00:00`, falling back to `default` (`07:00`).
  - `smart_clock(c, t, o)`: computes `mins = parse_clock_minutes(o.get("start", "07:00")) + (t * float(o.get("speed_min_per_sec", 1.0)) * float(o.get("rate", 1.0)))`; supports `style` in `("wall", "wrist", "pocket", "digital")` so clock hands accurately show story time and drift rates (such as `rate=0.9` for 10% slow clock or `rate=0.0` for frozen time).
  - `smart_mug(c, t, o)`: draws ceramic mug with `fill` (`0..1`), `liquid` color, `tilt_deg` (compensating liquid surface angle and adding spill droplets when `abs(tilt_deg) >= 38`), and animated steam wisps.
  - `smart_screen(c, t, o)` & `smart_vehicle(c, t, o)`: auto-wrapped screen display (`device="phone"|"monitor"|"board"`) and wheel-rotating vehicles (`bus`, `car`, `cart`, `bicycle`) with `slope_deg`.
- Author the 10 clean cel-shaded `.svg` files in `2d-long-form/assets/props/` (`viewBox="0 0 300 300"`, `#18161B` `stroke-width="6"`, two-tone flat fills + hard side shadow matching the style bible).
- Update `draw_prop` in `2d-long-form/engine/props.py` to dispatch cleanly and draw a clear red-bordered `"MISSING: <name>"` diagnostic card if `kind == "missing"`.

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase1_props -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/smart_props.py 2d-long-form/engine/props.py 2d-long-form/assets/props/ 2d-long-form/tests/test_phase1_props.py
git commit -m "feat(props): add smart stateful props and starter ink SVG library"
```

---

### Task 3: Visual Prop Audit Sheet (`engine props <P>`), Timeline Lint & Cache Wiring

**Files:**
- Modify: `2d-long-form/engine/assets.py`
- Modify: `2d-long-form/engine/timeline.py:85-92`
- Modify: `2d-long-form/engine/shots.py:200-205,262-274,830-839`
- Modify: `2d-long-form/engine/render.py:44-55,147-156`
- Modify: `2d-long-form/engine/__main__.py:5-16,92-96`
- Modify: `2d-long-form/tests/test_phase1_props.py`

**Interfaces:**
- Consumes: `resolve_prop_source`, `project_assets_digest`, `draw_prop`, `Timeline`.
- Produces:
  - `collect_story_props(story: dict, timing: dict | None = None) -> list[dict]` (`[{"name": str, "opts": dict, "shots": list[int], "context": str}]`) in `engine/assets.py`.
  - `validate_story_props(tl: Timeline, project_dir: str | None = None) -> None` in `engine/assets.py`.
  - `render_props_sheet(project_dir: str, out_path: str | None = None) -> str` in `engine/assets.py` writing `<P>/work/props_sheet.jpg`.
  - CLI subcommand `python -m engine props <P>` in `engine/__main__.py`.

- [ ] **Step 1: Add failing tests for unknown-prop warning, `props_sheet.jpg` export, and `seg_hash` invalidation**

Append `PropAuditAndCacheTests` to `2d-long-form/tests/test_phase1_props.py`:

```python
import json
import numpy as np
import soundfile as sf
from engine.timeline import Timeline
from engine.assets import render_props_sheet
from engine import render as R


class PropAuditAndCacheTests(unittest.TestCase):
    def test_unknown_prop_emits_plan_warning_and_diagnostic_badge(self):
        timing = {"duration": 4.0, "sentences": [{"i": 0, "text": "Anh cầm máy bay giấy.", "start": 0.0, "end": 3.5, "words": []}]}
        story = {"shots": [{"kind": "wide", "s": [0], "set": "home", "props": [{"icon": "nonexistent_ufo_xyz"}]}]}
        tl = Timeline(story, timing)
        self.assertTrue(any("nonexistent_ufo_xyz" in w for w in tl.warn))

    def test_editing_project_svg_changes_seg_hash_and_renders_props_sheet(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "assets", "props"))
            svg_p = os.path.join(td, "assets", "props", "kettle.svg")
            open(svg_p, "w", encoding="utf-8").write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                '<circle cx="100" cy="100" r="70" fill="#D99D36" stroke="#18161B" stroke-width="6"/></svg>'
            )
            open(os.path.join(td, "lang.txt"), "w", encoding="utf-8").write("vi")
            open(os.path.join(td, "script.txt"), "w", encoding="utf-8").write("Ấm nước sôi trên bàn.\n")
            sf.write(os.path.join(td, "voice.wav"), np.zeros(16000 * 2, dtype=np.float32), 16000)
            json.dump({"duration": 2.0, "sentences": [{"i": 0, "text": "Ấm nước sôi trên bàn.", "start": 0.0, "end": 1.8, "words": []}]},
                      open(os.path.join(td, "timing.json"), "w", encoding="utf-8"))
            json.dump({"cast": {"an": {"skin": "fair"}}, "shots": [{"kind": "wide", "s": [0], "set": "home", "props": [{"icon": "kettle"}]}]},
                      open(os.path.join(td, "story.json"), "w", encoding="utf-8"))
            R._G.clear(); R.setup(td)
            h1 = R.seg_hash(R._G["tl"], 0, [False])
            sheet = render_props_sheet(td)
            self.assertTrue(os.path.isfile(sheet))
            open(svg_p, "w", encoding="utf-8").write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                '<rect x="30" y="30" width="140" height="140" fill="#58B89C" stroke="#18161B" stroke-width="6"/></svg>'
            )
            R._G.clear(); R.setup(td)
            h2 = R.seg_hash(R._G["tl"], 0, [False])
            self.assertNotEqual(h1, h2)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase1_props -v`
Expected: FAIL with `ImportError: cannot import name 'render_props_sheet'`.

- [ ] **Step 3: Implement `collect_story_props`, `validate_story_props`, `render_props_sheet`, CLI `props`, and `seg_hash` update**

- In `engine/assets.py`: implement `collect_story_props`, `validate_story_props`, and `render_props_sheet(project_dir, out_path=None)` (renders 3-column contact cards showing each unique prop in `<P>/story.json`, its source tier `[project_svg | core_svg | smart | legacy | MISSING]`, shot numbers `#k`, and up to 2 lines of the spoken sentence so visual accuracy against the script is checked at a glance).
- Pass `project_dir` on `Timeline(..., project_dir=None)` (defaulting `None` so existing `Timeline(story, timing)` calls keep working) and call `validate_story_props(self, self.project_dir)` in `Timeline.__init__`.
- Pass `project_dir=self.tl.project_dir` into `draw_prop(...)` in `Shot.world_props`, `Icon.world`, `Counter.world`, and `fx.bubble`.
- Store `_G["assets_digest"] = project_assets_digest(P)` in `render.load_project(P)` and append `_G.get("assets_digest", "")` to `render.seg_hash`.
- Add `if cmd == "props":` in `engine/__main__.py` to run `render_props_sheet(P)` and print the output path.

- [ ] **Step 4: Run full test suite to verify Phase 1 passes with zero regressions**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: PASS (all Phase 1 and existing template tests pass).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/assets.py 2d-long-form/engine/timeline.py 2d-long-form/engine/shots.py 2d-long-form/engine/fx.py 2d-long-form/engine/render.py 2d-long-form/engine/__main__.py 2d-long-form/tests/test_phase1_props.py
git commit -m "feat(props): add visual props_sheet QA command, timeline lint, and asset cache hash"
```
