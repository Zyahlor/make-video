"""Shot library. Each shot is built from its story.json spec + timeline, and drawn per frame:
world (cached background + actors + world props) -> lighting -> overlays -> grade -> screen overlays."""
import math, random
import skia
from .kit import *
from .sets import SETS, block
from .props import DOCS, draw_prop, sleeve, bills, arrow
from .fx import poplabel, stamp, tag, lower_third, typed, ring, bubble, number_badge, draw_corner_hud, avoid_boxes, contrast_ratio, ensure_readable_style
from .templates import allow_poplabels
from .interactions import anchor_xy, prepare_interactions, draw_interactions
from .layers import build_scene_layers, composite_world, draw_set_flat, is_behind_seat
from .camera import solve_actor_layout, apply_angle_offset
from .modifiers import (
    draw_lighting_mood,
    draw_shadow_mask,
    draw_weather,
    draw_weather_scoped,
    effective_time,
    resolve_dof,
    resolve_modifiers,
    slide_offset,
    tilt_camera_adjust,
)

PADX, PADY = 420, 260
LABEL_SLOTS = [(330, -5), (560, 4), (780, -3), (200, 5)]


def colr(v, d=LIME): return NAMED.get(v, v) if v else d


DRAMATIC_EMOTIONS = ("shocked", "stressed", "angry", "scared", "excited")
TENSE_EMOTIONS = ("shocked", "stressed", "angry", "scared", "worried")


def _pose_motion(pose, t, ph, speaking=False, tremble=False):
    """Continuous pose-specific secondary arm motion ((dxL, dyL), (dxR, dyR)) so arms never freeze."""
    sp = 1.5 if speaking else 1.0
    swL = (3.5 * math.sin(t * 2.3 + ph), 5.0 * math.cos(t * 2.3 + ph))
    swR = (-3.5 * math.sin(t * 2.3 + ph + 0.7), 5.0 * math.cos(t * 2.3 + ph + 0.7))
    if pose == "wave":
        swR = (26.0 * math.sin(t * 9.5 + ph), -10.0 * math.cos(t * 9.5 + ph))
    elif pose in ("explain", "present_left"):
        swL = (10.0 * sp * math.sin(t * 4.4 + ph), -14.0 * sp * math.sin(t * 5.6 + ph))
    elif pose == "present":
        swR = (10.0 * sp * math.sin(t * 4.4 + ph), -14.0 * sp * math.sin(t * 5.6 + ph))
    elif pose == "point":
        swR = (9.0 * sp * math.sin(t * 5.2 + ph), 6.0 * sp * math.cos(t * 5.2 + ph))
    elif pose == "think":
        swR = (3.0 * math.sin(t * 3.4 + ph), 5.0 * math.cos(t * 3.4 + ph))
    elif pose == "shrug":
        up = -10.0 * abs(math.sin(t * 2.5 + ph))
        swL = (-5.0 * math.sin(t * 2.5 + ph), up)
        swR = (5.0 * math.sin(t * 2.5 + ph), up)
    elif pose == "celebrate":
        up = -18.0 * abs(math.sin(t * 7.2 + ph))
        swL = (-10.0 * math.sin(t * 7.2 + ph), up)
        swR = (10.0 * math.sin(t * 7.2 + ph), up)
    elif pose in ("stressed", "facepalm"):
        swL = (4.5 * math.sin(t * 22 + ph), 3.0 * math.cos(t * 19 + ph))
        swR = (-4.5 * math.sin(t * 21 + ph), 3.0 * math.cos(t * 23 + ph))
    if tremble:
        shx = 3.5 * math.sin(t * 38 + ph); shy = 2.5 * math.cos(t * 33 + ph)
        swL = (swL[0] + shx, swL[1] + shy)
        swR = (swR[0] - shx, swR[1] + shy)
    return swL, swR


class Actor:
    """A cast member in a shot, with pose/emotion beats, lively secondary motion, blinks, eye darts and lip-sync."""
    def __init__(self, shot, d, x, y, s, face):
        self.sh = shot; self.d = d; self.look = shot.cast[d["id"]]; self.x = d.get("x", x); self.y = y; self.s = d.get("s", s)
        self.face = d.get("face", face); self.ph = (sum(map(ord, d["id"])) % 17) / 3.0
        self.base = dict(pose=d.get("pose", "idle"), emotion=d.get("emotion", "neutral"), face=self.face,
                         posture=d.get("posture", "stand"), view=d.get("view", "front"))
        self.cur_posture = self.base["posture"]
        self.cur_x = self.x
        self.seat = d.get("seat")
        self.layer = d.get("layer") or ("behind" if is_behind_seat(self.seat) else "mid")
        self.beats = sorted([dict(b, t=shot.cue(b.get("at"))) for b in shot.spec.get("beats", []) if b.get("who", d["id"]) == d["id"]]
                            + [dict(b, t=shot.cue(b.get("at"))) for b in d.get("beats", [])], key=lambda b: b["t"])
        talk_spec = d.get("talk", shot.spec.get("talk") if shot.spec.get("who") == d["id"] else None)
        if talk_spec is None and d.get("talk") is not False and (shot.spec.get("auto_talk") or shot.tl.story.get("auto_talk")):
            if shot.spec.get("who") in (None, d["id"]) and d.get("view", "front") != "back":
                talk_spec = True
        self.talk = shot.tl.talk_spans(shot.sh, talk_spec)
        self.walk = d.get("walk"); self.enter = d.get("enter"); self.exit = d.get("exit")
        self.head = (self.x, self.y - 420 * self.s)

    def state(self, t):
        st = dict(self.base); prev = dict(self.base); tb = self.sh.t0
        for b in self.beats:
            if t >= b["t"]:
                prev = dict(st); tb = b["t"]
                for k in ("pose", "emotion", "face", "posture", "view"):
                    if k in b: st[k] = b[k]
        return st, prev, tb

    def pos_x(self, t):
        """Current world x and walking direction (0 if stationary, +1 right, -1 left)."""
        t0, t1 = self.sh.t0, self.sh.t1
        x = self.x; wdir = 0
        if self.walk:
            u = K(t, t0 + .1, max(.5, (t1 - t0) - .4))
            x = lerp(self.walk[0], self.walk[1], u)
            if 0 < u < 1: wdir = 1 if self.walk[1] >= self.walk[0] else -1
        elif self.enter:
            u = K(t, t0, 1.15); x0 = -260 if self.enter == "left" else W + 260
            x = lerp(x0, self.x, ease_out(u))
            if u < .97: wdir = 1 if self.enter == "left" else -1
        # In-shot beat locomotion: {"at": ..., "walk_to": target_x, "dur": 1.2}
        cur_base = x
        for b in self.beats:
            if "walk_to" in b and t >= b["t"]:
                dur = float(b.get("dur", 1.2))
                u = K(t, b["t"], max(0.25, dur))
                nxt = float(b["walk_to"])
                x = lerp(cur_base, nxt, ease(u))
                if 0 < u < 0.98: wdir = 1 if nxt >= cur_base else -1
                cur_base = nxt
        if self.exit:
            u = K(t, t1 - 1.15, 1.05); x1 = -300 if self.exit == "left" else W + 300
            if u > 0:
                x = lerp(x, x1, u * u)
                wdir = 1 if self.exit == "right" else -1
        return x, wdir

    def mouth_at(self, t):
        for a, b in self.talk:
            if a - .02 <= t <= b: return self.sh.mouth(t)
        return None

    def draw(self, c, t):
        st, prev, tb = self.state(t); t0, t1 = self.sh.t0, self.sh.t1
        eyes, mouth, brow, btilt, ex = EMOTIONS.get(st["emotion"], EMOTIONS["neutral"])
        k = K(t, tb, .32); pa = POSES.get(prev["pose"], POSES["idle"]); pb = POSES.get(st["pose"], POSES["idle"])
        arms = tuple((pa[i], pb[i], k) if pa[i] != pb[i] and k < 1 else pb[i] for i in range(2))
        face = lerp(prev["face"], st["face"], back(k, 1.2)) if prev["face"] != st["face"] else st["face"]
        x, wdir = self.pos_x(t)
        self.cur_x = x
        walking = wdir != 0
        legs = None
        breath = math.sin(t * 2.4 + self.ph)
        bob = 4.0 + 3.6 * breath
        tilt = 2.4 * math.sin(t * 1.85 + self.ph) + 0.9 * math.sin(t * 4.1 + self.ph * 1.7)
        lean = 1.5 * math.sin(t * 1.25 + self.ph * 1.3)
        d_dir = 1 if face >= 0 else -1
        if walking:
            ph = (t - t0) * 5.4
            legs = walk_legs(ph)
            bob = 6.5 * abs(math.sin(ph))
            tilt = 2.0 * math.sin(ph)
            lean = 4.2 * wdir
            face = .72 * wdir
            d_dir = wdir
            waL, waR = walk_arms(ph, d_dir=wdir, amp=0.9)
            arms = (waL if pb[0] == "down" else arms[0], waR if pb[1] == "down" else arms[1])
        m = None if st["view"] == "back" else self.mouth_at(t)
        speaking = m in ("open", "mid")
        if m:
            mouth = {'open': 'open', 'mid': 'mid', 'closed': mouth if mouth in ('smile', 'gentle', 'smirk', 'flat', 'frown', 'wavy', 'hmm') else 'flat'}[m]
            if speaking:
                bob += 4.5 if m == 'open' else 2.0
                tilt += 2.2 * math.sin(t * 8.5 + self.ph)
        # Natural eye blinks (with occasional double-blink)
        if eyes != 'closed' and (blink(t, 2.9, self.ph) or blink(t, 7.3, self.ph + 0.22)):
            eyes = 'closed'
        if st["pose"] in ("facepalm",): eyes = 'closed'
        # Subtle eye saccades (alive gaze) when not locked by emotion
        pupil = ex.get('pupil', None)
        pupil_y = ex.get('pupil_y', 0.0)
        if pupil is None:
            seg = int((t + self.ph) / 2.3)
            pupil = 0.38 * math.sin(seg * 2.7 + self.ph * 3.1)
            pupil_y = 0.22 * math.cos(seg * 1.9 + self.ph * 2.3)
        # Emotion-specific body attitude & recoil
        if st["emotion"] in ("smug", "sad", "tired", "worried"):
            tilt -= 4.2 * d_dir
            lean += 2.2 * d_dir
        elif st["emotion"] in ("shocked", "scared"):
            recoil = 1.0 - ease_out(K(t, tb, 0.55))
            lean -= 6.5 * d_dir * recoil
            tilt -= 4.0 * d_dir * recoil
        elif st["emotion"] in ("excited", "confident", "happy"):
            lean -= 1.5 * d_dir
        tremble = bool(ex.get('tremble'))
        if tremble:
            x += 2.0 * math.sin(t * 46 + self.ph)
            tilt += 1.5 * math.sin(t * 39 + self.ph)
        self.cur_posture = st["posture"]
        sq = (.075 * math.sin(K(t, t0, .28) * math.pi)
              + (.085 * math.sin(K(t, tb, .28) * math.pi) if tb > t0 else 0)
              + (0.025 * breath))
        sweat = (t - t0) * 1.15 if ex.get('sweat') else -1
        sparkle = (t - tb) / .3 if ex.get('sparkle') and t - tb < 1.2 else 0
        arm_d = ((0.0, 0.0), (0.0, 0.0)) if walking else _pose_motion(st["pose"], t, self.ph, speaking=speaking, tremble=tremble)
        if self.sh.dark_ok:
            c.drawOval(skia.Rect(x - 145 * self.s, self.y - 29 * self.s, x + 145 * self.s, self.y + 29 * self.s), fp((0, 0, 0), 66, blur=12))
            c.drawOval(skia.Rect(x - 92 * self.s, self.y - 12 * self.s, x + 92 * self.s, self.y + 12 * self.s), fp((0, 0, 0), 93))
        draw_char(c, x, self.y, self.s, self.look, face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=btilt, arms=arms,
                  tilt=tilt, bob=bob, squash=sq, sweat=sweat,
                  light=1 if face < 0 else -1, rim='#FFE6B0' if self.sh.night else None, legs=legs,
                  pupil=pupil, pupil_y=pupil_y, sparkle=sparkle,
                  posture=st["posture"], view=st["view"], lean=lean, arm_d=arm_d, extras=ex, t=t)
        drop = 64 if st["posture"] == "sit" else 90 if st["posture"] == "kneel" else 108 if st["posture"] == "crouch" else 96 if st["posture"] == "slump" else 0
        self.head = (x, self.y + (HEAD_CY + drop) * self.s)


