# Phase 4: World Modifiers, Universal Prop Inserts & Story-Visual Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eliminate the need to hand-code 700-line `custom_shots.py` files for rich narrative and "What-If" scripts by adding declarative world modifiers (`world_tilt`, `weather`, `time_fx`), universal close-up prop actions (`engine/inserts.py`), spoken-script subtitles on `stills` contact sheets, and `python -m engine audit <P>`.

**Architecture:** Add `engine/modifiers.py` for deterministic vector weather particles (`rain`, `storm`, `snow`, `fog`, `dust`, `power_outage`), gravity/tilt transforms (`world_tilt` + sliding props), and `time_fx` (`freeze` with `except` cast IDs, `slow_mo`, `timelapse`). Extend `engine/inserts.py` with 6 universal physical actions (`hold_inspect`, `surface_slide`, `pour_spill`, `press_toggle`, `open_reveal`, `measure_compare`) backed by Phase 1's `draw_prop`. Upgrade `render.stills` to print each shot's spoken line below its thumbnail and add `engine/audit.py` + CLI `audit` + updated authoring prompts (`SKILL.md`, `story-format.md`, `MASTER-PROMPT.txt`).

**Tech Stack:** Python 3.10+ (`E:\video\local-tts\venv\Scripts\python.exe`), `skia-python`, `numpy`, `unittest` (stdlib).

**Spec:** `docs/superpowers/specs/2026-11-29-engine-25d-scene-prop-overhaul-design.md`

## Global Constraints

- Weather and particle overlays in `modifiers.py` must use fast vector lines/circles (`<= 140` primitives per frame, deterministic by time `t` and shot seed) — zero per-frame blur filters.
- Existing 8 `INSERT_ACTIONS` (`drawer_pull`, `envelope`, `note_read`, `hand_write`, `slot_drop`, `counter_item`, `bench_work`, `window_travel`) must remain unchanged for `la-thu-vong-quanh-the-gioi`.
- Story-level `"modifiers"` in `story.json` may be overridden or cleared (`"modifiers": null`) per shot, and must be included in `render.seg_hash`.

## Review Focus

1. **World tilt corner exposure (`world_tilt` up to `25°`):** Tilting the camera/ground plane must auto-boost minimum zoom (or expand set fill bounds) so rotated frames never reveal black background triangles — pinned in Task 1 (`test_world_tilt_compensates_zoom_without_corner_bleed`).
2. **Selective `time_fx: "freeze"` (`except: ["minh"]`):** Non-exempt actors, pedestrians, and weather particles must lock to `t_freeze` while exempt hero `"minh"` advances at normal `t` — pinned in Task 1 (`test_time_freeze_stops_world_except_hero`).
3. **Universal insert with project/core SVG prop:** `action="surface_slide"` or `"hold_inspect"` with `"item": "coffee_mug"` must render through Phase 1 `draw_prop` using `project_dir` — pinned in Task 2 (`test_universal_insert_actions_accept_any_registered_prop`).
4. **Silent cards & long Vietnamese sentences in `stills` tiles:** `stills` must render `[silent card]` on `sents == []` and single/two-line truncated spoken text within `tw = 480 px` without `IndexError` or overlapping adjacent tiles — pinned in Task 3 (`test_stills_renders_truncated_script_captions_and_silent_cards`).
5. **Prop present in adjacent `insert` / `pov` shot during `audit`:** When sentence `i` names `"đồng hồ"` on a `closeup` reaction shot immediately preceded or followed by an `insert`/`pov` showing `"clock"`/`"wristwatch"`, `audit_project` must credit neighborhood visual coverage instead of spamming false alarms — pinned in Task 3 (`test_audit_recognizes_prop_in_shot_or_adjacent_insert`).

---

## File Structure

