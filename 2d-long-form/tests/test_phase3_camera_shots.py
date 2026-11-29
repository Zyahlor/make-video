import json
import math
import os
import tempfile
import unittest

from engine import kit, render, shots
from engine.timeline import Timeline


def _mini_story(shots_spec, cast=None):
    return {
        "title": "CameraPhase3Test",
        "template": "essay",
        "cast": cast or {
            "an": {"skin": "fair", "outfit": "sweater", "color": "#3F6A8A", "hair": "short"},
            "binh": {"skin": "light", "outfit": "tshirt", "color": "#C76D52", "hair": "bun"},
            "chi": {"skin": "tan", "outfit": "hoodie", "color": "#4E8C6F", "hair": "long"},
            "dung": {"skin": "fair", "outfit": "suit", "color": "#556070", "hair": "slick"},
        },
        "shots": shots_spec,
    }


def _mini_timing(n_sents=2, dur=3.0):
    sents = []
    for i in range(n_sents):
        t0 = i * dur
        sents.append({
            "i": i,
            "start": t0,
            "end": t0 + dur,
            "text": f"sentence {i} cue",
            "words": [
                {"w": "sentence", "n": "sentence", "t": t0},
                {"w": "cue", "n": "cue", "t": t0 + 1.0},
            ],
        })
    return {"duration": n_sents * dur, "sentences": sents}


class _DummyEnv:
    key = "dummy-camera"

    def mouth(self, t):
        return "closed"


def _viewport_corners(z: float, fx: float, fy: float, rot: float) -> list[tuple[float, float]]:
    """Return world coordinates of the 4 viewport corners matching engine.render._cam."""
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


