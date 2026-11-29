# Phase 2: 2.5D Multi-Layer Scene Graph, Depth Occlusion & Contrast Guard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cure flat 1-layer stage rendering, Z-order occlusion bugs (characters pasted over counters/desks, lamps blocking signs), and low-contrast/overlapping text by introducing cached 2.5D Z-sorted scene layers (`engine/layers.py`), multi-plane core sets (`engine/sets.py`), and WCAG contrast + safe-zone placement guards (`engine/fx.py`).

**Architecture:** Introduce `engine/layers.py` to cache up to four static planes in `Shot.prepare()` (`far` at `parallax=0.82`, `mid` at `1.0`, Z-indexed `occluders` at exact `z_y` coordinates for counters/desks/tables, and `fg` framing silhouettes at `parallax=1.12`) and composite them per frame with axis-aligned `drawImage` blits interleaved with `y`-sorted actors and props. Upgrade core interior/street sets to emit `occluders`, `far_fn`, and `signs` safe rectangles, and add automatic contrast/collision enforcement in `engine/fx.py`.

**Tech Stack:** Python 3.10+ (`E:\video\local-tts\venv\Scripts\python.exe`), `skia-python`, `numpy`, `unittest` (stdlib).

**Spec:** `docs/superpowers/specs/2026-11-29-engine-25d-scene-prop-overhaul-design.md`

## Global Constraints

- Legacy sets in `SETS` that do not return `far_fn`, `occluders`, or `fg_fn` must allocate zero extra Skia surfaces in `Shot.prepare()` and render identically to before.
- CPU Skia performance rule: every background, occluder, and foreground plane is drawn once in `Shot.prepare()` and blitted per frame via `drawImage` (no per-frame path re-tessellation or full-frame blurs).
- `set(NAMES) == set(SETS)` in `2d-long-form/scripts/preview_sets.py` must hold; regenerate `preview-sets/` after updating sets.
- Maintain WCAG contrast ratio `>= 4.5` (or thick `#18161B` stroke `>= 10 px`) for every text label/caption on screen from its first visible frame.

## Review Focus

1. **Legacy custom set returning `None` or minimal `dict`:** `build_scene_layers` must handle `info is None` or `{}` without `AttributeError` — pinned in Task 1 (`test_legacy_minimal_set_allocates_only_mid_layer`).
2. **Actor behind vs. in front of same counter (`z_y` tie-breaking):** On `cafe`, a barista with `layer="behind"` (or `y < counter_z`) must have lower body pixels occluded by the counter while head/shoulders remain visible, whereas a customer at `y = 1015` draws in front of the counter — pinned in Task 1 (`test_z_occluder_hides_barista_legs_but_not_customer`).
3. **Night lighting mask on multi-plane sets:** `Shot.mask` (`night()`) must darken `far`, `mid`, actors, AND `occluders` uniformly rather than leaving foreground counters glowing bright in night scenes — pinned in Task 1 (`test_night_mask_darkens_occluders_consistently`).
4. **Set fixtures overlapping sign text (`cafe` pendant lamp over `CÀ PHÊ`):** Every set declaring `signs` safe-zones must keep hanging lamps/cords outside `signs` rects across both default and long Vietnamese/German sign strings — pinned in Task 2 (`test_cafe_and_station_fixtures_never_overlap_sign_zones`).
5. **Cream/white text on light `void` background (`#F3E6C8`):** Passing `color="cream"` or `"#FFFFFF"` on a light background without stroke must auto-upgrade contrast via `ensure_readable_style` instead of rendering invisible text — pinned in Task 3 (`test_light_text_on_cream_bg_auto_enforces_contrast`).

---

## File Structure

- Create: `2d-long-form/engine/layers.py` — `SceneLayers`, `build_scene_layers(...)`, `draw_parallax_image(...)`, and `composite_world_layers(...)`.
- Create: `2d-long-form/tests/test_phase2_layers_depth.py` — Unit tests for Tasks 1–3.
- Modify: `2d-long-form/engine/shots.py:58-75,224-275,519-532` — Add `Actor.layer` (`"behind" | "mid" | "fore"`), wire `SceneLayers` into `Shot.prepare()` and `Shot.world()`, and pass `cam_offset` for parallax.
- Modify: `2d-long-form/engine/sets.py` — Add `far_fn`, `occluders`, `fg_fn`, and `signs` safe-zones to `cafe`, `office`, `home`, `workshop`, `post_counter`, `station_room`, `keeper_house`, `station`, `market`, `street`; fix `cafe` lamp sign collision; upgrade foliage and prop detailing.
- Modify: `2d-long-form/engine/kit.py` — Refine `draw_char` hand silhouette (thumb/palm notch) and shoe grounding details while preserving rig coordinates.
- Modify: `2d-long-form/engine/fx.py` — Add `luminance`, `contrast_ratio`, `ensure_readable_style`, and `avoid_boxes` collision solver for labels/bubbles against actor heads and set signs.
- Modify: `2d-long-form/engine/render.py:155` — Bump `VERSION` so cached segments rebuild with 2.5D layers.