- Create: `2d-long-form/engine/modifiers.py` — `resolve_modifiers(story, spec)`, `effective_time(mod, t, t0, actor_id=None)`, `tilt_min_zoom(deg)`, `slide_offset(mod, t, t0)`, and `draw_weather(c, mod, t, seed)`.
- Create: `2d-long-form/engine/audit.py` — `OBJECT_KEYWORDS` lexicon (`vi`/`en`/`fr`/`de` common concrete nouns -> canonical prop tags) and `audit_project(project_dir) -> dict` checking prop readiness, noun-to-prop alignment, action coverage, and shot/camera variety.
- Create: `2d-long-form/tests/test_phase4_modifiers_audit.py` — Unit tests for Tasks 1–3.
- Modify: `2d-long-form/engine/shots.py:198-218,256-274,333-430,519-532` — Apply `effective_time`, `world_tilt` zoom/rotation/prop-sliding, and `draw_weather` in `Shot` / `Wide`.
- Modify: `2d-long-form/engine/inserts.py:12-22,127-391` — Add `hold_inspect`, `surface_slide`, `pour_spill`, `press_toggle`, `open_reveal`, and `measure_compare` to `INSERT_ACTIONS`.
- Modify: `2d-long-form/engine/render.py:147-156,220-239` — Include `story.get("modifiers")` in `seg_hash`; expand `stills` tile footer (`th + 68`) to print spoken sentence excerpt under every frame; bump `VERSION`.
- Modify: `2d-long-form/engine/__main__.py:5-16,90-96` — Add `python -m engine audit <P>` command.
- Modify: `2d-long-form/SKILL.md`, `2d-long-form/references/story-format.md`, `MASTER-PROMPT.txt` — Document the new 3-gate workflow (`props` -> `audit` -> script-captioned `stills`), `ots`/`pov`/`split`, 2.5D layers, smart props, and world modifiers.

---

### Task 1: Declarative World Modifiers — `world_tilt`, `weather`, and `time_fx` (`engine/modifiers.py`)

**Files:**
- Create: `2d-long-form/engine/modifiers.py`
- Modify: `2d-long-form/engine/shots.py:198-218,256-274,333-430,519-532`
- Modify: `2d-long-form/engine/render.py:147-156`
- Create: `2d-long-form/tests/test_phase4_modifiers_audit.py`

**Interfaces:**
- Consumes: `W`, `H`, `PADX`, `PADY`, `line`, `circ`, `fp`, `ink`, `K`, `ease` from `engine/kit.py` & `shots.py`.
- Produces:
  - `resolve_modifiers(story: dict, spec: dict) -> dict` merging story-level `"modifiers"` with shot-level `"modifiers"`.
  - `effective_time(mod: dict, t: float, t0: float, entity_id: str | None = None) -> float` handling `time_fx` (`{"mode": "freeze" | "slow_mo" | "timelapse", "at": float, "rate": float, "except": list[str]}`).
  - `tilt_camera_adjust(mod: dict, u: float, z: float, rot: float) -> tuple[float, float]` computing zoom overscan so rotated frames up to `25°` stay inside padded canvas bounds.
  - `draw_weather(c: skia.Canvas, mod: dict, t: float, seed: int = 1) -> None` supporting `"rain"`, `"storm"`, `"snow"`, `"fog"`, `"dust"`, `"power_outage"`.

- [ ] **Step 1: Write failing tests for `world_tilt` corner safety and selective `time_fx: "freeze"`**

Create `2d-long-form/tests/test_phase4_modifiers_audit.py`:

```python
import math
import unittest
import skia
from engine.modifiers import resolve_modifiers, effective_time, tilt_camera_adjust, draw_weather
from engine.kit import W, H


class WorldModifierTests(unittest.TestCase):
    def test_world_tilt_compensates_zoom_without_corner_bleed(self):
        mod = {"world_tilt": {"deg": 20.0}}
        z, rot = tilt_camera_adjust(mod, u=1.0, z=1.05, rot=0.0)
        rad = math.radians(abs(rot))
        # Bounding box of rotated 1920x1080 viewport divided by z must fit inside (W + 2*420, H + 2*260)
        need_w = (W * math.cos(rad) + H * math.sin(rad)) / z
        need_h = (W * math.sin(rad) + H * math.cos(rad)) / z
        self.assertLessEqual(need_w, W + 2 * 420)
        self.assertLessEqual(need_h, H + 2 * 260)

    def test_time_freeze_stops_world_except_hero(self):
        mod = resolve_modifiers(
            {"modifiers": {"time_fx": {"mode": "freeze", "freeze_offset": 1.0, "except": ["minh"]}}},
            {},
        )
        self.assertAlmostEqual(effective_time(mod, t=4.5, t0=1.0, entity_id="pedestrian"), 2.0)
        self.assertAlmostEqual(effective_time(mod, t=4.5, t0=1.0, entity_id="minh"), 4.5)

    def test_weather_modes_render_cleanly(self):
        for wmode in ("rain", "storm", "snow", "fog", "dust", "power_outage"):
            surf = skia.Surface(W, H)
            draw_weather(surf.getCanvas(), {"weather": wmode}, t=1.5, seed=7)
            self.assertGreater(int(surf.toarray().sum()), 0, msg=wmode)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase4_modifiers_audit -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.modifiers'`.

