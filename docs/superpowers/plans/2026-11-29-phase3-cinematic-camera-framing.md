# Phase 3: Cinematic Camera Rig, Framing Solver & New Shot Kinds Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Break repetitive flat frontal stage framing by adding a Rule-of-Thirds + Lead-Room composition solver, vertical/tilt camera `angle` grammar (`eye`, `low`, `high`, `dutch`), and three cinematic shot kinds (`ots` over-the-shoulder, `pov` first-person view, and `split` simultaneous dual-scene framing).

**Architecture:** Create `engine/camera.py` housing `solve_actor_layout(...)` and `apply_camera_angle(...)`. Add `OTS`, `POV`, and `Split` subclasses in `engine/shots.py` leveraging Phase 1's `draw_prop` and Phase 2's cached `SceneLayers`, and register all three in `templates.py`, `render.py` (`WORLD` / `DEFAULT_SET` / `load_project`), and `timeline.py` monotony checks.

**Tech Stack:** Python 3.10+ (`E:\video\local-tts\venv\Scripts\python.exe`), `skia-python`, `numpy`, `unittest` (stdlib).

**Spec:** `docs/superpowers/specs/2026-11-29-engine-25d-scene-prop-overhaul-design.md`

## Global Constraints

- Explicit actor `"x"` or `"y"` values in `story.json` must always win over `solve_actor_layout` defaults so existing projects keep exact coordinates.
- Every camera transform (`angle`, `zoom`, `focus`, `rot`) must pass boundary clamping so padded canvas edges (`PADX=420, PADY=260`) never expose black corners at 1080p or 720p.
- `OTS`, `POV`, and `Split` must cache static backgrounds once in `prepare()` (no per-frame blurred full-frame redraws).
- Register new cast ID fields (`fore_who`, ` panels[*].who`, `panels[*].chars`) in `render.load_project(P)` early validation.

## Review Focus

1. **Explicit `x` preservation:** When a character dict specifies `"x": 510`, `solve_actor_layout` must return `510` untouched — pinned in Task 1 (`test_solver_preserves_explicit_actor_x`).
2. **Extreme camera angle edge clamping:** `"angle": "low"` or `"high"` combined with `"zoom": [1.0, 1.25]` must keep all 4 frame corners inside `[0..PW, 0..PH]` without black border bleed — pinned in Task 1 (`test_camera_angles_never_expose_black_padding_edges`).
3. **`ots` invalid or identical `fore_who` / `who`:** `OTS` with missing `fore_who` in `cast` or `fore_who == who` must fail fast with a clear error during `plan` — pinned in Task 2 (`test_ots_validates_distinct_valid_cast_ids`).
4. **`pov` with omitted `item` (pure gaze POV):** `POV` without `"item"` must render the set from eye level cleanly without raising `KeyError` — pinned in Task 2 (`test_pov_renders_with_and_without_held_prop`).
5. **`WORLD` & `DEFAULT_SET` parity in `render.whip_flags` and `templates.py`:** Using `"kind": "ots"`, `"pov"`, or `"split"` in `"template": "story"` must pass `Timeline` validation and `render.whip_flags(tl)` without `KeyError` — pinned in Task 3 (`test_new_cinema_kinds_work_in_story_template_and_whip_flags`).

---

## File Structure

- Create: `2d-long-form/engine/camera.py` — `solve_actor_layout(chars, focal_prop_x=None)` (Rule-of-Thirds + gaze lead room), `angle_transform(angle, z, fx, fy, rot)`, and framing monotony detector `check_framing_variety(tl)`.
- Create: `2d-long-form/tests/test_phase3_camera_shots.py` — Unit tests for Tasks 1–3.
- Modify: `2d-long-form/engine/shots.py:333-460,940-950` — Integrate `camera.py` into `Shot.camera` and `Wide.__init__`; add `OTS`, `POV`, and `Split` shot classes to `KINDS`.
- Modify: `2d-long-form/engine/templates.py:4-36` — Allow `"ots"`, `"pov"`, `"split"` in `ALL_KINDS`, `"story"`, and `"essay"`.
- Modify: `2d-long-form/engine/render.py:49-54,70-84,155` — Validate `fore_who` and `panels` cast IDs in `load_project`; add `"ots"` and `"pov"` to `WORLD` and `DEFAULT_SET`; bump `VERSION`.
- Modify: `2d-long-form/engine/timeline.py:60-74` — Invoke `check_framing_variety(self)` to flag 3+ back-to-back shots sharing identical `(set, kind, angle)`.

