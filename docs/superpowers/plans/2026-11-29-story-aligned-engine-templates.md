# Story-Aligned Engine Templates Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eliminate narration-to-visual mismatch on the shared `2d-long-form` engine by adding genre templates (`story`, `explainer`, `essay`), grounded set anchors, character postures/physical interactions, and parameterized close-up `insert` shots, then proving it end-to-end on `work/la-thu-vong-quanh-the-gioi`.

**Architecture:** Keep the existing ASR alignment (`timing.py`), timeline clock, lighting/grade pipeline (`kit.py`), parallel NVENC renderer (`render.py`), and audio mastering (`audio.py`) intact. Add three focused modules — `engine/templates.py` (genre grammar + timeline lints), `engine/interactions.py` (shoulder-attached bounded 2-bone arm reach, handover, shoulder-touch, anchor grounding), and `engine/inserts.py` (8 reusable physical close-up actions) — plus 4 story interiors with `anchors` in `engine/sets.py`, wired cleanly into `kit.py`, `shots.py`, `timeline.py`, and `render.py`.

**Tech Stack:** Python 3.10+ (`E:\video\local-tts\venv\Scripts\python.exe`), `skia-python`, `numpy`, `scipy`, `ffmpeg` (`h264_nvenc`), `unittest` (stdlib).

**Spec:** `docs/superpowers/specs/2026-11-29-story-aligned-engine-templates-design.md`

## Global Constraints

- Legacy projects without `"template"` in `story.json` (`examples/marshmallow`, `work/la-thu-vong-quanh-the-gioi-v2`, `work/la-thu-vong-quanh-the-gioi-v3`) must continue to pass `plan` and `stills` unchanged.
- Never edit or cut `voice.*`; `timing.json` and `audio.py` pipeline remain untouched.
- CPU Skia performance rule: static set backgrounds and static `insert` surfaces are drawn once in `Shot.prepare()`; per-frame drawing uses vector shapes and axis-aligned blits only (no per-frame full-screen blurs or full-frame rotated image blits).
- `set(NAMES) == set(SETS)` in `2d-long-form/scripts/preview_sets.py` must hold for all 33 sets.
- Run all Python commands on Windows via `E:\video\local-tts\venv\Scripts\python.exe` with `unittest` (`pytest` is not installed).
- Any change to `template` or `<project>/custom_shots.py` must alter `seg_hash` so stale `.mp4.ok` caches never mask visual updates.

## Review Focus

1. **Unreachable interaction target (`distance > 2 * bone`):** When an actor stands far from an anchor/prop (e.g., `x=300` reaching `x=1500`), `reach_arm` must clamp extension to `2 * bone` from the shoulder rather than detaching from the body or stretching across the room — pinned in Task 3 (`test_reach_arm_clamps_max_extension`).
2. **Missing/unknown set anchor name (`"on": "nonexistent"`):** Referencing an unknown anchor in `props` or `interactions` must fall back to a safe floor/center coordinate and emit a `Timeline` warning instead of raising `KeyError` mid-render — pinned in Task 3 (`test_unknown_anchor_warns_and_falls_back`).
3. **Back-view puppet face bleed (`"view": "back"` with `"talk": true` or emotion):** A character facing away (`view="back"`) must never draw eyes, eyebrows, glasses, moustache, or animated mouth on the back of their head — pinned in Task 3 (`test_back_view_hides_facial_features`).
4. **Insert cue missing or spoken at end of shot:** An `insert` shot with omitted `at`/`pull_at`/`drop_at` or an unfound cue word must still complete its visual state transition smoothly using fallback fractional timing without `TypeError` — pinned in Task 4 (`test_insert_actions_render_with_missing_cues`).
5. **Custom shot cache staleness:** Editing `<project>/custom_shots.py` without changing `story.json` must change `seg_hash` so `render` re-renders affected segments — pinned in Task 5 (`test_custom_shots_file_updates_seg_hash`).

---

## File Structure

- Create: `2d-long-form/engine/templates.py` — Template specs (`legacy`, `story`, `explainer`, `essay`), allowed kinds/overlays, and `validate_timeline(tl)` warnings (infographic leaks in `story`, static shots on physical-action sentences).
- Create: `2d-long-form/engine/interactions.py` — `shoulder_pos(actor, side)`, `reach_arm(c, sx, sy, tx, ty, color, skin, lw)`, `anchor_xy(info, name, default)`, and `draw_interaction(c, shot, inter, t)` (`work`, `handover`, `place`, `shoulder_touch`).
- Create: `2d-long-form/engine/inserts.py` — `Insert(Shot)` class implementing `drawer_pull`, `envelope`, `note_read`, `hand_write`, `slot_drop`, `counter_item`, `bench_work`, and `window_travel`.
- Create: `2d-long-form/tests/__init__.py` & `2d-long-form/tests/test_story_templates.py` — `unittest` suite covering Tasks 1–5.
- Modify: `2d-long-form/engine/sets.py` — Add `anchors` to key sets + add `set_workshop`, `set_post_counter`, `set_station_room`, `set_keeper_house` to `SETS`.
- Modify: `2d-long-form/scripts/preview_sets.py` — Add Vietnamese labels for `lighthouse`, `coast`, `workshop`, `post_counter`, `station_room`, `keeper_house` to `NAMES`.
- Modify: `2d-long-form/engine/kit.py` — Support `posture` (`stand|sit|kneel`), `view` (`front|back`), and `hide_left_arm` in `draw_char` and `draw_stick`.
- Modify: `2d-long-form/engine/shots.py` — Wire `posture`/`view`/`seat` on `Actor`, `"on"` anchor grounding on `Shot.world_props`, `interactions` on `Wide`, template policy on `Shot.over`, register `insert=Insert`, and `load_custom_shots(project_dir)`.
- Modify: `2d-long-form/engine/timeline.py` — Call `templates.validate_timeline(self)` at the end of `Timeline.__init__`.
- Modify: `2d-long-form/engine/render.py` — Load `<project>/custom_shots.py` in `load_project(P)` and include `story.get("template")` + custom file digest in `seg_hash`.
- Modify: `2d-long-form/SKILL.md`, `2d-long-form/references/story-format.md`, `MASTER-PROMPT.txt` — Document templates, sentence-to-action mapping table, `insert` actions, `interactions`, and `anchors`.
- Modify: `work/la-thu-vong-quanh-the-gioi/story.json` & `work/la-thu-vong-quanh-the-gioi/production-notes.md` — Full `"template": "story"` rebuild + 1080p render + verification frames.

