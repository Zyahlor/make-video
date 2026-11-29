import unittest
from unittest import mock
import numpy as np
import skia

from engine import kit, shots, render
from engine.timeline import Timeline


def _mini_story(shots_spec, cast=None):
    return {
        "title": "LayerDepthTest",
        "template": "essay",
        "cast": cast or {
            "barista": {"skin": "fair", "outfit": "tshirt", "color": "#D62828", "hair": "short"},
            "customer": {"skin": "light", "outfit": "tshirt", "color": "#D62828", "hair": "bun"},
        },
        "shots": shots_spec,
    }


def _mini_timing(n_sents=2, dur=3.0):
    sents = []
    for i in range(n_sents):
        t0 = i * dur
        sents.append({
            "i": i, "start": t0, "end": t0 + dur, "text": f"sentence {i} cue",
            "words": [
                {"w": "sentence", "n": "sentence", "t": t0},
                {"w": "cue", "n": "cue", "t": t0 + 1.0},
            ],
        })
    return {"duration": n_sents * dur, "sentences": sents}


class _DummyEnv:
    key = "dummy-layers"

    def mouth(self, t):
        return "closed"


def _rgb_at(buf: np.ndarray, x: int, y: int) -> tuple[int, int, int]:
    """Read (R, G, B) at design-space pixel (x, y) accounting for OS scale and BGR order."""
    px = int(round(x * (buf.shape[1] / kit.W)))
    py = int(round(y * (buf.shape[0] / kit.H)))
    pix = buf[py, px]
    if kit.BGR:
        return int(pix[2]), int(pix[1]), int(pix[0])
    return int(pix[0]), int(pix[1]), int(pix[2])