class CameraSolverTests(unittest.TestCase):
    def _build_shot(self, spec, cast=None):
        story = _mini_story([spec], cast=cast)
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        return shots.build(tl.shots[0], tl, built_cast, _DummyEnv())

    def test_solver_places_single_actor_on_third_facing_focal_prop(self):
        from engine.camera import solve_actor_layout

        right_prop = [{"id": "an"}]
        pos_left, face_right = solve_actor_layout(right_prop, prop_x=1350.0, shot_index=1)[0]
        self.assertGreaterEqual(pos_left, 560.0)
        self.assertLessEqual(pos_left, 740.0)
        self.assertGreater(face_right, 0.0)
        self.assertNotIn("x", right_prop[0])
        self.assertNotIn("face", right_prop[0])

        left_prop = [{"id": "an"}]
        pos_right, face_left = solve_actor_layout(left_prop, prop_x=400.0, shot_index=0)[0]
        self.assertGreaterEqual(pos_right, 1180.0)
        self.assertLessEqual(pos_right, 1360.0)
        self.assertLess(face_left, 0.0)

    def test_solver_preserves_explicit_actor_x(self):
        from engine.camera import solve_actor_layout

        layout = solve_actor_layout([{"id": "an", "x": 510, "face": -0.5}], prop_x=1400.0, shot_index=0)
        self.assertEqual(layout, [(510.0, -0.5)])

    def test_solver_multi_actor_and_alternating_thirds(self):
        from engine.camera import solve_actor_layout

        self.assertEqual(solve_actor_layout([{"id": "an"}], shot_index=0), [(640.0, 0.55)])
        self.assertEqual(solve_actor_layout([{"id": "an"}], shot_index=1), [(1280.0, -0.55)])
        self.assertEqual(
            solve_actor_layout([{"id": "an"}, {"id": "binh"}]),
            [(620.0, 0.7), (1300.0, -0.7)],
        )
        self.assertEqual(
            solve_actor_layout([{"id": "an"}, {"id": "binh"}, {"id": "chi"}]),
            [(480.0, 0.7), (960.0, -0.7), (1440.0, -0.7)],
        )
        four = solve_actor_layout([{"id": "an"}, {"id": "binh"}, {"id": "chi"}, {"id": "dung"}])
        self.assertEqual([round(x, 1) for x, _ in four], [300.0, 740.0, 1180.0, 1620.0])

    def test_camera_angles_never_expose_black_padding_edges(self):
        from engine.camera import ANGLES, apply_angle_offset

        self.assertEqual(ANGLES, ("eye", "low", "high", "dutch", "wide_establish", "top_down"))
        for angle in ANGLES:
            for start_fx, start_fy in ((400.0, 300.0), (1500.0, 800.0), (960.0, 545.0)):
                z, fx, fy, rot = apply_angle_offset(
                    angle, 1.0, start_fx, start_fy, 0.0, shots.PADX, shots.PADY
                )
                for wx, wy in _viewport_corners(z, fx, fy, rot):
                    self.assertGreater(wx, -shots.PADX, f"{angle} corner x={wx} leaked left pad")
                    self.assertLess(wx, kit.W + shots.PADX, f"{angle} corner x={wx} leaked right pad")
                    self.assertGreater(wy, -shots.PADY, f"{angle} corner y={wy} leaked top pad")
                    self.assertLess(wy, kit.H + shots.PADY, f"{angle} corner y={wy} leaked bottom pad")

    def test_unknown_angle_raises_value_error(self):
        from engine.camera import apply_angle_offset

        with self.assertRaises(ValueError):
            apply_angle_offset("upside_down", 1.0, 960.0, 545.0, 0.0)

    def test_wide_shot_respects_angle_and_seat_anchor_not_clobbered(self):
        low_shot = self._build_shot({
            "kind": "wide",
            "set": "office",
            "time": "day",
            "s": [0],
            "angle": "low",
            "cam": {"preset": "static"},
            "chars": [{"id": "an"}],
        })
        z, fx, fy, rot = low_shot.camera(0.5)
        self.assertGreaterEqual(z, 1.12)
        self.assertLess(fy, 545.0)
        self.assertEqual(rot, 0.0)

        seated_shot = self._build_shot({
            "kind": "wide",
            "set": "post_counter",
            "time": "day",
            "s": [0],
            "props": [{"icon": "letter", "x": 1400, "at": 0}],
            "chars": [{"id": "an", "seat": "counter_back"}],
        })
        expected_x, _ = seated_shot.info["anchors"]["counter_back"]
        self.assertAlmostEqual(seated_shot.actors[0].x, expected_x, places=3)

    def test_wide_stagger_depth_and_camera_paths_apply_angle(self):
        staggered = self._build_shot({
            "kind": "wide",
            "set": "office",
            "time": "day",
            "s": [0],
            "depth": "stagger",
            "angle": "dutch",
            "cam": {"keys": [
                {"at": 0.0, "z": 1.0, "x": 960.0, "y": 545.0, "rot": 0.0},
                {"at": 1.0, "z": 1.0, "x": 960.0, "y": 545.0, "rot": 0.0},
            ]},
            "chars": [{"id": "an"}, {"id": "binh"}],
        })
        self.assertAlmostEqual(staggered.actors[0].s, 1.06, places=4)
        self.assertAlmostEqual(staggered.actors[1].s, 0.94, places=4)
        z, fx, fy, rot = staggered.camera(0.5)
        self.assertGreaterEqual(z, 1.14)
        self.assertAlmostEqual(rot, -4.2, places=3)

        follow_shot = self._build_shot({
            "kind": "wide",
            "set": "office",
            "time": "day",
            "s": [0],
            "cam": {"follow": "an", "angle": "high"},
            "chars": [{"id": "an", "x": 450}],
        })
        zf, _, fyf, _ = follow_shot.camera(0.5)
        self.assertGreaterEqual(zf, 1.12)
        self.assertGreater(fyf, 545.0)