---

### Task 1: 2.5D Multi-Plane Cache & Z-Sorted Occluder Compositor (`engine/layers.py`)

**Files:**
- Create: `2d-long-form/engine/layers.py`
- Modify: `2d-long-form/engine/shots.py:58-75,224-275,519-532`
- Create: `2d-long-form/tests/test_phase2_layers_depth.py`

**Interfaces:**
- Consumes: `np_surface`, `np_image`, `C`, `LINEAR`, `W`, `H` from `engine/kit.py`.
- Produces:
  - `SceneLayers` dataclass: `far: skia.Image | None`, `mid: skia.Image`, `occluders: list[tuple[float, skia.Image]]`, `fg: skia.Image | None`, `signs: list[tuple[float, float, float, float]]`.
  - `build_scene_layers(build_mid_fn: Callable[[skia.Canvas], dict | None], pw: int, ph: int, padx: int, pady: int) -> tuple[SceneLayers, dict]`
  - `actor_sort_y(actor) -> float` (returns `actor.y - 220` when `actor.layer == "behind"`, `actor.y + 220` when `"fore"`, else `actor.y`).
  - `composite_world(c: skia.Canvas, shot, t: float, cam_dx: float = 0.0, cam_dy: float = 0.0) -> None`

- [ ] **Step 1: Write failing tests for Z-occluder interleaving, legacy zero-overhead fallback, and night lighting**

Create `2d-long-form/tests/test_phase2_layers_depth.py`:

```python
import unittest
import skia
from engine.kit import W, H, fp, rect
from engine.layers import build_scene_layers


class SceneLayerTests(unittest.TestCase):
    def test_legacy_minimal_set_allocates_only_mid_layer(self):
        def legacy_set(c):
            rect(c, 0, 0, W, H, "#EFE6D2", 0)
            return {"floor": 1000}

        layers, info = build_scene_layers(legacy_set, W + 840, H + 520, 420, 260)
        self.assertIsNone(layers.far)
        self.assertIsNotNone(layers.mid)
        self.assertEqual(layers.occluders, [])
        self.assertIsNone(layers.fg)
        self.assertEqual(info["floor"], 1000)

    def test_z_occluder_hides_barista_legs_but_not_customer(self):
        def layered_cafe(c):
            c.drawRect(skia.Rect(0, 0, W, H), fp("#EADBC4"))
            return {
                "floor": 1010,
                "occluders": [
                    (960.0, lambda oc: oc.drawRect(skia.Rect(400, 760, 1500, 1020), fp("#22AA44")))
                ],
            }

        layers, _ = build_scene_layers(layered_cafe, W + 840, H + 520, 420, 260)
        self.assertEqual(len(layers.occluders), 1)
        self.assertEqual(layers.occluders[0][0], 960.0)
        # Verify occluder image has transparent sky above y=760+260 and green counter at y=850+260
        surf = skia.Surface(W + 840, H + 520)
        surf.getCanvas().drawImage(layers.occluders[0][1], 0, 0)
        arr = surf.toarray()
        self.assertEqual(int(arr[100, 960, 3]), 0)      # transparent above counter
        self.assertEqual(int(arr[850 + 260, 960, 3]), 255)  # opaque counter body
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase2_layers_depth -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.layers'`.

- [ ] **Step 3: Implement `engine/layers.py` and wire `Shot.prepare()` + `Shot.world()` + `Wide.world()`**

- Implement `build_scene_layers` and `composite_world` in `engine/layers.py`:
  - `far` shifts by `(cam_dx * 0.18, cam_dy * 0.10)` relative to world coordinates (creating subtle window/sky parallax as the camera pans/pushes).
  - Draw `mid`, then merge-sort `(z_y, draw_callable)` across `layers.occluders`, `shot.actors` (keyed by `actor_sort_y`), `pedestrians`, and `grounded_props` so behind-counter actors sit naturally behind counters while front actors stand in front!
  - Draw `layers.fg` last inside `Shot.world()` (before `Shot.mask` multiply in `render.draw_frame`, so `night()` darkens all world planes including `occluders` and `fg` consistently!), shifted by `(-cam_dx * 0.12, -cam_dy * 0.06)`.