class Shot:
    kind = "base"; card = False; vig = .64

    def __init__(self, sh, tl, cast, env):
        self.sh = sh; self.spec = sh["spec"]; self.tl = tl; self.cast = cast; self.env = env
        self.t0, self.t1 = sh["t0"], sh["t1"]; self.f0, self.f1 = sh["f0"], sh["f1"]
        self.time = self.spec.get("time", "night"); self.night = self.time == "night"; self.dark_ok = True
        self.setname = self.spec.get("set"); self.info = None; self.bg = None; self.mask = None
        self.layers = None; self._cam_offset = (0.0, 0.0)
        self.mod = resolve_modifiers(tl.story, self.spec)
        tfx = self.mod.get("time_fx")
        if isinstance(tfx, dict) and tfx.get("at") is not None and tfx.get("freeze_t") is None:
            tfx_copy = dict(tfx)
            tfx_copy["freeze_t"] = self.cue(tfx["at"], 0.25)
            self.mod = dict(self.mod, time_fx=tfx_copy)
        self.actors = []; self.cam = self.spec.get("cam", {}); self.shakes = []; self.events = []
        self.labels = []
        for i, L in enumerate(self.spec.get("labels", [])):
            y, rot = LABEL_SLOTS[i % len(LABEL_SLOTS)]
            self.labels.append(dict(L, t=self.cue(L.get("at"), .25 + .2 * i), y=L.get("y", y), rot=L.get("rot", rot), _pinned=("x" in L and "y" in L)))
            self.events.append(("pop", self.labels[-1]["t"]))
        st = self.spec.get("stamp")
        if st:
            self.stamp = dict(st, t=self.cue(st.get("at"), .6)); self.shakes.append(self.stamp["t"]); self.events.append(("thud", self.stamp["t"]))
        else: self.stamp = None
        self.extra_sfx = [(e["name"], self.cue(e.get("at"))) for e in self.spec.get("sfx", [])]
        pol = self.spec.get("polaroid")
        self.pol = dict(pol, t=self.cue(pol.get("at"), .7)) if pol else None
        if self.pol: self.events.append(("shutter", self.pol["t"]))
        self.frozen = None

    def cue(self, at, default=0.0):
        return self.tl.cue(self.sh, at, default * (self.t1 - self.t0) if default <= 1 else default)

    def mouth(self, t): return self.env.mouth(t)

    # --- background + light caching
    def build_bg(self, c):  # override for non-set shots
        o = dict(self.spec); o.setdefault("time", self.time)
        self.info = SETS[self.setname or "void"](c, o)

    def prepare(self):
        """Cache the static background planes, the light map (multiply) and the glow map (add) for the whole shot."""
        PW, PH = W + 2 * PADX, H + 2 * PADY
        def _build_mid(c):
            res = self.build_bg(c)
            return self.info if res is None else res
        far_blur, mid_blur, fg_blur = resolve_dof(self.mod)
        layers, info = build_scene_layers(
            _build_mid, PW, PH, PADX, PADY,
            far_blur=far_blur, mid_blur=mid_blur, fg_blur=fg_blur,
        )
        self.layers = layers; self.bg = layers.mid; self.info = info; self.glow = None
        # Preserve the complete cached bitmap expected by legacy/custom draw_bg callers.
        # Standard world composition still uses the separate planes for depth/parallax.
        if layers.far is not None or layers.occluders or layers.fg is not None:
            flat_buf, flat_surface = np_surface(PW, PH)
            flat_c = flat_surface.getCanvas()
            for image in [layers.far, layers.mid] + [img for _, img in layers.occluders] + [layers.fg]:
                if image is not None:
                    flat_c.drawImage(image, 0, 0)
            self.bg = np_image(flat_buf)
        for a_ in self.actors:
            if a_.seat:
                sx, sy = anchor_xy(self, a_.seat, (a_.x, a_.y - 115 * a_.s))
                if "x" not in a_.d: a_.x = sx
                if "y" not in a_.d: a_.y = sy + 115 * a_.s
        prepare_interactions(self)
        if info.get("ambient") and info.get("lights") is not None and self.light_on():
            m, ms = np_surface(PW, PH); mc = ms.getCanvas(); mc.clear(C((255, 255, 255))); mc.save(); mc.translate(PADX, PADY)
            night(mc, info["lights"] + self.extra_lights(), info["ambient"]); mc.restore(); self.mask = np_image(m)
        bulbs = list(info.get("bulbs", [])) + self.extra_glow()
        if bulbs:
            g, gs = np_surface(PW, PH); gc = gs.getCanvas(); gc.clear(C((0, 0, 0))); gc.save(); gc.translate(PADX, PADY)
            for b in bulbs: add_light(gc, *b)
            gc.restore(); self.glow = np_image(g)

    def light_on(self): return True
    def extra_lights(self): return [('pool', a.x, a.y - 300 * a.s, 330 * a.s, .55) for a in self.actors]
    def extra_glow(self): return []

    def draw_bg(self, c): c.drawImage(self.bg, -PADX, -PADY, LINEAR)

    # --- per-frame layers
    def world(self, c, t):
        composite_world(
            c, self, t, self._cam_offset[0], self._cam_offset[1],
            actor_time_fn=lambda a: effective_time(self.mod, t, self.t0, a.d["id"]),
            prop_time=effective_time(self.mod, t, self.t0, "prop"),
        )
        draw_weather_scoped(c, self.mod, effective_time(self.mod, t, self.t0, "weather"), seed=self.sh["k"] + 1, info=self.info)

    def world_props(self, c, t, props=None):
        for p in self.spec.get("props", []) if props is None else props:
            tt = self.cue(p.get("at"), 0); u = K(t, tt, .35)
            if t >= tt:
                sc = p.get("s", .6) * back(u, 1.5)
                if p.get("on"):
                    ax, ay = anchor_xy(self, p["on"], (p.get("x", 960), p.get("y", 760)))
                    px, py = ax + p.get("dx", 0), ay - 105 * sc + p.get("dy", 0)
                else:
                    px, py = p.get("x", 1500), p.get("y", 760)
                if not p.get("pinned"):
                    sdx, sdy = slide_offset(self.mod, t, max(self.t0, tt))
                    px += sdx
                    py += sdy
                draw_prop(c, p["icon"], px, py, sc, t, rot=p.get("rot", 0), project_dir=self.tl.project_dir,
                          **{k: v for k, v in p.items() if k not in ("icon", "x", "y", "s", "at", "rot", "on", "dx", "dy", "pinned", "project_dir", "z_y", "layer")})

    def label_max_w(self, x): return max(400, min(1500, 2 * min(x, W - x) - 140))

    def _infer_bg_color(self):
        if self.spec.get("color"):
            return colr(self.spec["color"], "#F3E6C8")
        if self.setname == "black":
            return "#000000"
        if self.setname in ("void", None) and not self.night:
            return "#F3E6C8"
        return "#0A1136" if self.night else "#D9C6A5"

    def over(self, c, t):
        if not self.card and self.mod:
            t_fx = effective_time(self.mod, t, self.t0, "weather")
            draw_shadow_mask(c, self.mod, t_fx)
            draw_lighting_mood(c, self.mod, t_fx)
        show_labels = allow_poplabels(self.tl.story) or bool(self.spec.get("allow_labels"))
        signs = self.layers.signs if self.layers else (self.info or {}).get("signs", [])
        forbidden = list(signs) + [
            (a.head[0] - 130 * a.s, a.head[1] - 140 * a.s, a.head[0] + 130 * a.s, a.head[1] + 160 * a.s)
            for a in self.actors
        ]
        bg_col = self._infer_bg_color()
        for idx, L in enumerate(self.labels):
            if not (show_labels or L.get("force")): continue
            font = MARKER if L.get("font") == "marker" else None; x = L.get("x", self.label_x()); y = L["y"]
            mw = L.get("max_w", self.label_max_w(x))
            if not L.get("_pinned", "x" in L and "y" in L):
                sz = fit_size(L["text"], L.get("size", 120), mw, font)
                lw_est = min(mw, max(160.0, text_w(L["text"], sz, font) + 40.0))
                lh_est = max(80.0, sz * 1.15)
                x, y = avoid_boxes(x, y, lw_est, lh_est, forbidden)
                mw = L.get("max_w", self.label_max_w(x))
                forbidden.append((x - lw_est * 0.5, y - lh_est * 0.5, x + lw_est * 0.5, y + lh_est * 0.5))
            poplabel(c, L["text"], x, y, t - L["t"], L.get("size", 120), colr(L.get("color"), LIME if len(self.labels) < 2 or idx % 2 else CREAM), L["rot"], font, max_w=mw, bg=bg_col)
        if self.stamp:
            s = self.stamp; x = s.get("x", self.label_x()); mw = max(400, min(1100, 2 * min(x, W - x) - 260))
            stamp(c, s["text"], x, s.get("y", 640 if self.labels else 420), (t - s["t"]) / .9, s.get("rot", -9), s.get("size", 130), colr(s.get("color"), RED), max_w=mw)
        b = self.spec.get("bubble")
        if b:
            a = self.actor(b.get("who")); tb = self.cue(b.get("at"), .1)
            hx_, hy_ = (a.head if a else (960, 600))
            bw, bh = b.get("w", 560), b.get("h", 360)
            bx = b.get("x", hx_ + (380 if hx_ < 1000 else -380)); by = b.get("y", max(220, hy_ - 260))
            if not ("x" in b and "y" in b):
                bx, by = avoid_boxes(bx, by, bw, bh, forbidden)
            bubble(c, bx, by, bw, bh, t - tb, b.get("text"), b.get("icon"), (hx_ + (60 if bx > hx_ else -60), hy_ - 60), t, b.get("thought", True), project_dir=self.tl.project_dir)

    def screen(self, c, t):
        has_tag = bool(self.spec.get("tag"))
        if has_tag: tag(c, self.spec["tag"], (t - self.t0 - .2) / 1.0)
        lt = self.spec.get("lower_third")
        if lt: lower_third(c, lt["name"], lt.get("sub", ""), t - self.cue(lt.get("at"), .15), lt.get("x", 90), lt.get("y", 820 if has_tag else 930))
        if not self.card:
            if "hud" in self.spec:
                hud = self.spec["hud"]
            else:
                hud = self.tl.story.get("hud")
            if hud:
                draw_corner_hud(c, hud, t)

    def label_x(self):
        xs = [a.x for a in self.actors]
        if not xs: return 1420
        return 1440 if sum(xs) / len(xs) < 960 else 480

    def actor(self, id_):
        for a in self.actors:
            if a.d["id"] == id_: return a
        return self.actors[0] if self.actors else None

    def _clamp_cam(self, z, fx, fy):
        """Clamp camera focus inside the padded background bounds so zooms/pans never reveal black edges."""
        z = max(1.0, float(z))
        min_x = W * 0.5 / z - PADX + 48
        max_x = W + PADX - W * 0.5 / z - 48
        min_y = H * 0.5 / z - PADY + 36
        max_y = H + PADY - H * 0.5 / z - 36
        return z, max(min_x, min(max_x, fx)), max(min_y, min(max_y, fy))

    def _primary_focus(self):
        """Natural framing focus point: primary actor's upper torso/head, or screen center."""
        if not self.actors:
            return 960.0, 545.0
        a = self.actors[0]
        return float(a.x), max(380.0, min(640.0, float(a.y - 290 * a.s)))

    def _dramatic_beats(self):
        """Return timestamps of high-energy beats on actors for optional camera punch-in."""
        out = []
        for a in self.actors:
            for b in a.beats:
                if b.get("emotion") in DRAMATIC_EMOTIONS or b.get("pose") in ("facepalm", "stressed", "celebrate"):
                    out.append((b["t"], a))
        return out

    def camera(self, u):
        t = lerp(self.t0, self.t1, u)
        cam = {"preset": self.cam} if isinstance(self.cam, str) else dict(self.cam or {})
        preset = cam.get("preset")
        angle = self.spec.get("angle", cam.get("angle", "eye"))

        def _finish_cam(z_, fx_, fy_, rot_):
            z_, rot_ = tilt_camera_adjust(self.mod, u, z_, rot_, PADX, PADY)
            return apply_angle_offset(angle, z_, fx_, fy_, rot_, PADX, PADY)

        # 1. Explicit multi-keyframe camera path: cam: {keys: [{at, z, x, y, rot}, ...]}
        if "keys" in cam and len(cam["keys"]) >= 2:
            ks = sorted([(self.cue(k.get("at"), 0.0) if not isinstance(k.get("at"), (int, float)) or k.get("at", 0) > 1.0
                          else lerp(self.t0, self.t1, float(k.get("at", 0.0))), k) for k in cam["keys"]], key=lambda p: p[0])
            if t <= ks[0][0]:
                k0 = ks[0][1]; z, fx, fy, rot = k0.get("z", 1.0), k0.get("x", 960.0), k0.get("y", 545.0), k0.get("rot", 0.0)
            elif t >= ks[-1][0]:
                k1 = ks[-1][1]; z, fx, fy, rot = k1.get("z", 1.0), k1.get("x", 960.0), k1.get("y", 545.0), k1.get("rot", 0.0)
            else:
                z, fx, fy, rot = 1.0, 960.0, 545.0, 0.0
                for j in range(len(ks) - 1):
                    ta, ka = ks[j]; tb, kb = ks[j + 1]
                    if ta <= t <= tb:
                        ku = ease((t - ta) / max(tb - ta, 1e-4))
                        z = lerp(ka.get("z", 1.0), kb.get("z", 1.0), ku)
                        fx = lerp(ka.get("x", 960.0), kb.get("x", 960.0), ku)
                        fy = lerp(ka.get("y", 545.0), kb.get("y", 545.0), ku)
                        rot = lerp(ka.get("rot", 0.0), kb.get("rot", 0.0), ku)
                        break
            return _finish_cam(z, fx, fy, rot)

        # 2. Presets or default/custom zoom + focus
        ax, ay = self._primary_focus()
        e = ease(u)
        if preset == "static":
            return _finish_cam(1.0, 960.0, 545.0, 0.0)
        elif preset == "push_in":
            z0, z1 = cam.get("zoom", [1.0, 1.24])
            f0, f1 = [960.0, 545.0], [lerp(960.0, ax, 0.65), lerp(545.0, ay, 0.65)]
            rot = cam.get("rot", 0.0) * (e - .5)
        elif preset == "dramatic_zoom":
            z0, z1 = cam.get("zoom", [1.02, 1.30])
            f0, f1 = [lerp(960.0, ax, 0.35), lerp(545.0, ay, 0.35)], [ax, ay - 20]
            rot = cam.get("rot", 0.0) * e
        elif preset == "pull_out":
            z0, z1 = cam.get("zoom", [1.24, 1.0])
            f0, f1 = [lerp(960.0, ax, 0.65), lerp(545.0, ay, 0.65)], [960.0, 545.0]
            rot = cam.get("rot", 0.0) * (e - .5)
        elif preset == "pan_left":
            z0, z1 = cam.get("zoom", [1.14, 1.14])
            f0, f1 = [1100.0, 545.0], [820.0, 545.0]
            rot = cam.get("rot", 0.0) * (e - .5)
        elif preset == "pan_right":
            z0, z1 = cam.get("zoom", [1.14, 1.14])
            f0, f1 = [820.0, 545.0], [1100.0, 545.0]
            rot = cam.get("rot", 0.0) * (e - .5)
        elif preset == "dutch_in":
            z0, z1 = cam.get("zoom", [1.04, 1.22])
            f0, f1 = [960.0, 545.0], [lerp(960.0, ax, 0.5), lerp(545.0, ay, 0.5)]
            rot = cam.get("rot", -3.2) * e
        elif preset == "follow" or cam.get("follow"):
            a = self.actor(cam.get("follow")) if isinstance(cam.get("follow"), str) else (self.actors[0] if self.actors else None)
            z0, z1 = cam.get("zoom", [1.15, 1.20])
            z = lerp(z0, z1, e)
            px = a.pos_x(effective_time(self.mod, t, self.t0, a.d["id"]))[0] if a else 960.0
            py = max(430.0, min(600.0, a.y - 270 * a.s)) if a else 545.0
            rot = cam.get("rot", 0.0) * (e - .5)
            return _finish_cam(z, px, py, rot)
        else:
            z0, z1 = cam.get("zoom", [1.0, self.default_zoom()])
            f = cam.get("focus")
            if f is None:
                f0, f1 = self.default_focus()
            elif isinstance(f[0], (int, float)):
                f0, f1 = f, f
            else:
                f0, f1 = f[0], f[1]
            rot = cam.get("rot", self.default_rot()) * (e - .5)

        z = lerp(z0, z1, e)
        fx = lerp(f0[0], f1[0], e)
        fy = lerp(f0[1], f1[1], e)

        # 3. Dramatic beat punch-in (adds subtle +0.08 push toward actor on intense beats)
        if cam.get("punch", self.kind in ("wide", "dialogue", "medium", "closeup", "ots")):
            for bt, ba in self._dramatic_beats():
                if t >= bt > self.t0 + 0.15:
                    pu = ease_out(K(t, bt, 0.38))
                    z += 0.08 * pu
                    fx = lerp(fx, ba.cur_x, 0.22 * pu)
                    fy = lerp(fy, max(380.0, ba.y - 310 * ba.s), 0.22 * pu)

        # 4. Subtle organic camera drift (X/Y only, zero rotation so 2D verticals stay crisp)
        hh = cam.get("handheld", 0.6 if self.kind in ("wide", "dialogue", "medium", "closeup", "walk", "ots", "pov") else 0.0)
        if hh:
            ph_ = (self.sh["k"] * 1.7)
            fx += 3.0 * hh * math.sin(t * 0.9 + ph_)
            fy += 2.0 * hh * math.cos(t * 0.7 + ph_ * 1.3)

        return _finish_cam(z, fx, fy, rot)

    def default_zoom(self): return 1.07
    def default_focus(self): return [960.0, 545.0], [960.0, 545.0]
    def default_rot(self): return 0.0

    def sfx_events(self): return self.events + [(n, t) for n, t in self.extra_sfx]


