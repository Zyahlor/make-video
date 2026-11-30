"""Tests for P0 upgrades: Cached Plane DOF, Lighting/Shadow overlays, Audio upgrades, and Thumbnail Engine."""
from __future__ import annotations

import json
import os
import tempfile
import unittest

import numpy as np
import skia
import soundfile as sf

from engine import audio as audio_mod
from engine.kit import C, H, W, fp, np_surface
from engine.layers import build_scene_layers
from engine.modifiers import (
    LIGHTING_MOODS,
    SHADOW_MASKS,
    draw_lighting_mood,
    draw_shadow_mask,
    resolve_dof,
    resolve_modifiers,
)
from engine.thumb import render_thumbnail


class TestP0CinematicThumbAudio(unittest.TestCase):
    def test_resolve_dof_shorthands(self):
        self.assertEqual(resolve_dof({}), (0.0, 0.0, 0.0))
        self.assertEqual(resolve_dof({"dof": True}), (5.0, 0.0, 7.0))
        self.assertEqual(resolve_dof({"dof": 4}), (4.0, 0.0, 5.0))
        self.assertEqual(resolve_dof({"dof": {"far": 6, "mid": 2, "fg": 9}}), (6.0, 2.0, 9.0))
        mod = resolve_modifiers({"modifiers": {"dof": True}}, {"lighting_mood": "exit_green", "shadow_mask": "blinds"})
        self.assertEqual(mod["dof"], True)
        self.assertEqual(mod["lighting_mood"], "exit_green")
        self.assertEqual(mod["shadow_mask"], "blinds")

    def test_cached_plane_dof_blurs_far_and_fg(self):
        def _mid(c):
            def _far(fc):
                fc.drawRect(skia.Rect(20, 20, 60, 60), fp("#FFFFFF"))
            def _fg(fgc):
                fgc.drawRect(skia.Rect(20, 20, 60, 60), fp("#FF0000"))
            return {"far_fn": _far, "fg_fn": _fg}

        sharp, _ = build_scene_layers(_mid, 120, 120, 0, 0, far_blur=0.0, fg_blur=0.0)
        blurred, _ = build_scene_layers(_mid, 120, 120, 0, 0, far_blur=5.0, fg_blur=5.0)
        self.assertIsNotNone(blurred.far)
        self.assertIsNotNone(blurred.fg)
        s_arr = sharp.far.toarray()
        b_arr = blurred.far.toarray()
        # Edge pixel outside sharp white box (x=62, y=40) should now be non-zero after blur
        self.assertEqual(int(s_arr[40, 62, 0]), 0)
        self.assertGreater(int(b_arr[40, 62, 0]), 10)
        # Foreground alpha should spread smoothly
        fg_s = sharp.fg.toarray()
        fg_b = blurred.fg.toarray()
        self.assertEqual(int(fg_s[40, 62, 3]), 0)
        self.assertGreater(int(fg_b[40, 62, 3]), 10)

    def test_lighting_moods_and_shadow_masks_render(self):
        for mode in LIGHTING_MOODS:
            buf, surf = np_surface(W, H)
            c = surf.getCanvas()
            c.clear(C((40, 45, 60)))
            before = buf.copy()
            draw_lighting_mood(c, {"lighting_mood": mode}, 0.5)
            self.assertFalse(np.array_equal(before, buf), f"lighting_mood {mode} had no visual effect")

        for mode in SHADOW_MASKS:
            buf, surf = np_surface(W, H)
            c = surf.getCanvas()
            c.clear(C((180, 180, 180)))
            before = buf.copy()
            draw_shadow_mask(c, {"shadow_mask": mode}, 0.5)
            self.assertFalse(np.array_equal(before, buf), f"shadow_mask {mode} had no visual effect")

    def test_audio_sfx_custom_wav_moods_and_ambient(self):
        for name in ("door_chime", "alarm_siren", "radio_static", "glass_knock", "switch_click", "heartbeat", "barcode_beep"):
            self.assertIn(name, audio_mod.SFX)
            sig = audio_mod.SFX[name]()
            self.assertGreater(len(sig), 100)
            self.assertGreater(float(np.max(np.abs(sig))), 0.01)

        with tempfile.TemporaryDirectory() as tmp:
            sfx_dir = os.path.join(tmp, "assets", "sfx")
            os.makedirs(sfx_dir, exist_ok=True)
            wav_path = os.path.join(sfx_dir, "custom_ping.wav")
            tone = (np.sin(2 * np.pi * 880 * np.arange(4800) / 48000) * 0.5).astype(np.float32)
            sf.write(wav_path, tone, 48000)
            loaded = audio_mod.load_custom_sfx("custom_ping", tmp)
            self.assertIsNotNone(loaded)
            self.assertEqual(len(loaded), 4800)

        shots = [
            {"t0": 0.0, "t1": 3.0, "spec": {"mood": "calm", "weather": "rain"}},
            {"t0": 3.0, "t1": 6.0, "spec": {"mood": "tense", "lighting_mood": "cold_fluorescent"}},
        ]
        bed = audio_mod.music_bed_sections(6.0, "calm", shots, [])
        self.assertEqual(bed.shape[1], 2)
        self.assertGreater(float(np.max(np.abs(bed))), 0.01)

        amb = audio_mod.ambient_bed(6.0, shots, {})
        self.assertEqual(amb.shape[1], 2)
        self.assertGreater(float(np.max(np.abs(amb))), 0.001)

    def test_thumbnail_engine_both_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for layout in ("split_lightning", "dramatic_single"):
                story = {
                    "title": "Kẹt 30 Ngày",
                    "cast": {"an": {"outfit": "hoodie", "color": "#E5B84B", "hair": "short"}},
                    "thumbnail": {
                        "layout": layout,
                        "who": "an",
                        "set": "cafe",
                        "headline": "KẸT 30 NGÀY?",
                        "badge": "NGÀY 30",
                    },
                    "shots": [{"kind": "wide", "set": "cafe", "s": [0]}],
                }
                with open(os.path.join(tmp, "story.json"), "w", encoding="utf-8") as fh:
                    json.dump(story, fh, ensure_ascii=False)
                out_jpg = os.path.join(tmp, f"thumb_{layout}.jpg")
                res = render_thumbnail(tmp, out_jpg)
                self.assertEqual(res, out_jpg)
                self.assertTrue(os.path.isfile(out_jpg))
                img = skia.Image.open(out_jpg)
                self.assertIsNotNone(img)
                self.assertEqual((img.width(), img.height()), (1280, 720))

    def test_indoor_rain_clips_strictly_to_windows(self):
        from engine.modifiers import draw_weather_scoped
        buf, surf = np_surface(W, H)
        c = surf.getCanvas()
        c.clear(C((0, 0, 0)))
        info = {"indoor": True, "windows": [(100.0, 100.0, 400.0, 400.0)]}
        draw_weather_scoped(c, {"weather": {"mode": "rain", "intensity": 1.2}}, 0.5, seed=7, info=info)
        # Inside window has rain pixels; far right outside window MUST remain completely untouched (0)
        self.assertGreater(int(buf[120:380, 120:380, :3].sum()), 0)
        self.assertEqual(int(buf[100:900, 1000:1800, :3].sum()), 0)

        # Windowless indoor set draws zero outdoor rain
        buf2, surf2 = np_surface(W, H)
        c2 = surf2.getCanvas()
        c2.clear(C((0, 0, 0)))
        draw_weather_scoped(c2, {"weather": {"mode": "rain", "intensity": 1.2}}, 0.5, seed=7, info={"indoor": True, "windows": []})
        self.assertEqual(int(buf2[..., :3].sum()), 0)

    def test_new_urban_sets_and_floorplan_and_ui_screen_render(self):
        from engine.sets import SETS
        from engine.layers import draw_set_flat
        from engine import shots as SH
        from engine.timeline import Timeline

        for set_name in ("convenience_store", "cybercafe", "classroom"):
            self.assertIn(set_name, SETS)
            buf, surf = np_surface(W, H)
            info = draw_set_flat(surf.getCanvas(), SETS[set_name], {"time": "night"})
            self.assertTrue(info.get("indoor"))
            self.assertGreater(int(buf[..., :3].sum()), 1000)

        # Test floorplan + ui_screen (grid & rpg_choice) + split per-panel weather
        story = {
            "title": "Urban Test",
            "template": "story",
            "cast": {"an": {"outfit": "hoodie", "color": "#E2B23C"}},
            "shots": [
                {"kind": "floorplan", "s": [0], "title": "SƠ ĐỒ TẦNG 2", "clock": "03:11", "route": [[300, 700], [900, 400]], "markers": [{"x": 300, "y": 700, "label": "BẠN"}]},
                {"kind": "ui_screen", "mode": "grid", "s": [1], "title": "QUẢN LÝ PHÒNG MÁY"},
                {"kind": "ui_screen", "mode": "rpg_choice", "s": [2], "card_title": "NPC · BẾP"},
                {
                    "kind": "split", "layout": "vertical", "s": [3],
                    "left": {"set": "convenience_store", "time": "day", "who": "an"},
                    "right": {"set": "street", "time": "night", "who": "an", "weather": "rain", "lighting_mood": "emergency_red_pulse"},
                },
            ],
        }
        timing = {"duration": 12.0, "sentences": [{"i": i, "start": i * 3.0, "end": (i + 1) * 3.0, "words": []} for i in range(4)]}
        tl = Timeline(story, timing)
        cast = {"an": SH.make_look(story["cast"]["an"])}
        env = type("E", (), {"mouth": lambda self, t: "closed"})()
        for sh_item in tl.shots:
            shot = SH.build(sh_item, tl, cast, env)
            buf, surf = np_surface(W, H)
            shot.world(surf.getCanvas(), sh_item["t0"] + 1.0)
            self.assertGreater(int(buf[..., :3].sum()), 1000)

    def test_p2_minimal_glow_postures_hud_chapters_and_outdoor_sets(self):
        from engine.kit import draw_char, make_look
        from engine.fx import draw_corner_hud
        from engine.sets import SETS
        from engine.layers import draw_set_flat
        from engine.timeline import Timeline, export_chapters

        look = make_look({"style": "minimal_glow", "outfit": "hoodie", "color": "#E2B23C", "glasses": True})
        for posture in ("stand", "sit", "kneel", "crouch", "slump", "lie"):
            for eyes in ("dot", "happy", "closed", "angry", "wide"):
                buf, surf = np_surface(600, 600)
                c = surf.getCanvas()
                c.clear(C((10, 12, 18)))
                draw_char(c, 300, 480, 0.85, look, eyes=eyes, posture=posture, sweat=0.4, rim="#70E1FF")
                self.assertGreater(int(buf[..., :3].sum()), 5000)

        for set_name in ("alley_door", "gas_station", "bunker"):
            self.assertIn(set_name, SETS)
            buf, surf = np_surface(W, H)
            draw_set_flat(surf.getCanvas(), SETS[set_name], {"time": "night"})
            self.assertGreater(int(buf[..., :3].sum()), 5000)

        # Corner HUD draws visibly
        buf, surf = np_surface(W, H)
        surf.getCanvas().clear(C((0, 0, 0)))
        draw_corner_hud(surf.getCanvas(), {"clock": "02:14", "sub": "NGÀY 13 · NƯỚC 55L"}, 1.0)
        self.assertGreater(int(buf[40:160, 1400:1880, :3].sum()), 1000)

        # Auto chapters.txt + cutaway flag
        story = {
            "title": "Chapters Test",
            "shots": [
                {"kind": "wide", "set": "alley_door", "s": [0], "chapter": "Ngày 1: Bùng phát"},
                {"kind": "wide", "set": "gas_station", "s": [1], "cutaway": True},
                {"kind": "title", "text": "NGÀY 15", "hold": 2.0},
                {"kind": "wide", "set": "bunker", "s": [2]},
            ],
        }
        timing = {
            "duration": 10.0,
            "sentences": [
                {"i": 0, "start": 0.0, "end": 4.0, "words": []},
                {"i": 1, "start": 4.0, "end": 4.1, "words": []},
                {"i": 2, "start": 4.1, "end": 10.0, "words": []},
            ],
        }
        tl = Timeline(story, timing)
        self.assertFalse(any("only" in w and "frames" in w for w in tl.warn))
        with tempfile.TemporaryDirectory() as tmp:
            ch_path = os.path.join(tmp, "out", "chapters.txt")
            lines = export_chapters(tl, ch_path)
            self.assertEqual(lines, ["00:00 Ngày 1: Bùng phát", "00:04 NGÀY 15"])
            self.assertTrue(os.path.isfile(ch_path))


if __name__ == "__main__":
    unittest.main()
