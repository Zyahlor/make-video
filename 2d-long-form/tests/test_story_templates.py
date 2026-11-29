import math
import os
import unittest
import numpy as np
import skia

os.environ.setdefault("RM_LANG", "vi")

from engine.timeline import Timeline
from engine.sets import SETS
from scripts.preview_sets import NAMES

MOCK_TIMING = {
    "duration": 12.0,
    "sentences": [
        {
            "i": 0,
            "text": "Cô kéo ngăn dưới cùng ra rồi đặt thư lên quầy.",
            "start": 0.0,
            "end": 5.0,
            "words": [
                {"w": "Cô", "n": "co", "t": 0.0},
                {"w": "kéo", "n": "keo", "t": 0.8},
                {"w": "đặt", "n": "dat", "t": 3.0},
            ],
        },
        {
            "i": 1,
            "text": "Hai người im lặng suy nghĩ.",
            "start": 5.2,
            "end": 10.0,
            "words": [{"w": "Hai", "n": "hai", "t": 5.2}],
        },
    ],
}


class TemplateLintTests(unittest.TestCase):
    def test_legacy_project_allows_infographic_shots_without_template_warnings(self):
        from engine.templates import allow_poplabels

        story = {
            "shots": [
                {"kind": "counter", "s": [0], "value": {"to": 80}},
                {"kind": "table", "s": [1], "items": [{"type": "letter"}], "labels": [{"text": "OK"}]},
            ]
        }
        tl = Timeline(story, MOCK_TIMING)
        self.assertEqual(tl.warn, [])
        self.assertTrue(allow_poplabels(story))

    def test_story_template_warns_on_infographic_kinds_poplabels_and_static_action_verbs(self):
        from engine.templates import allow_poplabels

        story = {
            "template": "story",
            "shots": [
                {"kind": "wide", "s": [0], "set": "street", "chars": [{"id": "an"}], "labels": [{"text": "KÉO TỦ"}]},
                {"kind": "counter", "s": [1], "value": {"to": 80}},
            ],
        }
        tl = Timeline(story, MOCK_TIMING)
        joined = "\n".join(tl.warn)
        self.assertIn("template 'story'", joined)
        self.assertIn("poplabel", joined)
        self.assertIn("counter", joined)
        self.assertIn("physical action", joined)
        self.assertFalse(allow_poplabels(story))

    def test_essay_template_allows_versus_for_analysis_but_blocks_poplabels_by_default(self):
        from engine.templates import TEMPLATES, allow_poplabels

        self.assertIn("versus", TEMPLATES["essay"]["allowed_kinds"])
        self.assertNotIn("counter", TEMPLATES["story"]["allowed_kinds"])
        self.assertFalse(allow_poplabels({"template": "essay"}))

    def test_unknown_template_raises_system_exit(self):
        story = {"template": "nonexistent_mode", "shots": [{"kind": "wide", "s": [0, 1]}]}
        with self.assertRaises(SystemExit):
            Timeline(story, MOCK_TIMING)


class SetAnchorAndPreviewTests(unittest.TestCase):
    def test_all_sets_registered_in_preview_names(self):
        self.assertEqual(set(SETS.keys()), set(NAMES.keys()))

    def test_story_sets_render_and_expose_required_anchors(self):
        required = {
            "workshop": {"bench", "cabinet", "drawer"},
            "post_counter": {"counter", "map_wall"},
            "station_room": {"desk", "window", "bench"},
            "keeper_house": {"table", "chair", "window"},
            "office": {"desk", "window", "floor_center"},
            "home": {"sofa", "floor_center"},
            "street": {"sidewalk", "curb"},
            "coast": {"rail", "walkway"},
            "lighthouse": {"lookout", "cottage_door"},
        }
        surf = skia.Surface(320, 180)
        c = surf.getCanvas()
        for name, keys in required.items():
            self.assertIn(name, SETS, f"Missing set '{name}'")
            info = SETS[name](c, {"time": "dusk"})
            self.assertIn("anchors", info, f"{name} missing anchors")
            self.assertTrue(keys.issubset(info["anchors"].keys()), f"{name} missing {keys - set(info['anchors'])}")
            for k in keys:
                pt = info["anchors"][k]
                self.assertEqual(len(pt), 2, f"{name}.anchors[{k}] must be (x, y)")


class FakeEnv:
    key = "test"

    def mouth(self, t):
        return "open"