# ---------------------------------------------------------------- kinds
_SET_FLOORS = {
    "office": 1024, "home": 1030, "street": 1000, "skyline": 1000, "board": 1060,
    "factory": 1010, "port": 1010, "cafe": 1010, "lab": 1010, "station": 980,
    "hospital": 1010, "market": 1010, "rooftop": 1010, "void": 1010,
}


class Wide(Shot):
    kind = "wide"

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "office"
        floor = _SET_FLOORS.get(self.setname, 1010)
        chars = self.spec.get("chars", [])
        prop_x = None
        for pr in self.spec.get("props", []):
            if isinstance(pr, dict) and isinstance(pr.get("x"), (int, float)) and not isinstance(pr.get("x"), bool):
                prop_x = float(pr["x"])
                break
        layout = solve_actor_layout(chars, prop_x=prop_x, shot_index=self.sh["k"])
        stagger = self.spec.get("depth") == "stagger" and len(chars) == 2
        for i, d in enumerate(chars):
            x, face = layout[i]
            s_def = (1.06 if i == 0 else 0.94) if stagger else 1.0
            self.actors.append(Actor(self, d, x, d.get("y", floor), d.get("s", s_def), face))
            if d.get("enter") or d.get("walk"): self.events.append(("steps", self.t0))
        self.pedestrians = self._build_crowd(self.spec.get("crowd"), floor)

    def _build_crowd(self, spec, floor):
        """Optional bustling crowd of depth-layered walking passersby (back, mid, foreground)."""
        if not spec:
            return []
        cfg = {"count": int(spec)} if isinstance(spec, (int, float)) else dict(spec)
        n = max(1, int(cfg.get("count", 16)))
        spd_mul = float(cfg.get("speed", 1.0))
        r = random.Random(int(cfg.get("seed", 42 + self.sh["k"])))
        palette = ['#4A5A70', '#7D5C48', '#5B6E54', '#6E526A', '#3D6278', '#8F4644', '#B58E4A', '#4B5563', '#6B7280', '#9A634C']
        hair_cols = ['#1C1B22', '#3A2A1E', '#5C4028', '#8A8A92', '#26232C']
        emotions = ['calm', 'neutral', 'thinking', 'tired', 'smile']
        out = []
        for i in range(n):
            # 50% background, 30% midground, 20% foreground passersby for rich depth parallax
            frac = i / max(1, n)
            if frac < 0.50:
                layer = "back"; y = floor - r.uniform(55, 105); s = r.uniform(0.68, 0.80)
                base_spd = r.uniform(115, 185)
            elif frac < 0.80:
                layer = "mid"; y = floor - r.uniform(14, 42); s = r.uniform(0.86, 0.95)
                base_spd = r.uniform(155, 235)
            else:
                layer = "fore"; y = floor + r.uniform(55, 115); s = r.uniform(1.16, 1.30)
                base_spd = r.uniform(220, 320)
            direction = -1 if (i % 3 != 0) else 1  # mostly opposing flow so hero weaves through the crowd
            x0 = r.uniform(-380, W + 380)
            look = make_look(dict(
                skin=r.choice(list(SKINS)),
                outfit=r.choice(['suit', 'hoodie', 'tshirt', 'dress', 'sweater']),
                color=r.choice(palette),
                hair=r.choice(['short', 'slick', 'bun', 'long', 'curly', 'bald']),
                hair_col=r.choice(hair_cols),
                glasses=r.random() < 0.22,
                hat='cap' if r.random() < 0.14 else ('fedora' if r.random() < 0.08 else None),
            ))
            out.append(dict(
                x0=x0, y=y, s=s, dir=direction, speed=base_spd * spd_mul,
                look=look, ph=r.uniform(0, 12.0), emotion=r.choice(emotions), layer=layer,
            ))
        return out

    def _draw_ped(self, c, p, t):
        span = W + 840.0
        x = ((p["x0"] + p["dir"] * p["speed"] * (t - self.t0) + 420.0) % span) - 420.0
        ph = (t - self.t0) * (4.6 + (p["speed"] / 150.0)) + p["ph"]
        legs = walk_legs(ph, stride=48, lift=20)
        arms = walk_arms(ph, d_dir=p["dir"], amp=0.85)
        bob = 5.5 * abs(math.sin(ph))
        tilt = 1.8 * math.sin(ph)
        lean = 3.8 * p["dir"]
        eyes, mouth, brow, btilt, ex = EMOTIONS.get(p["emotion"], EMOTIONS["calm"])
        if eyes != 'closed' and blink(t, 3.1, p["ph"]):
            eyes = 'closed'
        if self.dark_ok:
            c.drawOval(skia.Rect(x - 125 * p["s"], p["y"] - 24 * p["s"], x + 125 * p["s"], p["y"] + 24 * p["s"]), fp((0, 0, 0), 54, blur=10))
            c.drawOval(skia.Rect(x - 78 * p["s"], p["y"] - 10 * p["s"], x + 78 * p["s"], p["y"] + 10 * p["s"]), fp((0, 0, 0), 76))
        draw_char(
            c, x, p["y"], p["s"], p["look"], face=0.72 * p["dir"],
            eyes=eyes, mouth=mouth, brow=brow, brow_tilt=btilt, arms=arms,
            tilt=tilt, bob=bob, light=1 if p["dir"] < 0 else -1,
            rim='#FFE6B0' if self.night else None, legs=legs, lean=lean, extras=ex, t=t,
        )

    def world(self, c, t):
        ped_t = effective_time(self.mod, t, self.t0, "pedestrian")
        extra = [(float(p["y"]), 0, (lambda p_=p: self._draw_ped(c, p_, ped_t))) for p in self.pedestrians] if self.pedestrians else None
        composite_world(
            c, self, t, self._cam_offset[0], self._cam_offset[1],
            extra_items=extra,
            actor_time_fn=lambda a: effective_time(self.mod, t, self.t0, a.d["id"]),
            prop_time=effective_time(self.mod, t, self.t0, "prop"),
        )
        draw_weather_scoped(c, self.mod, effective_time(self.mod, t, self.t0, "weather"), seed=self.sh["k"] + 1, info=self.info)

    def default_zoom(self): return 1.13

    def default_focus(self):
        ax, ay = self._primary_focus()
        return [960.0, 545.0], [lerp(960.0, ax, 0.45), lerp(545.0, ay, 0.45)]


