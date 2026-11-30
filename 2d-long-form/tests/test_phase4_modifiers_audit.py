import math
import unittest
import tempfile
from pathlib import Path
import json
import skia
import soundfile as sf
import warnings
import gc

import numpy as np

from engine import kit, render, shots
from engine.timeline import Timeline


def _mini_story(shots_spec, modifiers=None, cast=None):
    story = {
        "title": "Phase4ModifiersTest",
        "template": "essay",
        "cast": cast or {
            "minh": {"skin": "light", "outfit": "sweater", "color": "#3F6A8A", "hair": "short"},
            "lan": {"skin": "fair", "outfit": "tshirt", "color": "#C76D52", "hair": "bun"},
        },
        "shots": shots_spec,
    }
    if modifiers is not None:
        story["modifiers"] = modifiers
    return story


def _mini_timing(n_sents=2, dur=3.0):
    sents = []
    for i in range(n_sents):
        t0 = i * dur
        sents.append({
            "i": i,
            "start": t0,
            "end": t0 + dur,
            "text": f"sentence {i} cue word",
            "words": [
                {"w": "sentence", "n": "sentence", "t": t0},
                {"w": "cue", "n": "cue", "t": t0 + 0.9},
                {"w": "word", "n": "word", "t": t0 + 1.8},
            ],
        })
    return {"duration": n_sents * dur, "sentences": sents}


class _DummyEnv:
    key = "dummy-modifiers"

    def mouth(self, t):
        return "closed"


class _CountingCanvasProxy:
    """Thin Skia canvas proxy that counts draw primitives and rejects blur mask/image filters."""

    def __init__(self, canvas):
        self._canvas = canvas
        self.draw_count = 0
        self.blur_detected = False

    def _inspect_paint(self, paint):
        if paint is not None:
            if paint.getMaskFilter() is not None or paint.getImageFilter() is not None:
                self.blur_detected = True

    def _wrap_draw(self, name):
        fn = getattr(self._canvas, name)

        def _inner(*args, **kwargs):
            self.draw_count += 1
            for a in args:
                if hasattr(a, "getMaskFilter") and hasattr(a, "getImageFilter"):
                    self._inspect_paint(a)
            for v in kwargs.values():
                if hasattr(v, "getMaskFilter") and hasattr(v, "getImageFilter"):
                    self._inspect_paint(v)
            return fn(*args, **kwargs)

        return _inner

    def __getattr__(self, name):
        if name.startswith("draw"):
            return self._wrap_draw(name)
        return getattr(self._canvas, name)


def _viewport_corners(z: float, fx: float, fy: float, rot: float) -> list[tuple[float, float]]:
    rad = math.radians(rot)
    c, s = math.cos(rad), math.sin(rad)
    corners = []
    for sx, sy in ((0.0, 0.0), (kit.W, 0.0), (0.0, kit.H), (kit.W, kit.H)):
        ux = (sx - kit.W * 0.5) / z
        uy = (sy - kit.H * 0.5) / z
        wx = fx + ux * c + uy * s
        wy = fy - ux * s + uy * c
        corners.append((wx, wy))
    return corners