---

### Task 1: Template Registry & Timeline Semantic Lints

**Files:**
- Create: `2d-long-form/engine/templates.py`
- Modify: `2d-long-form/engine/timeline.py:57-90`
- Create: `2d-long-form/tests/__init__.py`
- Create: `2d-long-form/tests/test_story_templates.py`

**Interfaces:**
- Consumes: `Timeline` (`self.story`, `self.shots`, `self.S`, `self.warn`) from `engine/timeline.py`.
- Produces: `TEMPLATES: dict[str, dict]`, `allow_poplabels(story: dict) -> bool`, `validate_timeline(tl: Timeline) -> None` in `engine/templates.py`.

- [ ] **Step 1: Write failing tests for template validation and legacy compatibility**

Create `2d-long-form/tests/__init__.py` (empty) and `2d-long-form/tests/test_story_templates.py`:

```python
import unittest
from engine.timeline import Timeline
from engine.templates import TEMPLATES, allow_poplabels

MOCK_TIMING = {
    "duration": 12.0,
    "sentences": [
        {"i": 0, "text": "Cô kéo ngăn dưới cùng ra rồi đặt thư lên quầy.", "start": 0.0, "end": 5.0,
         "words": [{"w": "Cô", "n": "co", "t": 0.0}, {"w": "kéo", "n": "keo", "t": 0.8}, {"w": "đặt", "n": "dat", "t": 3.0}]},
        {"i": 1, "text": "Hai người im lặng suy nghĩ.", "start": 5.2, "end": 10.0,
         "words": [{"w": "Hai", "n": "hai", "t": 5.2}]},
    ],
}


class TemplateLintTests(unittest.TestCase):
    def test_legacy_project_allows_infographic_shots_without_template_warnings(self):
        story = {"shots": [
            {"kind": "counter", "s": [0], "value": {"to": 80}},
            {"kind": "table", "s": [1], "items": [{"type": "letter"}], "labels": [{"text": "OK"}]},
        ]}
        tl = Timeline(story, MOCK_TIMING)
        self.assertEqual(tl.warn, [])
        self.assertTrue(allow_poplabels(story))

    def test_story_template_warns_on_infographic_kinds_poplabels_and_static_action_verbs(self):
        story = {"template": "story", "shots": [
            {"kind": "wide", "s": [0], "set": "street", "chars": [{"id": "an"}], "labels": [{"text": "KÉO TỦ"}]},
            {"kind": "counter", "s": [1], "value": {"to": 80}},
        ]}
        tl = Timeline(story, MOCK_TIMING)
        joined = "\n".join(tl.warn)
        self.assertIn("template 'story'", joined)
        self.assertIn("poplabel", joined)
        self.assertIn("counter", joined)
        self.assertIn("physical action", joined)
        self.assertFalse(allow_poplabels(story))

    def test_essay_template_allows_versus_for_analysis_but_blocks_poplabels_by_default(self):
        self.assertIn("versus", TEMPLATES["essay"]["allowed_kinds"])
        self.assertNotIn("counter", TEMPLATES["story"]["allowed_kinds"])
```

- [ ] **Step 2: Run unit test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.templates'`.

- [ ] **Step 3: Implement `engine/templates.py` and wire `validate_timeline(self)` in `engine/timeline.py`**

In `2d-long-form/engine/templates.py`, define:
- `TEMPLATES` with keys `"legacy"`, `"explainer"`, `"story"`, `"essay"`:
  - `"story"` allows `{"wide", "dialogue", "walk", "closeup", "insert", "skyline", "map", "title"}` (forbids `counter`, `chart`, `list`, `versus`, and corporate `table`), sets `poplabels=False`, `stamps=False`.
  - `"essay"` adds `{"versus", "list", "icon"}` on top of `"story"`, `poplabels=False` unless `shot["spec"].get("allow_labels")` is explicitly `True`.
  - `"explainer"` and `"legacy"` allow all `KINDS` and `poplabels=True`.
