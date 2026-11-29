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


if __name__ == "__main__":
    unittest.main()