class OTSAndPOVShotTests(unittest.TestCase):
    _CAST = {
        "lan": {"skin": "fair", "outfit": "sweater", "color": "#3F6A8A", "hair": "bun"},
        "minh": {"skin": "tan", "outfit": "suit", "color": "#C76D52", "hair": "short"},
    }

    def _build_shot(self, spec, cast=None):
        story = _mini_story([spec], cast=cast or self._CAST)
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        return shots.build(tl.shots[0], tl, built_cast, _DummyEnv())

    def test_ots_validates_distinct_valid_cast_ids(self):
        invalid_specs = [
            {"kind": "ots", "set": "cafe", "s": [0], "who": "lan", "fore_who": "lan"},
            {"kind": "ots", "set": "cafe", "s": [0], "who": "lan"},
            {"kind": "ots", "set": "cafe", "s": [0], "fore_who": "minh"},
            {"kind": "ots", "set": "cafe", "s": [0], "who": "lan", "fore_who": "ghost"},
            {"kind": "ots", "set": "cafe", "s": [0], "who": "ghost", "fore_who": "minh"},
        ]
        for bad in invalid_specs:
            with self.subTest(spec=bad):
                with self.assertRaises(SystemExit) as ctx:
                    self._build_shot(bad)
                self.assertIn("ots requires distinct valid 'who' and 'fore_who' in cast", str(ctx.exception))

        rendered = {}
        for side, expected_x, expected_face in (("left", 640, 0.58), ("right", 1280, -0.58)):
            shot = self._build_shot({
                "kind": "ots",
                "set": "cafe",
                "time": "night",
                "s": [0],
                "who": "lan",
                "fore_who": "minh",
                "side": side,
                "emotion": "smile",
                "pose": "explain",
                "fore_pose": "idle",
            })
            self.assertEqual(shot.kind, "ots")
            self.assertAlmostEqual(shot.vig, 0.62, places=3)
            self.assertAlmostEqual(shot.default_zoom(), 1.10, places=3)
            self.assertEqual(shot.layers.occluders, [])
            self.assertIsNone(shot.layers.far)
            self.assertIsNone(shot.layers.fg)
            self.assertEqual(len(shot.actors), 1)
            self.assertEqual(shot.actors[0].x, expected_x)
            self.assertEqual(shot.actors[0].y, 1230)
            self.assertAlmostEqual(shot.actors[0].s, 1.52, places=3)
            self.assertAlmostEqual(shot.actors[0].face, expected_face, places=3)

            fr = render.Frame()
            render.draw_frame(shot, fr, shot.f0 + 1, False, False)
            self.assertGreater(int(fr.buf[..., :3].sum()), 0)
            rendered[side] = fr.buf[..., :3].copy()

        self.assertGreater(int((rendered["left"] != rendered["right"]).sum()), 0)

    def test_pov_renders_with_and_without_held_prop(self):
        with self.assertRaises(SystemExit) as ctx:
            self._build_shot({
                "kind": "pov",
                "set": "street",
                "time": "day",
                "s": [0],
                "who": "unknown_actor",
            })
        self.assertIn("unknown_actor", str(ctx.exception))

        gaze_shot = self._build_shot({
            "kind": "pov",
            "set": "street",
            "time": "day",
            "s": [0],
            "chars": [{"id": "lan"}],
            "look_at": [1120, 480],
        })
        self.assertEqual(gaze_shot.kind, "pov")
        self.assertAlmostEqual(gaze_shot.vig, 0.56, places=3)
        self.assertEqual(gaze_shot.hands, "none")
        self.assertEqual(len(gaze_shot.actors), 1)
        self.assertAlmostEqual(gaze_shot.actors[0].s, 0.92, places=3)
        self.assertEqual(gaze_shot.default_focus(), ([960.0, 545.0], [1120.0, 480.0]))
        fr_gaze = render.Frame()
        render.draw_frame(gaze_shot, fr_gaze, gaze_shot.f0 + 1, False, False)
        self.assertGreater(int(fr_gaze.buf[..., :3].sum()), 0)

        prop_shot = self._build_shot({
            "kind": "pov",
            "set": "street",
            "time": "night",
            "s": [0],
            "who": "minh",
            "item": "wristwatch",
            "item_opts": {"start": "07:05", "rate": 0.0},
            "hands": "two",
        })
        self.assertEqual(prop_shot.hands, "two")
        self.assertEqual(prop_shot.layers.occluders, [])
        self.assertIsNone(prop_shot.layers.far)
        self.assertIsNone(prop_shot.layers.fg)
        fr_prop = render.Frame()
        render.draw_frame(prop_shot, fr_prop, prop_shot.f0 + 1, False, False)
        self.assertGreater(int(fr_prop.buf[..., :3].sum()), 0)

        # Fallback hand look when `who` is omitted and item/hands are active
        fallback_shot = self._build_shot({
            "kind": "pov",
            "set": "cafe",
            "time": "day",
            "s": [0],
            "item": "coffee_mug",
        })
        self.assertEqual(fallback_shot.hands, "one")
        self.assertEqual(fallback_shot.hand["suit"], "#58B89C")
        self.assertEqual(fallback_shot.layers.occluders, [])
        fr_fb = render.Frame()
        render.draw_frame(fallback_shot, fr_fb, fallback_shot.f0 + 1, False, False)
        self.assertGreater(int(fr_fb.buf[..., :3].sum()), 0)

    def test_load_custom_shots_preserves_ots_and_pov(self):
        shots.load_custom_shots(None)
        self.assertIn("ots", shots.KINDS)
        self.assertIn("pov", shots.KINDS)