- `ACTION_WORDS_VI = {"keo", "roi", "dat", "dua", "tha", "viet", "mo", "ngoi", "sua", "cam", "nhat", "vuot"}` (and `en`/`fr`/`de` equivalents): in `"story"`/`"essay"`, if a `wide` or `closeup` shot's sentences contain an action word and the shot has no `interactions`, `walk`, `enter`, `exit`, `beats` changing `posture`/`pose`, or neighbouring `insert`, append a warning `"shot N: sentence has physical action '...' but shot is static (use 'insert', 'interactions', 'posture', or 'walk')"`.
- Wire `validate_timeline(self)` at the end of `Timeline.__init__` in `2d-long-form/engine/timeline.py` ( raise `SystemExit` only if `"template"` is set to an unknown name not in `TEMPLATES`).

- [ ] **Step 4: Run unit test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates -v`
Expected: PASS (3 tests).

---

### Task 2: Set Anchors, Four Story Interiors & Preview Sync

**Files:**
- Modify: `2d-long-form/engine/sets.py`
- Modify: `2d-long-form/scripts/preview_sets.py:18-36`
- Modify: `2d-long-form/tests/test_story_templates.py`

**Interfaces:**
- Consumes: `SETS`, `LW`, `INK`, `CREAM`, `AMBIENT`, `_with_depth` in `engine/sets.py`.
- Produces:
  - New entries in `SETS`: `"workshop"`, `"post_counter"`, `"station_room"`, `"keeper_house"` (bringing total `SETS` to 33).
  - `anchors: dict[str, tuple[float, float]]` returned inside the `info` dict of `workshop`, `post_counter`, `station_room`, `keeper_house`, `office`, `home`, `street`, `cafe`, `station`, `lighthouse`, `coast`.
  - Updated `NAMES` in `2d-long-form/scripts/preview_sets.py` matching all 33 `SETS`.

- [ ] **Step 1: Add failing tests for new sets, anchors, and preview parity**

Append `SetAnchorAndPreviewTests` to `2d-long-form/tests/test_story_templates.py`:

```python
import skia
from engine.sets import SETS
from scripts.preview_sets import NAMES


class SetAnchorAndPreviewTests(unittest.TestCase):
    def test_all_sets_registered_in_preview_names(self):
        self.assertEqual(set(SETS.keys()), set(NAMES.keys()))

    def test_story_sets_render_and_expose_required_anchors(self):
        required = {
            "workshop": {"bench", "cabinet", "drawer"},
            "post_counter": {"counter", "map_wall"},
            "station_room": {"desk", "window", "bench"},
            "keeper_house": {"table", "chair", "window"},
            "home": {"sofa", "floor_center"},
            "street": {"sidewalk", "curb"},
            "coast": {"rail", "walkway"},
            "lighthouse": {"lookout", "cottage_door"},
        }
        surf = skia.Surface(320, 180)
        c = surf.getCanvas()
        for name, keys in required.items():
            info = SETS[name](c, {"time": "dusk"})
            self.assertIn("anchors", info, f"{name} missing anchors")
            self.assertTrue(keys.issubset(info["anchors"].keys()), f"{name} missing {keys - set(info['anchors'])}")
```

- [ ] **Step 2: Run unit test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates.SetAnchorAndPreviewTests -v`
Expected: FAIL (`AssertionError: Items in the first set but not the second: 'lighthouse', 'coast'` and missing `'workshop'`, etc.).

- [ ] **Step 3: Implement anchors and the 4 story interior sets in `sets.py`, and sync `preview_sets.py`**

In `2d-long-form/engine/sets.py`:
- Add `"anchors"` dictionaries to `set_office` (`{"desk": (1480, 770), "window": (475, 420), "floor_center": (960, 1024)}`), `set_home` (`{"sofa": (960, 885), "sofa_left": (800, 885), "sofa_right": (1120, 885), "floor_center": (960, 1030), "window": (1440, 420)}`), `set_street` (`{"sidewalk": (1340, 845), "curb": (680, 845), "shop_door": (1510, 760)}`), `set_cafe` (`{"counter": (1370, 720), "table_left": (500, 960), "table_right": (760, 960)}`), `set_station` (`{"bench": (960, 980), "sign": (530, 380)}`), `set_lighthouse` (`{"lookout": (680, 1010), "cottage_door": (1796, 770)}`), `set_coast` (`{"rail": (960, 782), "walkway": (960, 1010)}`).
- Implement `set_workshop(c, o)` (`floor=1010`, watchmaker/craftsman workbench on left `bench: (430, 645)`, clock gears & tools on wall, wooden 3-drawer cabinet on right `cabinet: (1370, 480)`, `drawer: (1370, 845)`), `set_post_counter(c, o)` (`floor=1015`, wall map `map_wall: (540, 360)`, parcel shelves, service counter `counter: (1260, 755)`), `set_station_room(c, o)` (`floor=1010`, frosted window showing receding snow-covered tracks `window: (1460, 410)`, sorting desk `desk: (520, 745)`, wooden bench `bench: (980, 890)`), and `set_keeper_house(c, o)` (`floor=1015`, timber coastal cottage room with window looking onto dark sea/waves `window: (1440, 390)`, wooden worktable `table: (1180, 755)`, wooden chair `chair: (880, 885)`), registering all four in `SETS` before the `_with_depth` loop.
- In `2d-long-form/scripts/preview_sets.py`, add `"lighthouse": "Ngọn hải đăng"`, `"coast": "Bờ biển"`, `"workshop": "Tiệm thợ thủ công"`, `"post_counter": "Quầy bưu điện"`, `"station_room": "Phòng thư ga núi"`, `"keeper_house": "Nhà dưới chân tháp"` to `NAMES`.