class Walk(Wide):
    kind = "walk"

    def __init__(self, sh, tl, cast, env):
        sh["spec"].setdefault("set", "street")
        chars = sh["spec"].get("chars", []); n = len(chars)
        for i, d in enumerate(chars):
            if "walk" not in d:
                off = (n - 1 - i) * 280
                d["walk"] = [80 - off, 1700 - off]
        super().__init__(sh, tl, cast, env)
        # Enable smooth camera tracking by default on walk shots unless user overrides cam
        if not self.cam:
            self.cam = {"preset": "follow", "zoom": [1.14, 1.20]}


class Medium(Shot):
    """Waist-up medium shot (1 or 2 actors) with shallow depth-of-field background and smooth push-in."""
    kind = "medium"; vig = .58

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "office"
        chars = self.spec.get("chars")
        if chars:
            default_x = {1: [960], 2: [680, 1240]}.get(len(chars), [520 + i * 440 for i in range(len(chars))])
            for i, d in enumerate(chars):
                x = default_x[i] if i < len(default_x) else 960
                face = d.get("face", (.65 if x < 960 else -.65) if len(chars) > 1 else .35)
                self.actors.append(Actor(self, d, x, d.get("y", 1210), d.get("s", 1.48), face))
                if d.get("enter") or d.get("walk"): self.events.append(("steps", self.t0))
        elif self.spec.get("who"):
            side = self.spec.get("side", "center")
            x = 760 if side == "left" else 1160 if side == "right" else 960
            face = .55 if side == "left" else -.55 if side == "right" else .35
            d = {k: v for k, v in self.spec.items() if k not in ("s", "x", "y", "labels", "props", "stamp", "beats")}
            d["id"] = self.spec["who"]; d["beats"] = []
            d.setdefault("talk", self.spec.get("talk")); d.setdefault("x", x)
            self.actors.append(Actor(self, d, x, 1210, 1.48, d.get("face", face)))
        self.dark_ok = False

    def build_bg(self, c):
        blur_begin(c, 8); c.save(); c.translate(-320, -140); c.scale(1.25, 1.25)
        o = dict(self.spec); o.setdefault("time", self.time); info = draw_set_flat(c, SETS[self.setname], o); c.restore(); c.restore()
        if info.get("ambient"): night(c, [('pool', 960, 520, 950, .58)], info["ambient"] if self.time != "day" else '#E8E2DA')
        self.info = dict(info, lights=None, bulbs=[], far_fn=None, occluders=[], fg_fn=None)

    def default_zoom(self): return 1.12

    def default_focus(self):
        ax, ay = self._primary_focus()
        return [960.0, 520.0], [lerp(960.0, ax, 0.5), lerp(520.0, ay, 0.5)]


class Closeup(Shot):
    kind = "closeup"; vig = .6

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "office"
        side = self.spec.get("side", "left"); x = 840 if side == "left" else 1080; face = .72 if side == "left" else -.72
        d = {k: v for k, v in self.spec.items() if k not in ("s", "x", "y", "labels", "props", "stamp", "beats")}
        d["id"] = self.spec["who"]; d["beats"] = []
        d.setdefault("talk", self.spec.get("talk")); d.setdefault("x", x)
        self.actors.append(Actor(self, d, x, 1390, 2.15, d.get("face", face))); self.dark_ok = False

    def build_bg(self, c):
        blur_begin(c, 13); c.save(); c.translate(-900 if self.spec.get("side", "left") == "right" else -1500, -200); c.scale(1.5, 1.5)
        o = dict(self.spec); o.setdefault("time", self.time); info = draw_set_flat(c, SETS[self.setname], o); c.restore(); c.restore()
        if info.get("ambient"): night(c, [('pool', 960, 520, 900, .55)], info["ambient"] if self.time != "day" else '#E8E2DA')
        self.info = dict(info, lights=None, bulbs=[], far_fn=None, occluders=[], fg_fn=None)

    def extra_glow(self):
        a = self.actors[0]; return [(a.x - (600 if a.x > 960 else -420), 380, 700, '#FFD98A', 36 if self.night else 18)]

    def default_zoom(self): return 1.12

    def default_focus(self):
        a = self.actors[0]
        return [960.0, 520.0], [lerp(960.0, a.x, 0.55), 485.0]

    def default_rot(self):
        return 0.0


class OTS(Shot):
    """Over-The-Shoulder cinematic shot: focused speaker on third with darkened foreground listener shoulder on opposite edge."""
    kind = "ots"; vig = 0.62

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "office"
        who = self.spec.get("who")
        fore_who = self.spec.get("fore_who")
        if not who or not fore_who or who not in self.cast or fore_who not in self.cast or fore_who == who:
            raise SystemExit(f"shot {self.sh['k']}: ots requires distinct valid 'who' and 'fore_who' in cast")
        self.side = "right" if self.spec.get("side", "left") == "right" else "left"
        self.fore_who = fore_who
        self.fore_look = self.cast[fore_who]
        self.fore_pose = self.spec.get("fore_pose", "idle")
        self.fore_ph = (sum(map(ord, fore_who)) % 17) / 3.0
        x = 640 if self.side == "left" else 1280
        face = 0.58 if self.side == "left" else -0.58
        d = {k: v for k, v in self.spec.items() if k not in ("s", "x", "y", "labels", "props", "stamp", "beats", "fore_who", "fore_pose")}
        d["id"] = who; d["beats"] = []
        d.setdefault("talk", self.spec.get("talk")); d.setdefault("x", x)
        self.actors.append(Actor(self, d, x, 1230, 1.52, d.get("face", face)))
        self.dark_ok = False

    def build_bg(self, c):
        blur_begin(c, 6); c.save()
        c.translate(-260 if self.side == "left" else -160, -120); c.scale(1.22, 1.22)
        o = dict(self.spec); o.setdefault("time", self.time)
        info = draw_set_flat(c, SETS[self.setname], o)
        c.restore(); c.restore()
        if info.get("ambient"):
            px = 640 if self.side == "left" else 1280
            night(c, [('pool', px, 520, 920, .62)], info["ambient"] if self.time != "day" else '#E8E2DA')
        self.info = dict(info, lights=None, bulbs=[], far_fn=None, occluders=[], fg_fn=None)
        return self.info

    def world(self, c, t):
        self.draw_bg(c)
        for a in self.actors:
            a.draw(c, effective_time(self.mod, t, self.t0, a.d["id"]))
        pt = effective_time(self.mod, t, self.t0, "prop")
        self.world_props(c, pt)
        draw_interactions(c, self, pt)
        fx_ = 1540 if self.side == "left" else 380
        fy_ = 1520
        fore_t = effective_time(self.mod, t, self.t0, self.fore_who)
        fore_bob = 3.5 + 3.0 * math.sin(fore_t * 2.1 + self.fore_ph)
        fore_tilt = 1.4 * math.sin(fore_t * 1.5 + self.fore_ph)
        fore_arms = POSES.get(self.fore_pose, POSES["idle"])
        inner_dir = -1 if self.side == "left" else 1
        c.saveLayer(skia.Rect(fx_ - 620, -PADY, fx_ + 620, H + PADY), None)
        draw_char(
            c, fx_, fy_, 2.25, self.fore_look,
            face=0.55 * inner_dir, arms=fore_arms, tilt=fore_tilt, bob=fore_bob,
            light=inner_dir, rim='#FFE6B0' if self.night else '#FFF0D0',
            view='back', t=fore_t,
        )
        c.drawPaint(fp((12, 16, 26), 90, blend=skia.BlendMode.kSrcATop))
        rx_ = fx_ + inner_dir * 210
        c.drawCircle(
            rx_, 660, 340,
            sp(radial(rx_, 660, 340, [col('#FFE6B0', 55), col('#FFE6B0', 18), col('#FFE6B0', 0)], [0, .45, 1]),
               blend=skia.BlendMode.kSrcATop),
        )
        c.restore()
        draw_weather_scoped(c, self.mod, effective_time(self.mod, t, self.t0, "weather"), seed=self.sh["k"] + 1, info=self.info)

    def default_zoom(self): return 1.10

    def default_focus(self):
        a = self.actors[0]
        return [960.0, 520.0], [lerp(960.0, a.x, 0.35), 495.0]


class POV(Shot):
    """First-person view shot: pure gaze (sharp multi-plane set) or held-prop foreground with breathing forearms."""
    kind = "pov"; vig = 0.56

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "street"
        who = self.spec.get("who")
        if who is not None:
            if who not in self.cast:
                raise SystemExit(f"shot {self.sh['k']}: pov uses unknown cast id '{who}'")
            self.hand = make_look(self.cast[who])
        else:
            self.hand = make_look({"color": "#58B89C", "skin": "tan"})
        self.item = self.spec.get("item")
        self.item_opts = dict(self.spec.get("item_opts") or {})
        self.hands = self.spec.get("hands", "one" if self.item else "none")
        floor = _SET_FLOORS.get(self.setname, 1010)
        chars = self.spec.get("chars", [])
        if chars:
            layout = solve_actor_layout(chars, shot_index=self.sh["k"])
            for i, d in enumerate(chars):
                x, face = layout[i]
                self.actors.append(Actor(self, d, x, d.get("y", floor), d.get("s", 0.92), face))
                if d.get("enter") or d.get("walk"):
                    self.events.append(("steps", self.t0))

    def build_bg(self, c):
        o = dict(self.spec); o.setdefault("time", self.time)
        if self.item:
            blur_begin(c, 3.5)
            info = draw_set_flat(c, SETS[self.setname], o)
            c.restore()
            self.info = dict(info, far_fn=None, occluders=[], fg_fn=None)
            return self.info
        self.info = SETS[self.setname](c, o)
        return self.info

    def extra_lights(self):
        out = super().extra_lights()
        if self.item or self.hands != "none":
            out.append(('pool', 960, 660, 480, 0.72))
        return out

    def world(self, c, t):
        super().world(c, t)
        hand_t = effective_time(self.mod, t, self.t0, self.spec.get("who") or "prop")
        prop_t = effective_time(self.mod, t, self.t0, "prop")
        if self.hands != "none" or self.item:
            sw_x = 6.0 * math.sin(hand_t * 1.7)
            sw_y = 9.0 * math.cos(hand_t * 1.4)
            cuff = self.hand.get("shirt", "#F4EFE2")
            if self.hands == "two":
                sleeve(c, 380 + sw_x * 0.5, 1280 + sw_y * 0.5, 960 + sw_x - 115, 760 + sw_y,
                       165, self.hand["suit"], cuff=cuff, skin=self.hand["skin"])
                sleeve(c, 1540 + sw_x * 0.5, 1280 + sw_y * 0.5, 960 + sw_x + 115, 760 + sw_y,
                       165, self.hand["suit"], cuff=cuff, skin=self.hand["skin"])
            elif self.hands == "one":
                sleeve(c, 1480 + sw_x * 0.5, 1280 + sw_y * 0.5, 960 + sw_x + 30, 760 + sw_y,
                       165, self.hand["suit"], cuff=cuff, skin=self.hand["skin"])
            if self.item:
                opts = dict(self.item_opts)
                opts.setdefault("shadow", False)
                opts.setdefault("rot", self.spec.get("item_rot", -4))
                opts.pop("project_dir", None)
                draw_prop(
                    c, self.item, 960 + sw_x, 650 + sw_y,
                    self.spec.get("item_scale", 1.25), prop_t,
                    project_dir=self.tl.project_dir, **opts,
                )

    def default_zoom(self): return 1.08

    def default_focus(self):
        la = self.spec.get("look_at")
        if isinstance(la, (list, tuple)) and len(la) >= 2:
            return [960.0, 545.0], [float(la[0]), float(la[1])]
        return [960.0, 545.0], [960.0, 545.0]