class InteractionAndPostureTests(unittest.TestCase):
    def test_reach_arm_clamps_max_extension(self):
        from engine.interactions import compute_elbow

        (mx, my), (cx, cy) = compute_elbow(500.0, 700.0, 1800.0, 700.0, bone=110.0)
        dist = math.hypot(cx - 500.0, cy - 700.0)
        self.assertAlmostEqual(dist, 220.0, places=3)
        self.assertAlmostEqual(math.hypot(mx - 500.0, my - 700.0), 110.0, places=2)

    def test_unknown_anchor_warns_and_falls_back(self):
        from engine.kit import make_look, np_surface
        from engine.shots import build

        story = {
            "template": "story",
            "cast": {"hai": {"skin": "light", "hair": "bald", "outfit": "sweater", "color": "#346A70"}},
            "shots": [
                {
                    "kind": "wide",
                    "s": [0, 1],
                    "set": "keeper_house",
                    "chars": [{"id": "hai", "posture": "sit", "seat": "chair"}],
                    "props": [{"icon": "radio", "on": "missing_shelf", "at": 0}],
                    "interactions": [{"kind": "work", "who": "hai", "anchor": "table", "tool": "screwdriver"}],
                }
            ],
        }
        tl = Timeline(story, MOCK_TIMING)
        sh = build(tl.shots[0], tl, {"hai": make_look(story["cast"]["hai"])}, FakeEnv())
        buf, surf = np_surface(480, 270)
        sh.world(surf.getCanvas(), 1.0)
        self.assertTrue(any("missing_shelf" in w for w in tl.warn))

    def test_back_view_hides_facial_features(self):
        from engine.kit import make_look, draw_char, np_surface

        look = make_look({"skin": "light", "hair": "short", "hair_col": "#222222", "glasses": True})
        b_front, s_front = np_surface(400, 500)
        b_back, s_back = np_surface(400, 500)
        draw_char(s_front.getCanvas(), 200, 460, 1.0, look, view="front", eyes="wide", mouth="open")
        draw_char(s_back.getCanvas(), 200, 460, 1.0, look, view="back", eyes="wide", mouth="open")
        self.assertFalse(np.array_equal(b_front[20:220, 100:300], b_back[20:220, 100:300]))

    def test_handover_place_and_shoulder_touch_render_cleanly(self):
        from engine.kit import make_look, np_surface
        from engine.shots import build

        cast_raw = {
            "an": {"skin": "tan", "outfit": "hoodie", "color": "#D99D36", "hair": "bun"},
            "minh": {"skin": "tan", "outfit": "sweater", "color": "#526477", "hair": "short", "glasses": True, "beard": True},
        }
        cast = {k: make_look(v) for k, v in cast_raw.items()}
        story = {
            "template": "story",
            "cast": cast_raw,
            "shots": [
                {
                    "kind": "wide",
                    "s": [0],
                    "set": "post_counter",
                    "chars": [{"id": "an", "x": 760}, {"id": "minh", "x": 1160}],
                    "interactions": [
                        {"kind": "handover", "from": "an", "to": "minh", "item": "envelope", "at": 0.2},
                        {"kind": "place", "who": "minh", "anchor": "counter", "item": "envelope", "at": 0.5, "vanish_at": 0.8},
                    ],
                },
                {
                    "kind": "wide",
                    "s": [1],
                    "set": "coast",
                    "chars": [{"id": "an", "x": 820, "view": "back"}, {"id": "minh", "x": 1030, "view": "back"}],
                    "interactions": [{"kind": "shoulder_touch", "from": "an", "to": "minh", "at": 0.3}],
                },
            ],
        }
        tl = Timeline(story, MOCK_TIMING)
        buf, surf = np_surface(480, 270)
        for sh_dict in tl.shots:
            sh = build(sh_dict, tl, cast, FakeEnv())
            sh.world(surf.getCanvas(), (sh.t0 + sh.t1) * 0.5)
            self.assertTrue(buf[..., :3].any())