- [ ] **Step 4: Run unit tests and regenerate set previews**

Run (from `E:\video\2d-long-form`):
`..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates -v ; ..\local-tts\venv\Scripts\python.exe scripts/preview_sets.py ..\preview-sets`
Expected: PASS and `Exported 33 images to E:\video\preview-sets`.

---

### Task 3: Puppet Postures, Back View & Bounded Arm/Interaction Rig

**Files:**
- Create: `2d-long-form/engine/interactions.py`
- Modify: `2d-long-form/engine/kit.py:282-452`
- Modify: `2d-long-form/engine/shots.py:17-205`
- Modify: `2d-long-form/tests/test_story_templates.py`

**Interfaces:**
- Consumes: `SHOULDER`, `HEAD_CY`, `HEAD_R`, `BODY_TOP`, `BODY_BOT`, `LW`, `INK`, `line`, `circ`, `rect`, `oval` from `engine/kit.py`.
- Produces:
  - `draw_char(..., posture='stand', view='front')` and `draw_stick(..., posture='stand', view='front')` in `engine/kit.py` (plus `hide_left_arm` / `hide_right_arm` support).
  - `compute_elbow(sx: float, sy: float, tx: float, ty: float, bone: float = 112.0) -> tuple[tuple[float, float], tuple[float, float]]` (returns `(mx, my), (clamped_tx, clamped_ty)`).
  - `reach_arm(c, sx, sy, tx, ty, sleeve_col, skin_col, lw=6.0, bone=112.0, bend=1) -> tuple[float, float]` in `engine/interactions.py`.
  - `anchor_xy(shot, name: str, fallback: tuple[float, float] = (960.0, 820.0)) -> tuple[float, float]` (appends warning to `shot.tl.warn` if `name` is missing).
  - `draw_interactions(c, shot, t: float) -> None` supporting `"work"`, `"handover"`, `"place"`, `"shoulder_touch"` in `engine/interactions.py`.
  - `Actor` in `engine/shots.py` reading `posture` (`"stand"|"sit"|"kneel"`), `view` (`"front"|"back"`), `seat` (anchor name), and `beats` transitions on `posture`/`view`; `Shot.world_props` grounding props with `"on": "<anchor>"`; `Shot.over` respecting `allow_poplabels(self.tl.story)`.

- [ ] **Step 1: Add failing tests for bounded reach, unknown anchor warning, seated/kneeling postures, and back-view facial suppression**

Append `InteractionAndPostureTests` to `2d-long-form/tests/test_story_templates.py`:

```python
import math
import numpy as np
from engine.kit import make_look, draw_char, np_surface
from engine.interactions import compute_elbow
from engine.shots import build
from engine.timeline import Timeline


class FakeEnv:
    key = "test"
    def mouth(self, t): return "open"


class InteractionAndPostureTests(unittest.TestCase):
    def test_reach_arm_clamps_max_extension(self):
        (mx, my), (cx, cy) = compute_elbow(500.0, 700.0, 1800.0, 700.0, bone=110.0)
        dist = math.hypot(cx - 500.0, cy - 700.0)
        self.assertAlmostEqual(dist, 220.0, places=3)
        self.assertAlmostEqual(math.hypot(mx - 500.0, my - 700.0), 110.0, places=2)

    def test_unknown_anchor_warns_and_falls_back(self):
        story = {"template": "story", "cast": {"hai": {"skin": "light", "hair": "bald"}}, "shots": [
            {"kind": "wide", "s": [0, 1], "set": "keeper_house",
             "chars": [{"id": "hai", "posture": "sit", "seat": "chair"}],
             "props": [{"icon": "radio", "on": "missing_shelf", "at": 0}],
             "interactions": [{"kind": "work", "who": "hai", "anchor": "table", "tool": "screwdriver"}]}
        ]}
        tl = Timeline(story, MOCK_TIMING)
        sh = build(tl.shots[0], tl, {"hai": make_look(story["cast"]["hai"])}, FakeEnv())
        buf, surf = np_surface(480, 270)
        sh.world(surf.getCanvas(), 1.0)
        self.assertTrue(any("missing_shelf" in w for w in tl.warn))

    def test_back_view_hides_facial_features(self):
        look = make_look({"skin": "light", "hair": "short", "hair_col": "#222222", "glasses": True})
        b_front, s_front = np_surface(400, 500)
        b_back, s_back = np_surface(400, 500)
        draw_char(s_front.getCanvas(), 200, 460, 1.0, look, view="front", eyes="wide", mouth="open")
        draw_char(s_back.getCanvas(), 200, 460, 1.0, look, view="back", eyes="wide", mouth="open")
        # Front and back head regions must differ (back covers head with hair cap and omits eyes/mouth/glasses)
        self.assertFalse(np.array_equal(b_front[20:220, 100:300], b_back[20:220, 100:300]))
```

- [ ] **Step 2: Run unit test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates.InteractionAndPostureTests -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.interactions'`.

- [ ] **Step 3: Implement `kit.py` postures/back-view, `engine/interactions.py`, and `shots.py` integration**