class Split(Shot):
    """Simultaneous 2-panel split screen with independent sets, time-of-day lighting, actors, props, and tags."""
    kind = "split"; vig = 0.52

    def __init__(self, *a):
        super().__init__(*a)
        self.dark_ok = False
        self.layout = (self.spec.get("layout") or "vertical").strip().lower()
        if self.layout not in ("vertical", "diagonal", "horizontal"):
            raise SystemExit(f"shot {self.sh['k']}: unknown split layout '{self.layout}'")

        if self.layout == "horizontal":
            raw0 = self.spec.get("top") if self.spec.get("top") is not None else (self.spec.get("left") or {})
            raw1 = self.spec.get("bottom") if self.spec.get("bottom") is not None else (self.spec.get("right") or {})
        else:
            raw0 = self.spec.get("left") if self.spec.get("left") is not None else (self.spec.get("top") or {})
            raw1 = self.spec.get("right") if self.spec.get("right") is not None else (self.spec.get("bottom") or {})

        geoms, self.seam = self._build_geometry()
        self.panels = []
        for idx, (raw, geom) in enumerate(zip((raw0, raw1), geoms)):
            p = dict(raw or {})
            pset = p.get("set") or "office"
            if pset not in SETS:
                raise SystemExit(f"shot {self.sh['k']}: split panel {idx} unknown set '{pset}'")
            ptime = p.get("time") or "day"
            floor = _SET_FLOORS.get(pset, 1010) + geom["dy"]
            panel_actors = []
            chars = p.get("chars")
            if chars:
                n = len(chars)
                if n == 1:
                    xs = [geom["cx"]]
                elif self.layout == "horizontal":
                    step = min(440.0, 1200.0 / max(1, n - 1))
                    xs = [geom["cx"] - step * (n - 1) * 0.5 + i * step for i in range(n)]
                else:
                    step = min(280.0, 680.0 / max(1, n - 1))
                    xs = [geom["cx"] - step * (n - 1) * 0.5 + i * step for i in range(n)]
                for i, cd in enumerate(chars):
                    cid = cd.get("id")
                    if not cid or cid not in self.cast:
                        raise SystemExit(f"shot {self.sh['k']}: split panel uses unknown cast id '{cid}'")
                    default_face = (0.5 if idx == 0 else -0.5) if self.layout != "horizontal" else (0.45 if i % 2 == 0 else -0.45)
                    a_ = Actor(self, cd, xs[i], cd.get("y", floor), cd.get("s", 1.0), cd.get("face", default_face))
                    self.actors.append(a_)
                    panel_actors.append(a_)
                    if cd.get("enter") or cd.get("walk"):
                        self.events.append(("steps", self.t0))
            elif p.get("who"):
                cid = p["who"]
                if cid not in self.cast:
                    raise SystemExit(f"shot {self.sh['k']}: split panel uses unknown cast id '{cid}'")
                cd = {k: v for k, v in p.items() if k not in ("set", "time", "props", "tag", "chars", "who", "x", "y", "s")}
                cd["id"] = cid
                cd.setdefault("talk", p.get("talk"))
                default_face = (0.5 if idx == 0 else -0.5) if self.layout != "horizontal" else 0.45
                a_ = Actor(self, cd, p.get("x", geom["cx"]), p.get("y", floor), p.get("s", 1.0), p.get("face", default_face))
                self.actors.append(a_)
                panel_actors.append(a_)
                if p.get("enter") or p.get("walk"):
                    self.events.append(("steps", self.t0))

            self.panels.append({
                "spec": p,
                "set": pset,
                "time": ptime,
                "path": geom["path"],
                "cx": geom["cx"],
                "cy": geom["cy"],
                "dx": geom["dx"],
                "dy": geom["dy"],
                "actors": panel_actors,
                "props": list(p.get("props") or []),
                "tag": p.get("tag"),
            })

    def _build_geometry(self):
        x0, x1 = -PADX - 40.0, W + PADX + 40.0
        y0, y1 = -PADY - 40.0, H + PADY + 40.0
        if self.layout == "horizontal":
            p0 = skia.Path(); p0.addRect(skia.Rect(x0, y0, x1, 540.0))
            p1 = skia.Path(); p1.addRect(skia.Rect(x0, 540.0, x1, y1))
            return (
                {"path": p0, "cx": 960.0, "cy": 270.0, "dx": 0.0, "dy": -270.0},
                {"path": p1, "cx": 960.0, "cy": 810.0, "dx": 0.0, "dy": 270.0},
            ), ((x0, 540.0), (x1, 540.0))
        if self.layout == "diagonal":
            slope = (860.0 - 1060.0) / float(H + 2 * PADY)
            top_x = 1060.0 + (y0 + PADY) * slope
            bot_x = 860.0 + (y1 - (H + PADY)) * slope
            p0 = skia.Path.Polygon([(x0, y0), (top_x, y0), (bot_x, y1), (x0, y1)], True)
            p1 = skia.Path.Polygon([(top_x, y0), (x1, y0), (x1, y1), (bot_x, y1)], True)
            return (
                {"path": p0, "cx": 480.0, "cy": 540.0, "dx": -480.0, "dy": 0.0},
                {"path": p1, "cx": 1440.0, "cy": 540.0, "dx": 480.0, "dy": 0.0},
            ), ((top_x, y0), (bot_x, y1))
        # vertical (default)
        p0 = skia.Path(); p0.addRect(skia.Rect(x0, y0, 960.0, y1))
        p1 = skia.Path(); p1.addRect(skia.Rect(960.0, y0, x1, y1))
        return (
            {"path": p0, "cx": 480.0, "cy": 540.0, "dx": -480.0, "dy": 0.0},
            {"path": p1, "cx": 1440.0, "cy": 540.0, "dx": 480.0, "dy": 0.0},
        ), ((960.0, y0), (960.0, y1))

    def light_on(self):
        return False

    def build_bg(self, c):
        for panel in self.panels:
            c.save()
            c.clipPath(panel["path"], doAntiAlias=True)
            c.save()
            c.translate(panel["dx"], panel["dy"])
            opt = dict(panel["spec"])
            opt["time"] = panel["time"]
            info = draw_set_flat(c, SETS[panel["set"]], opt)
            panel["info"] = info or {}
            if panel["time"] != "day" and info.get("ambient"):
                night(c, info.get("lights") or [], info["ambient"])
            c.restore()
            c.restore()
        self.info = {"floor": 1010, "ambient": None, "lights": None, "bulbs": []}
        return self.info

    def world(self, c, t):
        self.draw_bg(c)
        prev_night = self.night
        any_panel_weather = False
        try:
            for idx, panel in enumerate(self.panels):
                p_mod = resolve_modifiers(None, panel["spec"])
                if p_mod.get("weather"):
                    any_panel_weather = True
                c.save()
                c.clipPath(panel["path"], doAntiAlias=True)
                self.night = (panel["time"] == "night")
                for a in panel["actors"]:
                    a.draw(c, effective_time(self.mod, t, self.t0, a.d["id"]))
                prop_t = effective_time(self.mod, t, self.t0, "prop")
                for pr in panel["props"]:
                    tt = self.cue(pr.get("at"), 0)
                    if prop_t >= tt:
                        u = K(prop_t, tt, 0.35)
                        sc = pr.get("s", 0.6) * back(u, 1.5)
                        px = pr.get("x", panel["cx"])
                        py = pr.get("y", panel["cy"] + 160.0)
                        draw_prop(
                            c, pr["icon"], px, py, sc, prop_t,
                            rot=pr.get("rot", 0), project_dir=self.tl.project_dir,
                            **{k: v for k, v in pr.items() if k not in ("icon", "x", "y", "s", "at", "rot", "project_dir")},
                        )
                if p_mod:
                    t_pfx = effective_time(self.mod, t, self.t0, "weather")
                    c.save()
                    c.translate(panel["dx"], panel["dy"])
                    draw_weather_scoped(c, p_mod, t_pfx, seed=self.sh["k"] * 13 + idx + 1, info=panel.get("info"))
                    c.restore()
                    draw_shadow_mask(c, p_mod, t_pfx)
                    draw_lighting_mood(c, p_mod, t_pfx)
                if panel["tag"]:
                    if self.layout == "horizontal":
                        tx, ty = 75.0, (125.0 if idx == 0 else 645.0)
                    else:
                        tw = text_w(panel["tag"], 44) + 64.0
                        tx = 75.0 if idx == 0 else max(1080.0, 1845.0 - tw)
                        ty = 125.0
                    tag(c, panel["tag"], (t - self.t0 - 0.15) / 1.0, x=tx, y=ty)
                c.restore()
        finally:
            self.night = prev_night
        self.world_props(c, effective_time(self.mod, t, self.t0, "prop"))
        sx0, sy0 = self.seam[0]
        sx1, sy1 = self.seam[1]
        c.drawLine(sx0, sy0, sx1, sy1, ink(LW * 2.2, '#18161B'))
        if not any_panel_weather:
            draw_weather_scoped(c, self.mod, effective_time(self.mod, t, self.t0, "weather"), seed=self.sh["k"] + 1, info=self.info)

    def default_zoom(self): return 1.04


class Title(Shot):
    kind = "title"; card = True

    def build_bg(self, c): SETS["black"](c, {"color": self.spec.get("bg", "#000000")}); self.info = {}

    def world(self, c, t):
        self.draw_bg(c); txt = self.spec.get("text", ""); sub = self.spec.get("sub")
        if self.sh["sents"]:
            a, b = self.tl.sent_span(self.sh["sents"][0]); b = self.tl.sent_span(self.sh["sents"][-1])[1]; t0, d = a, max(.3, b - a - .15)
        else: t0, d = self.t0 + .15, .45
        typed(c, txt, t, t0, d, self.spec.get("size", 140), colr(self.spec.get("color"), '#FFFFFF'), y=H / 2 - (40 if sub else 0))
        if sub and t > t0 + d: label(c, sub, W / 2, H / 2 + 150, fit_size(sub, 64, 1500), GOLD, align='center', skew=-0.1, alpha=K(t, t0 + d, .3))

    def default_zoom(self): return 1.03


