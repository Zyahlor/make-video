"""Custom 2D shots for 'Nếu Trọng Lực Nghiêng 45 Độ'.
Follows the 2d-long-form style bible: flat cel-shaded fills, uniform #18161B ink (LW=6),
cached static backgrounds in build_bg(), fast vector animation in world()."""
from __future__ import annotations
import math
import skia
from engine.kit import (
    W, H, LW, INK, RED, GOLD, CREAM, SKY, LIME,
    fp, ink, rect, circ, oval, line, poly, shape, label, fit_size,
    make_look, draw_char, lerp, ease, ease_out, back, pop, K, hx, shade,
    FONT_HAND, KALAM,
)
from engine.sets import SETS
from engine.props import sleeve, soft_shadow


def _draw_coffee_mug(c, x, y, s=1.0, rot=0.0, coffee_level=1.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    # handle
    c.drawArc(skia.Rect(24, -44, 62, -8), -90, 180, False, ink(10, "#FFF8EE"))
    c.drawArc(skia.Rect(24, -44, 62, -8), -90, 180, False, ink(5, INK))
    # mug body
    rect(c, -34, -58, 34, 0, "#FFF8EE", LW * 0.85, r=8)
    # hard side shadow
    rect(c, 12, -54, 31, -4, "#DDD3C4", 0, r=4)
    # coffee rim
    oval(c, -34, -66, 34, -50, "#4A2A18" if coffee_level > 0.2 else "#8C6850", LW * 0.7)
    # steam
    if coffee_level > 0.3:
        for dx in (-12, 8):
            p = skia.Path()
            p.moveTo(dx, -74)
            p.quadTo(dx - 10, -90, dx + 4, -108)
            c.drawPath(p, ink(3.5, "#FFFFFF", 185))
    c.restore()


def _draw_bus(c, x, y, s=1.0, rot=0.0, shadow=True):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    if shadow:
        oval(c, -210, 52, 210, 86, "#18161B", 0)
    rect(c, -210, -110, 210, 56, "#D6453A", LW, r=18)
    rect(c, -206, -12, 206, 18, "#F5E9CE", 0)
    line(c, -208, -12, 208, -12, 4, INK)
    line(c, -208, 18, 208, 18, 4, INK)
    for wx in (-178, -94, -10, 74):
        rect(c, wx, -88, wx + 66, -24, "#9AD0EC", LW * 0.75, r=6)
        line(c, wx + 10, -78, wx + 26, -34, 4, "#FFFFFF", 130)
    rect(c, 154, -88, 202, -18, "#9AD0EC", LW * 0.75, r=6)
    circ(c, 198, 34, 10, "#FFE47A", 4)
    for wx in (-126, 118):
        circ(c, wx, 56, 30, "#2B2A32", LW)
        circ(c, wx, 56, 12, "#C9CCD4", 4)
    c.restore()


def _draw_cart(c, x, y, s=1.0, rot=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    poly(c, [(-56, -54), (62, -54), (44, 0), (-42, 0)], "#D9E1E8", LW * 0.75)
    for gx in (-28, 0, 28):
        line(c, gx, -52, gx * 0.75, -2, 3.5, "#606B78")
    line(c, -49, -27, 53, -27, 3.5, "#606B78")
    line(c, -56, -54, -74, -76, 6, "#C8242C")
    line(c, -42, 0, -48, 28, 5, INK)
    line(c, -48, 28, 48, 28, 5, INK)
    circ(c, -36, 38, 10, "#2B2A32", 4)
    circ(c, 36, 38, 10, "#2B2A32", 4)
    c.restore()


def _draw_pocket_watch(c, pivot_x, pivot_y, chain_len, angle_deg, s=1.0, rattle=0.0):
    rad = math.radians(angle_deg + rattle)
    wx = pivot_x + math.sin(rad) * chain_len
    wy = pivot_y + math.cos(rad) * chain_len
    steps = 11
    for i in range(steps):
        u0 = i / steps
        u1 = (i + 1) / steps
        x0 = lerp(pivot_x, wx, u0)
        y0 = lerp(pivot_y, wy, u0)
        x1 = lerp(pivot_x, wx, u1)
        y1 = lerp(pivot_y, wy, u1)
        line(c, x0, y0, x1, y1, 8 * s, "#C9982E")
        line(c, x0, y0, x1, y1, 3 * s, "#F5D77A")
    c.save()
    c.translate(wx, wy)
    c.rotate(-angle_deg - rattle)
    c.scale(s, s)
    c.drawCircle(0, -82, 16, ink(6, "#C9982E"))
    rect(c, -12, -74, 12, -58, "#D9A83A", 4, r=3)
    circ(c, 0, 0, 66, "#E3B23C", LW)
    circ(c, 0, 0, 52, "#FAF3DE", LW * 0.7)
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        r0 = 40 if deg % 90 == 0 else 44
        line(c, math.cos(a) * r0, math.sin(a) * r0, math.cos(a) * 49, math.sin(a) * 49, 3.5, INK)
    line(c, 0, 0, -22, 14, 5, INK)
    line(c, 0, 0, 14, -32, 3.5, "#C8242C")
    circ(c, 0, 0, 6, INK, 0)
    c.restore()


def _draw_dining_room_bg(c):
    """Clean apartment breakfast room (no sofa blocking the table or character!)."""
    # Cream wall
    c.drawRect(skia.Rect(-500, -300, W + 500, 860), fp("#EFE6D2"))
    # Subtle vertical wallpaper stripes
    for xx in range(-400, W + 500, 110):
        line(c, xx, -300, xx, 860, 3, "#E5DAC2")
    # Baseboard
    rect(c, -500, 810, W + 500, 860, "#D8CEB8", LW * 0.7)
    # Warm wooden floor
    rect(c, -500, 860, W + 500, H + 400, "#B88454", LW * 0.8)
    for yy in range(905, H + 300, 52):
        line(c, -500, yy, W + 500, yy, 3, "#9B6D42")
    # Left wall corner shading line
    rect(c, -500, -300, 110, 860, "#DFD4BC", 0)
    line(c, 110, -300, 110, 860, LW, INK)
    line(c, 110, 860, -120, 1080, LW, INK)

    # Morning window on upper right
    wx0, wy0, wx1, wy1 = 1260, 130, 1780, 560
    rect(c, wx0, wy0, wx1, wy1, "#8BCBF0", LW, r=6)
    # Morning sun & distant city outside window
    circ(c, 1660, 230, 44, "#FFE074", LW * 0.7)
    for bx, bw, bh, bc in [(1290, 95, 190, "#D9A875"), (1400, 110, 235, "#C68E63"), (1535, 95, 175, "#E2BE96")]:
        rect(c, bx, wy1 - bh, bx + bw, wy1, bc, LW * 0.6)
    # Window crossbars & frame
    line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, LW * 0.8, "#FFFFFF")
    line(c, wx0, (wy0 + wy1) / 2, wx1, (wy0 + wy1) / 2, LW * 0.8, "#FFFFFF")
    rect(c, wx0 - 18, wy1, wx1 + 18, wy1 + 26, "#E3DAC6", LW * 0.8, r=4)
    # Curtains
    rect(c, wx0 - 60, wy0 - 16, wx0 + 35, wy1 + 65, "#4E829C", LW * 0.8, r=6)
    rect(c, wx1 - 35, wy0 - 16, wx1 + 60, wy1 + 65, "#4E829C", LW * 0.8, r=6)
    line(c, wx0 - 85, wy0 - 20, wx1 + 85, wy0 - 20, 9, "#7C5234")

    # Small framed wall picture above table
    rect(c, 520, 170, 860, 390, "#7C5234", LW * 0.8, r=6)
    rect(c, 542, 192, 838, 368, "#C7E2F0", 4)
    poly(c, [(542, 368), (645, 260), (725, 325), (780, 275), (838, 368)], "#7DA478", 4)

    # Kitchen chair tucked on right of table (behind Minh's plane)
    rect(c, 1020, 620, 1044, 920, "#8B5E3C", LW * 0.75)
    rect(c, 925, 760, 1044, 788, "#A6734B", LW * 0.75, r=4)
    rect(c, 932, 788, 954, 920, "#8B5E3C", LW * 0.75)


def register(Shot, Actor, kinds):

    class CoffeeSlideShot(Shot):
        """Dedicated breakfast room (no sofa!): coffee mug slides left on table and pours diagonally at 45° into wall corner."""
        kind = "coffee_slide"

        def __init__(self, *a):
            super().__init__(*a)
            self.setname = "void"
            self.mode = self.spec.get("mode", "slide")  # "slide" or "stream_closeup"
            self.t_slide = self.cue(self.spec.get("slide_at", "trượt"), 0.45) if self.mode == "slide" else self.t0
            self.actors = []
            for d in self.spec.get("chars", []):
                self.actors.append(Actor(self, d, d.get("x", 1180), d.get("y", 930), d.get("s", 1.0), d.get("face", -0.8)))

        def build_bg(self, c):
            if self.mode in ("slide", "window_look"):
                _draw_dining_room_bg(c)
            else:
                # Consistent close-up of the exact same left wall corner & dining room from shot #1
                c.drawRect(skia.Rect(-500, -300, W + 500, 860), fp("#EFE6D2"))
                for xx in range(-400, W + 500, 110):
                    line(c, xx, -300, xx, 860, 3, "#E5DAC2")
                rect(c, -500, -300, 210, 860, "#DFD4BC", 0)
                line(c, 210, -300, 210, 860, LW * 1.1, INK)
                rect(c, -500, 810, W + 500, 860, "#D8CEB8", LW * 0.8)
                rect(c, -500, 860, W + 500, H + 400, "#B88454", LW)
                for yy in range(905, H + 300, 52):
                    line(c, -500, yy, W + 500, yy, 3, "#9B6D42")
                line(c, 210, 860, 20, 1080, LW * 1.1, INK)
            self.info = {}

        def world(self, c, t):
            self.draw_bg(c)

            if self.mode == "slide":
                # Grounded wooden dining table (left-center, feet resting on wooden floor at y=935)
                tx0, ty0, tx1, ty1 = 270, 680, 940, 730
                oval(c, tx0 + 10, 922, tx1 - 10, 954, "#8E603A", 0)
                rect(c, tx0 + 38, ty1, tx0 + 70, 935, "#7C5234", LW * 0.85)
                rect(c, tx1 - 70, ty1, tx1 - 38, 935, "#7C5234", LW * 0.85)
                rect(c, tx0, ty0, tx1, ty1, "#A6734B", LW, r=8)
                rect(c, tx0 + 8, ty1 - 14, tx1 - 8, ty1 - 4, "#865A38", 0)

                for a in self.actors:
                    a.draw(c, t)

                u = K(t, self.t_slide, 0.9)
                eu = ease_out(u)
                mx = lerp(740, 295, eu)
                mrot = lerp(0, -48, ease(K(t, self.t_slide + 0.35, 0.45)))
                if 0.05 < u < 0.85:
                    for dy in (-46, -26, -8):
                        line(c, mx + 52, ty0 + dy, mx + 150, ty0 + dy, 4, "#FFFFFF", 210)
                _draw_coffee_mug(c, mx, ty0, s=1.2, rot=mrot, coffee_level=1.0 - 0.45 * K(t, self.t_slide + 0.55, 0.6))

                sp = K(t, self.t_slide + 0.55, 0.65)
                if sp > 0:
                    sx0, sy0 = 252, ty0 - 42
                    sx1 = lerp(sx0, 110, sp)
                    sy1 = lerp(sy0, ty0 + 110, sp)
                    p = skia.Path()
                    p.moveTo(sx0, sy0)
                    p.lineTo(sx1, sy1)
                    c.drawPath(p, ink(18, "#4A2A18"))
                    c.drawPath(p, ink(6, "#7A4C32"))
                    if sp > 0.7:
                        poly(c, [(110, ty0 + 60), (195, ty0 + 170), (110, ty0 + 195)], "#4A2A18", 4)

            elif self.mode == "window_look":
                # Same dining room (no sofa!): table stays on left, tilted mug & puddle remain consistent, Minh stands at window!
                tx0, ty0, tx1, ty1 = 270, 680, 940, 730
                oval(c, tx0 + 10, 922, tx1 - 10, 954, "#8E603A", 0)
                rect(c, tx0 + 38, ty1, tx0 + 70, 935, "#7C5234", LW * 0.85)
                rect(c, tx1 - 70, ty1, tx1 - 38, 935, "#7C5234", LW * 0.85)
                rect(c, tx0, ty0, tx1, ty1, "#A6734B", LW, r=8)
                _draw_coffee_mug(c, 295, ty0, s=1.2, rot=-48, coffee_level=0.3)
                poly(c, [(110, ty0 + 60), (195, ty0 + 170), (110, ty0 + 195)], "#4A2A18", 4)
                # Minh standing cleanly on the wooden floor right in front of the morning window
                for a in self.actors:
                    a.draw(c, t)

            else:
                # Shot #2: Consistent close-up of the left table edge + left wall corner from Shot #1!
                tx0, ty0, tx1, ty1 = 540, 560, 1280, 622
                oval(c, tx0 + 15, 920, tx1 - 15, 952, "#8E603A", 0)
                rect(c, tx0 + 48, ty1, tx0 + 90, 935, "#7C5234", LW)
                rect(c, tx1 - 90, ty1, tx1 - 48, 935, "#7C5234", LW)
                rect(c, tx0, ty0, tx1, ty1, "#A6734B", LW, r=10)
                rect(c, tx0 + 8, ty1 - 16, tx1 - 8, ty1 - 4, "#865A38", 0)

                # Minh reacting on the right beside the table
                for a in self.actors:
                    a.draw(c, t)

                # Tilted coffee mug at the exact left edge of the table (continuous from Shot #1!)
                _draw_coffee_mug(c, 575, ty0, s=1.75, rot=-46, coffee_level=0.75)

                # Smooth diagonal 45° coffee stream curving cleanly into the left wall-floor corner (x=210)
                wob = 5.5 * math.sin(t * 14.0)
                p = skia.Path()
                p.moveTo(508, ty0 - 62)
                p.quadTo(360, ty0 + 75 + wob, 212, 815)
                c.drawPath(p, ink(28, "#4A2A18"))
                c.drawPath(p, ink(8, "#855638"))

                # Clean coffee puddle pooling in the left baseboard corner
                poly(c, [(210, 745), (340, 860), (210, 870), (110, 915), (125, 795)], "#4A2A18", LW * 0.8)
                # Subtle dashed vertical guide + 45° indicator
                for yy in range(ty0 - 45, 810, 30):
                    line(c, 508, yy, 508, yy + 14, 3.5, "#7A6E5D", 160)
                label(c, "45°", 425, ty0 + 185, 68, RED, font=KALAM, stroke=8)

        def light_on(self):
            return False

    class StreetTiltShot(Shot):
        """Upright city street with 45°-tilted gravity phenomena (bus, carts, wall-walkers, bakery tray, ropes, aftermath)."""
        kind = "street_tilt"

        def __init__(self, *a):
            super().__init__(*a)
            self.setname = "street"
            self.mode = self.spec.get("mode", "bus_slide")
            self.actors = []
            for d in self.spec.get("chars", []):
                self.actors.append(Actor(self, d, d.get("x", 260), d.get("y", 910), d.get("s", 1.0), d.get("face", 0.8)))

        def build_bg(self, c):
            o = dict(self.spec)
            o.setdefault("time", self.time)
            o.setdefault("shop", "TIỆM BÁNH")
            self.info = SETS["street"](c, o)

        def world(self, c, t):
            self.draw_bg(c)
            u = K(t, self.t0, max(1.0, self.t1 - self.t0))

            if self.mode == "overview_tilt":
                # Shot #4: Upright buildings, lamp post, bakery & straight tree, while ALL movable objects slide/tilt east!
                # Straight green tree on left-center (proving fixed things stay vertical)
                rect(c, 535, 520, 565, 890, "#6E4B32", 5)
                for cx_, cy_, cr_ in [(500, 480, 62), (555, 440, 72), (605, 490, 58)]:
                    circ(c, cx_, cy_, cr_, "#4E8A58", 5)

                # Movable objects sliding/tilting east (right) at 45°!
                dx = lerp(0, 320, ease(u))
                # 1. Tipped metal trash bin sliding right
                c.save()
                c.translate(820 + dx, 845)
                c.rotate(42)
                rect(c, -34, -90, 34, 0, "#7C8794", 5, r=6)
                line(c, -22, -75, -22, -12, 3.5, "#555E6B")
                line(c, 0, -75, 0, -12, 3.5, "#555E6B")
                line(c, 22, -75, 22, -12, 3.5, "#555E6B")
                c.restore()

                # 2. Potted plant tilting & sliding right
                c.save()
                c.translate(1140 + dx * 0.9, 860)
                c.rotate(38)
                poly(c, [(-34, -52), (34, -52), (24, 0), (-24, 0)], "#C86B43", 5)
                circ(c, 0, -76, 32, "#4F8F56", 5)
                c.restore()

                # 3. Park bench sliding sideways toward right
                c.save()
                c.translate(1420 + dx * 0.8, 840)
                c.rotate(18)
                rect(c, -95, -55, 95, -34, "#8F5F3B", 5, r=3)
                rect(c, -95, -24, 95, -4, "#8F5F3B", 5, r=3)
                line(c, -70, -55, -70, 26, 6, "#2C3038")
                line(c, 70, -55, 70, 26, 6, "#2C3038")
                c.restore()

                # Diagonal wind/gravity pull streaks + flying loose papers
                for i in range(6):
                    px_ = ((320 + i * 260 + t * 240) % 1760) + 80
                    py_ = 360 + (i % 3) * 140 + 18 * math.sin(t * 5 + i)
                    c.save()
                    c.translate(px_, py_)
                    c.rotate(35)
                    rect(c, -18, -12, 18, 12, "#FAF4E4", 3)
                    c.restore()

                for a in self.actors:
                    a.draw(c, t)

            elif self.mode == "bus_slide":
                # Shot #5: Proper perspective! Big imposing red bus (s=1.75) towering over Minh (s=0.58 on sidewalk)
                bx = lerp(920, 1480, ease(u))
                by = 795 + 7 * math.sin(t * 16)
                for dy in (-60, 0, 55):
                    line(c, bx - 460, by + dy, bx - 350, by + dy, 6, "#FFFFFF", 190)
                _draw_bus(c, bx, by, s=1.72, rot=-11)
                for a in self.actors:
                    a.draw(c, t)

            elif self.mode == "carts_roll":
                # Shot #6: Proper waist-high shopping carts (s=1.45) relative to Minh (s=0.68)!
                for x0, x1, phase in [(660, 1080, 0.0), (960, 1440, 1.3), (1260, 1740, 2.5)]:
                    cx = lerp(x0, x1, ease(u))
                    cy = 855 - abs(12 * math.sin(t * 9 + phase))
                    _draw_cart(c, cx, cy, s=1.45, rot=14 + 4 * math.sin(t * 11 + phase))
                if int(t * 4) % 2 == 0:
                    sx, sy = lerp(1040, 1540, ease(u)), 790
                    for ang in range(0, 360, 60):
                        r = math.radians(ang)
                        line(c, sx + math.cos(r) * 14, sy + math.sin(r) * 14, sx + math.cos(r) * 40, sy + math.sin(r) * 40, 6, GOLD)
                for a in self.actors:
                    a.draw(c, t)

            elif self.mode == "wall_walk":
                # Metal handrail along sidewalk so people clearly cling to it while tilted 32°
                line(c, 160, 745, 1760, 745, 9, "#3B424D")
                for rx in range(220, 1760, 260):
                    line(c, rx, 745, rx, 910, 7, "#3B424D")
                for px, py, sc, col_ in [(410, 910, 0.88, "#E06D53"), (1460, 910, 0.88, "#5B7BB2")]:
                    c.save()
                    c.translate(px, py)
                    c.rotate(30)
                    draw_char(c, 0, 0, sc, make_look({"skin": "tan", "outfit": "hoodie", "color": col_, "hair": "short"}),
                              face=0.8, eyes="wide", mouth="open", bob=3 * math.sin(t * 4), t=t)
                    c.restore()
                for a in self.actors:
                    c.save()
                    ax, _ = a.pos_x(t)
                    c.translate(ax, a.y)
                    c.rotate(24)
                    c.translate(-ax, -a.y)
                    a.draw(c, t)
                    c.restore()

            elif self.mode == "lan_bakery":
                for a in self.actors:
                    if a.d["id"] == "lan":
                        c.save()
                        c.translate(a.x, a.y)
                        c.rotate(18)
                        c.translate(-a.x, -a.y)
                        a.draw(c, t)
                        fl = 10 * math.sin(t * 11)
                        poly(c, [(a.x - 16, a.y - 220), (a.x + 26, a.y - 220), (a.x + 125, a.y - 110 + fl), (a.x + 62, a.y - 95 + fl)], "#FFFFFF", 5)
                        c.save()
                        c.translate(a.x - 45, a.y - 245)
                        c.rotate(14 + 3 * math.sin(t * 8))
                        rect(c, -85, -10, 85, 8, "#AEB7C2", 5, r=4)
                        for bx in (-46, 0, 46):
                            oval(c, bx - 24, -36, bx + 24, -8, "#D99443", 5)
                        c.restore()
                        c.restore()
                    else:
                        a.draw(c, t)

            elif self.mode == "rope_bridge":
                # Two clean anchor posts on far left & right with taut climbing rope + iron hooks
                for lx in (240, 1680):
                    rect(c, lx - 10, 270, lx + 10, 910, "#3D434D", 5)
                    circ(c, lx, 260, 22, "#FFF2B2", 5)
                p = skia.Path()
                p.moveTo(240, 575)
                p.quadTo(960, 635 + 5 * math.sin(t * 4), 1680, 575)
                c.drawPath(p, ink(10, "#C99B58"))
                c.drawPath(p, ink(3.5, "#6E4D22"))
                for hx_ in (560, 960, 1360):
                    c.drawOval(skia.Rect(hx_ - 12, 594, hx_ + 12, 632), ink(6, "#8C96A4"))
                for a in self.actors:
                    a.draw(c, t)

            elif self.mode == "aftermath":
                # 3rd-floor balcony ledge on left building with red bus perched precariously
                rect(c, 60, 345, 560, 372, "#595E6B", LW * 0.8)
                _draw_bus(c, 320, 278, s=0.80, rot=-10, shadow=False)

                # Tall tree on far right so shopping carts visibly hang in the tree branches!
                rect(c, 1650, 390, 1705, 910, "#6E4B32", LW * 0.85)
                line(c, 1670, 490, 1520, 360, 16, "#6E4B32")
                line(c, 1685, 460, 1810, 355, 14, "#6E4B32")
                for cx_, cy_, cr_ in [(1560, 320, 105), (1685, 270, 120), (1790, 340, 100), (1655, 375, 95)]:
                    circ(c, cx_, cy_, cr_, "#3B6B46", LW * 0.8)
                # Shopping carts tangled in the high tree branches
                _draw_cart(c, 1530, 325, s=0.78, rot=36 + 3 * math.sin(t * 2.5))
                _draw_cart(c, 1735, 365, s=0.70, rot=-28 + 3 * math.cos(t * 2.2))

                for a in self.actors:
                    a.draw(c, t)

            else:
                for a in self.actors:
                    a.draw(c, t)

        def light_on(self):
            return self.time != "day"

    class ToolDrawerShot(Shot):
        """Close-up of workshop drawer sliding open with climbing rope, iron hooks, and heavy wrench."""
        kind = "tool_drawer"
        vig = 0.45

        def __init__(self, *a):
            super().__init__(*a)
            self.setname = "void"
            self.dark_ok = False
            self.t_open = self.cue(self.spec.get("open_at", "mở"), 0.15)
            self.t_grab = self.cue(self.spec.get("grab_at", "móc"), 0.55)

        def build_bg(self, c):
            c.drawRect(skia.Rect(-600, -400, W + 600, H + 400), fp("#7D5B40"))
            for yy in range(-300, H + 400, 120):
                line(c, -600, yy, W + 600, yy, 3, "#644730")

        def world(self, c, t):
            self.draw_bg(c)
            u_open = ease_out(K(t, self.t_open, 0.9))
            dy = lerp(-260, 0, u_open)

            c.save()
            c.translate(0, dy)
            soft_shadow(c, 330, 230, 1590, 860)
            rect(c, 320, 220, 1600, 840, "#8F6543", LW, r=12)
            rect(c, 365, 265, 1555, 785, "#5B3E28", LW * 0.85, r=6)
            rect(c, 840, 805, 1080, 830, "#C7CCD4", 5, r=10)

            # Coiled climbing rope
            rx, ry = 630, 525
            for r_ in (148, 122, 96, 70):
                c.drawCircle(rx, ry, r_, ink(18, "#D4A86A"))
                c.drawCircle(rx, ry, r_, ink(4.5, "#7E5B2D"))

            # Three iron carabiners / hooks
            for hx_, hy_, rot_ in [(975, 420, -18), (1055, 560, 22), (945, 650, -8)]:
                c.save()
                c.translate(hx_, hy_)
                c.rotate(rot_)
                c.drawOval(skia.Rect(-28, -52, 28, 52), ink(14, "#9BA5B4"))
                c.drawOval(skia.Rect(-28, -52, 28, 52), ink(4, INK))
                line(c, 22, -22, 22, 22, 7, "#E36452")
                c.restore()

            # Heavy silver wrench
            c.save()
            c.translate(1335, 535)
            c.rotate(-28)
            rect(c, -22, -165, 22, 165, "#B5BFC9", LW * 0.85, r=8)
            circ(c, 0, -175, 48, "#B5BFC9", LW * 0.85)
            rect(c, -18, -226, 18, -166, "#5B3E28", 0)
            circ(c, 0, 175, 36, "#B5BFC9", LW * 0.85)
            circ(c, 0, 175, 16, "#5B3E28", 4)
            c.restore()
            c.restore()

            u_g = ease(K(t, self.t_grab, 0.7))
            if u_g > 0:
                hx_ = lerp(1980, 1280, u_g)
                hy_ = lerp(960, 560, u_g)
                sleeve(c, 2020, 1020, hx_, hy_, 110, "#58B89C", skin="#D9A878")

        def light_on(self):
            return False

    class WaterWallShot(Shot):
        """Daytime city park/street with a dynamic layered foaming wall of floodwater surging over the fence."""
        kind = "water_wall"

        def __init__(self, *a):
            super().__init__(*a)
            self.setname = "street"
            self.surging = bool(self.spec.get("surging", False))
            self.actors = []
            for d in self.spec.get("chars", []):
                self.actors.append(Actor(self, d, d.get("x", 360), d.get("y", 910), d.get("s", 1.0), d.get("face", 0.8)))

        def build_bg(self, c):
            o = dict(self.spec)
            o.setdefault("time", "day")
            o.setdefault("shop", "CÔNG VIÊN")
            self.info = SETS["street"](c, o)

        def world(self, c, t):
            self.draw_bg(c)
            u = K(t, self.t0, max(1.0, self.t1 - self.t0))

            # Park iron fence
            fy = 770
            line(c, 0, fy - 70, W, fy - 70, 6, "#2E3540")
            line(c, 0, fy - 15, W, fy - 15, 6, "#2E3540")
            for fx in range(40, W, 64):
                line(c, fx, fy - 95, fx, fy + 10, 5, "#2E3540")

            # Curved curling wave wall (not a flat box!)
            crest_x = lerp(1240, 820, ease(u)) if self.surging else lerp(1380, 1140, ease(u))
            crest_y = lerp(240, 120, ease(u)) if self.surging else lerp(320, 220, ease(u))
            wob = 16 * math.sin(t * 7.0)

            # Back dark-blue water body
            p = skia.Path()
            p.moveTo(W + 100, H + 100)
            p.lineTo(crest_x - 210, H + 100)
            p.cubicTo(crest_x - 280, 620, crest_x - 160, 320 + wob, crest_x, crest_y + wob)
            p.quadTo(crest_x + 320, crest_y - 95 - wob, W + 100, crest_y - 20)
            p.close()
            shape(c, p, "#26729A", LW)

            # Mid teal wave curl & streak lines
            p2 = skia.Path()
            p2.moveTo(W + 100, H + 100)
            p2.lineTo(crest_x - 95, H + 100)
            p2.cubicTo(crest_x - 130, 660, crest_x - 20, 410 - wob, crest_x + 120, crest_y + 115)
            p2.lineTo(W + 100, crest_y + 65)
            p2.close()
            shape(c, p2, "#409AC2", 0)
            for k_ in range(5):
                sy = crest_y + 160 + k_ * 110
                line(c, crest_x - 110 + k_ * 22, sy, crest_x + 140 + k_ * 28, sy - 65, 5, "#9BE0F8", 160)

            # Frothy curling foam lip
            for i in range(11):
                ang_off = i * 0.65
                fx_ = crest_x - 70 + i * 95
                fy_ = crest_y + 18 * math.sin(t * 8 + ang_off) + (28 if i == 0 else -i * 6)
                circ(c, fx_, fy_, 44 + (i % 3) * 14, "#F0F9FF", 4)
            # Flying spray droplets ahead of wave
            for i in range(6):
                dx = crest_x - 130 - i * 42 + 12 * math.sin(t * 10 + i)
                dy = crest_y + 70 + i * 55 + 10 * math.cos(t * 9 + i)
                circ(c, dx, dy, 10 + (i % 2) * 5, "#FFFFFF", 3)

            for a in self.actors:
                a.draw(c, t)

        def light_on(self):
            return False

    class PocketWatchShot(Shot):
        """Close-up of Minh's hand holding a gold pocket watch on a chain tilting from 45° to 60°, or snapping back to 0°."""
        kind = "pocket_watch"
        vig = 0.50

        def __init__(self, *a):
            super().__init__(*a)
            self.setname = self.spec.get("set", "station_room")
            self.mode = self.spec.get("mode", "tilt_up")
            self.t_cue = self.cue(self.spec.get("at", "nhích"), 0.5)
            self.t_shake = self.cue(self.spec.get("shake_at", "rung"), 0.25) if self.mode == "snap_back" else self.t0
            if self.mode == "snap_back":
                self.shakes.append(self.t_shake)

        def build_bg(self, c):
            o = dict(self.spec)
            o.setdefault("time", self.time)
            self.info = SETS[self.setname](c, o)

        def world(self, c, t):
            self.draw_bg(c)
            c.drawRect(skia.Rect(-500, -300, W + 500, H + 300), fp("#141620", 110))

            px, py = 740, 230
            sleeve(c, 180, 120, px - 20, py, 115, "#58B89C", skin="#D9A878")

            for yy in range(py + 30, py + 470, 28):
                line(c, px, yy, px, yy + 14, 4, "#FFFFFF", 140)

            if self.mode == "tilt_up":
                u = ease(K(t, self.t_cue, 1.8))
                ang = lerp(45.0, 62.0, u)
                rattle = 2.6 * math.sin(t * 28.0) if u > 0.05 else 0.8 * math.sin(t * 5.0)
                _draw_pocket_watch(c, px, py, 360, ang, s=1.45, rattle=rattle)
                deg_txt = f"{int(round(ang))}°"
                label(c, deg_txt, px + 140, py + 410, 86, GOLD if ang < 55 else RED, font=KALAM, stroke=10)
            else:
                u_snap = K(t, self.t_cue, 0.35)
                if u_snap <= 0:
                    ang = 60.0
                    rattle = 4.5 * math.sin(t * 36.0)
                else:
                    ang = 60.0 * (1.0 - ease_out(u_snap)) + 10.0 * math.sin(u_snap * math.pi * 3) * (1.0 - u_snap)
                    rattle = 0.0
                _draw_pocket_watch(c, px, py, 360, ang, s=1.45, rattle=rattle)
                if u_snap > 0.25:
                    for a_ in range(0, 360, 45):
                        r = math.radians(a_)
                        r0 = 110 + 30 * u_snap
                        r1 = 155 + 45 * u_snap
                        line(c, px + math.cos(r) * r0, py + 360 + math.sin(r) * r0,
                             px + math.cos(r) * r1, py + 360 + math.sin(r) * r1, 6, GOLD, 220 * (1.0 - 0.5 * u_snap))

        def light_on(self):
            return False

    class TiltedCityViewShot(Shot):
        """Dusk rooftop look-down: tilted buildings + swirling floodwater carrying a park bench and street sign."""
        kind = "tilted_city"

        def __init__(self, *a):
            super().__init__(*a)
            self.setname = "skyline"

        def build_bg(self, c):
            o = dict(self.spec)
            o.setdefault("time", "dusk")
            self.info = SETS["skyline"](c, o)

        def world(self, c, t):
            c.save()
            c.translate(W / 2, H / 2)
            c.rotate(-34)
            c.scale(1.38, 1.38)
            c.translate(-W / 2, -H / 2)
            self.draw_bg(c)
            c.restore()

            u = K(t, self.t0, max(1.0, self.t1 - self.t0))
            wob = 14 * math.sin(t * 5.0)
            p = skia.Path()
            p.moveTo(-200, H + 200)
            p.lineTo(-200, 690 + wob)
            p.quadTo(560, 630 - wob, 1080, 700 + wob)
            p.quadTo(1560, 760 - wob, W + 200, 660 + wob)
            p.lineTo(W + 200, H + 200)
            p.close()
            shape(c, p, "#2A5468", LW)

            bx = lerp(340, 1020, u)
            by = 760 + 18 * math.sin(t * 3.5)
            c.save()
            c.translate(bx, by)
            c.rotate(-14 + 6 * math.sin(t * 3.0))
            rect(c, -95, -24, 95, -6, "#8F5F3B", 5, r=3)
            rect(c, -95, 2, 95, 20, "#8F5F3B", 5, r=3)
            line(c, -70, -24, -70, 44, 6, "#2C3038")
            line(c, 70, -24, 70, 44, 6, "#2C3038")
            c.restore()

            sx = lerp(1120, 1680, u)
            sy = 720 + 14 * math.cos(t * 4.0)
            c.save()
            c.translate(sx, sy)
            c.rotate(24 + 5 * math.cos(t * 3.2))
            line(c, 0, -20, 0, 90, 7, "#9099A4")
            rect(c, -85, -66, 85, -16, "#2E6DB4", 5, r=6)
            label(c, "PHỐ ĐÔNG", 0, -32, 26, "#FFFFFF", align="center", skew=0)
            c.restore()

        def light_on(self):
            return False

    kinds["coffee_slide"] = CoffeeSlideShot
    kinds["street_tilt"] = StreetTiltShot
    kinds["tool_drawer"] = ToolDrawerShot
    kinds["water_wall"] = WaterWallShot
    kinds["pocket_watch"] = PocketWatchShot
    kinds["tilted_city"] = TiltedCityViewShot