- In `2d-long-form/engine/kit.py`:
  - Add `posture='stand'` (`'stand'`, `'sit'`, `'kneel'`) and `view='front'` (`'front'`, `'back'`) keyword arguments to `draw_char` and `draw_stick`, plus `hide_left_arm` check mirroring `hide_right_arm`.
  - When `posture == 'sit'`: lower body/head offset by `+68 * s` and draw bent seated legs (`hip -> knee -> foot`). When `posture == 'kneel'`: lower body/head by `+92 * s` with bent kneeling legs.
  - When `view == 'back'`: draw rear hair coverage over the back of the head (or bald back-of-head crown + side tufts without beard/moustache/glasses/eyes/brows/mouth).
- In `2d-long-form/engine/interactions.py`:
  - Implement `compute_elbow(sx, sy, tx, ty, bone=112.0)` clamping `d <= 2 * bone`.
  - Implement `reach_arm(c, sx, sy, tx, ty, sleeve_col, skin_col, lw=LW, bone=112.0, bend=1)` drawing inked upper/forearm segments + hand circle.
  - Implement `anchor_xy(shot, name, fallback=(960.0, 820.0))` looking up `(shot.info or {}).get("anchors", {}).get(name)` and recording a warning in `shot.tl.warn` when absent.
  - Implement `prepare_interactions(shot)` (marks `hide_right_arm` or `hide_left_arm` on participating actors during active spans) and `draw_interactions(c, shot, t)` handling `"work"` (oscillating tool until `stop_at`), `"handover"` (item interpolated from `from` actor's reach to `to` actor's reach around `at`), `"place"` (item placed onto anchor at `at`, hidden after `vanish_at`), and `"shoulder_touch"` (`from` actor's arm reaching `to` actor's shoulder `(x - 42*s, y - 295*s)` at `at`).
- In `2d-long-form/engine/shots.py`:
  - Extend `Actor` state keys to `("pose", "emotion", "face", "posture", "view")`; if `"seat"` is given in `d`, resolve seat `(x, y)` from `shot.info["anchors"]` after `build_bg` (in `prepare()`).
  - In `Shot.world_props`, if `p.get("on")` is given, place prop at `anchor_xy(self, p["on"])` with vertical offset `-130 * s` so its base rests cleanly on the surface without a floating oval floor shadow.
  - Call `draw_interactions(c, self, t)` at the end of `Shot.world(c, t)`.
  - In `Shot.over`, skip `self.labels` unless `allow_poplabels(self.tl.story)` or `L.get("force")` is `True`.

- [ ] **Step 4: Run unit tests to verify they pass**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates -v`
Expected: PASS.

---

### Task 4: Parameterized Physical Insert Shots (`kind: "insert"`)

**Files:**
- Create: `2d-long-form/engine/inserts.py`
- Modify: `2d-long-form/engine/shots.py:540-555`
- Modify: `2d-long-form/tests/test_story_templates.py`

**Interfaces:**
- Consumes: `Shot` from `engine/shots.py`, `kit.py` drawing primitives, `reach_arm` from `engine/interactions.py`.
- Produces: `Insert(Shot)` (`kind = "insert"`) supporting `INSERT_ACTIONS = ("drawer_pull", "envelope", "note_read", "hand_write", "slot_drop", "counter_item", "bench_work", "window_travel")`, registered as `KINDS["insert"] = Insert`.

- [ ] **Step 1: Add failing tests for all 8 `insert` actions (including missing cues)**

Append `InsertShotTests` to `2d-long-form/tests/test_story_templates.py`:

```python
from engine.inserts import INSERT_ACTIONS


class InsertShotTests(unittest.TestCase):
    def test_all_eight_insert_actions_render_with_and_without_cues(self):
        specs = [
            {"kind": "insert", "s": [0], "action": "drawer_pull", "pull_at": "kéo", "drop_at": "missing_word", "who": "an"},
            {"kind": "insert", "s": [0], "action": "envelope", "side": "front", "stamp_year": "1946",
             "lines": ["Gửi người đợi tôi"], "postmarks": [{"shape": "circle", "text": "TUẦN TRƯỚC", "at": 0.3}]},
            {"kind": "insert", "s": [0], "action": "envelope", "side": "back", "destination": "Bến Cạn",
             "postmarks": [{"shape": "ship", "at": 0.2}, {"shape": "mountain", "at": 0.6}]},
            {"kind": "insert", "s": [0], "action": "note_read", "lines": ["Hải,", "Đừng chờ dưới ngọn đèn nữa."]},
            {"kind": "insert", "s": [0], "action": "hand_write", "who": "an", "greeting": "Chào cậu,", "lines": ["Hẹn gặp lại."]},
            {"kind": "insert", "s": [0], "action": "slot_drop", "who": "an", "target": "mailbox"},
            {"kind": "insert", "s": [0], "action": "counter_item", "who": "an", "surface": "counter", "vanish_at": 0.6},
            {"kind": "insert", "s": [0], "action": "bench_work", "who": "an", "prop": "radio", "tool": "screwdriver", "stop_at": 0.5},
            {"kind": "insert", "s": [0], "action": "window_travel", "vehicle": "train", "weather": "dusk", "chars": ["an"]},
        ]
        self.assertEqual(len(INSERT_ACTIONS), 8)
        tl = Timeline({"template": "story", "shots": [{"kind": "insert", "s": [0, 1], "action": "note_read", "lines": ["A"]}]}, MOCK_TIMING)
        cast = {"an": make_look({"skin": "tan", "color": "#D99D36"})}
        buf, surf = np_surface(480, 270)
        for sp in specs:
            sh_dict = dict(tl.shots[0], spec=sp)
            shot = build(sh_dict, tl, cast, FakeEnv())
            shot.world(surf.getCanvas(), 0.5)
            shot.world(surf.getCanvas(), 4.2)
            self.assertTrue(buf[..., :3].any(), f"Insert action {sp['action']} rendered blank")