class SplitAndIntegrationTests(unittest.TestCase):
    _CAST = {
        "lan": {"skin": "fair", "outfit": "sweater", "color": "#3F6A8A", "hair": "bun"},
        "minh": {"skin": "tan", "outfit": "suit", "color": "#C76D52", "hair": "short"},
    }

    def _build_shot(self, spec, cast=None):
        story = _mini_story([spec], cast=cast or self._CAST)
        story["template"] = "story"
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        return shots.build(tl.shots[0], tl, built_cast, _DummyEnv())

    def test_new_cinema_kinds_work_in_story_template_and_whip_flags(self):
        story = {
            "title": "CinemaStoryTest",
            "template": "story",
            "cast": self._CAST,
            "shots": [
                {"kind": "ots", "set": "station", "time": "day", "s": [0], "who": "lan", "fore_who": "minh"},
                {"kind": "pov", "set": "street", "time": "night", "s": [1], "who": "minh", "item": "clock"},
                {
                    "kind": "split",
                    "layout": "vertical",
                    "s": [2],
                    "left": {"set": "station", "time": "day", "who": "lan", "tag": "GA TAU"},
                    "right": {"set": "home", "time": "night", "who": "minh", "tag": "NHA"},
                },
            ],
        }
        tl = Timeline(story, _mini_timing(3, 3.0))
        discouraged = [w for w in tl.warn if "discouraged in template 'story'" in w]
        self.assertEqual(discouraged, [])

        whips = render.whip_flags(tl)
        self.assertEqual(len(whips), 3)
        self.assertTrue(whips[0])

        shots.load_custom_shots(None)
        self.assertIn("split", shots.KINDS)
        self.assertIn("split", shots._BASE_KINDS)

        rendered = {}
        for layout in ("vertical", "diagonal", "horizontal"):
            panel_a = {"set": "station", "time": "day", "who": "lan", "tag": "LEFT", "props": [{"icon": "clock", "at": 0}]}
            panel_b = {"set": "home", "time": "night", "who": "minh", "tag": "RIGHT"}
            spec = {
                "kind": "split",
                "layout": layout,
                "s": [0],
                "left": panel_a,
                "right": panel_b,
            }
            if layout == "horizontal":
                spec = {"kind": "split", "layout": "horizontal", "s": [0], "top": panel_a, "bottom": panel_b}
            shot = self._build_shot(spec)
            self.assertEqual(shot.kind, "split")
            self.assertAlmostEqual(shot.vig, 0.52, places=3)
            self.assertFalse(shot.dark_ok)
            self.assertFalse(shot.light_on())
            self.assertAlmostEqual(shot.default_zoom(), 1.04, places=3)
            self.assertEqual(len(shot.actors), 2)

            fr = render.Frame()
            render.draw_frame(shot, fr, shot.f0 + 1, False, False)
            self.assertGreater(int(fr.buf[..., :3].sum()), 0)
            rendered[layout] = fr.buf[..., :3].copy()

        self.assertGreater(int((rendered["vertical"] != rendered["diagonal"]).sum()), 0)
        self.assertGreater(int((rendered["vertical"] != rendered["horizontal"]).sum()), 0)

    def test_load_project_validates_fore_who_and_split_panel_cast_ids(self):
        timing = _mini_timing(1, 3.0)
        bad_stories = [
            {
                "title": "BadOTS",
                "template": "story",
                "cast": self._CAST,
                "shots": [{"kind": "ots", "set": "cafe", "s": [0], "who": "lan", "fore_who": "ghost"}],
            },
            {
                "title": "BadSplitWho",
                "template": "story",
                "cast": self._CAST,
                "shots": [{
                    "kind": "split",
                    "s": [0],
                    "left": {"set": "office", "who": "ghost"},
                    "right": {"set": "home", "who": "minh"},
                }],
            },
            {
                "title": "BadSplitChars",
                "template": "story",
                "cast": self._CAST,
                "shots": [{
                    "kind": "split",
                    "layout": "horizontal",
                    "s": [0],
                    "top": {"set": "office", "who": "lan"},
                    "bottom": {"set": "home", "chars": [{"id": "ghost"}]},
                }],
            },
        ]
        for idx, story in enumerate(bad_stories):
            with self.subTest(case=idx):
                with tempfile.TemporaryDirectory() as tmp:
                    with open(os.path.join(tmp, "story.json"), "w", encoding="utf-8") as f:
                        json.dump(story, f)
                    with open(os.path.join(tmp, "timing.json"), "w", encoding="utf-8") as f:
                        json.dump(timing, f)
                    with self.assertRaises(SystemExit) as ctx:
                        render.load_project(tmp)
                    self.assertIn("ghost", str(ctx.exception))

    def test_check_framing_variety_warns_on_four_identical_set_angle_shots(self):
        four_same = _mini_story([
            {"kind": "wide", "set": "office", "angle": "eye", "s": [0], "chars": [{"id": "an"}]},
            {"kind": "medium", "set": "office", "angle": "eye", "s": [1], "who": "an"},
            {"kind": "closeup", "set": "office", "angle": "eye", "s": [2], "who": "an"},
            {"kind": "wide", "set": "office", "angle": "eye", "s": [3], "chars": [{"id": "an"}]},
        ])
        tl_bad = Timeline(four_same, _mini_timing(4, 2.5))
        variety_warns = [w for w in tl_bad.warn if "four consecutive shots share identical set 'office' and angle 'eye'" in w]
        self.assertTrue(variety_warns, f"Expected framing variety warning, got: {tl_bad.warn}")

        varied_angle = _mini_story([
            {"kind": "wide", "set": "office", "angle": "eye", "s": [0], "chars": [{"id": "an"}]},
            {"kind": "medium", "set": "office", "angle": "low", "s": [1], "who": "an"},
            {"kind": "closeup", "set": "office", "angle": "eye", "s": [2], "who": "an"},
            {"kind": "wide", "set": "office", "angle": "eye", "s": [3], "chars": [{"id": "an"}]},
        ])
        tl_angle_ok = Timeline(varied_angle, _mini_timing(4, 2.5))
        self.assertEqual([w for w in tl_angle_ok.warn if "four consecutive shots share identical set" in w], [])

        varied_ots = _mini_story([
            {"kind": "wide", "set": "office", "angle": "eye", "s": [0], "chars": [{"id": "an"}]},
            {"kind": "ots", "set": "office", "angle": "eye", "s": [1], "who": "an", "fore_who": "binh"},
            {"kind": "closeup", "set": "office", "angle": "eye", "s": [2], "who": "an"},
            {"kind": "wide", "set": "office", "angle": "eye", "s": [3], "chars": [{"id": "an"}]},
        ])
        tl_ots_ok = Timeline(varied_ots, _mini_timing(4, 2.5))
        self.assertEqual([w for w in tl_ots_ok.warn if "four consecutive shots share identical set" in w], [])

    def test_pov_item_opts_rot_override_safe(self):
        shot = self._build_shot({
            "kind": "pov",
            "set": "street",
            "time": "day",
            "s": [0],
            "who": "minh",
            "item": "wristwatch",
            "item_opts": {"start": "08:15", "rate": 0.0, "rot": 15},
        })
        fr = render.Frame()
        render.draw_frame(shot, fr, shot.f0 + 1, False, False)
        self.assertGreater(int(fr.buf[..., :3].sum()), 0)


if __name__ == "__main__":
    unittest.main()