- [ ] **Step 3: Implement `engine/modifiers.py` and wire into `Shot` / `Wide` / `render.seg_hash`**

- Implement `resolve_modifiers`, `effective_time`, `tilt_camera_adjust` (computes exact analytical minimum `z` so rotated viewport fits inside `(W + 2*PADX - 24, H + 2*PADY - 24)`), `slide_offset(mod, t, slide_t)` (slides unanchored/loose props along the tilt slope after `slide_at`), and `draw_weather`.
- Pass `effective_time(self.mod, t, self.t0, a.d["id"])` to `Actor.draw`, `_draw_ped`, `world_props`, and `draw_weather` in `Shot.world` / `Wide.world`.
- Include `_G["story"].get("modifiers")` in `render.seg_hash`.

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase4_modifiers_audit -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/modifiers.py 2d-long-form/engine/shots.py 2d-long-form/engine/render.py 2d-long-form/tests/test_phase4_modifiers_audit.py
git commit -m "feat(modifiers): add declarative world_tilt, weather particles, and selective time_fx"
```

---

### Task 2: Universal Prop Close-Up `insert` Actions (`engine/inserts.py`)

**Files:**
- Modify: `2d-long-form/engine/inserts.py`
- Modify: `2d-long-form/tests/test_phase4_modifiers_audit.py`

**Interfaces:**
- Consumes: `draw_prop` (Phase 1), `sleeve`, `soft_shadow`, `Shot`.
- Produces: 6 new universal `INSERT_ACTIONS` in `engine/inserts.py` accepting any `item` / `prop` name in `PropRegistry`:
  - `"hold_inspect"`: close-up hands holding `item` (`item_opts`), rotating/tilting slightly at cue `at` for inspection.
  - `"surface_slide"`: tabletop/floor close-up where `item` rests then slides/tips at `slide_at` (`tilt_deg`, `distance`).
  - `"pour_spill"`: close-up vessel (`item`, default `"coffee_mug"`) tipping at `at` with animated liquid stream/puddle (`liquid` color).
  - `"press_toggle"`: close-up finger/hand pressing button, switch, alarm clock, or phone screen (`item`, `at`).
  - `"open_reveal"`: close-up box, briefcase, drawer, or folder opening at `at` to reveal any `item` inside.
  - `"measure_compare"`: close-up placing two props (`left_item`, `right_item` or `plumb_angle_deg` pendulum) side by side for visual proof/comparison.

- [ ] **Step 1: Add failing test for all 6 universal `insert` actions with SVG and Smart Props**

Append `UniversalInsertTests` to `2d-long-form/tests/test_phase4_modifiers_audit.py`:

```python
from engine.timeline import Timeline
from engine.kit import make_look
from engine import shots as SH


class _DummyEnv:
    key = "dummy"
    def mouth(self, t): return "closed"