```

- [ ] **Step 2: Run unit test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates.InsertShotTests -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.inserts'`.

- [ ] **Step 3: Implement `2d-long-form/engine/inserts.py` and register `KINDS["insert"]` in `shots.py`**

In `2d-long-form/engine/inserts.py`:
- Raise `SystemExit(f"shot {sh['k']}: unknown insert action '{act}'")` if `action` not in `INSERT_ACTIONS`.
- Cache the static background plane in `build_bg(self, c)` per `action`:
  - `drawer_pull`: close-up lower wooden cabinet + plank floor + actor's shoe tip in foreground; in `world()`, animate drawer opening on `pull_at` (default `0.15`), item (`envelope`/`key`/`photo`) dropping onto floor and sliding to shoe tip on `drop_at` (default `0.5`).
  - `envelope`: wood desk surface; in `world()`, draw physical aged parchment envelope (`#E6D3A7`, no corporate logo!), front (`stamp_year`, handwritten `lines`) or back (flap seams, optional `destination` handwriting, and custom postmarks: circular date postmark, boat stamp icon, or mountain stamp icon popping on at each postmark's `at`), plus flap opening if `opened=True`.
  - `note_read`: warm desk + aged letter sheet (`paper_col`) held at corner by sleeve/fingers; in `world()`, progressively reveal or fade in handwritten `lines` synchronized across `[t0, t1]`.
  - `hand_write`: top-down wooden desk + cream stationery; sleeve + hand + pen move across each line progressively drawing handwritten text `lines` (and placing stamp if `stamp_at` is set).
  - `slot_drop`: close-up red mailbox slot (`THƯ` / `MAIL`) or wooden door slot; hand pushes envelope smoothly into the slot on `at` (clipping envelope to the slot edge so it physically disappears inside!).
  - `counter_item`: close-up wooden counter, desk, or doorstep floor (`surface`); hand places item at `place_at` (or item rests from `t0`), and if `vanish_at` is set, a brief foreground wipe/cut or disappearance clears the item at `vanish_at`.
  - `bench_work`: close-up workbench with `radio` or `clock` + actor's hand holding `screwdriver` or `cloth`, oscillating subtly until `stop_at`, where the hand freezes still on the tool.
  - `window_travel`: interior/exterior train or bus window frame with scrolling outside landscape/poles/snowflakes (vector translation, zero full-frame blur) and silhouettes/heads of `chars` looking out.
- Register `KINDS["insert"] = Insert` in `2d-long-form/engine/shots.py`.

- [ ] **Step 4: Run unit tests to verify they pass**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates -v`
Expected: PASS.

---

### Task 5: Per-Project Custom Shots Hook & Cache Hash Integrity

**Files:**
- Modify: `2d-long-form/engine/shots.py:545-555`
- Modify: `2d-long-form/engine/render.py:44-54,146-153`
- Modify: `2d-long-form/tests/test_story_templates.py`

**Interfaces:**
- Consumes: `Shot`, `Actor`, `KINDS` from `engine/shots.py`; `load_project`, `seg_hash` from `engine/render.py`.
- Produces: `load_custom_shots(project_dir: str) -> str` (returns SHA-256 hex digest of `<project>/custom_shots.py`, or `""` if absent, and invokes `mod.register(Shot, Actor, KINDS)`).

- [ ] **Step 1: Write failing test for `<project>/custom_shots.py` loading and `seg_hash` invalidation**

Append `CustomShotHookTests` to `2d-long-form/tests/test_story_templates.py`:

```python
import json, tempfile, os
from engine import render as R


class CustomShotHookTests(unittest.TestCase):
    def test_custom_shots_file_registers_kind_and_updates_seg_hash(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "timing.json"), "w", encoding="utf-8") as f:
                json.dump(MOCK_TIMING, f)
            with open(os.path.join(td, "story.json"), "w", encoding="utf-8") as f:
                json.dump({"template": "story", "cast": {}, "shots": [{"kind": "custom_test", "s": [0, 1]}]}, f)
            custom_py = os.path.join(td, "custom_shots.py")
            with open(custom_py, "w", encoding="utf-8") as f:
                f.write("def register(Shot, Actor, kinds):\n    class C(Shot):\n        kind='custom_test'\n    kinds['custom_test']=C\n")
            story, tl, cast = R.load_project(td)
            R._G.update(P=td, story=story, tl=tl, cast=cast, env=FakeEnv())
            h1 = R.seg_hash(tl, 0, [False])
            with open(custom_py, "a", encoding="utf-8") as f:
                f.write("# edit\n")
            R.load_project(td)
            h2 = R.seg_hash(tl, 0, [False])
            self.assertNotEqual(h1, h2)
```

- [ ] **Step 2: Run unit test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_story_templates.CustomShotHookTests -v`
Expected: FAIL (`unknown kind 'custom_test'` or `AssertionError: h1 == h2`).

