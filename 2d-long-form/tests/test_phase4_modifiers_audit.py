import math
import unittest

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
            self.assertEqual(render.VERSION, "rm10-modifiers")
            render._G.update(story=story, tl=tl, cast=built_cast, env=_DummyEnv(), custom_digest="", assets_digest="")
            whips = render.whip_flags(tl)
            h1 = render.seg_hash(tl, 1, whips)
            render._G["story"] = dict(story, modifiers={"weather": "snow"})
            h2 = render.seg_hash(tl, 1, whips)
            self.assertNotEqual(h1, h2)
        finally:
            render._G.clear()
            render._G.update(orig_g)


if __name__ == "__main__":
    unittest.main()
