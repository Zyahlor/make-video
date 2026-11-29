import unittest
from engine import kit, shots, render
from engine.timeline import Timeline


def _mini_story(shots_spec):
    return {
        "title": "Test",
        "template": "essay",
        "cast": {
            "hero": {"skin": "fair", "outfit": "sweater", "color": "#3F6A8A", "hair": "short"},
            "friend": {"skin": "light", "outfit": "tshirt", "color": "#C76D52", "hair": "bun"},
        },
        "shots": shots_spec,
    }


def _mini_timing(n_sents=4, dur=3.0):
    sents = []
    for i in range(n_sents):
        t0 = i * dur
        sents.append({
            "i": i, "start": t0, "end": t0 + dur, "text": f"sentence {i} cue word",
            "words": [
                {"w": "sentence", "n": "sentence", "t": t0},
                {"w": "cue", "n": "cue", "t": t0 + 1.0},
                {"w": "word", "n": "word", "t": t0 + 1.6},
            ],
        })
    return {"duration": n_sents * dur, "sentences": sents}


class _DummyEnv:
    key = "dummy"
    def mouth(self, t):
        return "open" if int(t * 6) % 2 == 0 else "mid"


class ExpressiveEngineTests(unittest.TestCase):
    def test_all_emotions_render_cleanly(self):
        _, surf = kit.np_surface(640, 360)
        c = surf.getCanvas()
        look = kit.make_look({"skin": "fair", "outfit": "sweater", "color": "#3F6A8A"})
        for name, (eyes, mouth, brow, btilt, ex) in kit.EMOTIONS.items():
            kit.draw_char(
                c, 320, 340, 0.7, look, face=0.5, eyes=eyes, mouth=mouth,
                brow=brow, brow_tilt=btilt, lean=2.0,
                arm_d=((5.0, -5.0), (-5.0, 5.0)), extras=ex, t=1.2,
            )
        self.assertIn("stressed", kit.EMOTIONS)
        self.assertIn("confused", kit.EMOTIONS)

    def test_medium_shot_and_camera_presets_and_keys(self):
        presets = ["push_in", "pull_out", "pan_left", "pan_right", "dutch_in", "dramatic_zoom", "follow", "static"]
        story_shots = [
            {"kind": "medium", "set": "home", "s": [0], "who": "hero", "emotion": "stressed", "pose": "explain",
             "cam": {"keys": [{"at": 0.0, "z": 1.0, "x": 960, "y": 540, "rot": 0},
                              {"at": 1.0, "z": 1.25, "x": 860, "y": 480, "rot": -2.0}]}},
            {"kind": "walk", "set": "street", "s": [1], "chars": [{"id": "hero", "emotion": "thinking"}]},
            {"kind": "wide", "set": "home", "s": [2],
             "chars": [{"id": "hero", "x": 600, "emotion": "calm", "beats": [{"at": "cue", "walk_to": 1200, "dur": 1.0}]}]},
        ]
        story = _mini_story(story_shots)
        tl = Timeline(story, _mini_timing(3, 3.0))
        cast = {k: kit.make_look(v) for k, v in story["cast"].items()}
        env = _DummyEnv()
        fr = render.Frame()

        # Render medium shot with keyframed camera
        med = shots.build(tl.shots[0], tl, cast, env)
        self.assertEqual(med.kind, "medium")
        z0, _, _, r0 = med.camera(0.0)
        z1, _, _, r1 = med.camera(1.0)
        self.assertGreater(z1, z0)
        self.assertLess(r1, r0)
        render.draw_frame(med, fr, med.f0 + 15, False, False)

        # Walk shot should track actor X via follow camera
        wlk = shots.build(tl.shots[1], tl, cast, env)
        _, fx0, _, _ = wlk.camera(0.1)
        _, fx1, _, _ = wlk.camera(0.9)
        self.assertGreater(fx1, fx0)
        render.draw_frame(wlk, fr, wlk.f0 + 30, False, False)

        # In-shot beat walk_to locomotion
        wd = shots.build(tl.shots[2], tl, cast, env)
        a = wd.actors[0]
        x_before, _ = a.pos_x(wd.t0 + 0.2)
        x_after, _ = a.pos_x(wd.t1 - 0.1)
        self.assertAlmostEqual(x_before, 600.0, delta=1.0)
        self.assertAlmostEqual(x_after, 1200.0, delta=5.0)

        # All named presets produce valid clamped values
        for p in presets:
            wd.cam = p
            z, fx, fy, rot = wd.camera(0.5)
            self.assertGreaterEqual(z, 1.0)
            self.assertGreater(fx, 0)
            self.assertGreater(fy, 0)


if __name__ == "__main__":
    unittest.main()