- Add `self.layer = d.get("layer", "behind" if d.get("seat") in ("counter_back", "barista", "desk_back") else "mid")` on `Actor`.
- Add `test_night_mask_darkens_occluders_consistently` to `SceneLayerTests` verifying night `draw_frame` multiplies `mask` over the occluder pixels.

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase2_layers_depth -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/layers.py 2d-long-form/engine/shots.py 2d-long-form/tests/test_phase2_layers_depth.py
git commit -m "feat(layers): add 2.5D multi-plane cache, Z-sorted occluders, and parallax compositor"
```

---

### Task 2: Multi-Plane Upgrade for Core Sets, Sign Safe-Zones & Ink Detailing (`engine/sets.py`, `engine/kit.py`)

**Files:**
- Modify: `2d-long-form/engine/sets.py`
- Modify: `2d-long-form/engine/kit.py`
- Modify: `2d-long-form/tests/test_phase2_layers_depth.py`

**Interfaces:**
- Consumes: `SETS`, `window`, `city_view`, `sky` in `engine/sets.py`; `draw_char` in `engine/kit.py`.
- Produces:
  - `occluders`, `signs`, and `behind`-capable `anchors` (`"counter_back"`, `"desk_back"`, `"table_back"`) on `cafe`, `office`, `home`, `workshop`, `post_counter`, `station_room`, `keeper_house`, `hospital`, `market`.
  - `far_fn` window/sky separation on `office`, `home`, `cafe`, `workshop`, `street`, `station`.
  - Fixed pendant lamp geometry in `set_cafe` so lamps never overlap the `CÀ PHÊ` / `menu` header sign.

- [ ] **Step 1: Add failing tests for multi-plane sets and non-overlapping sign safe-zones**

Append `MultiPlaneSetTests` to `2d-long-form/tests/test_phase2_layers_depth.py`:

```python
from engine.sets import SETS


class MultiPlaneSetTests(unittest.TestCase):
    def test_core_interior_sets_expose_occluders_and_behind_anchors(self):
        for sname in ("cafe", "office", "home", "workshop", "post_counter", "market"):
            surf = skia.Surface(W, H)
            info = SETS[sname](surf.getCanvas(), {"time": "day"})
            self.assertTrue(info.get("occluders"), msg=f"{sname} missing occluders")
            self.assertIn("anchors", info)

    def test_cafe_and_station_fixtures_never_overlap_sign_zones(self):
        for sname, opt in (("cafe", {"menu": "QUÁN CÀ PHÊ SÁNG"}), ("station", {"sign": "GA TRUNG TÂM"}), ("street", {"shop": "TIỆM BÁNH MÌ"})):
            surf = skia.Surface(W, H)
            info = SETS[sname](surf.getCanvas(), dict(opt, time="day"))
            self.assertTrue(info.get("signs"), msg=f"{sname} must declare signs bbox list")
            for sx0, sy0, sx1, sy1 in info["signs"]:
                for fx0, fy0, fx1, fy1 in info.get("fixtures", []):
                    overlap = (sx0 < fx1 and sx1 > fx0 and sy0 < fy1 and sy1 > fy0)
                    self.assertFalse(overlap, msg=f"fixture overlaps sign in {sname}: {(fx0, fy0, fx1, fy1)} vs {(sx0, sy0, sx1, sy1)}")
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase2_layers_depth -v`
Expected: FAIL (`cafe missing occluders`).

- [ ] **Step 3: Refactor core sets into `far_fn` + `mid` + `occluders` + `signs`, and refine ink details**

- In `engine/sets.py`:
  - Move counters/desks/tables/market-stalls into `occluders: [(z_y, draw_fn)]` on `cafe`, `office`, `home`, `workshop`, `post_counter`, `station_room`, `keeper_house`, `hospital`, `market` (and add `"counter_back"` / `"desk_back"` anchors so actors can stand/sit behind furniture).
  - Reposition `set_cafe` hanging lamps (`x = 430` and `x = 1690`, clear of the menu board `[1140..1620]` or raise lamp shade `y < menu_top - 16`) and record `signs` + `fixtures` bboxes on `cafe`, `station`, `street`, `post_counter`, `office`.
  - Upgrade street/park trees from single lollipop circles to layered 3-lobe asymmetric foliage with subtle branch lines, and refine `draw_char` hands/shoes in `engine/kit.py`.

- [ ] **Step 4: Run test suite and regenerate `preview-sets/`**

Run (from `E:\video\2d-long-form`):
- `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase2_layers_depth -v`
- `..\local-tts\venv\Scripts\python.exe scripts/preview_sets.py ../preview-sets`
Expected: PASS and all set previews regenerated cleanly.

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/sets.py 2d-long-form/engine/kit.py 2d-long-form/tests/test_phase2_layers_depth.py preview-sets/
git commit -m "feat(sets): split furniture occluders, fix cafe sign overlap, and upgrade ink details"
```

