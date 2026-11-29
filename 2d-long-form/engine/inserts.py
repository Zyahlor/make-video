"""Parameterized physical close-up insert shots (kind='insert') for narrative storytelling."""
from __future__ import annotations
import math
import skia
from .kit import (
    W, H, LW, INK, RED, GOLD, CREAM, FONT_HAND, LANG,
    fp, ink, rect, circ, oval, line, poly, shape, label, fit_size,
    make_look, draw_char, lerp, ease, ease_out, pop, K, linear, hx,
)
from .props import soft_shadow, sleeve, draw_prop
from .modifiers import effective_time, draw_weather

UNIVERSAL_ACTIONS = (
    "hold_inspect", "surface_slide", "pour_spill", "press_toggle", "open_reveal", "measure_compare",
)

INSERT_ACTIONS = (
    "drawer_pull",
    "envelope",
    "note_read",
    "hand_write",
    "slot_drop",
    "counter_item",
    "bench_work",
    "window_travel",
) + UNIVERSAL_ACTIONS


def _wood_bg(c, base="#7E5C42", grain="#684A34", vertical=False):
    c.drawRect(skia.Rect(-600, -400, W + 600, H + 400), fp(base))
    if vertical:
        for xx in range(-500, W + 600, 150):
            line(c, xx, -400, xx, H + 400, 3, grain)
    else:
        for yy in range(-300, H + 400, 130):
            line(c, -600, yy, W + 600, yy, 3, grain)


def _draw_postmark(c, pm: dict, x: float, y: float, u: float):
    """Draw a diegetic ink postmark (circle, ship, or mountain) stamped onto an envelope."""
    if u <= 0:
        return
    sc = 1.35 - 0.35 * ease_out(min(u * 4.0, 1.0))
    a = min(1.0, u * 6.0)
    col_ = pm.get("color", "#4B3E36")
    sh = pm.get("shape", "circle")
    c.save()
    c.translate(x, y)
    c.rotate(pm.get("rot", -10))
    c.scale(sc, sc)
    if sh == "circle":
        c.drawCircle(0, 0, 74, ink(4.5, col_, 220 * a))
        c.drawCircle(0, 0, 58, ink(2.2, col_, 190 * a))
        for dy in (-22, 0, 22):
            line(c, 74, dy, 168, dy + 6 * math.sin(dy), 3, col_, 170 * a)
        txt = pm.get("text", "TUẦN TRƯỚC" if LANG == "vi" else "LAST WEEK")
        label(c, txt, 0, 7, fit_size(txt, 22, 108), col_, align="center", skew=0, alpha=0.88 * a)
    elif sh == "ship":
        c.drawCircle(0, 0, 68, ink(4.0, col_, 210 * a))
        poly(c, [(-40, 12), (40, 12), (28, 32), (-28, 32)], col_, 0)
        rect(c, -16, -14, 16, 12, col_, 0)
        line(c, 0, -14, 0, -34, 4, col_, 220 * a)
        line(c, -44, 42, 44, 42, 3, col_, 180 * a)
    elif sh == "mountain":
        c.drawCircle(0, 0, 68, ink(4.0, col_, 210 * a))
        p = skia.Path()
        p.moveTo(-46, 26); p.lineTo(-10, -30); p.lineTo(14, 8); p.lineTo(30, -16); p.lineTo(50, 26)
        c.drawPath(p, ink(5, col_, 220 * a))
        line(c, -48, 34, 48, 34, 3, col_, 180 * a)
    c.restore()