class Skyline(Shot):
    kind = "skyline"

    def __init__(self, *a):
        super().__init__(*a); self.setname = "skyline"

    def default_zoom(self): return 1.1


class Table(Shot):
    kind = "table"; vig = .46

    def __init__(self, *a):
        super().__init__(*a); self.setname = "table"; self.dark_ok = False
        self.items = [dict(it, t=self.cue(it.get("at"), .02 + .3 * i)) for i, it in enumerate(self.spec.get("items", [{"type": "newspaper"}]))]
        for it in self.items:
            self.events.append(("paper", it["t"]))
            if it.get("stamp"): it["st"] = self.cue(it["stamp"].get("at"), .65); self.shakes.append(it["st"]); self.events.append(("thud", it["st"]))
            if it.get("ring_at") is not None: it["rt"] = self.cue(it["ring_at"]); self.events.append(("scribble", it["rt"]))
        hid = self.spec.get("hand"); self.hand = make_look(self.cast[hid]) if hid in self.cast else make_look({})

    def light_on(self): return False

    def world(self, c, t):
        self.draw_bg(c); n = len(self.items)
        # slow drift-rotate only the paper layer (a rotated full-frame background is very slow to draw)
        r = self.cam.get("rot", 1.6) * (ease(K(t, self.t0, self.t1 - self.t0)) - .5)
        c.save(); c.translate(960, 540); c.rotate(r); c.translate(-960, -540); self._items(c, t, n); c.restore()

    def _items(self, c, t, n):
        slots = {1: [(760, 545, 4)], 2: [(560, 560, -5), (1300, 520, 6)], 3: [(480, 560, -6), (1000, 520, 4), (1480, 580, -3)]}.get(n, [(400 + i * 360, 540, (-1) ** i * 5) for i in range(n)])
        for i, it in enumerate(self.items):
            if t < it["t"]: continue
            x, y, rot = slots[i % len(slots)]; k = back(K(t, it["t"], .5), 1.3); fromx = -900 if x < 960 else W + 900; px = lerp(fromx, x, k)
            c.save(); c.translate(px, y); c.rotate(rot); sc = it.get("scale", .82 if n > 1 else 1.0); c.scale(sc, sc)
            DOCS[it.get("type", "newspaper")](c, it, t, K(t, it.get("rt", 1e9), .45))
            if it.get("stamp"): stamp(c, it["stamp"]["text"], it["stamp"].get("x", -60), it["stamp"].get("y", 220), (t - it["st"]) / .9, -14, it["stamp"].get("size", 96), colr(it["stamp"].get("color"), RED))
            c.restore()
            if i == 0 and t - it["t"] < 2.2:
                hx_ = px - (480 if fromx < 0 else -480); sv = 1 if fromx < 0 else -1
                sleeve(c, hx_ - 560 * sv, 700, hx_, 640, 170, self.hand['suit'], skin=self.hand['skin'])

    def label_x(self): return 1490 if len(self.items) < 2 else 960

    def label_max_w(self, x):
        if len(self.items) < 2 and x > 1200:
            return max(360, min(640, 2 * (W - x) - 140))
        return super().label_max_w(x)

    def default_zoom(self): return 1.08

    def camera(self, u):
        z, fx, fy, r = super().camera(u); return z, fx, fy, 0.0


class Map(Shot):
    kind = "map"; vig = .55

    def __init__(self, *a):
        super().__init__(*a); self.setname = "map"; self.dark_ok = False
        pl = self.spec.get("places", [{"name": "A"}, {"name": "B"}]); n = len(pl)
        for i, p in enumerate(pl):
            p.setdefault("x", 420 + i * (1080 / max(1, n - 1)) if n > 1 else 960); p.setdefault("y", 640 - (i % 2) * 110)
        self.places = pl; self.rt = self.cue(self.spec.get("at"), .15); self.events.append(("whoosh", self.rt))

    def light_on(self): return False

    def world(self, c, t):
        self.draw_bg(c); pl = self.places; dur = max(1.2, min(2.6, (self.t1 - self.rt) * .7)); u = ease(K(t, self.rt, dur)) * (len(pl) - 1)
        for p in pl:
            for k_, a_ in ((46, 30), (28, 60)): c.drawCircle(p["x"], p["y"], k_, fp('#FFD98A', a_))
            circ(c, p["x"], p["y"], 13, '#FFE9A0', LW * .7); label(c, p["name"], p["x"], p["y"] + 90, fit_size(p["name"], 62, 440), CREAM, align='center', stroke=10)
        def arc(P0, P1, f): return lerp(P0["x"], P1["x"], f), lerp(P0["y"], P1["y"], f) - 190 * math.sin(math.pi * f)
        for j in range(len(pl) - 1):
            seg = min(max(u - j, 0), 1)
            for i in range(0, 41, 2):
                if i / 40 <= seg: c.drawCircle(*arc(pl[j], pl[j + 1], i / 40), 7, fp(RED))
        if u > 0 and len(pl) > 1:
            j = min(int(u), len(pl) - 2); self.vehicle(c, arc(pl[j], pl[j + 1], min(u - j, 1)), t)

    def vehicle(self, c, pos, t):
        v = self.spec.get("vehicle", "train"); c.save(); c.translate(pos[0], pos[1] - 34)
        if v == "plane":
            poly(c, [(-70, 0), (60, -10), (80, 0), (60, 10)], '#E8E8F0', LW * .8); poly(c, [(-10, -4), (20, -60), (34, -60), (20, -4)], '#C8242C', LW * .7); poly(c, [(-60, -2), (-50, -34), (-40, -34), (-44, -2)], '#C8242C', LW * .7)
        elif v == "ship":
            poly(c, [(-80, 0), (80, 0), (60, 30), (-60, 30)], '#C8242C', LW * .8); rect(c, -30, -40, 30, 0, '#F4EFE2', LW * .7); rect(c, -8, -66, 8, -40, INK, LW * .5)
        elif v == "car":
            from .props import ICONS
            c.scale(.35, .35); ICONS['car'](c, t, {})
        else:
            rect(c, -60, -34, 40, 20, '#2B2D3C', LW * .8); rect(c, 40, -50, 76, 20, '#C8242C', LW * .8); rect(c, -44, -58, -20, -34, '#2B2D3C', LW * .7)
            for wx in (-36, 6, 54): circ(c, wx, 24, 13, '#D0A548', LW * .6)
            for i in range(3): c.drawCircle(-34 - i * 26 - (t * 40 % 26), -76 - i * 16, 14 + i * 5, fp('#C9D4FF', 90 - i * 25))
        c.restore()

    def default_zoom(self): return 1.06


class Chart(Shot):
    kind = "chart"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "board"; self.time = self.spec.get("time", "day"); self.night = False
        self.ch = self.spec.get("chart", {}); self.ct = self.cue(self.ch.get("at"), .08)
        if self.spec.get("who"):
            d = dict(id=self.spec["who"], x=140, face=.7, pose=self.spec.get("pose", "point"), emotion=self.spec.get("emotion", "confident"))
            self.actors.append(Actor(self, d, 140, 1060, .95, .7))
        self.events.append(("tick", self.ct))

    def world(self, c, t):
        super().world(c, t); x0, y0, x1, y1 = self.info["board"]; chalk = self.info["chalk"]
        inkc = '#F4F2E8' if chalk else INK; ch = self.ch; vals = ch.get("values", [1, 2, 3]); labs = ch.get("labels", [""] * len(vals))
        title = ch.get("title", ""); unit = ch.get("unit", ""); suf = ch.get("suffix", "")
        if title: label(c, title, (x0 + x1) / 2, y0 + 86, fit_size(title, 70, x1 - x0 - 120), inkc, font=FONT_HAND, align='center', skew=0)
        gx0, gy0, gx1, gy1 = x0 + 120, y0 + 140, x1 - 80, y1 - 90
        c.drawLine(gx0, gy1, gx1, gy1, ink(5, inkc)); c.drawLine(gx0, gy0, gx0, gy1, ink(5, inkc))
        vmax = max(max(vals), 1e-9) * 1.12; n = len(vals); hi = colr(ch.get("color"), '#FF6F61' if ch.get("trend") == "down" else '#5FCB72')
        if ch.get("type", "bar") == "bar":
            bw = (gx1 - gx0) / n * .56
            for i, v in enumerate(vals):
                u = ease_out(K(t, self.ct + i * .18, .7)); cx = gx0 + (i + .5) * (gx1 - gx0) / n; hgt = (gy1 - gy0) * v / vmax * u
                rect(c, cx - bw / 2, gy1 - hgt, cx + bw / 2, gy1, hi if i == ch.get("highlight", n - 1) else ('#8FB8D8' if not chalk else '#A8C8B8'), LW * .8)
                if u > .05 and ch.get("show_values", True): label(c, f"{unit}{fmt(v * u)}{suf}", cx, gy1 - hgt - 18, fit_size(f"{unit}{fmt(v)}{suf}", 48, bw * 1.6), inkc, align='center', skew=0)
                label(c, str(labs[i]) if i < len(labs) else "", cx, gy1 + 56, fit_size(str(labs[i]) if i < len(labs) else "", 42, bw * 1.8), inkc, align='center', skew=0)
        else:
            u = ease(K(t, self.ct, min(2.4, (self.t1 - self.ct) * .7))); pts = [(gx0 + 30 + i * (gx1 - gx0 - 60) / max(1, n - 1), gy1 - (gy1 - gy0) * v / vmax) for i, v in enumerate(vals)]
            p = skia.Path(); p.moveTo(*pts[0]); last = pts[0]; prev = pts[0]
            for i in range(1, n):
                seg = min(max(u * (n - 1) - (i - 1), 0), 1)
                if seg <= 0: break
                q = (lerp(pts[i - 1][0], pts[i][0], seg), lerp(pts[i - 1][1], pts[i][1], seg)); p.lineTo(*q); prev, last = pts[i - 1], q
            c.drawPath(p, ink(12, hi))
            if u > 0 and n > 1: arrow(c, prev, last, hi, 40)
            for i, (px, py) in enumerate(pts):
                if i < len(labs): label(c, str(labs[i]), px, gy1 + 56, fit_size(str(labs[i]), 42, 200), inkc, align='center', skew=0)

    def default_zoom(self): return 1.05


def fmt(v):
    if abs(v) >= 1e9: return f"{v / 1e9:.1f}B".replace(".0B", "B")
    if abs(v) >= 1e6: return f"{v / 1e6:.1f}M".replace(".0M", "M")
    if abs(v) >= 1e4: return f"{v / 1e3:.0f}K"
    if abs(v - round(v)) < 1e-6 or abs(v) >= 100: return f"{round(v):,}"
    return f"{v:.1f}"