def _rgb_patch(buf: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
    """Return HxWx3 RGB slice in design-space coordinates."""
    sx = buf.shape[1] / kit.W
    sy = buf.shape[0] / kit.H
    patch = buf[int(y0 * sy):int(y1 * sy), int(x0 * sx):int(x1 * sx), :3]
    return patch[..., ::-1] if kit.BGR else patch


class SceneLayerTests(unittest.TestCase):
    def _build_shot(self, spec, cast=None):
        story = _mini_story([spec], cast=cast)
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        env = _DummyEnv()
        return shots.build(tl.shots[0], tl, built_cast, env)

    def test_legacy_minimal_set_allocates_only_mid_layer(self):
        from engine import layers as layers_mod

        calls = []
        orig_np_surface = layers_mod.np_surface

        def _counting_surface(*args, **kwargs):
            calls.append((args, kwargs))
            return orig_np_surface(*args, **kwargs)

        with mock.patch.object(layers_mod, "np_surface", side_effect=_counting_surface):
            shot = self._build_shot({
                "kind": "wide",
                "set": "void",
                "time": "day",
                "s": [0],
                "chars": [{"id": "customer", "x": 960}],
            })

        self.assertIsNotNone(shot.layers)
        self.assertIsNone(shot.layers.far)
        self.assertIsNone(shot.layers.fg)
        self.assertEqual(shot.layers.occluders, [])
        self.assertIsNotNone(shot.layers.mid)
        self.assertIs(shot.bg, shot.layers.mid)
        self.assertEqual(len(calls), 1, "Legacy set must allocate only the mid surface in build_scene_layers")

    def test_legacy_build_bg_override_returning_none_still_populates_info(self):
        story = _mini_story([{"kind": "wide", "set": "void", "time": "day", "s": [0], "chars": []}])
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}

        class _LegacySubShot(shots.Shot):
            def build_bg(self, c):
                c.drawRect(skia.Rect(0, 0, kit.W, kit.H), kit.fp("#223344"))
                self.info = {"floor": 990, "ambient": None, "lights": [], "bulbs": [], "custom_flag": True}
                # Explicitly returns None like all legacy subclasses

        sh = _LegacySubShot(tl.shots[0], tl, built_cast, _DummyEnv())
        sh.prepare()
        self.assertTrue(sh.info.get("custom_flag"))
        self.assertIsNotNone(sh.layers)
        self.assertIsNone(sh.layers.far)
        self.assertIs(sh.bg, sh.layers.mid)

    def test_behind_seats_default_layer_and_explicit_override(self):
        from engine.layers import BEHIND_SEATS, actor_sort_y, is_behind_seat

        self.assertTrue(
            frozenset((
                "counter_back", "barista", "desk_back", "table_back", "booth_back",
                "bench_back", "sofa_back", "bed_back", "stall_left_back", "stall_right_back",
            )).issubset(BEHIND_SEATS)
        )
        self.assertTrue(is_behind_seat("barista"))
        self.assertTrue(is_behind_seat("custom_podium_back"))
        self.assertFalse(is_behind_seat(None))
        self.assertFalse(is_behind_seat("sofa"))
        shot = self._build_shot({
            "kind": "wide",
            "set": "void",
            "time": "day",
            "s": [0],
            "chars": [
                {"id": "barista", "x": 600, "y": 1000, "seat": "barista"},
                {"id": "customer", "x": 1200, "y": 1000, "seat": "barista", "layer": "fore"},
            ],
        })
        a_behind, a_fore = shot.actors
        self.assertEqual(a_behind.layer, "behind")
        self.assertEqual(a_fore.layer, "fore")
        self.assertAlmostEqual(actor_sort_y(a_behind), 780.0)
        self.assertAlmostEqual(actor_sort_y(a_fore), 1220.0)

    def test_z_occluder_hides_barista_legs_but_not_customer(self):
        def _test_counter_set(c, o):
            c.drawRect(skia.Rect(-500, -300, kit.W + 500, kit.H + 300), kit.fp("#182030"))

            def _draw_counter(oc):
                oc.drawRect(skia.Rect(150, 760, 1770, 1020), kit.fp("#00FF00"))

            return {
                "floor": 1010,
                "ambient": None,
                "lights": [],
                "bulbs": [],
                "occluders": [(960.0, _draw_counter)],
            }

        with mock.patch.dict(shots.SETS, {"_test_counter": _test_counter_set}):
            shot = self._build_shot({
                "kind": "wide",
                "set": "_test_counter",
                "time": "day",
                "s": [0],
                "chars": [
                    {"id": "barista", "x": 600, "y": 1010, "layer": "behind", "pose": "idle"},
                    {"id": "customer", "x": 1320, "y": 1010, "layer": "mid", "pose": "idle"},
                ],
            })

        buf, surf = kit.np_surface(kit.W, kit.H)
        c = surf.getCanvas()
        c.clear(kit.C((0, 0, 0)))
        shot.world(c, shot.t0 + 0.5)

        # Behind-actor lower torso at (600, 820) must be occluded by bright green counter (#00FF00)
        r_b, g_b, b_b = _rgb_at(buf, 600, 820)
        self.assertGreater(g_b, 220, f"Expected green counter over behind-actor torso, got {(r_b, g_b, b_b)}")
        self.assertLess(r_b, 30, f"Expected behind-actor red torso hidden by counter, got {(r_b, g_b, b_b)}")

        # Behind-actor head at (600, 580) is above counter (y < 760) and should NOT be green or bg-only
        r_bh, g_bh, b_bh = _rgb_at(buf, 600, 580)
        self.assertGreater(r_bh, 140, f"Expected behind-actor head visible above counter, got {(r_bh, g_bh, b_bh)}")

        # Mid/front-actor lower torso at (1320, 820) must draw ON TOP of green counter (red suit)
        r_f, g_f, b_f = _rgb_at(buf, 1320, 820)
        self.assertGreater(r_f, 160, f"Expected front-actor red torso over green counter, got {(r_f, g_f, b_f)}")
        self.assertLess(g_f, 90, f"Expected front-actor to cover green counter, got {(r_f, g_f, b_f)}")

    def test_night_mask_darkens_occluders_consistently(self):
        def _test_night_occ_set(c, o):
            c.drawRect(skia.Rect(-500, -300, kit.W + 500, kit.H + 300), kit.fp("#202840"))

            def _draw_white_occ(oc):
                oc.drawRect(skia.Rect(140, 220, 520, 620), kit.fp("#FFFFFF"))

            return {
                "floor": 1010,
                "ambient": "#4C5CA0",
                "lights": [],
                "bulbs": [],
                "occluders": [(950.0, _draw_white_occ)],
            }

        with mock.patch.dict(shots.SETS, {"_test_night_occ": _test_night_occ_set}):
            shot = self._build_shot({
                "kind": "wide",
                "set": "_test_night_occ",
                "time": "night",
                "cam": "static",
                "s": [0],
                "chars": [{"id": "customer", "x": 1580, "y": 1010}],
            })

        fr = render.Frame()
        render.draw_frame(shot, fr, shot.f0 + 10, False, False)

        # Sample center of white occluder patch well outside the customer's light pool on the right
        patch = _rgb_patch(fr.buf, 220, 320, 440, 520)
        mean_rgb = patch.mean(axis=(0, 1))
        mean_luma = float(0.2126 * mean_rgb[0] + 0.7152 * mean_rgb[1] + 0.0722 * mean_rgb[2])
        self.assertLess(mean_luma, 200.0, f"Night mask should darken white occluder below 200, got luma={mean_luma:.1f} rgb={mean_rgb}")
        self.assertGreater(mean_luma, 25.0, f"White occluder should still be visible under night mask, got luma={mean_luma:.1f}")

    def test_far_layer_parallax_shifts_with_camera_offset(self):
        def _test_parallax_set(c, o):
            # Mid layer leaves a transparent window opening from y=100..500 so far layer shows through
            c.drawRect(skia.Rect(-500, 500, kit.W + 500, kit.H + 300), kit.fp("#242424"))

            def _draw_far(fc):
                fc.drawRect(skia.Rect(-500, -300, kit.W + 500, kit.H + 300), kit.fp("#101428"))
                fc.drawRect(skia.Rect(900, 120, 960, 460), kit.fp("#FF2020"))

            def _draw_fg(fgc):
                fgc.drawRect(skia.Rect(900, 620, 960, 920), kit.fp("#2040FF"))

            return {
                "floor": 1010,
                "ambient": None,
                "lights": [],
                "bulbs": [],
                "far_fn": _draw_far,
                "fg_fn": _draw_fg,
                "signs": [(100.0, 200.0, 300.0, 260.0)],
            }

        with mock.patch.dict(shots.SETS, {"_test_parallax": _test_parallax_set}):
            shot = self._build_shot({
                "kind": "wide",
                "set": "_test_parallax",
                "time": "day",
                "s": [0],
                "chars": [],
            })

        self.assertIsNotNone(shot.layers.far)
        self.assertIsNotNone(shot.layers.fg)
        self.assertEqual(shot.layers.signs, [(100.0, 200.0, 300.0, 260.0)])

        def _render_world_and_find_x(cam_dx: float, y_band: tuple[int, int], channel: str) -> float:
            shot._cam_offset = (cam_dx, 0.0)
            buf, surf = kit.np_surface(kit.W, kit.H)
            c = surf.getCanvas()
            c.clear(kit.C((0, 0, 0)))
            shot.world(c, shot.t0 + 0.5)
            rgb = _rgb_patch(buf, 0, y_band[0], kit.W, y_band[1])
            if channel == "red":
                mask = (rgb[..., 0] > 200) & (rgb[..., 1] < 80) & (rgb[..., 2] < 80)
            else:
                mask = (rgb[..., 2] > 200) & (rgb[..., 0] < 80) & (rgb[..., 1] < 100)
            xs = np.where(mask)[1]
            self.assertGreater(len(xs), 100, f"Marker {channel} not found in band {y_band}")
            return float(xs.mean())

        far_x0 = _render_world_and_find_x(0.0, (140, 440), "red")
        far_x1 = _render_world_and_find_x(200.0, (140, 440), "red")
        self.assertAlmostEqual(far_x1 - far_x0, 200.0 * 0.18, delta=1.5)

        fg_x0 = _render_world_and_find_x(0.0, (640, 900), "blue")
        fg_x1 = _render_world_and_find_x(200.0, (640, 900), "blue")
        self.assertAlmostEqual(fg_x1 - fg_x0, -200.0 * 0.12, delta=1.5)

    def test_draw_frame_sets_cam_offset_and_wide_crowd_sorts_with_occluders(self):
        def _test_crowd_occ(c, o):
            c.drawRect(skia.Rect(-500, -300, kit.W + 500, kit.H + 300), kit.fp("#223044"))

            def _occ1(oc):
                oc.drawRect(skia.Rect(200, 820, 600, 1020), kit.fp("#448844"))

            def _occ2(oc):
                oc.drawRect(skia.Rect(1200, 820, 1600, 1020), kit.fp("#448888"))

            return {
                "floor": 1010,
                "ambient": None,
                "lights": [],
                "bulbs": [],
                # Deliberately unsorted + equal z_y tie to verify sorting safety
                "occluders": [(960.0, _occ2), (960.0, _occ1)],
            }

        with mock.patch.dict(shots.SETS, {"_test_crowd_occ": _test_crowd_occ}):
            shot = self._build_shot({
                "kind": "wide",
                "set": "_test_crowd_occ",
                "time": "day",
                "cam": "pan_right",
                "crowd": {"count": 4, "seed": 1},
                "s": [0],
                "chars": [
                    {"id": "barista", "x": 700, "y": 1010},
                    {"id": "customer", "x": 1200, "y": 1010},
                ],
            })

        fr = render.Frame()
        render.draw_frame(shot, fr, shot.f0 + 1, False, False)
        # pan_right starts around fx=820 != 960 -> _cam_offset[0] should be non-zero
        self.assertNotAlmostEqual(shot._cam_offset[0], 0.0, delta=10.0)


