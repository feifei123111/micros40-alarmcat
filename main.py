"""World's worst alarm clock vs. an impossibly sleepy orange cat.

One caption-free picture, drawn from scratch with a tiny scanline
rasteriser (pure standard library, no Pillow) and written as a PNG
with zlib.  The scene is rendered at twice the final size and box
downsampled, which gives smooth cartoon edges without any imaging
library.  Everything is a fixed function of the constants below, so
every run produces byte-identical output.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = H = 1024                # final image size (the gate allows 1024x1024)
RW, RH = W * SS, H * SS    # raster size

# Palette: warm dawn room, one orange cat, one red clock.
INK = (58, 36, 28)          # outline brown
WALL_TOP = (255, 226, 178)
WALL_BOT = (255, 199, 148)
FLOOR = (196, 128, 84)
FLOOR_LINE = (170, 105, 66)
RUG = (126, 178, 190)
RUG_RING = (96, 150, 166)
CAT = (245, 146, 52)
CAT_LIGHT = (252, 196, 128)
CAT_STRIPE = (214, 105, 30)
CAT_PINK = (244, 150, 150)
CLOCK_RED = (214, 62, 58)
CLOCK_DARK = (168, 40, 40)
FACE = (255, 248, 230)
BELL = (246, 190, 74)
BELL_DARK = (214, 150, 40)
STEEL = (150, 160, 172)
STEEL_DARK = (105, 115, 128)
WHITE = (255, 255, 255)
SWEAT = (110, 190, 235)
PUDDLE = (140, 205, 235)
MUFF = (92, 140, 200)
MUFF_DARK = (62, 102, 162)


class Canvas:
    """RGB raster stored as one bytearray per row; spans fill by slice."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rows = [bytearray(w * 3) for _ in range(h)]

    def span(self, y, x0, x1, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)

    def polygon(self, pts, rgb):
        """Scanline fill of a simple polygon (points in raster coords)."""
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            hits = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= yc < by) or (by <= yc < ay):
                    hits.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self.span(y, int(math.ceil(hits[i] - 0.5)),
                          int(math.floor(hits[i + 1] - 0.5)), rgb)

    def ellipse(self, cx, cy, rx, ry, rgb, rot=0.0):
        if rot:
            pts = []
            ca, sa = math.cos(rot), math.sin(rot)
            for i in range(72):
                t = 2.0 * math.pi * i / 72
                ex, ey = rx * math.cos(t), ry * math.sin(t)
                pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
            self.polygon(pts, rgb)
            return
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            f = 1.0 - ((y + 0.5 - cy) / ry) ** 2
            if f < 0.0:
                continue
            dx = rx * math.sqrt(f)
            self.span(y, int(math.ceil(cx - dx - 0.5)),
                      int(math.floor(cx + dx - 0.5)), rgb)

    def capsule(self, ax, ay, bx, by, r, rgb):
        """Thick line segment with round caps."""
        steps = max(2, int(math.hypot(bx - ax, by - ay) / max(1.0, r * 0.6)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(ax + (bx - ax) * t, ay + (by - ay) * t, r, r, rgb)

    def arc(self, cx, cy, r, a0, a1, width, rgb):
        """Stroked circular arc, angles in radians (0 = +x, CCW positive
        in maths coords; screen y grows downward so it reads mirrored)."""
        steps = max(4, int(abs(a1 - a0) * r / max(1.0, width * 0.6)))
        prev = None
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(t), cy + r * math.sin(t))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1], width / 2.0, rgb)
            prev = p

    def outline_ellipse(self, cx, cy, rx, ry, rgb, line=7.0, rot=0.0):
        self.ellipse(cx, cy, rx + line, ry + line, INK, rot)
        self.ellipse(cx, cy, rx, ry, rgb, rot)

    def outline_polygon(self, pts, rgb, line=7.0):
        self.polygon(pts, rgb)
        n = len(pts)
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            self.capsule(ax, ay, bx, by, line / 2.0, INK)


def S(v):
    """Scene units are final-image pixels; scale to raster pixels."""
    return v * SS