class Counter(Shot):
    kind = "counter"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        self.v = self.spec.get("value", {"to": 100}); self.ct = self.cue(self.v.get("at"), .1)
        cmp_ = self.spec.get("compare"); self.cmp = dict(cmp_, t=self.cue(cmp_.get("at"), .6)) if cmp_ else None
        self.events += [("tick", self.ct)] + ([("pop", self.cmp["t"])] if self.cmp else [])

    def build_bg(self, c): self.info = SETS["void"](c, {"color": self.spec.get("color") or "#F3E6C8", "floor": False})

    def world(self, c, t):
        self.draw_bg(c); v = self.v; u = ease_out(K(t, self.ct, v.get("dur", 1.3)))
        if t < self.ct: return
        nf = fmt if v.get("short") else (lambda q: f"{round(q):,}" if abs(v["to"]) >= 100 else f"{q:.1f}".rstrip("0").rstrip("."))
        val = lerp(v.get("from", 0), v["to"], u); txt = f"{v.get('prefix', '')}{nf(val)}{v.get('suffix', '')}"
        full = f"{v.get('prefix', '')}{nf(v['to'])}{v.get('suffix', '')}"; size = fit_size(full, 240, 1500, MARKER); pu = pop(K(t, self.ct, .3))
        y = 470 if self.cmp or self.spec.get("caption") else 600
        bg_col = self.spec.get("color") or "#F3E6C8"
        raw_num_col = colr(v.get("color"), LIME)
        num_stroke = 12 if contrast_ratio(raw_num_col, bg_col) < 4.5 else 0
        num_col, num_stroke, num_scol = ensure_readable_style(raw_num_col, bg_col, stroke=num_stroke)
        c.save(); c.translate(960, y); c.rotate(-3); c.scale(pu, pu); label(c, txt, 0, 0, size, num_col, font=MARKER, align='center', stroke=num_stroke, stroke_col=num_scol, skew=0)
        c.restore()
        if self.spec.get("icon"): draw_prop(c, self.spec["icon"], 300, 560, .9 * back(K(t, self.ct, .4), 1.5), t, project_dir=self.tl.project_dir)
        cap = self.spec.get("caption")
        if cap:
            cap_col, cap_stroke, cap_scol = ensure_readable_style(INK, bg_col, stroke=0)
            label(c, cap, 960, y + 130, fit_size(cap, 80, 1500), cap_col, align='center', stroke=cap_stroke, stroke_col=cap_scol, skew=-0.1, alpha=K(t, self.ct + .3, .3))
        if self.cmp and t >= self.cmp["t"]:
            k = back(K(t, self.cmp["t"], .35), 1.4); c.save(); c.translate(960, 860); c.scale(k, k); c.rotate(2)
            s_ = self.cmp["text"]; size = fit_size(s_, 70, 1400); w = text_w(s_, size)
            rect(c, -w / 2 - 50, -size, w / 2 + 50, size * .55, '#FFFFFF', LW, r=20); label(c, s_, 0, 0, size, RED, align='center', skew=-0.08)
            c.restore()
            if self.cmp.get("icon"): draw_prop(c, self.cmp["icon"], 1640, 560, .8 * back(K(t, self.cmp["t"], .4), 1.5), t, project_dir=self.tl.project_dir)

    def default_zoom(self): return 1.06


class Icon(Shot):
    kind = "icon"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        ic = self.spec.get("icons", [{"name": "bulb"}]); n = len(ic); xs = {1: [960], 2: [620, 1300], 3: [460, 960, 1460]}.get(n, [300 + i * 1320 / max(1, n - 1) for i in range(n)])
        self.icons = [dict(d, t=self.cue(d.get("at"), .05 + .25 * i), x=d.get("x", xs[i]), y=d.get("y", 470)) for i, d in enumerate(ic)]
        self.events += [("pop", d["t"]) for d in self.icons]
        for d in self.spec.get("chars", []): self.actors.append(Actor(self, d, d.get("x", 1650), 1010, d.get("s", .8), d.get("face", -.6)))

    def build_bg(self, c): self.info = SETS["void"](c, {"color": self.spec.get("color") or "#F3E6C8", "floor": bool(self.spec.get("chars"))})

    def world(self, c, t):
        super().world(c, t)
        bg_col = self.spec.get("color") or "#F3E6C8"
        cap_col, cap_stroke, cap_scol = ensure_readable_style(INK, bg_col, stroke=0)
        for d in self.icons:
            if t < d["t"]: continue
            k = back(K(t, d["t"], .4), 1.6); fl = 8 * math.sin((t - d["t"]) * 2.2); sc = d.get("s", 1.6 if len(self.icons) == 1 else 1.2 if len(self.icons) == 2 else .95)
            draw_prop(c, d["name"], d["x"], d["y"] + fl, sc * k, t, project_dir=self.tl.project_dir, **{x: v for x, v in d.items() if x not in ("name", "x", "y", "s", "at", "t", "label", "project_dir")})
            if d.get("label"):
                s_ = d["label"]; mw = {1: 900, 2: 560, 3: 410}.get(len(self.icons), 320)
                label(c, s_, d["x"], d["y"] + 210 * sc + 70, fit_size(s_, 80, mw), cap_col, align='center', stroke=cap_stroke, stroke_col=cap_scol, skew=-0.1, alpha=K(t, d["t"] + .05, .2))

    def label_x(self): return 960 if len(self.icons) > 1 else 1440

    def default_zoom(self): return 1.06


class ListItem(Shot):
    kind = "list"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        if self.spec.get("who"):
            d = dict(id=self.spec["who"], emotion=self.spec.get("emotion", "confident"), pose=self.spec.get("pose", "explain"), beats=self.spec.get("char_beats", []))
            self.actors.append(Actor(self, d, 1500, 1010, 1.0, -.6))
        self.events.append(("pop", self.t0 + .1))

    def build_bg(self, c): self.info = SETS["void"](c, {"color": self.spec.get("color", "#F3E6C8"), "floor": bool(self.spec.get("who"))})

    def world(self, c, t):
        super().world(c, t); n = self.spec.get("number", 1); txt = self.spec.get("text", "")
        cx = 700 if self.actors else 960; number_badge(c, n, cx, 300, t - self.t0 - .1, colr(self.spec.get("badge"), GOLD))
        lines = wrap(txt, 110, 1000 if self.actors else 1500)
        size = 110 if len(lines) <= 2 else 84; lines = wrap(txt, size, 1000 if self.actors else 1500)
        for i, ln in enumerate(lines[:3]):
            a = K(t, self.t0 + .35 + i * .15, .25); label(c, ln, cx, 560 + i * size * 1.1, size, INK, font=FONT_HAND, align='center', skew=0, alpha=a)
        u = K(t, self.t0 + .5, .5)
        if u > 0 and lines:
            w_ = min(1300, text_w(lines[0], size, FONT_HAND)) * ease(u); y = 560 + (min(3, len(lines)) - 1) * size * 1.1 + 40
            c.drawLine(cx - w_ / 2, y, cx + w_ / 2, y + 6, ink(14, colr(self.spec.get("badge"), GOLD)))

    def default_zoom(self): return 1.05


class Versus(Shot):
    kind = "versus"; vig = .45

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        self.sides = []
        for side, x, face in (("left", 520, .5), ("right", 1400, -.5)):
            d = dict(self.spec.get(side, {})); d.setdefault("x", x); d.setdefault("face", face)
            if d.get("who"):
                d["id"] = d["who"]; self.actors.append(Actor(self, d, x, 1000, d.get("s", 1.0), face))
            self.sides.append(dict(d, t=self.cue(d.get("at"), .05 if side == "left" else .45)))
        self.events += [("pop", s_["t"]) for s_ in self.sides]

    def build_bg(self, c):
        lc, rc = self.spec.get("colors", ['#BFD9F2', '#F6C7B6'])
        c.drawRect(skia.Rect(-900, -700, 960, H + 700), fp(lc)); c.drawRect(skia.Rect(960, -700, W + 900, H + 700), fp(rc))
        c.drawRect(skia.Rect(-900, 1000, W + 900, H + 700), fp((0, 0, 0), 40)); line(c, -900, 1000, W + 900, 1000, LW)
        self.info = dict(floor=1000, ambient=None, lights=[], bulbs=[])

    def world(self, c, t):
        self.draw_bg(c)
        for a in self.actors:
            side = next(s_ for s_ in self.sides if s_.get("id") == a.d["id"])
            if t >= side["t"] - .05: a.draw(c, t)
        zz = skia.Path(); zz.moveTo(960, -700)
        for i in range(30): zz.lineTo(960 + (24 if i % 2 else -24), -700 + i * 80)
        c.drawPath(zz, ink(LW * 1.4)); u = K(t, self.t0 + .2, .35)
        if u > 0:
            c.save(); c.translate(960, 520); k = back(u, 1.6); c.scale(k, k); circ(c, 0, 0, 92, RED, LW * 1.2); label(c, "VS", 0, 34, 100, '#FFFFFF', font=MARKER, align='center', skew=0); c.restore()
        for s_ in self.sides:
            if s_.get("title"): poplabel(c, s_["title"], s_["x"], 180, t - s_["t"], 100, CREAM if s_["x"] < 960 else LIME, -3 if s_["x"] < 960 else 3)

    def default_zoom(self): return 1.04


class Crowd(Shot):
    kind = "crowd"; vig = .55

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "void"
        n = int(self.spec.get("count", 21)); r = random.Random(n); palette = ['#3B4660', '#7A5A3C', '#5A6B4A', '#6A4A6A', '#3F5F72', '#8A3A3A', '#C9A04A', '#2F6B9A']
        self.people = []
        rows = 3; per = math.ceil(n / rows)
        for i in range(n):
            row = i // per; x = 160 + (i % per) * (1600 / max(1, per - 1)) + (row % 2) * 40; y = 760 + row * 120; s = .42 + row * .1
            look = make_look(dict(skin=r.choice(list(SKINS)), outfit=r.choice(['suit', 'hoodie', 'tshirt', 'dress']), color=r.choice(palette),
                                  hair=r.choice(['short', 'slick', 'bun', 'long', 'curly', 'bald']), hair_col=r.choice(['#1C1B22', '#6B4A2A', '#C9A04A', '#8A8A92'])))
            self.people.append((x, y, s, look, r.uniform(-.6, .6), r.uniform(0, 6)))
        hid = self.spec.get("highlight"); self.hl = None
        if hid:
            self.hl = dict(t=self.cue(self.spec.get("at"), .5)); mid = len(self.people) // 2 + per // 2
            x, y, s, _, f, ph = self.people[min(mid, n - 1)]; self.people[min(mid, n - 1)] = (x, y, s, self.cast[hid], f, ph); self.hl.update(x=x, y=y, s=s)
            self.events.append(("scribble", self.hl["t"]))

    def build_bg(self, c):
        o = dict(self.spec); o.setdefault("time", self.time); o["floor"] = False; self.info = SETS[self.setname](c, o)

    def world(self, c, t):
        self.draw_bg(c); em = self.spec.get("emotion", "neutral"); e = EMOTIONS.get(em, EMOTIONS["neutral"])
        for (x, y, s, look, f, ph) in self.people:
            entity = self.spec.get("highlight") if self.hl and (x, y) == (self.hl["x"], self.hl["y"]) else "pedestrian"
            at = effective_time(self.mod, t, self.t0, entity)
            draw_char(c, x, y, s, look, face=f, eyes='closed' if blink(at, 2.6, ph) else e[0], mouth=e[1], brow=e[2], brow_tilt=e[3],
                      bob=3 * abs(math.sin(at * 2 + ph)), tilt=2 * math.sin(at * 1.7 + ph), light=-1)
        if self.hl: ring(c, self.hl["x"], self.hl["y"] - 330 * self.hl["s"], 190 * self.hl["s"] + 40, 330 * self.hl["s"] + 40, (t - self.hl["t"]) / .45)
        draw_weather_scoped(c, self.mod, effective_time(self.mod, t, self.t0, "weather"), seed=self.sh["k"] + 1, info=self.info)

    def light_on(self): return self.time != "day"
    def extra_lights(self): return []