---

### Task 1: Rule-of-Thirds Composition Solver & Camera Angle Grammar (`engine/camera.py`)

**Files:**
- Create: `2d-long-form/engine/camera.py`
- Modify: `2d-long-form/engine/shots.py:333-460`
- Create: `2d-long-form/tests/test_phase3_camera_shots.py`

**Interfaces:**
- Consumes: `W`, `H`, `lerp`, `ease` from `engine/kit.py`.
- Produces:
  - `ANGLES = ("eye", "low", "high", "dutch", "wide_establish")`
  - `solve_actor_layout(chars: list[dict], prop_x: float | None = None) -> list[tuple[float, float]]` returning `[(x, face), ...]` using thirds (`640`, `1280`) and gaze lead room toward `prop_x` or conversation partner.
  - `apply_angle_offset(angle: str, z: float, fx: float, fy: float, rot: float) -> tuple[float, float, float, float]`

- [ ] **Step 1: Write failing tests for thirds layout, explicit `x` preservation, and angle boundary safety**

Create `2d-long-form/tests/test_phase3_camera_shots.py`:

```python
import unittest
from engine.camera import solve_actor_layout, apply_angle_offset
from engine.kit import W, H


class CameraSolverTests(unittest.TestCase):
    def test_solver_places_single_actor_on_third_facing_focal_prop(self):
        # Prop on right (x=1350) -> solo actor placed on left third (~640) facing right (+face)
        [(x, face)] = solve_actor_layout([{"id": "an"}], prop_x=1350)
        self.assertTrue(560 <= x <= 740)
        self.assertGreater(face, 0)

    def test_solver_preserves_explicit_actor_x(self):
        [(x, face)] = solve_actor_layout([{"id": "an", "x": 510, "face": -0.5}], prop_x=1350)
        self.assertEqual(x, 510)
        self.assertEqual(face, -0.5)

    def test_camera_angles_never_expose_black_padding_edges(self):
        PADX, PADY = 420, 260
        for ang in ("eye", "low", "high", "dutch", "wide_establish"):
            z, fx, fy, rot = apply_angle_offset(ang, 1.15, 960.0, 545.0, 0.0)
            self.assertGreaterEqual(z, 1.0)
            self.assertGreaterEqual(fx - (W * 0.5 / z), -PADX)
            self.assertLessEqual(fx + (W * 0.5 / z), W + PADX)
            self.assertGreaterEqual(fy - (H * 0.5 / z), -PADY)
            self.assertLessEqual(fy + (H * 0.5 / z), H + PADY)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase3_camera_shots -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.camera'`.

- [ ] **Step 3: Implement `engine/camera.py` and wire into `Wide.__init__` and `Shot.camera`**

- Implement `solve_actor_layout` (places 1-actor shots on `x=640` facing right `+0.65` when `prop_x > 960`, `x=1280` facing left `-0.65` when `prop_x < 960`, or alternating thirds `[640, 1280]` by shot index `k % 2` when no prop exists; places 2-actor dialogue on `[620, 1300]` with Asymmetric Depth option `"depth": "stagger"` scaling one actor `1.06` and the other `0.94`).
- Implement `apply_angle_offset(angle, z, fx, fy, rot)` (`"low"` shifts `fy -= 78`, `z = max(z, 1.12)`; `"high"` shifts `fy += 72`, `z = max(z, 1.12)`; `"dutch"` adds `-4.2` deg rotation with `z = max(z, 1.14)` so rotated corners stay inside `PADX`/`PADY`; `"wide_establish"` uses `z = 1.02`) and clamp inside padded bounds.
- Read `self.angle = self.spec.get("angle", self.cam.get("angle", "eye") if isinstance(self.cam, dict) else "eye")` in `Shot.camera`.

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase3_camera_shots -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/camera.py 2d-long-form/engine/shots.py 2d-long-form/tests/test_phase3_camera_shots.py
git commit -m "feat(camera): add Rule-of-Thirds layout solver and bounded angle presets"
```

---

### Task 2: Cinematic Shot Kinds — `OTS` (Over-The-Shoulder) & `POV` (First-Person View)

**Files:**
- Modify: `2d-long-form/engine/shots.py`
- Modify: `2d-long-form/tests/test_phase3_camera_shots.py`

**Interfaces:**
- Consumes: `Shot`, `Actor`, `SETS`, `blur_begin`, `draw_prop`, `sleeve`, `make_look`.
- Produces:
  - `OTS(Shot)` (`kind = "ots"`): spec fields `who` (focused speaker on far third, `s=1.52`), `fore_who` (foreground listener back-of-head/shoulder silhouette on opposite edge, `s=2.25`, darkened 35% with rim highlight), `side` (`"left" | "right"`, side of focused `who`), `set`, `time`, `talk`, `beats`.
  - `POV(Shot)` (`kind = "pov"`): spec fields `who` (owner of hands/gaze), `set`, `time`, optional `item` (any prop name from Phase 1 `PropRegistry`), `item_opts` (`dict`), `hands` (`"none" | "one" | "two"`, default `"one"` if `item` is set else `"none"`), `look_at` (`[fx, fy]` pan target).

- [ ] **Step 1: Add failing tests for `OTS` cast validation and `POV` with/without held prop**

Append `OTSAndPOVShotTests` to `2d-long-form/tests/test_phase3_camera_shots.py`:

```python
import skia
from engine.timeline import Timeline
from engine.kit import make_look
from engine import shots as SH