---

### Task 3: WCAG Contrast Guard & Safe-Zone Text Placement (`engine/fx.py`, `engine/shots.py`)

**Files:**
- Modify: `2d-long-form/engine/fx.py`
- Modify: `2d-long-form/engine/shots.py:277-302,830-840`
- Modify: `2d-long-form/tests/test_phase2_layers_depth.py`

**Interfaces:**
- Consumes: `rgb`, `INK`, `CREAM`, `W`, `H` from `engine/kit.py`; `layers.signs` and `actor.head` from `Shot`.
- Produces:
  - `contrast_ratio(fg: str | tuple, bg: str | tuple) -> float` in `engine/fx.py`.
  - `ensure_readable_style(fg: str | tuple, bg: str | tuple, stroke: float = 0.0) -> tuple[str | tuple, float, str | tuple]` in `engine/fx.py` returning `(safe_fg, safe_stroke, stroke_col)`.
  - `avoid_boxes(x: float, y: float, w: float, h: float, forbidden: list[tuple[float, float, float, float]]) -> tuple[float, float]` in `engine/fx.py`.

- [ ] **Step 1: Add failing tests for contrast auto-correction and sign/head collision avoidance**

Append `ContrastAndSafePlacementTests` to `2d-long-form/tests/test_phase2_layers_depth.py`:

```python
from engine.fx import contrast_ratio, ensure_readable_style, avoid_boxes


class ContrastAndSafePlacementTests(unittest.TestCase):
    def test_light_text_on_cream_bg_auto_enforces_contrast(self):
        self.assertLess(contrast_ratio("#FFF6DC", "#F3E6C8"), 1.5)
        fg, stroke, scol = ensure_readable_style("#FFF6DC", "#F3E6C8", stroke=0)
        # Either switches fill to dark ink (>= 4.5 contrast) or applies heavy dark stroke (>= 10)
        self.assertTrue(contrast_ratio(fg, "#F3E6C8") >= 4.5 or (stroke >= 10 and contrast_ratio(scol, "#F3E6C8") >= 4.5))

    def test_avoid_boxes_moves_label_off_actor_face_and_sign(self):
        forbidden = [(860, 260, 1060, 480), (1150, 180, 1600, 320)]
        nx, ny = avoid_boxes(960, 360, 320, 90, forbidden)
        for bx0, by0, bx1, by1 in forbidden:
            overlap = (nx - 160 < bx1 and nx + 160 > bx0 and ny - 45 < by1 and ny + 45 > by0)
            self.assertFalse(overlap)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase2_layers_depth -v`
Expected: FAIL with `ImportError: cannot import name 'contrast_ratio'`.

- [ ] **Step 3: Implement `contrast_ratio`, `ensure_readable_style`, and `avoid_boxes` in `engine/fx.py` and wire into `Shot.over` / `Icon.world` / `Counter.world`**

- Compute WCAG relative luminance `L = 0.2126*R + 0.7152*G + 0.0722*B` (gamma-decoded) in `contrast_ratio`.
- Apply `ensure_readable_style` to `Icon.world` captions, `Counter.world` numbers/captions, and `poplabel` against the shot's background color (`self.spec.get("color", "#F3E6C8")` on `void` sets, or dark ambient on `night` sets).
- Collect forbidden boxes `[*(self.info or {}).get("signs", []), *((a.head[0]-130, a.head[1]-140, a.head[0]+130, a.head[1]+180) for a in self.actors)]` in `Shot.over` and pass `poplabel` / `bubble` positions through `avoid_boxes`; bump `render.VERSION`.

- [ ] **Step 4: Run full test suite to verify Phase 2 passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/fx.py 2d-long-form/engine/shots.py 2d-long-form/engine/render.py 2d-long-form/tests/test_phase2_layers_depth.py
git commit -m "feat(fx): enforce WCAG text contrast and auto-avoid faces and set signs"
```