def draw_room(c):
    # Dawn wall as a vertical gradient, then a plank floor.
    horizon = S(790)
    for y in range(RH):
        if y < horizon:
            t = y / horizon
            rgb = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                        for i in range(3))
        else:
            rgb = FLOOR
        c.span(y, 0, RW - 1, rgb)
    for i, fy in enumerate((838, 892, 952)):
        c.capsule(S(0), S(fy), S(1024), S(fy), S(3), FLOOR_LINE)
    # Rug the whole disaster sits on.
    c.outline_ellipse(S(512), S(880), S(430), S(96), RUG, S(6))
    c.ellipse(S(512), S(880), S(352), S(70), RUG_RING)
    c.ellipse(S(512), S(880), S(300), S(54), RUG)


def draw_spent_props(c):
    """Everything the clock already tried, abandoned on the floor."""
    # Megaphone, dropped on its side at lower left.
    cone = [(S(96), S(872)), (S(196), S(818)), (S(196), S(922))]
    c.outline_polygon(cone, STEEL, S(6))
    c.outline_ellipse(S(196), S(870), S(20), S(52), STEEL_DARK, S(5))
    c.capsule(S(96), S(872), S(66), S(872), S(13), INK)
    c.capsule(S(96), S(872), S(66), S(872), S(8), CLOCK_RED)
    # Tipped bucket and its puddle, lower right.
    c.ellipse(S(872), S(936), S(118), S(26), PUDDLE)
    bucket = [(S(796), S(856)), (S(884), S(830)), (S(902), S(916)),
              (S(812), S(940))]
    c.outline_polygon(bucket, MUFF, S(6))
    c.arc(S(850), S(884), S(58), math.radians(195), math.radians(340),
          S(7), MUFF_DARK)
    # A pair of cymbals, one face down.
    c.outline_ellipse(S(300), S(950), S(64), S(20), BELL, S(5))
    c.ellipse(S(300), S(944), S(22), S(9), BELL_DARK)
    c.outline_ellipse(S(712), S(958), S(58), S(18), BELL, S(5))
    c.ellipse(S(712), S(952), S(20), S(8), BELL_DARK)
    # The feather that tickled nothing, barbs and all.
    c.ellipse(S(512), S(962), S(66), S(17), WHITE, rot=math.radians(-14))
    c.capsule(S(452), S(976), S(572), S(946), S(3.5), STEEL)
    for fx in (486, 512, 538):
        c.capsule(S(fx), S(968 - (fx - 452) // 4), S(fx + 16),
                  S(950 - (fx - 452) // 4), S(3), STEEL)


def draw_clock(c):
    cx, cy, r = S(430), S(560), S(262)
    # Flailing arms first (behind the body): white gloves, mid-panic.
    c.capsule(S(196), S(520), S(96), S(404), S(17), INK)
    c.capsule(S(196), S(520), S(96), S(404), S(11), CLOCK_DARK)
    c.outline_ellipse(S(88), S(392), S(34), S(38), WHITE, S(6))
    for dx, dy in ((-26, -34), (2, -44), (28, -30)):
        c.capsule(S(88), S(392), S(88 + dx), S(392 + dy), S(10), INK)
        c.capsule(S(88), S(392), S(88 + dx), S(392 + dy), S(6), WHITE)
    c.capsule(S(656), S(612), S(792), S(548), S(17), INK)
    c.capsule(S(656), S(612), S(792), S(548), S(11), CLOCK_DARK)
    c.outline_ellipse(S(808), S(536), S(34), S(38), WHITE, S(6))
    for dx, dy in ((-28, -28), (-2, -44), (26, -34)):
        c.capsule(S(808), S(536), S(808 + dx), S(536 + dy), S(10), INK)
        c.capsule(S(808), S(536), S(808 + dx), S(536 + dy), S(6), WHITE)
    # Legs and shoes, buckling under the cat.
    for lx, bend in ((330, -26), (530, 26)):
        c.capsule(S(lx), S(792), S(lx + bend), S(862), S(17), INK)
        c.capsule(S(lx), S(792), S(lx + bend), S(862), S(11), CLOCK_DARK)
        c.outline_ellipse(S(lx + bend + (18 if bend > 0 else -18)), S(876),
                          S(46), S(20), INK, S(4))
    # Bells: left one ringing hard, right one being used as a pillow.
    c.capsule(S(292), S(348), S(238), S(268), S(13), INK)
    c.capsule(S(568), S(348), S(622), S(268), S(13), INK)
    c.outline_ellipse(S(226), S(246), S(104), S(66), BELL, S(7),
                      rot=math.radians(-32))
    c.ellipse(S(226), S(246), S(74), S(42), BELL_DARK, rot=math.radians(-32))
    c.ellipse(S(226), S(246), S(58), S(30), BELL, rot=math.radians(-32))
    # Ringing arcs hurled at the cat, bouncing off the earmuffs.
    for rr, a0, a1 in ((158, -58, 30), (206, -50, 22), (254, -42, 14)):
        c.arc(S(226), S(246), S(rr), math.radians(a0), math.radians(a1),
              S(11), CLOCK_RED)
    # Hammer between the bells, bent from overwork.
    c.capsule(S(430), S(306), S(398), S(224), S(10), INK)
    c.outline_ellipse(S(392), S(212), S(26), S(26), STEEL, S(6))
    # Body and face.
    c.outline_ellipse(cx, cy, r, r, CLOCK_RED, S(8))
    c.outline_ellipse(cx, cy, S(216), S(216), FACE, S(6))
    # Hour dots (no numerals: the picture carries no text at all).
    for i in range(12):
        t = math.pi * i / 6.0
        big = (i % 3 == 0)
        c.ellipse(cx + S(184) * math.cos(t), cy + S(184) * math.sin(t),
                  S(13 if big else 8), S(13 if big else 8), INK)
    # Dizzy spiral eyes: this clock has given everything.
    for ex in (356, 504):
        for rr in (30, 20, 10):
            c.arc(S(ex), S(508), S(rr), math.radians(-40),
                  math.radians(300), S(7), INK)
    # Clock hands drooping like exhausted arms, pointing at the cat.
    c.capsule(cx, cy, S(430), S(392), S(15), INK)
    c.capsule(cx, cy, S(566), S(636), S(12), INK)
    c.outline_ellipse(cx, cy, S(20), S(20), CLOCK_RED, S(5))
    # Wavy, panting mouth and a tongue of defeat.
    pts = []
    for i in range(41):
        x = 368 + i * 3.1
        pts.append((S(x), S(676 + 13 * math.sin(i / 40.0 * math.pi * 4))))
    for a, b in zip(pts, pts[1:]):
        c.capsule(a[0], a[1], b[0], b[1], S(7), INK)
    c.outline_ellipse(S(492), S(700), S(24), S(34), CAT_PINK, S(5),
                      rot=math.radians(18))
    # Sweat flying off the case.
    for sx, sy, ang in ((168, 420, -50), (150, 540, -80), (692, 400, -130),
                        (706, 520, -100), (430, 268, -90)):
        drop = [(S(sx), S(sy - 30)), (S(sx + 17), S(sy + 12)),
                (S(sx - 17), S(sy + 12))]
        c.outline_polygon(drop, SWEAT, S(4))
        c.ellipse(S(sx), S(sy + 6), S(13), S(13), SWEAT)


def draw_cat(c):
    """The cat: sprawled over the clock, head on the right bell."""
    # Tail curling down the clock's right side, tip hooked in sleep.
    tail = [(S(848), S(452)), (S(930), S(526)), (S(942), S(632)),
            (S(894), S(714)), (S(828), S(718))]
    for a, b in zip(tail, tail[1:]):
        c.capsule(a[0], a[1], b[0], b[1], S(30), INK)
    for a, b in zip(tail, tail[1:]):
        c.capsule(a[0], a[1], b[0], b[1], S(22), CAT)
    for tx, ty in ((934, 580), (918, 664)):
        c.capsule(S(tx - 20), S(ty), S(tx + 20), S(ty + 12), S(9), CAT_STRIPE)
    # Body: a huge loaf draped across the top of the clock.
    c.outline_ellipse(S(618), S(396), S(262), S(124), CAT, S(8),
                      rot=math.radians(-6))
    # Belly patch and back stripes.
    c.ellipse(S(640), S(448), S(168), S(58), CAT_LIGHT, rot=math.radians(-6))
    for sx, sy, ln in ((452, 316, 52), (540, 292, 60), (800, 330, 48)):
        c.capsule(S(sx), S(sy), S(sx + 14), S(sy + ln), S(13), CAT_STRIPE)
    # One hind paw dangling over the clock face, toes splayed.
    c.capsule(S(560), S(452), S(548), S(566), S(40), INK)
    c.capsule(S(560), S(452), S(548), S(566), S(32), CAT)
    c.outline_ellipse(S(546), S(592), S(46), S(38), CAT, S(7))
    for dx in (-26, 0, 26):
        c.capsule(S(546 + dx), S(612), S(546 + dx), S(632), S(5), INK)
    c.ellipse(S(546), S(598), S(17), S(13), CAT_PINK)
    # The right bell, flattened under the cat's cheek like a pillow.
    c.outline_ellipse(S(604), S(336), S(104), S(54), BELL, S(7),
                      rot=math.radians(24))
    c.ellipse(S(604), S(336), S(74), S(33), BELL_DARK, rot=math.radians(24))
    c.ellipse(S(604), S(336), S(56), S(23), BELL, rot=math.radians(24))
    # Head resting on that bell, cheek squished flat, bigger than the loaf.
    c.outline_ellipse(S(722), S(282), S(140), S(112), CAT, S(8),
                      rot=math.radians(8))
    # Ears, one folded down in total surrender.
    ear_l = [(S(628), S(216)), (S(604), S(112)), (S(692), S(172))]
    c.outline_polygon(ear_l, CAT, S(7))
    c.polygon([(S(630), S(200)), (S(618), S(142)), (S(666), S(174))], CAT_PINK)
    ear_r = [(S(790), S(184)), (S(868), S(132)), (S(840), S(238))]
    c.outline_polygon(ear_r, CAT, S(7))
    c.polygon([(S(798), S(190)), (S(844), S(158)), (S(826), S(218))], CAT_PINK)
    # Forehead stripes.
    for sx in (692, 732, 772):
        c.capsule(S(sx), S(182), S(sx + 6), S(218), S(9), CAT_STRIPE)
    # Earmuffs: the final defence. Band over the head, big soft cups.
    c.arc(S(724), S(286), S(134), math.radians(196), math.radians(344),
          S(20), MUFF_DARK)
    c.outline_ellipse(S(602), S(314), S(46), S(60), MUFF, S(7),
                      rot=math.radians(-14))
    c.ellipse(S(602), S(314), S(27), S(39), MUFF_DARK, rot=math.radians(-14))
    c.outline_ellipse(S(850), S(284), S(46), S(60), MUFF, S(7),
                      rot=math.radians(16))
    c.ellipse(S(850), S(284), S(27), S(39), MUFF_DARK, rot=math.radians(16))
    # Blissfully shut eyes, tiny nose, smug little mouth.
    c.arc(S(678), S(292), S(28), math.radians(15), math.radians(165),
          S(8), INK)
    c.arc(S(780), S(284), S(28), math.radians(15), math.radians(165),
          S(8), INK)
    nose = [(S(714), S(330)), (S(746), S(330)), (S(730), S(350))]
    c.outline_polygon(nose, CAT_PINK, S(4))
    c.arc(S(712), S(348), S(21), math.radians(10), math.radians(140),
          S(6), INK)
    c.arc(S(748), S(348), S(21), math.radians(40), math.radians(170),
          S(6), INK)
    # Whiskers, limp.
    for wy, tilt in ((336, -8), (354, 6), (372, 20)):
        c.capsule(S(662), S(wy), S(566), S(wy + tilt), S(4), INK)
        c.capsule(S(800), S(wy - 8), S(892), S(wy - 8 + tilt), S(4), INK)
    # A drool bubble at the corner of the mouth.
    c.outline_ellipse(S(774), S(382), S(21), S(21), PUDDLE, S(4))
    c.ellipse(S(767), S(375), S(6), S(6), WHITE)
    # Front paw hugging the bell-pillow.
    c.capsule(S(624), S(436), S(548), S(366), S(36), INK)
    c.capsule(S(624), S(436), S(548), S(366), S(28), CAT)
    c.outline_ellipse(S(540), S(356), S(40), S(34), CAT, S(7))
    for dx in (-20, 2, 24):
        c.capsule(S(540 + dx), S(334), S(540 + dx), S(318), S(5), INK)


def render():
    c = Canvas(RW, RH)
    draw_room(c)
    draw_spent_props(c)
    draw_clock(c)
    draw_cat(c)
    # Box downsample SS x SS -> final pixels.
    out = []
    for y in range(H):
        row = bytearray(W * 3)
        src = [c.rows[y * SS + k] for k in range(SS)]
        for x in range(W):
            for ch in range(3):
                total = 0
                for k in range(SS):
                    base = (x * SS) * 3 + ch
                    total += src[k][base] + src[k][base + 3]
                row[x * 3 + ch] = total // (SS * SS)
        out.append(bytes(row))
    return out


def png_bytes(rows):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + r for r in rows)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = png_bytes(render())
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
    except OSError:
        path = "entry.png"
    with open(path, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