- [ ] **Step 3: Implement `load_custom_shots` in `shots.py` and update `load_project` + `seg_hash` in `render.py`**

- In `2d-long-form/engine/shots.py`, implement `load_custom_shots(project_dir: str) -> str`: reset `KINDS` to base built-ins + `letter_scenes`, then if `<project_dir>/custom_shots.py` exists, compute its SHA-256 hex digest, load it via `importlib.util.spec_from_file_location`, and call `module.register(Shot, Actor, KINDS)`.
- In `2d-long-form/engine/render.py`, call `custom_digest = SH.load_custom_shots(P)` inside `load_project(P)`, store `_G["custom_digest"] = custom_digest`, and include `_G["story"].get("template", "")` and `_G.get("custom_digest", "")` inside `seg_hash`.
- Verify legacy projects (`examples/marshmallow`, `work/la-thu-vong-quanh-the-gioi-v3`) still load cleanly.

- [ ] **Step 4: Run full unit test suite and legacy `plan` check**

Run (from `E:\video\2d-long-form`):
`..\local-tts\venv\Scripts\python.exe -m unittest discover -s tests -v ; ..\local-tts\venv\Scripts\python.exe -m engine plan ..\work\la-thu-vong-quanh-the-gioi-v3`
Expected: All tests PASS and `v3` plan exits `0`.

---

### Task 6: Prompt & Skill Documentation (`MASTER-PROMPT.txt`, `SKILL.md`, `story-format.md`)

**Files:**
- Modify: `MASTER-PROMPT.txt`
- Modify: `2d-long-form/SKILL.md`
- Modify: `2d-long-form/references/story-format.md`

**Interfaces:**
- Consumes: Final schema of `template`, `insert` (8 actions), `interactions` (`work`, `handover`, `place`, `shoulder_touch`), `posture` (`stand`, `sit`, `kneel`), `view` (`front`, `back`), `anchors`, and the 4 new sets.
- Produces: Authoritative prompt/skill rules enforcing template selection and sentence-by-sentence physical action alignment.

- [ ] **Step 1: Update `2d-long-form/references/story-format.md` with exact schemas**

Document:
- Top-level `"template": "story" | "explainer" | "essay"`.
- New sets (`workshop`, `post_counter`, `station_room`, `keeper_house`) and set `anchors` table.
- `Actor` fields `posture`, `view`, `seat`, shot-level `interactions`, and prop grounding `"on": "<anchor>"`.
- `kind: "insert"` and all 8 `action` specs with JSON examples.
- Optional `<project>/custom_shots.py` extension contract.

- [ ] **Step 2: Update `2d-long-form/SKILL.md` and `MASTER-PROMPT.txt` with the Sentence-to-Visual Alignment Workflow**

Add explicit rules:
1. Choose `"template"` before writing `story.json` (`"story"` for fiction/family/survival, `"explainer"` for finance/news/how-to, `"essay"` for psychology/philosophy).
2. **Mandatory Sentence-to-Action Mapping (`Bảng ánh xạ Câu → Hành động`)**: for `"story"` and `"essay"`, map every physical verb in `script.txt` to an `insert` action, an `interactions` entry, a `posture`/`view` change, or a `walk`/`window_travel` shot — never replace a physical story event with a static street shot, floating icon, neon `poplabel`, `counter`, or corporate `doc_letter`.
3. Contact-sheet verification (`--fracs .2,.55,.85`) must explicitly compare each shot's rendered action against the spoken sentence text, not merely check technical layout.

- [ ] **Step 3: Verify documentation consistency against engine registries**

Run (from `E:\video\2d-long-form`):
`..\local-tts\venv\Scripts\python.exe -c "from engine.sets import SETS; from engine.inserts import INSERT_ACTIONS; md = open('references/story-format.md', encoding='utf-8').read(); assert all(k in md for k in SETS) and all(a in md for a in INSERT_ACTIONS); print('DOCS_IN_SYNC')"`
Expected: `DOCS_IN_SYNC`.

---

### Task 7: Benchmark Rebuild & Full 1080p Verification (`work/la-thu-vong-quanh-the-gioi`)

**Files:**
- Modify: `work/la-thu-vong-quanh-the-gioi/story.json`
- Modify: `work/la-thu-vong-quanh-the-gioi/production-notes.md`

**Interfaces:**
- Consumes: `"template": "story"`, sets (`workshop`, `post_counter`, `station_room`, `keeper_house`, `lighthouse`, `coast`, `street`, `home`), `insert` (all 8 actions), `interactions` (`work`, `handover`, `place`, `shoulder_touch`), `posture` (`sit`, `kneel`), `view` (`back`).
- Produces: Re-rendered `work/la-thu-vong-quanh-the-gioi/out/La_Thu_Vong_Quanh_The_Gioi.mp4` (1920×1080, 30 fps, `-14 LUFS`) with 0 `plan` warnings and 100% sentence-to-action visual fidelity.

- [ ] **Step 1: Rewrite `work/la-thu-vong-quanh-the-gioi/story.json` using `"template": "story"`**