class Floorplan(Shot):
    """Top-down architectural tactical floorplan with rooms, glowing zones, animated route, and pulsing markers."""
    kind = "floorplan"; vig = .48

    def light_on(self): return False

    def build_bg(self, c):
        c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), fp("#0C121E"))
        # Subtle architectural blueprint grid
        for gx in range(-400, W + 400, 64):
            line(c, gx, -240, gx, H + 240, 1.5, "#1A263A", 140)
        for gy in range(-240, H + 240, 64):
            line(c, -400, gy, W + 400, gy, 1.5, "#1A263A", 140)
        self.info = {"floor": H, "ambient": None, "lights": None, "bulbs": []}
        return self.info

    def world(self, c, t):
        self.draw_bg(c)
        title = str(self.spec.get("title") or "SƠ ĐỒ MẶT BẰNG")
        clock_txt = str(self.spec.get("clock") or "")
        # Top tactical header bar
        rect(c, 80, 48, W - 80, 128, "#131C2E", 3, r=10, v="#2C3E5C")
        label(c, title, 120, 104, fit_size(title, 44, 1220), "#E6F1FF", align="left")
        if clock_txt:
            rect(c, W - 330, 62, W - 104, 114, "#0B2E22", 2.5, r=8, v="#28FF9A")
            label(c, clock_txt, W - 217, 102, 36, "#28FF9A", align="center")

        rooms = self.spec.get("rooms") or [
            {"name": "KHU CHÍNH", "x": 160, "y": 170, "w": 1060, "h": 760, "color": "#141E30"},
            {"name": "PHÒNG VIP 2", "x": 1240, "y": 170, "w": 520, "h": 420, "color": "#261E14", "glow": "#FFB84D"},
            {"name": "BẾP / KHO", "x": 1240, "y": 610, "w": 520, "h": 320, "color": "#0F261D", "glow": "#28FF9A"},
        ]
        for rm in rooms:
            rx, ry, rw, rh = float(rm["x"]), float(rm["y"]), float(rm["w"]), float(rm["h"])
            rcol = rm.get("color", "#141E30")
            glow = rm.get("glow")
            rect(c, rx, ry, rx + rw, ry + rh, rcol, 6, r=6, v=glow or "#4E6A8F")
            if glow:
                c.drawRect(skia.Rect(rx + 6, ry + 6, rx + rw - 6, ry + rh - 6), fp(glow, 24))
            if rm.get("name"):
                label(c, str(rm["name"]), rx + 24, ry + 48, 30, glow or "#9BB4D4", align="left")

        # Optional furniture rows (e.g., PC monitor banks or store shelves)
        for row in self.spec.get("furniture") or []:
            fx, fy, fw, fh = float(row["x"]), float(row["y"]), float(row["w"]), float(row["h"])
            fcol = row.get("color", "#26B5E8")
            rect(c, fx, fy, fx + fw, fy + fh, "#1B293E", 2.5, r=4, v=fcol)
            c.drawRect(skia.Rect(fx + 6, fy + 6, fx + fw - 6, fy + 14), fp(fcol, 190))

        # Animated dotted tactical route
        route = self.spec.get("route") or []
        if len(route) >= 2:
            prog = ease(K(t, self.t0 + 0.35, max(0.8, (self.t1 - self.t0) * 0.65)))
            segs = len(route) - 1
            for i in range(segs):
                seg_u = max(0.0, min(1.0, prog * segs - i))
                if seg_u <= 0.0:
                    continue
                x0, y0 = float(route[i][0]), float(route[i][1])
                x1, y1 = float(route[i + 1][0]), float(route[i + 1][1])
                ex, ey = lerp(x0, x1, seg_u), lerp(y0, y1, seg_u)
                line(c, x0, y0, ex, ey, 7, "#FFE24A", 230)

        # Pulsing tactical markers (hero / threats / EXIT)
        for mk in self.spec.get("markers") or []:
            mx, my = float(mk["x"]), float(mk["y"])
            mcol = mk.get("color", "#FF4757")
            rad = float(mk.get("r", 20))
            if mk.get("pulse", True):
                p = ((t - self.t0) * 1.4 + (mx + my) * 0.002) % 1.0
                c.drawCircle(mx, my, rad + p * 38.0, ink(4.0, mcol, int(210 * (1.0 - p))))
            circ(c, mx, my, rad, mcol, 4, v="#0A0E16")
            if mk.get("label"):
                label(c, str(mk["label"]), mx, my - rad - 12, 26, "#FFFFFF", align="center", stroke=5, stroke_col="#0A0E16")


class UIScreen(Shot):
    """Full-frame diegetic software UI ('grid' PC manager or 'rpg_choice' terminal + character card)."""
    kind = "ui_screen"; vig = .42

    def light_on(self): return False

    def build_bg(self, c):
        c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), fp("#0D1119"))
        self.info = {"floor": H, "ambient": None, "lights": None, "bulbs": []}
        return self.info

    def world(self, c, t):
        self.draw_bg(c)
        mode = str(self.spec.get("mode") or "grid").strip().lower()
        u = K(t, self.t0, max(0.5, self.t1 - self.t0))

        if mode == "rpg_choice":
            # Left: dark terminal chat progressively revealing lines
            rect(c, 90, 120, 960, 950, "#111622", 4, r=14, v="#2C3A52")
            rect(c, 90, 120, 960, 185, "#182132", 3, r=10, v="#2C3A52")
            term_title = str(self.spec.get("terminal_title") or "LAN CHAT · PORT #51")
            label(c, term_title, 125, 166, 32, "#70E1FF", align="left")
            lines = self.spec.get("lines") or ["> đưa đây", "> nhanh lên", "> không thì đừng trách"]
            for idx, ln in enumerate(lines[:7]):
                lt = self.t0 + 0.35 + idx * 0.75
                if t >= lt:
                    alpha = min(1.0, (t - lt) / 0.25)
                    col_l = "#FF6B78" if idx == len(lines) - 1 else "#D9E8F5"
                    label(c, str(ln), 130, 270 + idx * 88, 46, col_l, align="left", alpha=alpha)

            # Right: gold-framed RPG NPC card + inventory slots + action button
            rect(c, 1030, 120, 1830, 950, "#151A26", 6, r=18, v="#E5B84B")
            card_title = str(self.spec.get("card_title") or "NPC · BẾP")
            rect(c, 1080, 165, 1780, 250, "#242018", 3, r=10, v="#E5B84B")
            label(c, card_title, 1430, 224, 48, "#FFE26A", align="center")

            # Inventory resource slots
            slots = self.spec.get("slots") or [
                {"label": "NƯỚC: 20L", "color": "#2980B9"},
                {"label": "MÌ BÒ: 14", "color": "#C0392B"},
            ]
            for si, sl in enumerate(slots[:3]):
                sy = 310 + si * 125
                scol = sl.get("color", "#2980B9")
                rect(c, 1110, sy, 1750, sy + 94, scol, 4, r=12, v="#0A0D14")
                label(c, str(sl.get("label", "")), 1430, sy + 64, 42, "#FFFFFF", align="center", stroke=5, stroke_col="#0A0D14")

            # Pulsing moral-choice action button
            btn_txt = str(self.spec.get("action_label") or "CHIẾM")
            btn_col = str(self.spec.get("action_color") or "#E53935")
            pulse = 1.0 + 0.03 * math.sin((t - self.t0) * 6.5)
            c.save()
            c.translate(1430, 815)
            c.scale(pulse, pulse)
            rect(c, -260, -64, 260, 64, btn_col, 6, r=16, v="#FFFFFF")
            label(c, btn_txt, 0, 22, 56, "#FFFFFF", align="center", stroke=6, stroke_col="#18161B")
            c.restore()
            return

        # Default mode: "grid" (e.g. QUẢN LÝ PHÒNG MÁY 60 tiles + live clock + animated cursor)
        title = str(self.spec.get("title") or "QUẢN LÝ PHÒNG MÁY")
        clock_txt = str(self.spec.get("clock") or "03:11")
        subtitle = str(self.spec.get("subtitle") or "ĐANG CHƠI: 19/60 · COMBO ĐÊM 22:00-06:00")
        rect(c, 70, 48, W - 70, 146, "#151D2C", 4, r=12, v="#2C3E5C")
        label(c, title, 110, 112, 46, "#FFFFFF", align="left")
        label(c, subtitle, 820, 112, 32, "#7BE3FF", align="left")
        rect(c, W - 290, 66, W - 96, 128, "#0E2920", 3, r=8, v="#28FF9A")
        label(c, clock_txt, W - 193, 114, 42, "#28FF9A", align="center")

        cols = int(self.spec.get("cols", 10))
        rows = int(self.spec.get("rows", 6))
        active_set = set(self.spec.get("active") or [4, 7, 12, 14, 16, 19, 24, 31, 38, 44])
        alert_set = set(self.spec.get("alert") or [12, 14])
        vip_set = set(self.spec.get("vip") or [51, 52])
        target_tile = int(self.spec.get("cursor_tile", 14))

        gx0, gy0, gw, gh = 86.0, 180.0, W - 172.0, H - 245.0
        cw, ch = gw / cols, gh / rows
        cursor_xy = (gx0 + gw * 0.5, gy0 + gh * 0.5)
        for idx in range(cols * rows):
            num = idx + 1
            r_i, c_i = divmod(idx, cols)
            tx0 = gx0 + c_i * cw + 8
            ty0 = gy0 + r_i * ch + 8
            tx1 = gx0 + (c_i + 1) * cw - 8
            ty1 = gy0 + (r_i + 1) * ch - 8
            if num in alert_set:
                blink_on = ((t - self.t0) * 3.0) % 1.0 < 0.65
                bg = "#9E1C28" if blink_on else "#52121A"
                bd = "#FF4D5E"
            elif num in vip_set:
                bg = "#4A3614"; bd = "#FFB84D"
            elif num in active_set:
                bg = "#133E52"; bd = "#38D9FF"
            else:
                bg = "#182030"; bd = "#2A364D"
            rect(c, tx0, ty0, tx1, ty1, bg, 3, r=10, v=bd)
            tag_num = f"VIP {num}" if num in vip_set else f"#{num:02d}"
            label(c, tag_num, (tx0 + tx1) * 0.5, (ty0 + ty1) * 0.5 + 12, 28, "#FFFFFF", align="center")
            if num == target_tile:
                cursor_xy = ((tx0 + tx1) * 0.5, (ty0 + ty1) * 0.5)

        # Animated mouse cursor gliding toward target tile
        cu = ease(min(1.0, u * 1.45))
        cx = lerp(W * 0.78, cursor_xy[0], cu)
        cy = lerp(H * 0.82, cursor_xy[1], cu)
        poly(c, [(cx, cy), (cx, cy + 44), (cx + 13, cy + 32), (cx + 28, cy + 32)], "#FFFFFF", 3, v="#0A0E16")


KINDS = dict(wide=Wide, dialogue=Wide, walk=Walk, medium=Medium, closeup=Closeup, ots=OTS, pov=POV, split=Split,
             floorplan=Floorplan, ui_screen=UIScreen,
             title=Title, skyline=Skyline, table=Table, map=Map, chart=Chart,
             counter=Counter, icon=Icon, list=ListItem, versus=Versus, crowd=Crowd)


from .letter_scenes import install as _install_letter_scenes
_install_letter_scenes(Shot, Actor, KINDS)
from .inserts import install_insert as _install_insert
_install_insert(Shot, KINDS)

_BASE_KINDS = dict(KINDS)


def load_custom_shots(project_dir):
    """Reset KINDS to built-ins and optionally load <project_dir>/custom_shots.py via register(Shot, Actor, kinds)."""
    import hashlib, importlib.util, os
    KINDS.clear(); KINDS.update(_BASE_KINDS)
    if not project_dir:
        return ""
    path = os.path.join(project_dir, "custom_shots.py")
    if not os.path.isfile(path):
        return ""
    with open(path, "rb") as f:
        data = f.read()
    digest = hashlib.sha256(data).hexdigest()[:16]
    spec = importlib.util.spec_from_file_location("_project_custom_shots", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if hasattr(mod, "register"):
        mod.register(Shot, Actor, KINDS)
    return digest


def build(sh, tl, cast, env):
    k = sh["spec"].get("kind", "wide")
    if k not in KINDS: raise SystemExit(f"shot {sh['k']}: unknown kind '{k}'. Kinds: {', '.join(KINDS)}")
    s = KINDS[k](sh, tl, cast, env); s.prepare(); return s