def _draw_envelope_card(c, x, y, w, h, side="front", opened=0.0, stamp_year="1946", lines=None, destination=None):
    """Draw a tactile aged paper envelope centred at (x, y)."""
    hw, hh = w / 2.0, h / 2.0
    c.save()
    c.translate(x, y)
    soft_shadow(c, -hw + 12, -hh + 14, hw + 18, hh + 20)
    rect(c, -hw, -hh, hw, hh, "#E9D8B0", LW, r=8)
    if side == "back" or opened > 0:
        if opened > 0:
            # inner letter paper peeking upward as flap opens
            peek = 120 * opened
            rect(c, -hw + 44, -hh - peek + 18, hw - 44, hh - 36, "#F6EBD0", LW * .75, r=4)
            for i in range(3):
                line(c, -hw + 95, -hh - peek + 65 + i * 36, hw - 140, -hh - peek + 65 + i * 36, 3.5, "#8E7E66")
        line(c, -hw + 4, hh - 4, 0, -16, 4, "#AE9972")
        line(c, hw - 4, hh - 4, 0, -16, 4, "#AE9972")
        flap_tip_y = lerp(42, -hh - 210, opened)
        poly(c, [(-hw, -hh), (0, flap_tip_y), (hw, -hh)], "#F1E3C2", LW * .85)
        if destination:
            label(c, destination, 0, hh - 88, fit_size(destination, 58, w - 160, FONT_HAND), "#3E342C",
                  font=FONT_HAND, align="center", skew=0)
    else:
        # vintage postage stamp top-right
        sx0, sy0, sx1, sy1 = hw - 178, -hh + 44, hw - 48, -hh + 206
        rect(c, sx0, sy0, sx1, sy1, "#A84A4E", LW * .7)
        rect(c, sx0 + 12, sy0 + 12, sx1 - 12, sy1 - 12, "#DEC0A0", 2.5)
        if stamp_year:
            label(c, str(stamp_year), (sx0 + sx1) / 2, sy1 - 28, fit_size(str(stamp_year), 34, 96), "#4E2629",
                  align="center", skew=0)
        # handwritten address lines
        addr = lines or []
        y0 = -20 if len(addr) <= 2 else -55
        for i, ln in enumerate(addr[:4]):
            sz = fit_size(str(ln), 54, w - 260, FONT_HAND)
            label(c, str(ln), -hw + 95, y0 + i * 74, sz, "#2E2620", font=FONT_HAND, skew=0)
    c.restore()