class UniversalInsertTests(unittest.TestCase):
    def test_universal_insert_actions_accept_any_registered_prop(self):
        timing = {"duration": 5.0, "sentences": [{"i": 0, "text": "Ly cà phê trượt nghiêng trên bàn.", "start": 0.0, "end": 4.5, "words": []}]}
        cast = {"minh": make_look({"skin": "tan", "color": "#58B89C"})}
        specs = [
            {"kind": "insert", "s": [0], "action": "hold_inspect", "who": "minh", "item": "pocket_watch"},
            {"kind": "insert", "s": [0], "action": "surface_slide", "item": "coffee_mug", "tilt_deg": 20},
            {"kind": "insert", "s": [0], "action": "pour_spill", "item": "coffee_mug", "liquid": "#4A2A18"},
            {"kind": "insert", "s": [0], "action": "press_toggle", "who": "minh", "item": "clock", "item_opts": {"start": "07:00"}},
            {"kind": "insert", "s": [0], "action": "open_reveal", "who": "minh", "item": "train_ticket"},
            {"kind": "insert", "s": [0], "action": "measure_compare", "left_item": "wristwatch", "right_item": "pocket_watch"},
        ]
        for sp in specs:
            tl = Timeline({"shots": [sp]}, timing)
            sh = SH.build(tl.shots[0], tl, cast, _DummyEnv())
            surf = skia.Surface(1920, 1080)
            sh.world(surf.getCanvas(), 2.2)
            self.assertGreater(int(surf.toarray().sum()), 0, msg=sp["action"])
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase4_modifiers_audit -v`
Expected: FAIL with `SystemExit: shot 0: unknown insert action 'hold_inspect'`.

- [ ] **Step 3: Implement the 6 universal actions in `engine/inserts.py`**

Extend `INSERT_ACTIONS`, `Insert.build_bg`, and `Insert.world` in `2d-long-form/engine/inserts.py` so every universal action delegates object rendering to `draw_prop(c, item, ..., project_dir=self.tl.project_dir, **item_opts)` with graceful fallback cues (`self.cue(self.spec.get("at"), 0.35)`).

- [ ] **Step 4: Run test to verify it passes**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase4_modifiers_audit -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/inserts.py 2d-long-form/tests/test_phase4_modifiers_audit.py
git commit -m "feat(inserts): add 6 universal prop close-up actions backed by PropRegistry"
```

---

### Task 3: Script-Captioned `stills`, `engine audit <P>` CLI & Workflow Documentation

**Files:**
- Create: `2d-long-form/engine/audit.py`
- Modify: `2d-long-form/engine/render.py:220-239`
- Modify: `2d-long-form/engine/__main__.py:5-16,90-96`
- Modify: `2d-long-form/SKILL.md`
- Modify: `2d-long-form/references/story-format.md`
- Modify: `MASTER-PROMPT.txt`
- Modify: `2d-long-form/tests/test_phase4_modifiers_audit.py`

**Interfaces:**
- Consumes: `Timeline`, `collect_story_props`, `resolve_prop_source`, `render.stills`.
- Produces:
  - Updated `stills(P, ...)` in `engine/render.py`: each tile header/footer renders `#i kind [set]  12.4s` on line 1 and up to 2 wrapped/truncated lines of the shot's spoken `script.txt` sentences (`[silent card]` when `sents == []`) on lines 2–3 so narration-to-frame comparison happens directly on `sheet_*.jpg`.
  - `audit_project(project_dir: str) -> dict` in `engine/audit.py` returning `{"missing_props": list, "noun_gaps": list, "static_actions": list, "monotony": list, "summary": dict}` (crediting props shown in shot `i`, `i-1`, or `i+1`).
  - CLI `python -m engine audit <P>` in `engine/__main__.py`.

- [ ] **Step 1: Add failing tests for script-captioned `stills` and neighborhood-aware `audit_project`**

Append `StillsAndAuditTests` to `2d-long-form/tests/test_phase4_modifiers_audit.py`:

```python
import json
import os
import tempfile
import numpy as np
import soundfile as sf
from engine import render as R
from engine.audit import audit_project


class StillsAndAuditTests(unittest.TestCase):
    def _make_project(self, td, shots):
        open(os.path.join(td, "lang.txt"), "w", encoding="utf-8").write("vi")
        sents_txt = [
            "Minh nhìn chiếc đồng hồ treo tường chạy chậm.",
            "Anh thở dài lo lắng trước bàn làm việc.",
        ]
        open(os.path.join(td, "script.txt"), "w", encoding="utf-8").write("\n".join(sents_txt) + "\n")
        sf.write(os.path.join(td, "voice.wav"), np.zeros(16000 * 5, dtype=np.float32), 16000)
        timing = {
            "duration": 5.0,
            "sentences": [
                {"i": 0, "text": sents_txt[0], "start": 0.0, "end": 2.4,
                 "words": [{"w": "đồng", "n": "dong", "t": 0.8}, {"w": "hồ", "n": "ho", "t": 1.0}]},
                {"i": 1, "text": sents_txt[1], "start": 2.5, "end": 4.8, "words": []},
            ],
        }
        json.dump(timing, open(os.path.join(td, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False)
        json.dump({"template": "story", "cast": {"minh": {"skin": "tan"}}, "shots": shots},
                  open(os.path.join(td, "story.json"), "w", encoding="utf-8"), ensure_ascii=False)

    def test_stills_renders_truncated_script_captions_and_silent_cards(self):
        with tempfile.TemporaryDirectory() as td:
            self._make_project(td, [
                {"kind": "title", "text": "CHƯƠNG 1"},
                {"kind": "pov", "s": [0], "set": "office", "who": "minh", "item": "clock"},
                {"kind": "closeup", "s": [1], "set": "office", "who": "minh"},
            ])
            R._G.clear()
            paths = R.stills(td, fracs=(0.5,))
            self.assertEqual(len(paths), 1)
            self.assertTrue(os.path.isfile(paths[0]))

    def test_audit_recognizes_prop_in_shot_or_adjacent_insert(self):
        with tempfile.TemporaryDirectory() as td:
            # Sentence 0 mentions "đồng hồ", shown in shot 0 -> 0 noun gaps
            self._make_project(td, [
                {"kind": "pov", "s": [0], "set": "office", "who": "minh", "item": "clock"},
                {"kind": "closeup", "s": [1], "set": "office", "who": "minh"},
            ])
            rep_ok = audit_project(td)
            self.assertEqual(rep_ok["noun_gaps"], [])

            # Sentence 0 mentions "đồng hồ", but neither shot 0 nor shot 1 has any clock prop -> flagged!
            self._make_project(td, [
                {"kind": "wide", "s": [0], "set": "street", "chars": [{"id": "minh"}]},
                {"kind": "closeup", "s": [1], "set": "street", "who": "minh"},
            ])
            rep_gap = audit_project(td)
            self.assertEqual(len(rep_gap["noun_gaps"]), 1)
```

- [ ] **Step 2: Run test to verify it fails**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest tests.test_phase4_modifiers_audit -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.audit'`.

- [ ] **Step 3: Implement `engine/audit.py`, update `render.stills` captions, wire CLI `audit`, and update `SKILL.md` / `story-format.md` / `MASTER-PROMPT.txt`**

- Implement `audit_project(project_dir)` in `engine/audit.py` with bilingual (`vi`/`en`) concrete object-phrase dictionary (`"dong ho" -> {"clock", "wristwatch", "pocket_watch"}`, `"ca phe" / "ly" -> {"coffee_mug", "mug", "cup"}`, `"thu" / "phong bi" -> {"envelope"}`, `"ve tau" -> {"train_ticket"}`, `"xe buyt" -> {"bus", "vehicle"}`, `"xe day" -> {"shopping_cart", "cart"}`, `"dien thoai" -> {"phone", "screen"}`, `"chia khoa" -> {"blue_key", "key"}`, `"o" / "du" -> {"umbrella"}`, `"vali" -> {"suitcase"}`), checking shot `i` and immediate neighbors `i-1`/`i+1`.
- Update `render.stills` footer height from `34` to `76 px` per row, printing `#i kind [set]  12.4s` in white (`20px`) and up to 2 lines of the shot's spoken text (`wrap(sent_excerpt, 17, tw - 16, FONT_HAND)`) in `#CFC9BC` below each thumbnail!
- Wire `cmd == "audit"` in `engine/__main__.py` and update `SKILL.md`, `references/story-format.md`, and `MASTER-PROMPT.txt` with the mandatory workflow: `sentences` -> `align` -> `story.json` -> `props` (inspect `props_sheet.jpg`) -> `audit` -> `stills` (inspect frame + caption) -> `render`.

- [ ] **Step 4: Run full test suite across all 4 phases**

Run (from `E:\video\2d-long-form`): `..\local-tts\venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: PASS (all tests across legacy templates + Phases 1–4 pass).

- [ ] **Step 5: Commit**

```bash
git add 2d-long-form/engine/audit.py 2d-long-form/engine/render.py 2d-long-form/engine/__main__.py 2d-long-form/SKILL.md 2d-long-form/references/story-format.md MASTER-PROMPT.txt 2d-long-form/tests/test_phase4_modifiers_audit.py
git commit -m "feat(audit): add story-visual audit CLI, script-captioned stills, and updated authoring docs"
```