class InsertShotTests(unittest.TestCase):
    def test_all_eight_insert_actions_render_with_and_without_cues(self):
        from engine.inserts import INSERT_ACTIONS
        from engine.kit import make_look, np_surface
        from engine.shots import build

        specs = [
            {"kind": "insert", "s": [0], "action": "drawer_pull", "pull_at": "kéo", "drop_at": "missing_word", "who": "an"},
            {"kind": "insert", "s": [0], "action": "envelope", "side": "front", "stamp_year": "1946",
             "lines": ["Gửi người đang đợi tôi", "ở ngọn hải đăng phía Bắc."],
             "postmarks": [{"shape": "circle", "text": "TUẦN TRƯỚC", "at": 0.3}]},
            {"kind": "insert", "s": [0], "action": "envelope", "side": "back", "destination": "Bến Cạn", "opened": True,
             "postmarks": [{"shape": "ship", "at": 0.2}, {"shape": "mountain", "at": 0.6}]},
            {"kind": "insert", "s": [0], "action": "note_read", "header": "Thư của Lan",
             "lines": ["Hải,", "Đừng chờ dưới ngọn đèn nữa."]},
            {"kind": "insert", "s": [0], "action": "hand_write", "who": "an", "greeting": "Chào cậu,",
             "lines": ["Lâu rồi không gặp."], "stamp_at": 0.7},
            {"kind": "insert", "s": [0], "action": "slot_drop", "who": "an", "target": "mailbox"},
            {"kind": "insert", "s": [0], "action": "counter_item", "who": "an", "surface": "counter", "vanish_at": 0.6},
            {"kind": "insert", "s": [0], "action": "bench_work", "who": "an", "prop": "radio", "tool": "screwdriver", "stop_at": 0.5},
            {"kind": "insert", "s": [0], "action": "window_travel", "vehicle": "train", "weather": "dusk", "chars": ["an"]},
        ]
        self.assertTrue({"drawer_pull", "envelope", "note_read", "hand_write", "slot_drop",
                         "counter_item", "bench_work", "window_travel"}.issubset(INSERT_ACTIONS))
        tl = Timeline({"template": "story", "shots": [{"kind": "insert", "s": [0, 1], "action": "note_read", "lines": ["A"]}]}, MOCK_TIMING)
        cast = {"an": make_look({"skin": "tan", "outfit": "hoodie", "color": "#D99D36", "hair": "bun"})}
        buf, surf = np_surface(480, 270)
        for sp in specs:
            sh_dict = dict(tl.shots[0], spec=sp)
            shot = build(sh_dict, tl, cast, FakeEnv())
            shot.world(surf.getCanvas(), 0.5)
            shot.world(surf.getCanvas(), 4.2)
            self.assertTrue(buf[..., :3].any(), f"Insert action {sp['action']} rendered blank")

    def test_unknown_insert_action_raises_system_exit(self):
        from engine.kit import make_look
        from engine.shots import build

        tl = Timeline({"template": "story", "shots": [{"kind": "insert", "s": [0, 1], "action": "bogus"}]}, MOCK_TIMING)
        with self.assertRaises(SystemExit):
            build(tl.shots[0], tl, {"an": make_look({})}, FakeEnv())


class CustomShotHookTests(unittest.TestCase):
    def test_custom_shots_file_registers_kind_and_updates_seg_hash(self):
        import json
        import tempfile
        from engine import render as R
        from engine import shots as SH

        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "timing.json"), "w", encoding="utf-8") as f:
                json.dump(MOCK_TIMING, f)
            with open(os.path.join(td, "story.json"), "w", encoding="utf-8") as f:
                json.dump({"template": "story", "cast": {}, "shots": [{"kind": "custom_test", "s": [0, 1]}]}, f)
            custom_py = os.path.join(td, "custom_shots.py")
            with open(custom_py, "w", encoding="utf-8") as f:
                f.write("def register(Shot, Actor, kinds):\n    class C(Shot):\n        kind='custom_test'\n    kinds['custom_test']=C\n")
            story, tl, cast = R.load_project(td)
            self.assertIn("custom_test", SH.KINDS)
            R._G.update(P=td, story=story, tl=tl, cast=cast, env=FakeEnv())
            h1 = R.seg_hash(tl, 0, [False])
            with open(custom_py, "a", encoding="utf-8") as f:
                f.write("# edit\n")
            R.load_project(td)
            h2 = R.seg_hash(tl, 0, [False])
            self.assertNotEqual(h1, h2)
            # Switching template must also invalidate seg_hash
            R._G["story"] = dict(story, template="explainer")
            h3 = R.seg_hash(tl, 0, [False])
            self.assertNotEqual(h2, h3)