Map every single narrative beat physically across sentences `0..75` (preserving `voice.wav`, `timing.json`, and the 2 silent chapter `title` cards):
- Sents 0–3: `street` clock shop exterior (`SỬA ĐỒNG HỒ`) → `workshop` interior (An + shop owner `owner` tidying cabinet) → `insert: drawer_pull` (pulling bottom drawer on `"kéo"`, yellowed envelope dropping on `"cộp"` and sliding to her shoe).
- Sents 4–8: `insert: envelope` (`side: "front"`, `stamp_year: "1946"`, handwritten lighthouse address, fresh circular postmark `"TUẦN TRƯỚC"` stamping over the 1946 stamp on `"mới tinh"`) + `workshop` reaction closeup of An.
- Sents 9–15: `post_counter` interior (`an` + `postal` checking wall map, `interactions: place` putting envelope on counter at `"đặt thư"` and `vanish_at: "biến mất"`, An turning away/back).
- Sents 16–19: `insert: counter_item` / `envelope` (`side: "back"`, boat postmark at `"con tàu"`, handwritten `"Bến Cạn"` at `"nét mực"`).
- Sents 20–23: `street` bakery (`QUÁN BÁNH`, `baker` pointing to red mailbox by embankment) → `insert: slot_drop` (An sliding envelope into red mailbox slot on `"bỏ"`, gear-like `"lách cách"` tick).
- Sents 24–27: `insert: envelope` (`side: "back"`, mountain postmark at `"ngọn núi"`) → `home` night (An realizing the letter's rule).
- Sents 28–29: `map` route (`BẾN CẠN -> GA NÚI -> CẢNG XA -> ĐẢO NHỎ`) → `insert: envelope` / montage showing weathered postmarks across 80 years (no finance `counter`!).
- Chapter 1 (`# Một cái tên trong nét mực`, sents 30–42): `station_room` (`an` + `minh`, `handover` of envelope, Minh freezing at Lan's handwriting) → `coast` flashback (`lan` promising `hai` by the lighthouse) → `coast` (`storm: true`, broken bridge & swept postbox) → `station_room` dialogue (`minh` looking toward snow-covered tracks window `view: "back"`, turning to resolve the journey) → `insert: window_travel` (`vehicle: "train"`, `weather: "dusk"`, `chars: ["an", "minh"]`) + `walk` along `coast`.
- Chapter 2 (`# Ngọn đèn cuối đường`, sents 43–66): `lighthouse` (`lit: false`, tall dark lighthouse emerging from mist) → `keeper_house` (`hai` seated at table `work` with `radio` & `screwdriver`) → `insert: bench_work` (hand stopping on screwdriver at `"dừng lại"`) → `keeper_house` (`handover` envelope from `an` to `hai`, Hải stroking old postmark) → `insert: envelope` (`opened: true`) → `insert: note_read` (Lan's aged letter lines appearing progressively across sents 52–54) → `keeper_house` (`hai` transitioning `posture` to `"sit"` on `"ngồi xuống"`, reflecting on seasons waited) → `coast` / `lighthouse` (`minh` and `hai` in `view: "back"` looking out to sea with `shoulder_touch` on `"đặt tay"`) → `coast` walk/dialogue home (`an` + `minh`).
- Ending (sents 67–75): `street` closed clock shop morning → `table`/`insert` on An's desk (`photo` `subject: "lighthouse"` + Hải's thank-you note, no corporate header) → `insert: hand_write` (An writing to an old friend & sticking a stamp on `"dán tem"`) → `insert: slot_drop` (dropping letter into red corner mailbox on `"thả thư"`, `"lách cách"`) → `street` / `lighthouse` warm closing wide shot (no neon `poplabel`).

- [ ] **Step 2: Run `engine plan` and inspect 3-point contact sheets (`--fracs .2,.55,.85`)**

Run (from `E:\video\2d-long-form`):
`..\local-tts\venv\Scripts\python.exe -u -m engine plan ..\work\la-thu-vong-quanh-the-gioi ; $env:RM_RES="720"; ..\local-tts\venv\Scripts\python.exe -u -m engine stills ..\work\la-thu-vong-quanh-the-gioi --fracs .2,.55,.85`
Expected: **0 warnings** in `plan`, and visual inspection of every contact sheet confirms every spoken sentence matches the rendered physical action with zero floating props, zero detached arms, zero clipped text, and zero infographic elements.

- [ ] **Step 3: Render Full HD 1080p video, mix audio, mux final MP4, and verify**

Run (from `E:\video\2d-long-form` with `RM_RES` unset):
`Remove-Item Env:\RM_RES -ErrorAction SilentlyContinue; ..\local-tts\venv\Scripts\python.exe -u -m engine render ..\work\la-thu-vong-quanh-the-gioi ; ..\local-tts\venv\Scripts\python.exe -u -m engine audio ..\work\la-thu-vong-quanh-the-gioi ; ..\local-tts\venv\Scripts\python.exe -u -m engine final ..\work\la-thu-vong-quanh-the-gioi`
Then verify with `ffprobe`, `ffmpeg -af ebur128`, and 10 extracted full-res 1080p frames across key physical actions (`drawer_pull`, `envelope` 1946+postmark, `post_counter` vanish, `slot_drop`, `station_room` snow window, `window_travel` train, `bench_work` screwdriver stop, `note_read` Lan's letter, `shoulder_touch` looking out to sea, `hand_write` ending).
Expected: `1920x1080`, `30 fps`, duration `~253.4s`, Integrated Loudness `-14.0 ± 0.5 LUFS`, and all 10 frames visually verified.