def _boxes_intersect(a, b) -> bool:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0


class MultiPlaneSetTests(unittest.TestCase):
    def _build_shot(self, spec, cast=None):
        story = _mini_story([spec], cast=cast)
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        env = _DummyEnv()
        return shots.build(tl.shots[0], tl, built_cast, env)

    def test_core_interior_sets_expose_occluders_and_behind_anchors(self):
        expected_back_anchor = {
            "cafe": "counter_back",
            "office": "desk_back",
            "home": "sofa_back",
            "workshop": "bench_back",
            "post_counter": "counter_back",
            "station_room": "desk_back",
            "keeper_house": "table_back",
            "hospital": "bed_back",
            "market": "counter_back",
        }
        _, surf = kit.np_surface(320, 180)
        c = surf.getCanvas()
        for name, back_key in expected_back_anchor.items():
            info = shots.SETS[name](c, {"time": "day"})
            occs = info.get("occluders") or []
            self.assertGreater(len(occs), 0, f"Set '{name}' must expose non-empty occluders")
            for z_y, fn in occs:
                self.assertIsInstance(z_y, (int, float), f"Set '{name}' occluder z_y must be numeric")
                self.assertTrue(callable(fn), f"Set '{name}' occluder draw_fn must be callable")
                self.assertGreaterEqual(z_y, 940.0, f"Set '{name}' occluder z_y too small: {z_y}")
                self.assertLessEqual(z_y, 980.0, f"Set '{name}' occluder z_y too large: {z_y}")
            anchors = info.get("anchors") or {}
            self.assertIn(back_key, anchors, f"Set '{name}' missing behind anchor '{back_key}'")
            self.assertEqual(len(anchors[back_key]), 2)

        # Also verify far_fn on core windowed/outdoor sets
        for name in ("office", "home", "cafe", "street", "station"):
            info = shots.SETS[name](c, {"time": "day"})
            self.assertTrue(callable(info.get("far_fn")), f"Set '{name}' must expose callable far_fn")

    def test_cafe_and_station_fixtures_never_overlap_sign_zones(self):
        cases = [
            ("cafe", {"time": "day", "menu": "QUÁN CÀ PHÊ SÁNG"}),
            ("station", {"time": "day", "sign": "GA TRUNG TÂM"}),
            ("street", {"time": "night", "shop": "TIỆM BÁNH MÌ"}),
            ("post_counter", {"time": "day"}),
            ("office", {"time": "night"}),
        ]
        _, surf = kit.np_surface(320, 180)
        c = surf.getCanvas()
        for name, spec in cases:
            info = shots.SETS[name](c, spec)
            signs = info.get("signs") or []
            fixtures = info.get("fixtures") or []
            self.assertGreater(len(signs), 0, f"Set '{name}' must declare signs safe-zones")
            self.assertGreater(len(fixtures), 0, f"Set '{name}' must declare fixtures bboxes")
            for sbox in signs:
                self.assertEqual(len(sbox), 4)
                for fbox in fixtures:
                    self.assertEqual(len(fbox), 4)
                    self.assertFalse(
                        _boxes_intersect(sbox, fbox),
                        f"Set '{name}': fixture {fbox} overlaps sign {sbox}",
                    )

    def test_medium_and_closeup_strip_occluders_and_render_cleanly(self):
        from engine.layers import draw_set_flat

        self.assertTrue(callable(draw_set_flat))
        fr = render.Frame()
        for setname in ("cafe", "office"):
            med = self._build_shot({
                "kind": "medium",
                "set": setname,
                "time": "day",
                "s": [0],
                "who": "customer",
            })
            self.assertEqual(med.layers.occluders, [], f"Medium on '{setname}' must strip occluders")
            self.assertIsNone(med.layers.far, f"Medium on '{setname}' must bake far into blurred mid")
            self.assertIsNone(med.layers.fg, f"Medium on '{setname}' must strip fg")
            render.draw_frame(med, fr, med.f0 + 5, False, False)
            self.assertTrue(fr.buf[..., :3].any(), f"Medium on '{setname}' rendered blank")

            cu = self._build_shot({
                "kind": "closeup",
                "set": setname,
                "time": "night",
                "s": [0],
                "who": "customer",
            })
            self.assertEqual(cu.layers.occluders, [], f"Closeup on '{setname}' must strip occluders")
            self.assertIsNone(cu.layers.far, f"Closeup on '{setname}' must bake far into blurred mid")
            self.assertIsNone(cu.layers.fg, f"Closeup on '{setname}' must strip fg")
            render.draw_frame(cu, fr, cu.f0 + 5, False, False)
            self.assertTrue(fr.buf[..., :3].any(), f"Closeup on '{setname}' rendered blank")

    def test_behind_counter_actor_in_cafe_renders_behind_real_cafe_counter(self):
        from engine.layers import actor_sort_y

        shot = self._build_shot({
            "kind": "wide",
            "set": "cafe",
            "time": "day",
            "cam": "static",
            "s": [0],
            "chars": [
                {"id": "barista", "seat": "counter_back", "pose": "idle"},
                {"id": "customer", "x": 600, "pose": "idle"},
            ],
        })
        barista, customer = shot.actors
        self.assertEqual(barista.layer, "behind")
        self.assertEqual(customer.layer, "mid")
        self.assertGreater(len(shot.layers.occluders), 0)
        counter_z = shot.layers.occluders[0][0]
        self.assertLess(actor_sort_y(barista), counter_z)
        self.assertGreater(actor_sort_y(customer), counter_z)

        fr = render.Frame()
        render.draw_frame(shot, fr, shot.f0 + 10, False, False)
        self.assertTrue(fr.buf[..., :3].any())
        # Verify the counter front face at (1400, 860) occludes the red barista torso behind it
        r, g, b = _rgb_at(fr.buf, 1400, 860)
        self.assertLess(r - g, 55, f"Expected wooden cafe counter over red barista torso at (1400, 860), got {(r, g, b)}")

    def test_all_new_back_seats_resolve_behind_their_set_occluders(self):
        from engine.layers import actor_sort_y

        cases = [
            ("workshop", "bench_back"),
            ("home", "sofa_back"),
            ("hospital", "bed_back"),
            ("market", "stall_left_back"),
            ("market", "stall_right_back"),
        ]
        for setname, seat_key in cases:
            shot = self._build_shot({
                "kind": "wide",
                "set": setname,
                "time": "day",
                "cam": "static",
                "s": [0],
                "chars": [{"id": "barista", "seat": seat_key, "pose": "idle"}],
            })
            actor = shot.actors[0]
            self.assertEqual(
                actor.layer,
                "behind",
                f"Expected seat='{seat_key}' on '{setname}' to default to layer='behind', got {actor.layer!r}",
            )
            self.assertGreater(len(shot.layers.occluders), 0, f"Set '{setname}' must have occluders")
            occ_z = shot.layers.occluders[0][0]
            self.assertLess(
                actor_sort_y(actor),
                occ_z,
                f"Expected actor_sort_y({actor_sort_y(actor)}) < occluder_z({occ_z}) for seat='{seat_key}' on '{setname}'",
            )