def install_insert(Shot, kinds):
    class Insert(Shot):
        kind = "insert"
        vig = 0.48

        def __init__(self, *a):
            super().__init__(*a)
            self.action = self.spec.get("action", "envelope")
            if self.action not in INSERT_ACTIONS:
                raise SystemExit(f"shot {self.sh['k']}: unknown insert action '{self.action}'. Options: {', '.join(INSERT_ACTIONS)}")
            self.setname = "void"
            self.dark_ok = False
            hid = self.spec.get("who")
            self.hand = make_look(self.cast[hid]) if hid in self.cast else make_look({"color": "#D99D36", "skin": "tan"})

        def light_on(self):
            return False

        def default_zoom(self):
            return 1.05

        def build_bg(self, c):
            act = self.action
            if act in UNIVERSAL_ACTIONS:
                _wood_bg(c, "#7D604B", "#69503E")
                line(c, -600, 780, W + 600, 780, LW, "#493A30")
            elif act == "drawer_pull":
                c.drawRect(skia.Rect(-600, -400, W + 600, 815), fp("#6A5848"))
                c.drawRect(skia.Rect(-600, 815, W + 600, H + 400), fp("#84694F"))
                for xx in range(-500, W + 600, 180):
                    line(c, xx, 815, xx - 220, H + 300, 3.5, "#69523D")
                line(c, -600, 815, W + 600, 815, LW)
                # lower cabinet body on right
                rect(c, 860, 120, 1880, 865, "#724B33", LW)
                rect(c, 910, 175, 1820, 425, "#946A47", LW * .8)
                circ(c, 1365, 300, 16, "#D6B26B", LW * .6)
                # dark open cavity for bottom drawer
                rect(c, 910, 470, 1820, 805, "#2F241E", LW * .8)
                # actor's shoe resting on floor on left
                poly(c, [(210, 740), (330, 740), (355, 895), (210, 895)], "#484E5A", LW * .8)
                rect(c, 200, 885, 455, 955, "#4E3A2C", LW, r=28)
                line(c, 215, 938, 445, 938, 5, "#2C2018")
            elif act in ("envelope", "note_read", "hand_write"):
                _wood_bg(c, "#7D5B41" if act != "note_read" else "#5D4432",
                         "#664833" if act != "note_read" else "#493426")
                if act == "hand_write":
                    has_env = self.spec.get("stamp_at") is not None
                    px0, px1 = (240, 1110) if has_env else (460, 1455)
                    soft_shadow(c, px0 + 12, 106, px1 + 13, 996)
                    rect(c, px0, 95, px1, 985, "#F6EBD0", LW, r=6)
                    # subtle ruled lines on the inner letter sheet
                    for ly in range(260, 900, 104):
                        line(c, px0 + 68, ly + 12, px1 - 68, ly + 12, 2, "#D5C5A3", 170)
                    if has_env:
                        # separate envelope resting beside the letter sheet on the right
                        c.save(); c.translate(1505, 455); c.rotate(5)
                        soft_shadow(c, -238, -148, 252, 162)
                        rect(c, -245, -155, 245, 155, "#E9D8B0", LW * .9, r=6)
                        for ly in (-10, 40):
                            line(c, -165, ly, 85, ly, 3.5, "#9A886A")
                        c.restore()
            elif act == "slot_drop":
                if self.spec.get("target") == "door":
                    _wood_bg(c, "#7C543A", "#603F2A", vertical=True)
                    rect(c, 540, 380, 1380, 560, "#B8934A", LW, r=18)
                    rect(c, 600, 435, 1320, 505, "#221C1A", LW * .8, r=8)
                else:
                    c.drawRect(skia.Rect(-600, -400, W + 600, H + 400), fp("#96B2BE"))
                    rect(c, 500, 80, 1420, 1140, "#C6333C", LW, r=70)
                    rect(c, 440, 50, 1480, 175, "#DF4C50", LW, r=30)
                    rect(c, 610, 390, 1310, 475, "#231E26", LW, r=12)
                    txt = self.spec.get("label", "THƯ" if LANG == "vi" else "MAIL")
                    label(c, txt, 960, 620, 108, CREAM, align="center", skew=0)
                    rect(c, 620, 710, 1300, 1030, "#A0252E", LW * .8, r=16)
                    circ(c, 1190, 870, 22, GOLD, LW * .6)
            elif act == "counter_item":
                surf_t = self.spec.get("surface", "counter")
                if surf_t == "floor_door":
                    c.drawRect(skia.Rect(-600, -400, W + 600, 340), fp("#5D4534"))
                    line(c, -600, 340, W + 600, 340, LW)
                    _wood_bg(c, "#8D7156", "#745B44")
                    c.drawRect(skia.Rect(-600, -400, W + 600, 340), fp("#5D4534"))
                    line(c, -600, 340, W + 600, 340, LW * 1.2)
                    line(c, -600, 355, W + 600, 355, 10, "#241B15", 130)
                else:
                    _wood_bg(c, "#8E6342" if surf_t == "counter" else "#7A583E", "#754F33")
                    rect(c, -600, -400, W + 600, 120, "#503929", LW)
            elif act == "bench_work":
                _wood_bg(c, "#6E4F38", "#573D2B")
                # warm lamp pool highlight
                c.drawCircle(960, 460, 620, fp("#FFE6A4", 36))
                if self.spec.get("prop", "radio") == "clock":
                    circ(c, 960, 540, 260, "#C9A868", LW * 1.2)
                    circ(c, 960, 540, 215, "#F5EAD0", LW * .8)
                    for i in range(12):
                        ang = i * math.pi / 6
                        line(c, 960 + 175 * math.cos(ang), 540 + 175 * math.sin(ang),
                             960 + 200 * math.cos(ang), 540 + 200 * math.sin(ang), 5, INK)
                    circ(c, 900, 560, 52, "#D4B26A", LW * .6); circ(c, 1015, 515, 38, "#B89552", LW * .6)
                else:
                    # large detailed vintage tabletop radio
                    line(c, 1240, 285, 1480, 60, LW * 1.1, "#6C727A"); circ(c, 1480, 60, 14, "#D0D4DC", LW * .6)
                    soft_shadow(c, 535, 295, 1405, 835)
                    rect(c, 520, 280, 1390, 820, "#875736", LW * 1.1, r=34)
                    rect(c, 575, 335, 1335, 495, "#F2E2B8", LW * .8, r=14)
                    for xx in range(620, 1300, 55):
                        line(c, xx, 365, xx, 465, 4, "#685540")
                    line(c, 920, 345, 920, 485, 6, RED)
                    for i in range(9):
                        line(c, 585 + i * 54, 545, 585 + i * 54, 755, 8, "#4A3322")
                    for cx in (1145, 1275):
                        circ(c, cx, 650, 48, "#DEC78E", LW * .8); circ(c, cx, 650, 14, INK, 0)
            elif act == "window_travel":
                weather = self.spec.get("weather", "dusk")
                top, bot = {
                    "night": ("#0D1638", "#253874"),
                    "snow": ("#5B6E82", "#B8C7D4"),
                    "day": ("#63B2E8", "#CBEAF8"),
                }.get(weather, ("#36285F", "#E68E64"))
                c.drawRect(skia.Rect(-600, -400, W + 600, H + 400), sp_linear(top, bot))
                poly(c, [(-400, 740), (320, 520), (880, 620), (1460, 480), (2300, 680), (2300, 1200), (-400, 1200)],
                     "#2B3854" if weather != "snow" else "#8FA2B2", 0)
            self.info = dict(floor=None, ambient=None, lights=[], bulbs=[])

        def world(self, c, t):
            self.draw_bg(c)
            if self.action in UNIVERSAL_ACTIONS:
                self.universal_world(c, effective_time(self.mod, t, self.t0, "prop"))
                draw_weather(c, self.mod, effective_time(self.mod, t, self.t0, "weather"), self.sh["k"] + 1)
                return
            dur = max(0.1, self.t1 - self.t0)
            u = K(t, self.t0, dur)
            act = self.action
            if act == "drawer_pull":
                pull_t = self.cue(self.spec.get("pull_at"), 0.12)
                drop_t = self.cue(self.spec.get("drop_at"), 0.48)
                pull = ease(K(t, pull_t, 0.72))
                dx, dy = -290 * pull, 65 * pull
                # drawer side depth + front panel
                poly(c, [(910, 475), (1820, 475), (1820 + dx, 475 + dy), (910 + dx, 475 + dy)], "#5A3D29", LW * .75)
                rect(c, 910 + dx, 520 + dy, 1820 + dx, 800 + dy, "#A6774C", LW * .85)
                hx_k, hy_k = 1365 + dx, 660 + dy
                circ(c, hx_k, hy_k, 17, "#D9B66C", LW * .6)
                # envelope dropping out and sliding to shoe tip
                f = K(t, drop_t, 0.45)
                slide = ease(K(t, drop_t + 0.40, 0.65))
                if t >= drop_t - 0.05:
                    ex = lerp(980, 585, slide) - 45 * f
                    ey = lerp(740, 918, f * f)
                    if f >= 1.0:
                        ey = 918 - 10 * math.sin(slide * math.pi)
                    c.save(); c.translate(ex, ey); c.rotate(-14 * (1 - f))
                    c.drawOval(skia.Rect(-95, 22, 95, 42), fp((24, 18, 12), 75))
                    rect(c, -92, -46, 92, 34, "#E9D8B0", 4.5, r=5)
                    line(c, -88, -42, 0, 2, 3, "#A8946E"); line(c, 88, -42, 0, 2, 3, "#A8946E")
                    rect(c, 42, -34, 74, -4, "#B8484A", 2.5)
                    c.restore()
                # actor's sleeve enters from off-screen left, pulling handle then recoiling slightly on drop
                rec = ease(K(t, drop_t, 0.35))
                sleeve(c, -120, 520, lerp(hx_k - 36, hx_k - 140, rec), lerp(hy_k, hy_k - 70, rec),
                       130, self.hand["suit"], skin=self.hand["skin"])
            elif act == "envelope":
                side = self.spec.get("side", "front")
                opened = ease(K(t, self.cue(self.spec.get("open_at"), 0.22), 0.75)) if self.spec.get("opened") else 0.0
                _draw_envelope_card(
                    c, 960, 560, 1140, 680, side=side, opened=opened,
                    stamp_year=self.spec.get("stamp_year", "1946"),
                    lines=self.spec.get("lines"), destination=self.spec.get("destination"),
                )
                for idx, pm in enumerate(self.spec.get("postmarks", [])):
                    pt = self.cue(pm.get("at"), min(0.85, 0.2 + 0.3 * idx)) if pm.get("at") is not None else self.t0
                    px = pm.get("x", 1320 if side == "front" else (740 + idx * 360))
                    py = pm.get("y", 360 if side == "front" else 610)
                    _draw_postmark(c, pm, px, py, t - pt)
            elif act == "note_read":
                soft_shadow(c, 442, 108, 1492, 998)
                rect(c, 430, 95, 1480, 985, self.spec.get("paper_col", "#F2E4C4"), LW, r=6)
                line(c, 442, 540, 1468, 540, 2.5, "#CBBBA0", 160)
                y_cur = 215
                hdr = self.spec.get("header")
                if hdr:
                    label(c, hdr, 520, y_cur, fit_size(hdr, 46, 860, FONT_HAND), "#7B6B58", font=FONT_HAND, skew=0)
                    y_cur += 85
                lines = self.spec.get("lines", [])
                n = max(1, len(lines))
                reveal_all = self.spec.get("reveal") == "all"
                for i, ln in enumerate(lines[:8]):
                    a = 1.0 if reveal_all else K(u, i / (n + 0.4), 0.16)
                    if a <= 0:
                        continue
                    sz = fit_size(str(ln), 52, 880, FONT_HAND)
                    label(c, str(ln), 520, y_cur + i * 86, sz, "#2E2620", font=FONT_HAND, skew=0, alpha=a)
                # subtle sleeve holding lower-left corner
                sleeve(c, 80, 1020, 445, 905, 125, self.hand["suit"], skin=self.hand["skin"])
            elif act == "hand_write":
                has_env = self.spec.get("stamp_at") is not None
                tx0 = 315 if has_env else 550
                max_tw = 710 if has_env else 820
                lines = ([self.spec["greeting"]] if self.spec.get("greeting") else []) + list(self.spec.get("lines", []))
                n = max(1, len(lines))
                pen_x, pen_y = float(tx0 + 60), 260.0
                for i, ln in enumerate(lines[:6]):
                    seg_u = K(u, i / (n + 0.35), 0.85 / (n + 0.35))
                    if seg_u <= 0:
                        continue
                    txt = str(ln)
                    shown = txt[: max(1, int(len(txt) * seg_u))]
                    sz = fit_size(txt, 52 if has_env else 54, max_tw, FONT_HAND)
                    yy = 245 + i * 104
                    w_shown = label(c, shown, tx0, yy, sz, "#2E2620", font=FONT_HAND, skew=0)
                    pen_x, pen_y = tx0 + w_shown + 8, yy - 8
                # stamp lands on the SEPARATE envelope (right), never on the inner letter sheet
                if has_env:
                    st_t = self.cue(self.spec.get("stamp_at"), 0.7)
                    if t >= st_t:
                        k = pop(K(t, st_t, 0.28))
                        c.save(); c.translate(1665, 392); c.rotate(5); c.scale(k, k)
                        rect(c, -38, -46, 38, 46, "#B8484A", 4); rect(c, -29, -37, 29, 37, "#E5C4A0", 2)
                        c.restore()
                # sleeve + fountain pen on top so nib points crisply at active text on the inner sheet
                sleeve(c, 1980, 1180, pen_x + 118, pen_y + 24, 130, self.hand["suit"], skin=self.hand["skin"])
                line(c, pen_x, pen_y, pen_x + 135, pen_y - 72, 11, "#2B3240")
                circ(c, pen_x, pen_y, 5, "#18161B", 0)
            elif act == "slot_drop":
                at_t = self.cue(self.spec.get("at"), 0.15)
                q = ease(K(t, at_t, 0.95))
                slot_y = 435 if self.spec.get("target") == "door" else 425
                # clip so envelope physically disappears INSIDE the dark slot!
                c.save()
                c.clipRect(skia.Rect(0, slot_y, W, H + 200))
                ey = lerp(740, slot_y - 260, q)
                c.save(); c.translate(960, ey); c.rotate(-3 * (1 - q))
                rect(c, -250, -140, 250, 140, "#E9D8B0", LW, r=8)
                line(c, -245, -135, 0, 18, 4, "#A6916B"); line(c, 245, -135, 0, 18, 4, "#A6916B")
                rect(c, 145, -110, 215, -30, "#B8484A", 3)
                c.restore()
                c.restore()
                # hand pushing envelope up into slot
                hand_y = lerp(895, slot_y + 115, min(1.0, q * 1.15))
                sleeve(c, 1520, 1280, 1020, hand_y, 145, self.hand["suit"], skin=self.hand["skin"])
            elif act == "counter_item":
                place_t = self.cue(self.spec.get("place_at"), 0.0) if self.spec.get("place_at") is not None else self.t0
                vanish_t = self.cue(self.spec.get("vanish_at"), 1e9) if self.spec.get("vanish_at") is not None else 1e9
                p = ease(K(t, place_t, 0.55))
                if t < vanish_t:
                    ex = lerp(1520, 960, p) if self.spec.get("place_at") else 960
                    ey = 620 if self.spec.get("surface") == "floor_door" else 560
                    _draw_envelope_card(c, ex, ey, 620, 380, side=self.spec.get("side", "front"),
                                        stamp_year=self.spec.get("stamp_year", "1946"), lines=self.spec.get("lines"))
                    if self.spec.get("place_at") and t < place_t + 1.1:
                        ret = ease(K(t, place_t + 0.6, 0.5))
                        sleeve(c, 2060, 740, lerp(ex + 220, 1980, ret), ey + 40, 140, self.hand["suit"], skin=self.hand["skin"])
            elif act == "bench_work":
                stop_t = self.cue(self.spec.get("stop_at"), 1e9) if self.spec.get("stop_at") is not None else 1e9
                wob = 0.0 if t >= stop_t else 16.0 * math.sin(t * 8.0)
                tx, ty = 955 + wob * 0.5, 560 + wob * 0.6
                # screwdriver shaft + handle
                line(c, tx, ty, tx + 115, ty + 115, 11, "#C4CCD4")
                rect(c, tx + 95, ty + 95, tx + 195, ty + 150, "#C8483E", LW * .8, r=14)
                sleeve(c, 1980, 1020, tx + 165, ty + 130, 145, self.hand["suit"], skin=self.hand["skin"])
            elif act == "window_travel":
                weather = self.spec.get("weather", "dusk")
                # scrolling utility poles + trees outside window
                speed = 540.0
                for k in range(5):
                    px = W + 240 - ((t * speed + k * 520) % (W + 640))
                    line(c, px, 140, px, 960, 12, "#242A36")
                    line(c, px - 55, 220, px + 55, 220, 8, "#242A36")
                if weather == "snow":
                    for k in range(28):
                        sx = W + 100 - ((t * 320 + k * 97) % (W + 200))
                        sy = (t * 95 + k * 63) % H
                        c.drawCircle(sx, sy, 5, fp("#FFFFFF", 185))
                # interior train/bus window frame
                c.drawRect(skia.Rect(-200, -100, W + 200, 130), fp("#2C3540"))
                c.drawRect(skia.Rect(-200, 815, W + 200, H + 200), fp("#2C3540"))
                c.drawRect(skia.Rect(-200, -100, 190, H + 200), fp("#2C3540"))
                c.drawRect(skia.Rect(W - 190, -100, W + 200, H + 200), fp("#2C3540"))
                c.drawRect(skia.Rect(190, 130, W - 190, 815), ink(LW * 1.3, "#1A2028"))
                # characters seated inside looking out window
                cids = self.spec.get("chars", [])
                xs = [640, 1260] if len(cids) >= 2 else [960]
                for i, cid in enumerate(cids[:2]):
                    if cid in self.cast:
                        draw_char(c, xs[i], 1165, 1.15, self.cast[cid], face=0.35 if i == 0 else -0.35,
                                  eyes="dot", mouth="flat", posture="sit",
                                  rim="#FFD996" if weather != "day" else None)

        def universal_world(self, c, t):
            sp = self.spec
            act = self.action
            at = self.cue(sp.get("at"), .35)
            u = ease(K(t, at, .8))
            item = sp.get("item") or sp.get("prop") or "coffee_mug"
            opts = dict(sp.get("item_opts") or {})
            scale = float(sp.get("item_scale", 1.25))

            def prop(name, x, y, rot=0, extra=None):
                o = dict(opts)
                o.update(extra or {})
                o["rot"] = float(o.get("rot", 0)) + rot
                o.pop("project_dir", None)
                draw_prop(c, name, x, y, scale, t, project_dir=self.tl.project_dir, **o)

            def hand(x0, y0, x1, y1):
                sleeve(c, x0, y0, x1, y1, 100, self.hand["suit"], skin=self.hand["skin"])

            if act == "hold_inspect":
                x, y = 960 + 28 * u, 550 - 45 * u
                hand(300, 1140, x - 190, y + 150)
                hand(1620, 1140, x + 190, y + 150)
                prop(item, x, y, -14 * u)
            elif act == "surface_slide":
                u = ease(K(t, self.cue(sp.get("slide_at", sp.get("at")), .35), 1.1))
                distance = float(sp.get("distance", 520))
                x = 690 + distance * u
                soft_shadow(c, x - 160, 735, x + 160, 775)
                prop(item, x, 565, float(sp.get("tilt_deg", 18)) * u)
            elif act == "pour_spill":
                liquid = sp.get("liquid") or "#6B3820"
                angle = 65 * u
                rad = math.radians(angle + float(opts.get("rot", 0)))
                rim_x = 850 + scale * (-8 * math.cos(rad) + 86 * math.sin(rad))
                rim_y = 510 + scale * (-8 * math.sin(rad) - 86 * math.cos(rad))
                # Puddle grows while a short stream connects it to the tilted vessel.
                if u > 0:
                    oval(c, 1030 - 90 * u, 785 - 24 * u, 1030 + 280 * u, 785 + 24 * u, liquid, 0)
                    line(c, rim_x, rim_y, 1120, 780, 10 * u, liquid)
                hand(250, 1120, 695, 650)
                prop(item, 850, 510, angle, {"tilt_deg": 0, "fill": float(opts.get("fill", .8)) * (1 - u)})
            elif act == "press_toggle":
                prop(item, 960, 600, extra={"pressed": u > .5})
                # A finger approaches the device and withdraws after contact.
                contact = 1 - abs(2 * u - 1)
                hand(1600, 1170, 1030, 330 + 190 * contact)
                if u > .5:
                    circ(c, 1160, 470, 18, "#90BE64", LW * .5)
            elif act == "open_reveal":
                rect(c, 610, 390, 1310, 805, "#352A26", LW, r=16)
                prop(item, 960, 555)
                # Sliding lid masks the object at rest, exposing it at the cue.
                c.save()
                c.clipRect(skia.Rect(590, 370, 1330, 825))
                rect(c, 610 + 710 * u, 390, 1310 + 710 * u, 805, "#B08250", LW, r=16)
                c.restore()
                hand(1750, 1080, 1260 + 260 * u, 730)
            elif act == "measure_compare":
                prop(sp.get("left_item") or item, 590, 575)
                prop(sp.get("right_item") or item, 1470 - 190 * u, 575)
                hand(1870, 1100, 1610 - 190 * u, 740)
                line(c, 570, 850, 1310, 850, 6, "#E5C474")
                for x in range(570, 1311, 74):
                    line(c, x, 850, x, 875, 4, "#E5C474")
                if sp.get("plumb_angle_deg") is not None:
                    rad = math.radians(float(sp["plumb_angle_deg"]) * u)
                    x, y = 960 + 280 * math.sin(rad), 160 + 280 * math.cos(rad)
                    line(c, 960, 160, x, y, 5, "#E5C474")
                    circ(c, x, y, 24, "#E5C474", LW)

    kinds["insert"] = Insert


def sp_linear(top: str, bot: str):
    return skia.Paint(AntiAlias=True, Shader=linear(0, 0, 0, H, [hx(top), hx(bot)]))