class WorldModifierTests(unittest.TestCase):
    def test_world_tilt_compensates_zoom_without_corner_bleed(self):
        from engine.modifiers import slide_offset, tilt_camera_adjust

        max_w = kit.W + 2 * 420.0
        max_h = kit.H + 2 * 260.0

        for deg in (20.0, 30.0, -25.0):
            z, rot = tilt_camera_adjust({"world_tilt": deg}, u=0.5, z=1.0, rot=0.0, padx=420.0, pady=260.0)
            self.assertAlmostEqual(rot, deg, places=4)
            rad = math.radians(abs(rot))
            rot_w = (kit.W * math.cos(rad) + kit.H * math.sin(rad)) / z
            rot_h = (kit.W * math.sin(rad) + kit.H * math.cos(rad)) / z
            self.assertLess(rot_w, max_w)
            self.assertLess(rot_h, max_h)
            self.assertGreaterEqual(z, 1.0)

        # Ramp mode starts at 0 tilt at u=0 and reaches full target tilt by u=0.5
        z0, rot0 = tilt_camera_adjust({"world_tilt": {"deg": 20.0, "ramp": True}}, u=0.0, z=1.0, rot=0.0)
        z1, rot1 = tilt_camera_adjust({"world_tilt": {"deg": 20.0, "ramp": True}}, u=0.5, z=1.0, rot=0.0)
        self.assertAlmostEqual(rot0, 0.0, places=4)
        self.assertAlmostEqual(rot1, 20.0, places=4)
        self.assertGreater(z1, z0)

        # Clamped to [-35, 35]
        _, rot_clamped = tilt_camera_adjust({"world_tilt": 60.0}, u=0.5, z=1.0, rot=0.0)
        self.assertAlmostEqual(rot_clamped, 35.0, places=4)

        # Absent world_tilt is a no-op
        self.assertEqual(tilt_camera_adjust({}, u=0.5, z=1.15, rot=1.5), (1.15, 1.5))

        # slide_offset moves props along sign(deg) when slide_props is enabled and t > slide_t
        mod_slide = {"world_tilt": {"deg": 20.0, "slide_props": True}}
        self.assertEqual(slide_offset(mod_slide, t=1.0, slide_t=1.0), (0.0, 0.0))
        dx1, dy1 = slide_offset(mod_slide, t=1.5, slide_t=1.0)
        dx2, dy2 = slide_offset(mod_slide, t=2.0, slide_t=1.0)
        dx_late, _ = slide_offset(mod_slide, t=12.0, slide_t=1.0)
        self.assertGreater(dx1, 0.0)
        self.assertGreater(dx2, dx1)
        self.assertLessEqual(abs(dx_late), 600.0)
        # Negative tilt slides left
        dx_neg, _ = slide_offset({"world_tilt": {"deg": -20.0, "slide_props": True}}, t=1.6, slide_t=1.0)
        self.assertLess(dx_neg, 0.0)
        # Disabled slide_props returns (0.0, 0.0)
        self.assertEqual(slide_offset({"world_tilt": 20.0}, t=2.0, slide_t=1.0), (0.0, 0.0))

    def test_time_freeze_stops_world_except_hero(self):
        from engine.modifiers import effective_time, resolve_modifiers

        story = {
            "modifiers": {
                "weather": "rain",
                "time_fx": {"mode": "freeze", "freeze_offset": 0.4, "except": ["minh"]},
            }
        }
        spec = {"kind": "wide", "world_tilt": 15.0}
        mod = resolve_modifiers(story, spec)
        self.assertEqual(mod["weather"], "rain")
        self.assertEqual(mod["world_tilt"], 15.0)

        t0 = 2.0
        # Pedestrian freezes at t0 + 0.4 = 2.4
        self.assertAlmostEqual(effective_time(mod, t=2.1, t0=t0, entity_id="pedestrian"), 2.1, places=5)
        self.assertAlmostEqual(effective_time(mod, t=4.5, t0=t0, entity_id="pedestrian"), 2.4, places=5)
        # Exempt hero "minh" keeps moving at real time
        self.assertAlmostEqual(effective_time(mod, t=4.5, t0=t0, entity_id="minh"), 4.5, places=5)

        # Shorthand strings for freeze / slow_mo / timelapse
        self.assertAlmostEqual(effective_time({"time_fx": "freeze"}, t=5.0, t0=2.0), 2.0, places=5)
        self.assertAlmostEqual(effective_time({"time_fx": "slow_mo"}, t=6.0, t0=2.0), 3.0, places=5)
        self.assertAlmostEqual(effective_time({"time_fx": "timelapse"}, t=4.0, t0=2.0), 10.0, places=5)

        # Explicit per-shot "modifiers": None clears story-level modifiers completely
        cleared = resolve_modifiers(story, {"kind": "wide", "modifiers": None})
        self.assertEqual(cleared, {})

    def test_weather_modes_render_cleanly(self):
        from engine.modifiers import WEATHER_MODES, draw_weather

        self.assertEqual(WEATHER_MODES, ("rain", "storm", "snow", "fog", "dust", "power_outage"))
        for mode in WEATHER_MODES:
            with self.subTest(mode=mode):
                buf, surf = kit.np_surface(kit.W, kit.H)
                c = surf.getCanvas()
                c.clear(kit.C((0, 0, 0), 0))
                proxy = _CountingCanvasProxy(c)
                draw_weather(proxy, {"weather": mode}, t=1.25, seed=7)

                self.assertFalse(proxy.blur_detected, f"{mode} used a blur filter")
                self.assertLessEqual(proxy.draw_count, 140, f"{mode} exceeded 140 primitives ({proxy.draw_count})")
                self.assertGreater(int(np.count_nonzero(buf[..., 3])), 0, f"{mode} drew zero visible pixels")

                # Determinism check: identical inputs -> identical output
                buf2, surf2 = kit.np_surface(kit.W, kit.H)
                c2 = surf2.getCanvas()
                c2.clear(kit.C((0, 0, 0), 0))
                draw_weather(c2, {"weather": {"mode": mode, "intensity": 1.0}}, t=1.25, seed=7)
                self.assertTrue(np.array_equal(buf, buf2), f"{mode} was not deterministic")

    def test_shot_integration_with_modifiers_and_seg_hash(self):
        orig_g = dict(render._G)
        try:
            story = _mini_story(
                [
                    {
                        "kind": "wide",
                        "set": "street",
                        "time": "night",
                        "s": [0],
                        "crowd": {"count": 4, "seed": 5},
                        "chars": [{"id": "minh", "walk": [300, 1400]}],
                        "props": [
                            {"icon": "coffee", "x": 900, "y": 820, "at": 0},
                            {"icon": "lamp", "x": 1100, "y": 820, "at": 0, "pinned": True},
                        ],
                        "modifiers": {
                            "world_tilt": {"deg": 20.0, "ramp": True, "slide_props": True},
                            "weather": "rain",
                            "time_fx": {"mode": "freeze", "at": "cue", "except": ["minh"]},
                        },
                    },
                    {
                        "kind": "wide",
                        "set": "office",
                        "time": "day",
                        "s": [1],
                        "chars": [{"id": "lan"}],
                    },
                ],
                modifiers={"weather": "dust"},
            )
            tl = Timeline(story, _mini_timing(2, 3.0))
            built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}

            shot0 = shots.build(tl.shots[0], tl, built_cast, _DummyEnv())
            # Cue "at": "cue" should be resolved into shot0.mod without mutating spec
            self.assertIn("freeze_t", shot0.mod["time_fx"])
            self.assertNotIn("freeze_t", story["shots"][0]["modifiers"]["time_fx"])

            # Camera tilt should keep all 4 viewport corners strictly inside padded bounds
            z, fx, fy, rot = shot0.camera(0.6)
            self.assertGreater(rot, 15.0)
            for wx, wy in _viewport_corners(z, fx, fy, rot):
                self.assertGreater(wx, -shots.PADX)
                self.assertLess(wx, kit.W + shots.PADX)
                self.assertGreater(wy, -shots.PADY)
                self.assertLess(wy, kit.H + shots.PADY)

            # Frame renders cleanly with non-zero pixels
            fr = render.Frame()
            mid_f = (shot0.f0 + shot0.f1) // 2
            render.draw_frame(shot0, fr, mid_f, False, False)
            self.assertGreater(int(np.count_nonzero(fr.buf[..., :3])), 0)

            # Backward-compatible shot with no modifiers inherits story-level modifiers
            shot1 = shots.build(tl.shots[1], tl, built_cast, _DummyEnv())
            self.assertEqual(shot1.mod, {"weather": "dust"})

            # VERSION bumped and seg_hash sensitive to story-level modifiers
            self.assertEqual(render.VERSION, "rm12-p0-cinematic-thumb-audio")
            render._G.update(story=story, tl=tl, cast=built_cast, env=_DummyEnv(), custom_digest="", assets_digest="")
            whips = render.whip_flags(tl)
            h1 = render.seg_hash(tl, 1, whips)
            render._G["story"] = dict(story, modifiers={"weather": "snow"})
            h2 = render.seg_hash(tl, 1, whips)
            self.assertNotEqual(h1, h2)
        finally:
            render._G.clear()
            render._G.update(orig_g)