class _DummyEnv:
    key = "dummy"
    def mouth(self, t): return "closed"


class OTSAndPOVShotTests(unittest.TestCase):
    def setUp(self):
        self.timing = {"duration": 4.0, "sentences": [{"i": 0, "text": "Nhìn đồng hồ này xem.", "start": 0.0, "end": 3.5, "words": []}]}
        self.cast = {"minh": make_look({"skin": "tan", "color": "#58B89C"}), "lan": make_look({"skin": "fair", "color": "#E2A83B"})}

    def test_ots_validates_distinct_valid_cast_ids(self):
        bad_story = {"shots": [{"kind": "ots", "s": [0], "set": "cafe", "who": "minh", "fore_who": "minh"}]}
        tl = Timeline(bad_story, self.timing)
        with self.assertRaises(SystemExit):
            SH.build(tl.shots[0], tl, self.cast, _DummyEnv())

        ok_story = {"shots": [{"kind": "ots", "s": [0], "set": "cafe", "who": "lan", "fore_who": "minh"}]}
        tl2 = Timeline(ok_story, self.timing)
        shot = SH.build(tl2.shots[0], tl2, self.cast, _DummyEnv())
        surf = skia.Surface(1920, 1080)
        shot.world(surf.getCanvas(), 1.0)
        self.assertGreater(int(surf.toarray().sum()), 0)

    def test_pov_renders_with_and_without_held_prop(self):
        for spec in (
            {"kind": "pov", "s": [0], "set": "street", "who": "minh"},
            {"kind": "pov", "s": [0], "set": "home", "who": "minh", "item": "wristwatch", "item_opts": {"start": "07:05"}},
        ):
            tl = Timeline({"shots": [spec]}, self.timing)
            shot = SH.build(tl.shots[0], tl, self.cast, _DummyEnv())
            surf = skia.Surface(1920, 1080)
            shot.world(surf.getCanvas(), 1.2)
            self.assertGreater(int(surf.toarray().sum()), 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase3_camera_shots -v`
Expected: FAIL with `SystemExit: shot 0: unknown kind 'ots'`.

- [ ] **Step 3: Implement `OTS` and `POV` in `engine/shots.py` and register in `KINDS`**

- In `OTS`: validate `fore_who` and `who` are both in `self.cast` and `fore_who != who` (else `raise SystemExit(...)`). Cache blurred shallow-DOF background (`sigma=6`) in `build_bg`; draw focused `Actor` (`who`) at `x = 640` (`side="left"`) or `1280` (`side="right"`), `s = 1.52`, then draw `fore_who` in `view="back"` at the opposite frame edge (`x = 1560` or `360`, `y = 1480`, `s = 2.25`) darkened slightly so focus stays on the speaker!
- In `POV`: render crisp or lightly peripheral-vignetted set background in `build_bg` with gentle breathing drift (`sin(t * 1.6)`), optional background `chars` in the distance, and if `hands != "none"` or `item` is set, draw the character's sleeved forearm(s) entering from bottom-left/bottom-right holding `draw_prop(c, item, 960, 690, ...)` with subtle hand sway.

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase3_camera_shots -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/shots.py 2d-long-form/tests/test_phase3_camera_shots.py
git commit -m "feat(shots): add Over-The-Shoulder (ots) and First-Person (pov) cinema shot kinds"
```

---

### Task 3: Simultaneous `Split` Screen Shot, Template/Whip Wiring & Framing Variety Lint

**Files:**
- Modify: `2d-long-form/engine/shots.py`
- Modify: `2d-long-form/engine/templates.py:4-36`
- Modify: `2d-long-form/engine/render.py:49-54,70-84,155`
- Modify: `2d-long-form/engine/timeline.py:60-74`
- Modify: `2d-long-form/engine/camera.py`
- Modify: `2d-long-form/tests/test_phase3_camera_shots.py`

**Interfaces:**
- Consumes: `SETS`, `Actor`, `draw_prop`, `TEMPLATES`, `Timeline`.
- Produces:
  - `Split(Shot)` (`kind = "split"`): spec `layout` (`"vertical" | "diagonal" | "horizontal"`, default `"vertical"`), `left` / `right` panel dicts (`{"set": str, "time": str, "who": str | None, "chars": list, "props": list, "tag": str | None}`), drawing two clipped world scenes simultaneously separated by a crisp `#18161B` (`LW * 1.8`) ink gutter.
  - `check_framing_variety(tl: Timeline) -> None` in `engine/camera.py`.
  - Updated `WORLD`, `DEFAULT_SET`, and `load_project` cast ID validator in `engine/render.py`.

- [ ] **Step 1: Add failing tests for `Split` rendering, `whip_flags` safety, and story template allowance**

Append `SplitAndIntegrationTests` to `2d-long-form/tests/test_phase3_camera_shots.py`:

```python
from engine.render import whip_flags


class SplitAndIntegrationTests(unittest.TestCase):
    def test_new_cinema_kinds_work_in_story_template_and_whip_flags(self):
        timing = {
            "duration": 9.0,
            "sentences": [
                {"i": 0, "text": "Minh đứng ở ga tàu.", "start": 0.0, "end": 2.8, "words": []},
                {"i": 1, "text": "Anh nhìn chiếc vé trên tay.", "start": 3.0, "end": 5.8, "words": []},
                {"i": 2, "text": "Ở nhà Lan cũng đang chờ điện thoại.", "start": 6.0, "end": 8.8, "words": []},
            ],
        }
        story = {
            "template": "story",
            "shots": [
                {"kind": "ots", "s": [0], "set": "station", "who": "minh", "fore_who": "lan"},
                {"kind": "pov", "s": [1], "set": "station", "who": "minh", "item": "train_ticket"},
                {"kind": "split", "s": [2],
                 "left": {"set": "station", "time": "day", "who": "minh"},
                 "right": {"set": "home", "time": "night", "who": "lan"}},
            ],
        }
        tl = Timeline(story, timing)
        self.assertFalse(any("discouraged in template 'story'" in w for w in tl.warn), msg=tl.warn)
        whips = whip_flags(tl)
        self.assertEqual(len(whips), 3)
        cast = {"minh": make_look({"skin": "tan"}), "lan": make_look({"skin": "fair"})}
        split_shot = SH.build(tl.shots[2], tl, cast, _DummyEnv())
        surf = skia.Surface(1920, 1080)
        split_shot.world(surf.getCanvas(), 7.0)
        self.assertGreater(int(surf.toarray().sum()), 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase3_camera_shots -v`
Expected: FAIL (`discouraged in template 'story'` and `unknown kind 'split'`).

- [ ] **Step 3: Implement `Split`, update `templates.py`, `render.py`, and `check_framing_variety`**

- Implement `Split(Shot)` caching left and right panel backgrounds once in `prepare()` (each rendered into half-frame/clipped regions so night/day per-panel ambient works independently!) and drawing clipped panel actors/props + thick ink divider in `world(c, t)`.
- Add `"ots"`, `"pov"`, `"split"` to `ALL_KINDS`, `TEMPLATES["story"]["allowed_kinds"]`, and `TEMPLATES["essay"]["allowed_kinds"]`.
- Add `"ots"` and `"pov"` to `render.WORLD` and `render.DEFAULT_SET` (`ots="office"`, `pov="street"`), and check `sh.get("fore_who")` + panel `who`/`chars` in `render.load_project`.
- Add `check_framing_variety(tl)` in `camera.py` warning when 3 consecutive world shots repeat the exact same `(set, kind, angle)`.

- [ ] **Step 4: Run full test suite to verify Phase 3 passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/shots.py 2d-long-form/engine/camera.py 2d-long-form/engine/templates.py 2d-long-form/engine/render.py 2d-long-form/engine/timeline.py 2d-long-form/tests/test_phase3_camera_shots.py
git commit -m "feat(cinema): add simultaneous split-screen shot, whip wiring, and framing variety lint"
```
