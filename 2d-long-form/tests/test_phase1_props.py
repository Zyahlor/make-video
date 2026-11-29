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


if __name__ == "__main__":
    unittest.main()