class UniversalInsertTests(unittest.TestCase):
    def test_universal_insert_actions_accept_any_registered_prop(self):
        # A project-only, bright magenta prop proves the registry path is used.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "assets" / "props"
            root.mkdir(parents=True)
            (root / "test_token.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                '<rect width="100" height="100" fill="#ff00ff"/></svg>', encoding="utf-8")
            for action in ("hold_inspect", "surface_slide", "pour_spill", "press_toggle", "open_reveal", "measure_compare"):
                for item in ("test_token", "coffee_mug"):
                    with self.subTest(action=action, item=item):
                        story = _mini_story([dict(kind="insert", action=action, item=item,
                            left_item=item, right_item="clock", s=[0], at=0.3, slide_at=0.3,
                            item_opts={"rot": 7, "fill": 0.6, "shadow": False})])
                        tl = Timeline(story, _mini_timing(1), project_dir=td)
                        cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
                        shot = shots.build(tl.shots[0], tl, cast, _DummyEnv())
                        shot.prepare()
                        frames = []
                        for frac in (0.1, 0.75):
                            surf = skia.Surface(kit.W, kit.H)
                            shot.world(surf.getCanvas(), shot.t0 + frac * (shot.t1 - shot.t0))
                            frames.append(surf.toarray())
                        self.assertFalse(np.array_equal(*frames), "action must animate across its cue")
                        if item == "test_token":
                            pixels = frames[-1]
                            self.assertGreater(int(np.count_nonzero((pixels[..., 0] > 240) &
                                (pixels[..., 1] < 20) & (pixels[..., 2] > 240))), 500)


class StillsAndAuditTests(unittest.TestCase):
    def setUp(self):
        self.saved_globals = dict(render._G)
        render._G.clear()
        self.addCleanup(self.restore_globals)

    def restore_globals(self):
        render._G.clear()
        render._G.update(self.saved_globals)

    def make_project(self, td, specs, texts=None):
        root = Path(td)
        texts = texts or ["Minh nhìn chiếc đồng hồ chạy chậm.", "Anh thở dài lo lắng."]
        (root / "script.txt").write_text("\n".join(texts), encoding="utf-8")
        timing = _mini_timing(len(texts))
        for sent, text in zip(timing["sentences"], texts):
            sent["text"] = text
        (root / "timing.json").write_text(json.dumps(timing, ensure_ascii=False), encoding="utf-8")
        (root / "story.json").write_text(json.dumps(_mini_story(specs), ensure_ascii=False), encoding="utf-8")
        sf.write(str(root / "voice.wav"), np.zeros(16000 * 6, dtype=np.float32), 16000)

    def test_stills_renders_truncated_script_captions_and_silent_cards(self):
        with tempfile.TemporaryDirectory() as td:
            self.make_project(td, [dict(kind="title", text="CHƯƠNG 1"),
                dict(kind="pov", set="office", who="minh", item="clock", s=[0]),
                dict(kind="closeup", set="office", who="minh", s=[1])],
                ["Minh nhìn chiếc đồng hồ " + "rất chậm " * 80 + ".", "Anh thở dài."])
            paths = render.stills(td)
            img = skia.Image.open(paths[0])
            self.assertEqual((img.width(), img.height()), (1920, 346))
            story, tl, _ = render.load_project(td)
            self.assertEqual(render.shot_caption(tl.shots[0], []), "[silent card]")
            excerpt = render.shot_caption(tl.shots[1], ["Lời thật trong script."])
            self.assertEqual(excerpt, "Lời thật trong script.")
            lines = render.caption_lines("đồng hồ " * 300, skia.Font(kit.FONT_HAND, 17), 464)
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[-1].endswith("…"))
            self.assertTrue(all(skia.Font(kit.FONT_HAND, 17).measureText(s) <= 464 for s in lines))

    def test_audit_recognizes_prop_in_shot_or_adjacent_insert(self):
        from engine.audit import audit_project
        with tempfile.TemporaryDirectory() as td:
            for neighbor in ("before", "after", "same", "absent"):
                specs = [dict(kind="closeup", who="minh", set="office", s=[0]),
                         dict(kind="closeup", who="minh", set="office", s=[1])]
                insert = dict(kind="insert", action="hold_inspect", item="clock")
                if neighbor == "before": specs.insert(0, insert)
                if neighbor == "after": specs.insert(1, insert)
                if neighbor == "same": specs[0] = dict(kind="pov", who="minh", item="wristwatch", s=[0])
                self.make_project(td, specs)
                with self.subTest(neighbor=neighbor):
                    report = audit_project(td)
                    self.assertEqual(len(report["noun_gaps"]), 1 if neighbor == "absent" else 0)

    def test_audit_reports_missing_props_static_actions_and_monotony(self):
        from engine.audit import audit_project
        with tempfile.TemporaryDirectory() as td:
            specs = [dict(kind="wide", set="office", s=[i], chars=[{"id": "minh"}]) for i in range(4)]
            specs[0]["props"] = [{"icon": "missing_widget", "x": 900, "y": 800}]
            self.make_project(td, specs, ["Anh cầm chiếc chìa khóa.", "He slides the mug.",
                                          "Il regarde la montre.", "Die Uhr bleibt stehen."])
            report = audit_project(td)
            self.assertEqual(report["missing_props"][0]["name"], "missing_widget")
            self.assertGreaterEqual(len(report["static_actions"]), 2)
            self.assertTrue(report["monotony"])
            self.assertEqual(report["summary"]["shots"], 4)
            # Phrase boundaries prevent Vietnamese 'ở' / French 'du' becoming umbrellas.
            self.make_project(td, [dict(kind="closeup", who="minh", s=[0])], ["Anh ở nhà và đủ vui."])
            self.assertEqual(audit_project(td)["noun_gaps"], [])

    def test_voice_envelope_cache_closes_files_on_write_and_read(self):
        with tempfile.TemporaryDirectory() as td:
            self.make_project(td, [dict(kind="pov", item="clock", s=[0, 1])])
            _, tl, _ = render.load_project(td)
            with warnings.catch_warnings(record=True) as seen:
                warnings.simplefilter("always", ResourceWarning)
                first = render.Env(tl, str(Path(td, "voice.wav")), str(Path(td, "mouth.json")))
                second = render.Env(tl, str(Path(td, "voice.wav")), str(Path(td, "mouth.json")))
                gc.collect()
            self.assertEqual(first.key, second.key)
            self.assertEqual([w for w in seen if issubclass(w.category, ResourceWarning)], [])

    def test_props_gate_tracks_insert_defaults_options_and_split_panels(self):
        from engine.assets import collect_story_props
        story = _mini_story([
            dict(kind="insert", action="hold_inspect", item_opts={"fill": .3}),
            dict(kind="split", left=dict(props=[dict(icon="clock", rate=.9)]),
                 right=dict(props=[dict(icon="blue_key"), dict(icon="phone")])),
        ])
        entries = {e["name"]: e for e in collect_story_props(story)}
        self.assertEqual(set(entries), {"coffee_mug", "clock", "blue_key", "phone"})
        self.assertEqual(entries["coffee_mug"]["opts"], {"fill": .3})
        self.assertEqual(entries["clock"]["shots"], [1])
        self.assertEqual(entries["clock"]["opts"], {"rate": .9})

    def test_audit_does_not_treat_conjunction_du_as_umbrella(self):
        from engine.audit import audit_project
        with tempfile.TemporaryDirectory() as td:
            self.make_project(td, [dict(kind="closeup", who="minh", s=[0])], ["Dù trời tối, anh vẫn đi."])
            self.assertEqual(audit_project(td)["noun_gaps"], [])

    def test_audit_credits_builtin_drawings_and_interactions(self):
        from engine.audit import audit_project
        with tempfile.TemporaryDirectory() as td:
            for spec, text in ((dict(kind="insert", action="bench_work", prop="clock"), "Chiếc đồng hồ chạy."),
                               (dict(kind="insert", action="envelope"), "Bức thư nằm đó."),
                               (dict(kind="letter_scene", action="drawer_drop"), "Chiếc phong bì rơi xuống."),
                               (dict(kind="wide", interactions=[dict(kind="place", item="key")]), "Anh cầm chìa khóa.")):
                self.make_project(td, [dict(spec, s=[0])], [text])
                with self.subTest(spec=spec):
                    report = audit_project(td)
                    self.assertEqual(report["noun_gaps"], [])
                    self.assertEqual(report["missing_props"], [])

    def test_cli_rejects_stale_timing_without_leaking_file(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as td:
            self.make_project(td, [dict(kind="pov", item="clock", s=[0, 1])])
            result = subprocess.run([sys.executable, "-W", "error::ResourceWarning", "-m", "engine", "stills", td],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing or stale", result.stderr)
            self.assertNotIn("ResourceWarning", result.stderr)


class FinalRegressionTests(unittest.TestCase):
    def test_interactions_draw_project_registered_prop(self):
        from engine.interactions import draw_interactions
        with tempfile.TemporaryDirectory() as td:
            root = Path(td, "assets", "props")
            root.mkdir(parents=True)
            (root / "token.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                '<rect width="100" height="100" fill="#ff00ff"/></svg>', encoding="utf-8")
            for interaction in (dict(kind="place", who="minh", item="token", x=980, y=700),
                                dict(kind="handover", **{"from": "minh", "to": "lan"}, item="token")):
                shot = self.build(dict(kind="wide", set="office", time="day", chars=[
                    dict(id="minh", x=750), dict(id="lan", x=1150)], interactions=[interaction]))
                shot.tl.project_dir = td
                surface = skia.Surface(kit.W, kit.H)
                draw_interactions(surface.getCanvas(), shot, 2.0)
                pixels = surface.toarray()
                self.assertGreater(np.count_nonzero((pixels[..., 0] > 240) & (pixels[..., 1] < 20) & (pixels[..., 2] > 240)), 500)

    def test_pour_spill_applies_one_vessel_rotation(self):
        from engine import inserts
        from unittest.mock import patch
        original = inserts.draw_prop
        options = []
        def observe(*args, **kwargs):
            options.append(kwargs)
            return original(*args, **kwargs)
        shot = self.build(dict(kind="insert", action="pour_spill", item="coffee_mug", at=0,
                               item_opts={"steam": False, "shadow": False}))
        with patch.object(inserts, "draw_prop", side_effect=observe):
            self.world_pixels(shot, 2.0)
        self.assertLessEqual(abs(options[0]["rot"] + options[0].get("tilt_deg", 0)), 65.01)

    def build(self, spec):
        story = _mini_story([dict(spec, s=[0])])
        tl = Timeline(story, _mini_timing(1))
        cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        return shots.build(tl.shots[0], tl, cast, _DummyEnv())

    def world_pixels(self, shot, t):
        surface = skia.Surface(kit.W, kit.H)
        surface.getCanvas().clear(skia.ColorTRANSPARENT)
        shot.world(surface.getCanvas(), t)
        return surface.toarray()

    def test_legacy_draw_bg_preserves_far_plane_and_counter(self):
        shot = self.build(dict(kind="wide", set="street", time="day"))
        surface = skia.Surface(kit.W, kit.H)
        shot.draw_bg(surface.getCanvas())
        self.assertEqual(int(surface.toarray()[100, 900, 3]), 255)
        cafe = self.build(dict(kind="wide", set="cafe", time="day"))
        surface = skia.Surface(kit.W, kit.H)
        cafe.draw_bg(surface.getCanvas())
        # Flat background must include foreground furniture, like the old custom API.
        flat = surface.toarray()
        world = self.world_pixels(cafe, 1.5)
        np.testing.assert_array_equal(flat[850:950, 1100:1700], world[850:950, 1100:1700])

    def test_freeze_and_weather_apply_to_pov_split_and_crowd(self):
        specs = [dict(kind="pov", set="office", who="minh", item="coffee_mug", item_opts={"steam": True}),
                 dict(kind="split", left=dict(set="office", chars=[dict(id="minh", walk=[400, 800])]),
                      right=dict(set="home", who="lan")),
                 dict(kind="crowd", set="street", time="day", count=4)]
        for spec in specs:
            with self.subTest(kind=spec["kind"]):
                mod = dict(time_fx={"mode": "freeze", "freeze_t": .8}, weather="snow")
                shot = self.build(dict(spec, modifiers=mod))
                np.testing.assert_array_equal(self.world_pixels(shot, 1.4), self.world_pixels(shot, 2.4))
                # With weather exempted it must appear and continue to move.
                mod["time_fx"]["except"] = ["weather"]
                shot = self.build(dict(spec, modifiers=mod))
                self.assertFalse(np.array_equal(self.world_pixels(shot, 1.4), self.world_pixels(shot, 2.4)))

    def test_tilted_transition_frames_do_not_expose_black_corners(self):
        shot = self.build(dict(kind="wide", set="street", time="day", world_tilt=25))
        for frame_i, incoming, outgoing in ((shot.f0, True, False), (shot.f1 - 1, False, True)):
            with self.subTest(incoming=incoming):
                frame = render.Frame()
                render.draw_frame(shot, frame, frame_i, incoming, outgoing)
                rgb = frame.buf[..., :3]
                corners = [rgb[:12, :12], rgb[:12, -12:], rgb[-12:, :12], rgb[-12:, -12:]]
                self.assertTrue(all(float(p.mean()) > 10 for p in corners))

    def test_explicit_actor_and_prop_depth_respect_counter(self):
        from engine.layers import actor_sort_y
        shot = self.build(dict(kind="wide", set="cafe", time="day", chars=[dict(id="minh", x=1400, y=1010, layer="behind_counter")]))
        self.assertLess(actor_sort_y(shot.actors[0]), 950)
        shot.actors[0].d["z_y"] = 765
        self.assertEqual(actor_sort_y(shot.actors[0]), 765)
        # Magenta SVG placed fully inside counter bounds must be hidden at explicit back depth.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td, "assets", "props")
            root.mkdir(parents=True)
            (root / "token.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                '<rect width="100" height="100" fill="#ff00ff"/></svg>', encoding="utf-8")
            for depth, visible in ((700, False), (1100, True)):
                prop_shot = self.build(dict(kind="wide", set="cafe", time="day", props=[
                    dict(icon="token", x=1400, y=865, s=.3, z_y=depth, shadow=False)]))
                prop_shot.tl.project_dir = td
                pixels = self.world_pixels(prop_shot, 1.5)
                count = np.count_nonzero((pixels[..., 0] > 240) & (pixels[..., 1] < 20) & (pixels[..., 2] > 240))
                self.assertEqual(count > 500, visible)

    def test_top_down_camera_preset_is_bounded(self):
        shot = self.build(dict(kind="wide", set="office", time="day", angle="top_down"))
        z, fx, fy, rot = shot.camera(.5)
        self.assertGreaterEqual(z, 1.25)
        for x, y in _viewport_corners(z, fx, fy, rot):
            self.assertGreater(x, -shots.PADX)
            self.assertLess(x, kit.W + shots.PADX)
            self.assertGreater(y, -shots.PADY)
            self.assertLess(y, kit.H + shots.PADY)

    def test_svg_without_viewbox_uses_original_numeric_dimensions(self):
        from engine.assets import load_raster_prop
        with tempfile.TemporaryDirectory() as td:
            p = Path(td, "rectangle.svg")
            p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">'
                         '<rect width="100" height="50" fill="red"/></svg>', encoding="utf-8")
            image = load_raster_prop("project_svg", str(p), 256).toarray()
            self.assertGreater(int(image[128, 128, 3]), 240)
            self.assertEqual(int(image[10, 128, 3]), 0)

    def test_props_sheet_marks_malformed_svg_and_ignores_layout_project_dir(self):
        from engine.assets import render_props_sheet, collect_story_props
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "assets" / "props").mkdir(parents=True)
            (root / "assets" / "props" / "broken.svg").write_text("<svg", encoding="utf-8")
            story = _mini_story([dict(kind="wide", s=[0], props=[dict(icon="broken", project_dir="wrong")])])
            (root / "story.json").write_text(json.dumps(story), encoding="utf-8")
            self.assertEqual(collect_story_props(story)[0]["opts"], {})
            path = render_props_sheet(td)
            self.assertTrue(Path(path).is_file())

    def test_nullable_optional_fields_render_cleanly(self):
        from engine.modifiers import draw_weather
        surf = skia.Surface(kit.W, kit.H)
        draw_weather(surf.getCanvas(), {"weather": {"mode": "rain", "intensity": None}}, 1)
        for kind in ("icon", "counter"):
            with self.subTest(kind=kind):
                story = _mini_story([dict(kind=kind, color=None, s=[0], icons=[{"name": "clock"}], value={"to": 10})])
                tl = Timeline(story, _mini_timing(1))
                shot = shots.build(tl.shots[0], tl, {}, _DummyEnv())
                shot.world(surf.getCanvas(), 1)
        story = _mini_story([dict(kind="wide", s=[0], time_fx={"mode": "freeze", "at": None})])
        tl = Timeline(story, _mini_timing(1))
        shot = shots.build(tl.shots[0], tl, {}, _DummyEnv())
        self.assertNotIn("freeze_t", shot.mod["time_fx"])


if __name__ == "__main__":
    unittest.main()