class ContrastAndSafePlacementTests(unittest.TestCase):
    def _build_shot(self, spec, cast=None):
        story = _mini_story([spec], cast=cast)
        tl = Timeline(story, _mini_timing(1, 3.0))
        built_cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        env = _DummyEnv()
        return shots.build(tl.shots[0], tl, built_cast, env)

    def _assert_readable(self, fg, stroke, scol, bg):
        from engine.fx import contrast_ratio

        ok_fill = contrast_ratio(fg, bg) >= 4.5
        ok_stroke = stroke >= 10 and contrast_ratio(scol, bg) >= 4.5
        self.assertTrue(
            ok_fill or ok_stroke,
            f"Style {(fg, stroke, scol)} unreadable on {bg}: fill_cr={contrast_ratio(fg, bg):.2f}, stroke_cr={contrast_ratio(scol, bg):.2f}",
        )

    def test_light_text_on_cream_bg_auto_enforces_contrast(self):
        from engine.fx import contrast_ratio, ensure_readable_style

        self.assertLess(contrast_ratio("#FFF6DC", "#F3E6C8"), 1.5)

        fg1, st1, sc1 = ensure_readable_style("#FFF6DC", "#F3E6C8", stroke=0)
        self._assert_readable(fg1, st1, sc1, "#F3E6C8")

        fg2, st2, sc2 = ensure_readable_style(kit.LIME, "#F3E6C8", stroke=0)
        self._assert_readable(fg2, st2, sc2, "#F3E6C8")

        fg3, st3, sc3 = ensure_readable_style(kit.LIME, "#F3E6C8", stroke=4)
        self._assert_readable(fg3, st3, sc3, "#F3E6C8")
        self.assertGreaterEqual(st3, 12.0)
        self.assertEqual(fg3, kit.LIME)
        self.assertEqual(sc3, kit.INK)

        fg4, st4, sc4 = ensure_readable_style(kit.INK, "#0A1136", stroke=0)
        self._assert_readable(fg4, st4, sc4, "#0A1136")
        self.assertEqual(fg4, kit.CREAM)

    def test_avoid_boxes_moves_label_off_actor_face_and_sign(self):
        from engine.fx import avoid_boxes

        forbidden = [(860, 260, 1060, 480), (1150, 180, 1600, 320)]
        w, h = 320, 90
        nx, ny = avoid_boxes(960, 360, w, h, forbidden)
        placed = (nx - w / 2, ny - h / 2, nx + w / 2, ny + h / 2)
        for fb in forbidden:
            self.assertFalse(
                _boxes_intersect(placed, fb),
                f"Placed box {placed} intersects forbidden {fb}",
            )
        self.assertGreaterEqual(placed[0], 80.0)
        self.assertGreaterEqual(placed[1], 70.0)
        self.assertLessEqual(placed[2], kit.W - 80.0)
        self.assertLessEqual(placed[3], kit.H - 90.0)

    def test_avoid_boxes_keeps_clear_position_unchanged(self):
        from engine.fx import avoid_boxes

        forbidden = [(860, 260, 1060, 480), (1150, 180, 1600, 320)]
        nx, ny = avoid_boxes(360, 200, 280, 80, forbidden)
        self.assertEqual((nx, ny), (360, 200))

    def test_icon_and_counter_render_with_contrast_guard(self):
        fr = render.Frame()
        icon_shot = self._build_shot({
            "kind": "icon",
            "color": "#F3E6C8",
            "s": [0],
            "icons": [{"name": "bulb", "label": "IDEAS", "at": 0.0}],
        })
        render.draw_frame(icon_shot, fr, icon_shot.f0 + 5, False, False)
        self.assertTrue(fr.buf[..., :3].any())
        # Caption alpha starts at +0.05 (so clearly visible by frame 5 / 0.167s) in dark INK
        cap_patch = _rgb_patch(fr.buf, 820, 815, 1100, 915)
        self.assertTrue(((cap_patch[..., 0] < 160) & (cap_patch[..., 1] < 160) & (cap_patch[..., 2] < 160)).any(),
                        "Expected Icon caption to be visible in dark ink early at +0.167s")

        counter_shot = self._build_shot({
            "kind": "counter",
            "color": "#F3E6C8",
            "s": [0],
            "value": {"from": 0, "to": 120, "prefix": "$", "at": 0.0},
            "caption": "TOTAL COST",
        })
        render.draw_frame(counter_shot, fr, counter_shot.f0 + 25, False, False)
        self.assertTrue(fr.buf[..., :3].any())
        # Counter LIME number on cream #F3E6C8 must have dark INK stroke pixels around y=470
        # (after finish() bloom+lift, INK ~(24,22,27) lands well below 130 while cream/LIME are >180 in G)
        num_patch = _rgb_patch(fr.buf, 740, 260, 1180, 500)
        self.assertTrue(((num_patch[..., 0] < 130) & (num_patch[..., 1] < 130) & (num_patch[..., 2] < 130)).any(),
                        "Expected Counter LIME value on cream bg to render with crisp dark INK stroke")

    def test_shot_over_avoids_signs_and_faces_for_unpinned_labels_and_bubbles(self):
        from engine import fx as fx_mod

        def _sign_set(c, o):
            c.drawRect(skia.Rect(-500, -300, kit.W + 500, kit.H + 300), kit.fp("#F3E6C8"))
            return {
                "floor": 1010,
                "ambient": None,
                "lights": [],
                "bulbs": [],
                "signs": [(1200.0, 240.0, 1700.0, 420.0)],
            }

        with mock.patch.dict(shots.SETS, {"_test_sign_set": _sign_set}):
            shot = self._build_shot({
                "kind": "wide",
                "set": "_test_sign_set",
                "time": "day",
                "allow_labels": True,
                "s": [0],
                "chars": [{"id": "customer", "x": 500, "y": 1010}],
                "labels": [
                    {"text": "BIG SIGN", "at": 0.0},
                    {"text": "PINNED", "x": 1440, "y": 330, "at": 0.0},
                ],
                "bubble": {"who": "customer", "text": "WHOA", "at": 0.0},
            })

        pop_calls = []
        bub_calls = []
        orig_pop = shots.poplabel
        orig_bub = shots.bubble

        def _cap_pop(*args, **kwargs):
            pop_calls.append((args, kwargs))
            return orig_pop(*args, **kwargs)

        def _cap_bub(*args, **kwargs):
            bub_calls.append((args, kwargs))
            return orig_bub(*args, **kwargs)

        _, surf = kit.np_surface(kit.W, kit.H)
        with mock.patch.object(shots, "poplabel", side_effect=_cap_pop), \
             mock.patch.object(shots, "bubble", side_effect=_cap_bub):
            shot.over(surf.getCanvas(), shot.t0 + 1.0)

        self.assertEqual(len(pop_calls), 2)
        self.assertEqual(len(bub_calls), 1)
        # First label was unpinned (default x=1440, y=330 right inside sign box 1200..1700, 240..420)
        unpinned_x, unpinned_y = pop_calls[0][0][2], pop_calls[0][0][3]
        self.assertFalse(
            1200.0 <= unpinned_x <= 1700.0 and 240.0 <= unpinned_y <= 420.0,
            f"Expected unpinned label moved outside sign box, got ({unpinned_x}, {unpinned_y})",
        )
        # Second label was pinned at (1440, 330)
        self.assertEqual((pop_calls[1][0][2], pop_calls[1][0][3]), (1440, 330))
        # bg kwarg was forwarded
        self.assertIsNotNone(pop_calls[0][1].get("bg"))
        # Bubble was unpinned and moved clear of actor head and sign
        bx, by = bub_calls[0][0][1], bub_calls[0][0][2]
        bub_box = (bx - 280, by - 180, bx + 280, by + 180)
        a = shot.actors[0]
        face_box = (a.head[0] - 130 * a.s, a.head[1] - 140 * a.s, a.head[0] + 130 * a.s, a.head[1] + 160 * a.s)
        self.assertFalse(_boxes_intersect(bub_box, face_box), f"Bubble {bub_box} overlaps face {face_box}")
        self.assertFalse(_boxes_intersect(bub_box, (1200.0, 240.0, 1700.0, 420.0)), f"Bubble {bub_box} overlaps sign")


if __name__ == "__main__":
    unittest.main()
