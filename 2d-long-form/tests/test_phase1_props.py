import os
import tempfile
import unittest

import numpy as np
import skia

from engine import assets


class Phase1PropsTests(unittest.TestCase):
    def test_svg_without_width_height_renders_nonzero_pixels(self):
        svg_bytes = (
            b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
            b'<rect x="20" y="20" width="160" height="160" fill="#E8485A"/>'
            b"</svg>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            props_dir = os.path.join(tmp, "assets", "props")
            os.makedirs(props_dir, exist_ok=True)
            svg_path = os.path.join(props_dir, "box_prop.svg")
            with open(svg_path, "wb") as f:
                f.write(svg_bytes)

            kind, resolved = assets.resolve_prop_source("box_prop", tmp)
            self.assertEqual(kind, "project_svg")
            self.assertEqual(resolved, svg_path)

            img1 = assets.load_raster_prop(kind, resolved, target_px=360)
            img2 = assets.load_raster_prop(kind, resolved, target_px=360)
            self.assertIsInstance(img1, skia.Image)
            self.assertEqual(img1.width(), 384)
            self.assertEqual(img1.height(), 384)
            self.assertIs(img1, img2)

            arr = np.asarray(img1.toarray())
            self.assertGreater(int(arr[..., 3].max()), 0)
            self.assertGreater(int(arr[..., :3].sum()), 0)

    def test_prop_name_rejects_path_traversal(self):
        for bad in ("../secret", "sub/item", "..\\secret", "", "BadName", "a b"):
            with self.subTest(name=bad):
                with self.assertRaises(ValueError):
                    assets.resolve_prop_source(bad, None)

    def test_project_assets_digest_changes_on_svg_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            props_dir = os.path.join(tmp, "assets", "props")
            os.makedirs(props_dir, exist_ok=True)
            badge = os.path.join(props_dir, "badge.svg")
            with open(badge, "wb") as f:
                f.write(b'<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="40" fill="#123456"/></svg>')

            d1 = assets.project_assets_digest(tmp)
            d1_again = assets.project_assets_digest(tmp)
            self.assertEqual(len(d1), 16)
            self.assertRegex(d1, r"^[0-9a-f]{16}$")
            self.assertEqual(d1, d1_again)

            with open(badge, "wb") as f:
                f.write(b'<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="40" fill="#654321"/></svg>')

            d2 = assets.project_assets_digest(tmp)
            self.assertNotEqual(d1, d2)

    def test_resolve_priority_and_legacy_fallback(self):
        self.assertEqual(assets.resolve_prop_source("bulb", None), ("legacy", "bulb"))
        self.assertEqual(assets.resolve_prop_source("nonexistent_xyz", None), ("missing", None))

        with tempfile.TemporaryDirectory() as tmp:
            props_dir = os.path.join(tmp, "assets", "props")
            os.makedirs(props_dir, exist_ok=True)
            png_path = os.path.join(props_dir, "sprite_icon.png")

            surf = skia.Surface(64, 64)
            surf.getCanvas().clear(skia.Color(40, 180, 90, 255))
            surf.makeImageSnapshot().save(png_path, skia.kPNG)

            kind, resolved = assets.resolve_prop_source("sprite_icon", tmp)
            self.assertEqual(kind, "project_png")
            self.assertEqual(resolved, png_path)

            img1 = assets.load_raster_prop(kind, resolved, target_px=360)
            img2 = assets.load_raster_prop(kind, resolved, target_px=768)
            self.assertIsInstance(img1, skia.Image)
            self.assertEqual(img1.width(), 64)
            self.assertEqual(img1.height(), 64)
            self.assertIs(img1, img2)

            # Project SVG takes priority over project PNG and legacy icons
            bulb_svg = os.path.join(props_dir, "bulb.svg")
            with open(bulb_svg, "wb") as f:
                f.write(b'<svg viewBox="0 0 100 100"><rect width="100" height="100" fill="#FFD447"/></svg>')
            self.assertEqual(assets.resolve_prop_source("bulb", tmp), ("project_svg", bulb_svg))

    def test_load_raster_prop_rejects_non_raster_kinds(self):
        for kind, path in (("missing", None), ("legacy", "bulb"), ("smart", "clock")):
            with self.subTest(kind=kind, path=path):
                with self.assertRaises(ValueError):
                    assets.load_raster_prop(kind, path)


class SmartPropTests(unittest.TestCase):
    def _render_prop(self, name, t=0.0, s=0.8, rot=0, project_dir=None, size=320, **opts):
        from engine.props import draw_prop

        surf = skia.Surface(size, size)
        c = surf.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        draw_prop(c, name, size / 2, size / 2, s, t, rot=rot, project_dir=project_dir, **opts)
        return np.asarray(surf.makeImageSnapshot().toarray())

    def test_smart_clock_frozen_and_malformed_time_safe(self):
        from engine.smart_props import parse_clock_minutes

        self.assertEqual(parse_clock_minutes("07:30"), 450.0)
        self.assertEqual(parse_clock_minutes("bad-input"), 420.0)
        self.assertEqual(parse_clock_minutes(None), 420.0)
        self.assertEqual(parse_clock_minutes("25:99"), 420.0)
        self.assertEqual(parse_clock_minutes("7:30 PM"), 1170.0)
        self.assertEqual(parse_clock_minutes("12:00 AM"), 0.0)
        self.assertEqual(parse_clock_minutes("12:00 PM"), 720.0)

        a0 = self._render_prop("clock", t=0.0, start="07:00", rate=0.0)
        a1 = self._render_prop("clock", t=9.5, start="07:00", rate=0.0)
        self.assertGreater(int(a0[..., 3].max()), 0)
        self.assertTrue(np.array_equal(a0, a1))

    def test_smart_clock_rate_differs_from_normal(self):
        slow = self._render_prop("clock", t=10.0, start="07:00", speed_min_per_sec=1.0, rate=0.9)
        norm = self._render_prop("clock", t=10.0, start="07:00", speed_min_per_sec=1.0, rate=1.0)
        self.assertGreater(int(slow[..., 3].max()), 0)
        self.assertGreater(int(norm[..., 3].max()), 0)
        self.assertFalse(np.array_equal(slow, norm))

        # All 4 clock styles render cleanly
        for style in ("wall", "wrist", "pocket", "digital"):
            with self.subTest(style=style):
                arr = self._render_prop("clock", t=3.0, start="08:15", style=style)
                self.assertGreater(int(arr[..., 3].max()), 0)

    def test_smart_mug_and_screen_and_vehicle_render(self):
        mug_arr = self._render_prop("mug", t=1.5, tilt_deg=40, fill=0.7)
        self.assertGreater(int(mug_arr[..., 3].max()), 0)
        self.assertGreater(int(mug_arr[..., :3].sum()), 0)

        screen_arr = self._render_prop(
            "screen",
            t=0.5,
            device="phone",
            title="THÔNG BÁO",
            lines=["Trễ 10 phút"],
        )
        self.assertGreater(int(screen_arr[..., 3].max()), 0)
        self.assertGreater(int(screen_arr[..., :3].sum()), 0)

        for device in ("phone", "laptop", "monitor", "board"):
            with self.subTest(device=device):
                arr = self._render_prop("screen", t=0.0, device=device, title="Tiêu đề", lines=["Dòng 1", "Dòng 2"])
                self.assertGreater(int(arr[..., 3].max()), 0)

        veh_t0 = self._render_prop("vehicle", t=0.0, vehicle_kind="bus", slope_deg=15, speed=2.0)
        veh_t1 = self._render_prop("vehicle", t=1.2, vehicle_kind="bus", slope_deg=15, speed=2.0)
        self.assertGreater(int(veh_t0[..., 3].max()), 0)
        self.assertFalse(np.array_equal(veh_t0, veh_t1))

        for vkind in ("bus", "car", "cart", "bicycle"):
            with self.subTest(vehicle_kind=vkind):
                arr = self._render_prop("vehicle", t=0.5, vehicle_kind=vkind, slope_deg=8, speed=1.5)
                self.assertGreater(int(arr[..., 3].max()), 0)

    def test_core_svg_pack_renders_all_starter_props(self):
        starter_names = (
            "coffee_mug",
            "pocket_watch",
            "wristwatch",
            "shopping_cart",
            "umbrella",
            "suitcase",
            "bowl_noodles",
            "train_ticket",
            "eyeglasses",
            "medicine_bottle",
        )
        for name in starter_names:
            with self.subTest(name=name):
                kind, path = assets.resolve_prop_source(name, None)
                self.assertEqual(kind, "core_svg")
                self.assertIsNotNone(path)
                arr = self._render_prop(name, t=0.0, s=0.8)
                self.assertGreater(int(arr[..., 3].max()), 0)
                self.assertGreater(int(arr[..., :3].sum()), 0)

    def test_missing_prop_draws_diagnostic_badge_without_raising(self):
        from engine.props import draw_prop

        surf = skia.Surface(320, 320)
        c = surf.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        draw_prop(c, "nonexistent_prop_xyz", 160, 160, 0.8, 0.0)
        arr = np.asarray(surf.makeImageSnapshot().toarray())
        self.assertGreater(int(arr[..., 3].max()), 0)
        self.assertGreater(int(arr[..., :3].sum()), 0)

        with self.assertRaises(ValueError):
            draw_prop(c, "../evil", 160, 160, 0.8, 0.0)

    def test_routing_priority_project_and_stateful_overrides(self):
        # Stateful key routes coffee_mug to smart_mug instead of static core_svg
        static_mug = self._render_prop("coffee_mug", t=0.0)
        tilted_mug = self._render_prop("coffee_mug", t=0.0, tilt_deg=42, fill=0.6)
        self.assertFalse(np.array_equal(static_mug, tilted_mug))

        # Project SVG overrides everything (even smart props with stateful keys)
        with tempfile.TemporaryDirectory() as tmp:
            props_dir = os.path.join(tmp, "assets", "props")
            os.makedirs(props_dir, exist_ok=True)
            override_svg = os.path.join(props_dir, "clock.svg")
            with open(override_svg, "wb") as f:
                f.write(
                    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300">'
                    b'<rect x="30" y="30" width="240" height="240" fill="#11CC66"/>'
                    b"</svg>"
                )
            proj_arr = self._render_prop("clock", t=0.0, project_dir=tmp, start="07:00", rate=1.0)
            smart_arr = self._render_prop("clock", t=0.0, project_dir=None, start="07:00", rate=1.0)
            self.assertFalse(np.array_equal(proj_arr, smart_arr))


class PropAuditAndCacheTests(unittest.TestCase):
    def _sample_timing(self, text="Chiếc ấm đun nước sôi trên bếp."):
        return {
            "duration": 3.0,
            "sentences": [
                {
                    "i": 0,
                    "text": text,
                    "start": 0.0,
                    "end": 2.5,
                    "words": [{"w": "test", "n": "test", "t": 0.0}],
                }
            ],
        }

    def test_unknown_prop_emits_plan_warning_and_diagnostic_badge(self):
        from engine.timeline import Timeline

        story = {
            "template": "essay",
            "cast": {},
            "shots": [
                {
                    "kind": "wide",
                    "s": [0],
                    "set": "home",
                    "props": [{"icon": "nonexistent_ufo_xyz", "x": 960, "y": 540}],
                }
            ],
        }
        tl = Timeline(story, self._sample_timing())
        self.assertTrue(
            any("nonexistent_ufo_xyz" in w and "unknown prop" in w for w in tl.warn),
            f"Expected unknown prop warning for nonexistent_ufo_xyz, got: {tl.warn}",
        )

        with tempfile.TemporaryDirectory() as td:
            import json
            with open(os.path.join(td, "story.json"), "w", encoding="utf-8") as f:
                json.dump(story, f)
            sheet_path = assets.render_props_sheet(td)
            self.assertTrue(os.path.isfile(sheet_path))
            self.assertGreater(os.path.getsize(sheet_path), 0)

    def test_editing_project_svg_changes_seg_hash_and_renders_props_sheet(self):
        import json
        from engine import render as R

        class _FakeEnv:
            key = "fake-env"

            def mouth(self, t):
                return "closed"

        with tempfile.TemporaryDirectory() as td:
            props_dir = os.path.join(td, "assets", "props")
            os.makedirs(props_dir, exist_ok=True)
            kettle_svg = os.path.join(props_dir, "kettle.svg")
            with open(kettle_svg, "wb") as f:
                f.write(
                    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                    b'<circle cx="100" cy="110" r="60" fill="#B8483A"/>'
                    b"</svg>"
                )
            story = {
                "template": "essay",
                "cast": {},
                "shots": [
                    {
                        "kind": "wide",
                        "s": [0],
                        "set": "home",
                        "props": [{"icon": "kettle", "x": 800, "y": 600}],
                    }
                ],
            }
            timing = self._sample_timing("Ấm nước reo trên bếp.")
            with open(os.path.join(td, "story.json"), "w", encoding="utf-8") as f:
                json.dump(story, f, ensure_ascii=False)
            with open(os.path.join(td, "timing.json"), "w", encoding="utf-8") as f:
                json.dump(timing, f, ensure_ascii=False)

            sheet_path = assets.render_props_sheet(td)
            self.assertEqual(sheet_path, os.path.join(td, "work", "props_sheet.jpg"))
            self.assertTrue(os.path.isfile(sheet_path))
            img = skia.Image.open(sheet_path)
            self.assertIsNotNone(img)
            self.assertGreater(img.width(), 0)
            self.assertGreater(img.height(), 0)

            s1, tl1, cast1 = R.load_project(td)
            self.assertFalse(any("kettle" in w for w in tl1.warn))
            R._G.update(P=td, story=s1, tl=tl1, cast=cast1, env=_FakeEnv())
            h1 = R.seg_hash(tl1, 0, [False])

            with open(kettle_svg, "wb") as f:
                f.write(
                    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                    b'<circle cx="100" cy="110" r="60" fill="#2A7B9B"/>'
                    b"</svg>"
                )

            s2, tl2, cast2 = R.load_project(td)
            R._G.update(P=td, story=s2, tl=tl2, cast=cast2, env=_FakeEnv())
            h2 = R.seg_hash(tl2, 0, [False])
            self.assertNotEqual(h1, h2)

    def test_legacy_insert_internal_items_do_not_trigger_false_missing_warnings(self):
        from engine.timeline import Timeline

        story = {
            "template": "story",
            "cast": {},
            "shots": [
                {"kind": "insert", "s": [0], "action": "drawer_pull", "item": "photo"},
            ],
        }
        tl = Timeline(story, self._sample_timing("Anh kéo ngăn kéo ra."))
        self.assertFalse(
            any("unknown prop" in w for w in tl.warn),
            f"Unexpected unknown prop warning: {tl.warn}",
        )

    def test_empty_story_renders_informational_props_sheet(self):
        import json

        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "story.json"), "w", encoding="utf-8") as f:
                json.dump({"template": "essay", "cast": {}, "shots": [{"kind": "title", "text": "Intro"}]}, f)
            out = assets.render_props_sheet(td)
            self.assertTrue(os.path.isfile(out))
            img = skia.Image.open(out)
            self.assertIsNotNone(img)
            self.assertEqual((img.width(), img.height()), (440, 360))

    def test_collect_story_props_and_project_dir_propagation(self):
        from engine import fx, shots as SH
        from engine.kit import make_look, np_surface
        from engine.timeline import Timeline

        class _FakeEnv:
            key = "fake"

            def mouth(self, t):
                return "closed"

        story = {
            "template": "explainer",
            "cast": {"an": {"skin": "fair", "outfit": "sweater", "color": "#3F6A8A", "hair": "short"}},
            "shots": [
                {
                    "kind": "wide",
                    "s": [0],
                    "set": "home",
                    "chars": [{"id": "an", "x": 600}],
                    "props": [{"icon": "custom_gem", "x": 1200, "y": 540}],
                    "bubble": {"who": "an", "icon": "custom_gem"},
                },
                {
                    "kind": "counter",
                    "s": [0],
                    "icon": "custom_gem",
                    "value": {"to": 10},
                    "compare": {"text": "vs", "icon": "custom_gem"},
                },
                {
                    "kind": "icon",
                    "s": [0],
                    "icons": [{"name": "custom_gem"}],
                },
                {
                    "kind": "pov",
                    "s": [0],
                    "left_item": "missing_left_xyz",
                    "right_item": "missing_right_xyz",
                },
            ],
        }
        collected = assets.collect_story_props(story, self._sample_timing("Một viên ngọc."))
        names = [e["name"] for e in collected]
        self.assertEqual(names, ["custom_gem", "missing_left_xyz", "missing_right_xyz"])
        self.assertEqual(collected[0]["shots"], [0, 1, 2])
        self.assertEqual(collected[0]["context"], "Một viên ngọc.")

        with tempfile.TemporaryDirectory() as td:
            props_dir = os.path.join(td, "assets", "props")
            os.makedirs(props_dir, exist_ok=True)
            with open(os.path.join(props_dir, "custom_gem.svg"), "wb") as f:
                f.write(
                    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
                    b'<polygon points="100,20 180,100 100,180 20,100" fill="#00D4AA"/>'
                    b"</svg>"
                )
            tl = Timeline(story, self._sample_timing(), project_dir=td)
            self.assertFalse(any("custom_gem" in w for w in tl.warn))
            self.assertTrue(any("missing_left_xyz" in w for w in tl.warn))
            self.assertTrue(any("missing_right_xyz" in w for w in tl.warn))

            cast = {"an": make_look(story["cast"]["an"])}
            env = _FakeEnv()
            for idx in (0, 1, 2):
                sh = SH.build(tl.shots[idx], tl, cast, env)
                buf, surf = np_surface(480, 270)
                sh.world(surf.getCanvas(), 0.8)
                sh.over(surf.getCanvas(), 0.8)
                self.assertTrue(buf[..., :3].any())

            buf, surf = np_surface(320, 320)
            fx.bubble(surf.getCanvas(), 160, 160, 220, 180, 0.5, icon="custom_gem", tail=(160, 280), t=0.5, project_dir=td)
            self.assertTrue(buf[..., :3].any())


if __name__ == "__main__":
    unittest.main()
