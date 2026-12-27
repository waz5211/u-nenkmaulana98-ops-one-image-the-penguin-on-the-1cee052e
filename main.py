#!/usr/bin/env python3
"""The Penguin on the Night Shift at the Tiny Lighthouse.

Pure-standard-library storybook illustration. A very round penguin is
squeezed into the lamp room of a lighthouse far too small for him,
nightcap drooping, cocoa in one flipper, pulling the lamp cord with
the other, while his beam tucks three sleepy boats into the night sea.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import random
import struct
import sys
import zlib

S = 2                      # supersampling factor for smooth edges
W = H = 1024
IW, IH = W * S, H * S


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette
NAVY_TOP = C("0a1c3d")
NAVY_MID = C("14315e")
TEAL_HOR = C("1f5f74")
SEA_TOP = C("174a63")
SEA_BOT = C("0b2c47")
CREAM = C("fff3d6")
WARM = C("ffd66e")
WARM_DEEP = C("f5a83d")
RED = C("d94f3d")
RED_DARK = C("b23a2e")
WHITE = C("fdfbf4")
INK = C("1d2a44")
PENG = C("26355c")
PENG_DARK = C("1a2747")
BELLY = C("fff8ea")
ORANGE = C("f59a3c")
PINK = C("f7a8a0")
TEAL = C("2aa198")
TEAL_DARK = C("1c7a74")
ROCK = C("485b84")
ROCK_DARK = C("36476c")
SNOW = C("eaf4fb")
WOOD = C("8a5a3b")
WOOD_DARK = C("6e452b")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(IW * IH * 3)

    def _row_span(self, y, x0, x1, col):
        if y < 0 or y >= IH:
            return
        x0 = max(0, x0)
        x1 = min(IW - 1, x1)
        if x1 < x0:
            return
        i = (y * IW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def rect(self, x, y, w, h, col):
        x0, y0 = int(x * S), int(y * S)
        x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
        for yy in range(y0, y1 + 1):
            self._row_span(yy, x0, x1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        cyi, ryi = cy * S, ry * S
        for yy in range(int(cyi - ryi), int(cyi + ryi) + 1):
            t = (yy - cyi) / ryi
            if abs(t) > 1:
                continue
            dx = rx * S * math.sqrt(1 - t * t)
            self._row_span(yy, int(cx * S - dx), int(cx * S + dx), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def polygon(self, pts, col):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) / (y2 - y1) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row_span(yy, int(nodes[i]), int(nodes[i + 1]), col)

    def polygon_alpha(self, pts, col, alpha):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        px = self.px
        keep = 1.0 - alpha
        for yy in range(max(0, int(min(ys))), min(IH - 1, int(max(ys))) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) / (y2 - y1) * (x2 - x1))
            nodes.sort()
            base = yy * IW * 3
            for i in range(0, len(nodes) - 1, 2):
                x0 = max(0, int(nodes[i]))
                x1 = min(IW - 1, int(nodes[i + 1]))
                for xx in range(x0, x1 + 1):
                    j = base + xx * 3
                    px[j] = int(px[j] * keep + col[0] * alpha)
                    px[j + 1] = int(px[j + 1] * keep + col[1] * alpha)
                    px[j + 2] = int(px[j + 2] * keep + col[2] * alpha)

    def ellipse_alpha(self, cx, cy, rx, ry, col, alpha):
        cyi, ryi = cy * S, ry * S
        px = self.px
        keep = 1.0 - alpha
        for yy in range(max(0, int(cyi - ryi)), min(IH - 1, int(cyi + ryi)) + 1):
            t = (yy - cyi) / ryi
            if abs(t) > 1:
                continue
            dx = rx * S * math.sqrt(1 - t * t)
            x0 = max(0, int(cx * S - dx))
            x1 = min(IW - 1, int(cx * S + dx))
            base = yy * IW * 3
            for xx in range(x0, x1 + 1):
                j = base + xx * 3
                px[j] = int(px[j] * keep + col[0] * alpha)
                px[j + 1] = int(px[j + 1] * keep + col[1] * alpha)
                px[j + 2] = int(px[j + 2] * keep + col[2] * alpha)

    def line(self, x1, y1, x2, y2, width, col):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist * S / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col)

    def curve(self, p0, p1, p2, width, col):
        steps = 40
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.line(prev[0], prev[1], x, y, width, col)
            prev = (x, y)

    def vgrad(self, y0, y1, top, mid, bot):
        for yy in range(int(y0 * S), int(y1 * S)):
            t = (yy / S - y0) / (y1 - y0)
            col = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, bot, (t - 0.5) * 2)
            self._row_span(yy, 0, IW - 1, col)


def draw():
    cv = Canvas()
    rng = random.Random(20261227)

    # ---- sky and sea -------------------------------------------------
    cv.vgrad(0, 700, NAVY_TOP, NAVY_MID, TEAL_HOR)
    cv.vgrad(700, 1024, SEA_TOP, SEA_TOP, SEA_BOT)

    # stars
    for _ in range(190):
        x, y = rng.uniform(6, 1018), rng.uniform(6, 660)
        r = rng.choice([1.2, 1.6, 2.0, 2.6])
        col = lerp(CREAM, WARM, rng.random() * 0.6)
        cv.circle(x, y, r, col)
    for _ in range(26):  # sparkle crosses
        x, y = rng.uniform(20, 1000), rng.uniform(20, 560)
        a = rng.uniform(6, 11)
        cv.line(x - a, y, x + a, y, 2.2, CREAM)
        cv.line(x, y - a, x, y + a, 2.2, CREAM)
        cv.circle(x, y, 2.6, WHITE)

    # sleepy crescent moon, top right
    cv.circle(862, 148, 74, C("f7e3ac"))
    cv.circle(898, 128, 66, lerp(NAVY_TOP, NAVY_MID, 0.35))
    cv.curve((806, 150), (822, 162), (840, 150), 5, C("b98d4f"))   # closed eye
    cv.circle(812, 182, 9, PINK)                                   # cheek
    cv.curve((800, 196), (812, 204), (826, 196), 4, C("b98d4f"))   # small smile

    # distant headland silhouette
    cv.polygon([(700, 700), (820, 648), (950, 676), (1024, 660), (1024, 700)],
               C("123650"))

    # ---- light beam (behind boats, over sky/sea) ---------------------
    cv.polygon_alpha([(392, 252), (1024, 470), (1024, 830), (392, 330)],
                     WARM, 0.16)
    cv.polygon_alpha([(392, 262), (1024, 545), (1024, 770), (392, 320)],
                     WARM, 0.16)
    # beam reflection shimmer on the water
    cv.polygon_alpha([(470, 838), (1024, 800), (1024, 1024), (620, 1024)],
                     WARM, 0.10)

    # ---- rocky island ------------------------------------------------
    cv.ellipse(318, 812, 300, 92, ROCK_DARK)
    cv.polygon([(66, 790), (150, 700), (300, 664), (470, 692), (566, 776),
                (540, 842), (120, 850)], ROCK)
    cv.polygon([(150, 700), (300, 664), (470, 692), (486, 714),
                (340, 692), (196, 716), (162, 720)], SNOW)
    cv.ellipse(190, 782, 62, 24, C("4c5b80"))
    cv.ellipse(462, 798, 74, 26, C("4c5b80"))
    cv.ellipse(330, 822, 90, 24, ROCK_DARK)
    # little ice chunks bobbing by the rock
    for (x, y, w) in [(86, 884, 44), (560, 872, 38), (640, 906, 30)]:
        cv.polygon([(x - w, y), (x - w // 3, y - 14), (x + w // 2, y - 10),
                    (x + w, y), (x + w // 2, y + 10), (x - w // 2, y + 10)], SNOW)
    # foam where rock meets sea
    for x in range(40, 620, 46):
        cv.curve((x, 862), (x + 22, 848), (x + 44, 862), 5, C("bfe3ee"))

    # ---- tiny lighthouse tower (striped, tapered) --------------------
    tx, tw_top, tw_bot, ty_top, ty_bot = 330, 62, 88, 392, 700
    stripes = [RED, WHITE, RED, WHITE, RED]
    band = (ty_bot - ty_top) / len(stripes)
    for i, col in enumerate(stripes):
        y0 = ty_top + i * band
        y1 = y0 + band + 1
        w0 = tw_top + (tw_bot - tw_top) * (y0 - ty_top) / (ty_bot - ty_top)
        w1 = tw_top + (tw_bot - tw_top) * (y1 - ty_top) / (ty_bot - ty_top)
        cv.polygon([(tx - w0, y0), (tx + w0, y0), (tx + w1, y1), (tx - w1, y1)], col)
    # shading on the tower's right side
    cv.polygon_alpha([(tx + 18, ty_top), (tx + tw_top, ty_top),
                      (tx + tw_bot, ty_bot), (tx + 30, ty_bot)], INK, 0.14)
    # door + warm round window
    cv.polygon([(306, 700), (306, 634), (330, 612), (354, 634), (354, 700)], WOOD_DARK)
    cv.polygon([(313, 700), (313, 640), (330, 622), (347, 640), (347, 700)], WOOD)
    cv.circle(344, 668, 4, WARM)
    cv.circle(330, 520, 21, WOOD_DARK)
    cv.circle(330, 520, 16, WARM)
    cv.line(314, 520, 346, 520, 4, WOOD_DARK)
    cv.line(330, 504, 330, 536, 4, WOOD_DARK)

    # gallery platform + railing
    cv.rect(232, 372, 196, 20, RED_DARK)
    cv.rect(232, 372, 196, 7, RED)
    for x in range(240, 424, 18):
        cv.rect(x, 338, 5, 36, INK)
    cv.rect(236, 334, 188, 6, INK)

    # ---- lamp room: warm glass box the penguin is squeezed into ------
    cv.ellipse_alpha(330, 272, 210, 185, C("ffbe55"), 0.24)   # halo
    cv.ellipse_alpha(330, 272, 152, 134, C("ffcf70"), 0.26)
    cv.rect(246, 192, 168, 148, C("ffe9a8"))           # glowing interior

    # penguin body, far too big for the room: belly pressed to the glass
    cv.ellipse(330, 310, 88, 102, PENG)                # body
    cv.ellipse(330, 342, 60, 72, BELLY)               # belly
    cv.ellipse(330, 356, 44, 50, C("ffefc9"))         # belly glow shading
    # a pocket on the belly with a fish tail poking out: his packed lunch
    cv.polygon([(318, 362), (330, 344), (342, 362)], C("7fb8cc"))
    cv.polygon([(330, 344), (330, 362), (342, 362)], C("4a7a94"))
    cv.rect(304, 360, 52, 34, TEAL)
    cv.rect(304, 360, 52, 8, TEAL_DARK)
    cv.ellipse(330, 394, 26, 8, TEAL)
    cv.ellipse(330, 242, 66, 60, PENG)                 # head
    cv.ellipse(304, 250, 29, 36, BELLY)               # face patches
    cv.ellipse(356, 250, 29, 36, BELLY)
    # eyes nearly shut, pupils peeking under heavy lids: fighting sleep
    cv.ellipse(305, 254, 8, 10, INK)
    cv.ellipse(355, 254, 8, 10, INK)
    cv.circle(308, 250, 3, WHITE)
    cv.circle(358, 250, 3, WHITE)
    cv.curve((291, 246), (305, 238), (319, 246), 6, PENG)    # droopy lids
    cv.curve((341, 246), (355, 238), (369, 246), 6, PENG)
    # raised, determined eyebrows: he will NOT fall asleep on shift
    cv.curve((292, 230), (305, 224), (318, 229), 4, INK)
    cv.curve((342, 229), (355, 224), (368, 230), 4, INK)
    # beak, mid-yawn
    cv.ellipse(330, 276, 18, 13, ORANGE)
    cv.ellipse(330, 281, 10, 8, C("c96a2e"))
    cv.ellipse(330, 278, 6, 4, C("8a4a2b"))
    cv.circle(280, 272, 12, PINK)
    cv.circle(380, 272, 12, PINK)

    # droopy nightcap, flopped out over the roof edge with its pompom
    cv.curve((352, 196), (424, 178), (452, 238), 34, RED)
    cv.circle(454, 250, 18, CREAM)
    cv.polygon([(268, 214), (306, 168), (362, 172), (394, 214),
                (362, 228), (330, 210), (298, 228)], RED)
    cv.rect(262, 206, 136, 20, CREAM)
    for x in range(276, 392, 22):
        cv.circle(x, 216, 4.5, RED)

    # scarf, trailing out of the lamp room in the sea breeze
    cv.curve((280, 308), (330, 332), (382, 306), 26, TEAL)
    cv.curve((286, 316), (330, 338), (376, 314), 5, TEAL_DARK)
    cv.curve((374, 312), (442, 306), (480, 342), 22, TEAL)
    cv.curve((480, 342), (494, 358), (490, 378), 18, TEAL_DARK)
    for i in range(3):
        cv.line(476 + i * 9, 374, 472 + i * 9, 394, 5, TEAL)

    # left flipper out of the window, holding a mug of cocoa
    cv.curve((262, 322), (206, 330), (176, 306), 30, PENG_DARK)
    cv.rect(128, 272, 52, 44, RED)
    cv.rect(128, 272, 52, 10, RED_DARK)
    cv.ellipse(154, 272, 26, 8, C("7a4a2b"))           # cocoa surface
    cv.circle(146, 270, 6, CREAM)                      # marshmallows
    cv.circle(164, 273, 5, CREAM)
    cv.curve((180, 282), (202, 294), (180, 308), 8, RED_DARK)  # handle
    # steam curls and one small heart rising from the cocoa
    cv.curve((140, 258), (130, 242), (142, 228), 4.5, CREAM)
    cv.curve((168, 258), (178, 242), (166, 228), 4.5, CREAM)
    cv.circle(148, 210, 7, PINK)
    cv.circle(162, 210, 7, PINK)
    cv.polygon([(141, 214), (169, 214), (155, 232)], PINK)

    # right flipper pulling the lamp cord, tassel and all
    cv.curve((398, 322), (452, 348), (466, 398), 30, PENG_DARK)
    cv.line(466, 392, 466, 452, 5, CREAM)
    cv.polygon([(454, 452), (478, 452), (472, 486), (460, 486)], WARM_DEEP)
    cv.circle(466, 448, 8, WARM)

    # feet poking out under the lamp room, toes curled over the gallery
    for fx in (296, 364):
        cv.ellipse(fx, 378, 24, 11, ORANGE)
        for toe in (-14, 0, 14):
            cv.circle(fx + toe, 388, 7, ORANGE)
            cv.line(fx + toe, 382, fx + toe, 392, 3.5, C("c96a2e"))

    # lamp-room frame over the penguin: he really is inside the glass
    cv.rect(246, 192, 10, 148, INK)
    cv.rect(404, 192, 10, 148, INK)
    cv.rect(246, 192, 168, 10, INK)
    cv.rect(246, 330, 168, 10, INK)
    cv.rect(272, 192, 6, 148, INK)
    cv.rect(382, 192, 6, 148, INK)
    # glass glints, kept to the corners
    cv.line(258, 326, 272, 300, 5, C("fff8dc"))
    cv.line(400, 252, 394, 224, 5, C("fff8dc"))
    # roof perched high, lifted a little by the squeeze beneath it
    cv.polygon([(228, 198), (330, 112), (432, 198)], RED_DARK)
    cv.polygon([(330, 112), (432, 198), (330, 198)], RED)
    cv.rect(228, 192, 204, 10, RED_DARK)
    cv.circle(330, 112, 11, WARM_DEEP)
    cv.line(330, 102, 330, 84, 6, INK)
    cv.circle(330, 80, 8, WARM)
    # the nightcap has escaped over the roof edge: flop and pompom on show
    cv.curve((368, 188), (428, 182), (452, 238), 32, RED)
    cv.circle(454, 252, 18, CREAM)
    cv.rect(262, 204, 136, 20, CREAM)
    for x in range(276, 392, 22):
        cv.circle(x, 214, 4.5, RED)

    # alarm clock hung on the tower wall: nearly bedtime, but not yet
    cv.circle(272, 452, 24, WARM_DEEP)
    cv.circle(272, 452, 19, CREAM)
    cv.line(272, 452, 272, 438, 4, INK)
    cv.line(272, 452, 284, 458, 4, INK)
    cv.circle(256, 428, 9, WARM_DEEP)
    cv.circle(288, 428, 9, WARM_DEEP)
    cv.line(262, 474, 256, 486, 5, WARM_DEEP)
    cv.line(282, 474, 288, 486, 5, WARM_DEEP)

    # string of warm bulbs down to the rock
    pts = [(250, 400), (190, 470), (150, 560), (140, 660)]
    for i in range(len(pts) - 1):
        cv.curve(pts[i], ((pts[i][0] + pts[i + 1][0]) / 2,
                          (pts[i][1] + pts[i + 1][1]) / 2 + 26),
                 pts[i + 1], 3, INK)
    for (x, y) in [(222, 446), (176, 524), (150, 612), (142, 668)]:
        cv.circle(x, y, 13, WARM)
        cv.circle(x, y, 7, CREAM)

    # sleepy gull on the rock, earmuffs on, head nodding
    cv.ellipse(138, 722, 36, 24, WHITE)
    cv.polygon([(104, 716), (76, 700), (84, 728), (106, 734)], C("c9d6e4"))
    cv.circle(172, 700, 17, WHITE)
    cv.polygon([(187, 698), (210, 705), (187, 712)], ORANGE)
    cv.curve((162, 698), (170, 704), (178, 698), 3.5, INK)
    cv.circle(164, 690, 11, RED)
    cv.curve((164, 690), (172, 678), (186, 684), 5, RED)
    cv.curve((122, 724), (142, 710), (160, 726), 6, C("c9d6e4"))
    cv.line(132, 746, 132, 758, 4, ORANGE)
    cv.line(148, 746, 148, 758, 4, ORANGE)

    # waves and beam sparkles first, so they never strike through a sail
    for _ in range(46):
        x, y = rng.uniform(20, 990), rng.uniform(724, 1000)
        w = rng.uniform(18, 44)
        cv.curve((x, y), (x + w / 2, y - 7), (x + w, y), 4,
                 rng.choice([C("2a6a86"), C("357a94"), C("7fb8cc")]))
    for _ in range(70):
        x, y = rng.uniform(430, 1010), rng.uniform(760, 1010)
        cv.line(x - 7, y, x + 7, y, 3, WARM)

    # ---- sleepy boats in the beam ------------------------------------
    def boat(cx, cy, s, hull, blanket):
        # hull
        cv.polygon([(cx - 78 * s, cy), (cx + 78 * s, cy),
                    (cx + 52 * s, cy + 40 * s), (cx - 52 * s, cy + 40 * s)], hull)
        cv.rect(cx - 82 * s, cy - 8 * s, 164 * s, 12 * s, WOOD_DARK)
        # blanket tucked over the hull, like the boat is in bed
        cv.polygon([(cx - 70 * s, cy + 4 * s), (cx + 30 * s, cy + 4 * s),
                    (cx + 18 * s, cy + 34 * s), (cx - 48 * s, cy + 34 * s)], blanket)
        for i in range(3):
            cv.line(cx - 58 * s + i * 30 * s, cy + 6 * s,
                    cx - 46 * s + i * 30 * s, cy + 32 * s, 5 * s, CREAM)
        # mast + sail with a sleepy face
        cv.line(cx + 6 * s, cy - 6 * s, cx + 6 * s, cy - 118 * s, 7 * s, WOOD_DARK)
        cv.polygon([(cx + 12 * s, cy - 116 * s), (cx + 12 * s, cy - 16 * s),
                    (cx + 74 * s, cy - 16 * s)], CREAM)
        cv.polygon([(cx + 12 * s, cy - 116 * s), (cx + 12 * s, cy - 16 * s),
                    (cx + 74 * s, cy - 16 * s)], CREAM)
        cv.curve((cx + 26 * s, cy - 62 * s), (cx + 36 * s, cy - 54 * s),
                 (cx + 46 * s, cy - 62 * s), 4 * s, INK)          # closed eye
        cv.circle(cx + 30 * s, cy - 44 * s, 7 * s, PINK)          # cheek
        cv.curve((cx + 38 * s, cy - 40 * s), (cx + 44 * s, cy - 36 * s),
                 (cx + 50 * s, cy - 40 * s), 3.5 * s, INK)        # smile
        # nightcap on the mast
        cv.curve((cx + 6 * s, cy - 118 * s), (cx + 40 * s, cy - 128 * s),
                 (cx + 52 * s, cy - 104 * s), 16 * s, TEAL)
        cv.circle(cx + 54 * s, cy - 100 * s, 9 * s, CREAM)
        # lantern at the bow, lit by the beam
        cv.line(cx - 74 * s, cy - 6 * s, cx - 74 * s, cy - 34 * s, 5 * s, WOOD_DARK)
        cv.circle(cx - 74 * s, cy - 42 * s, 13 * s, WARM)
        cv.circle(cx - 74 * s, cy - 42 * s, 7 * s, CREAM)
        # wake
        cv.curve((cx - 96 * s, cy + 46 * s), (cx, cy + 60 * s),
                 (cx + 96 * s, cy + 46 * s), 5 * s, C("7fb8cc"))

    def zzz(x, y, s, col):
        cv.line(x, y, x + 26 * s, y, 6 * s, col)
        cv.line(x + 26 * s, y, x, y + 30 * s, 6 * s, col)
        cv.line(x, y + 30 * s, x + 26 * s, y + 30 * s, 6 * s, col)

    boat(700, 742, 0.62, C("7a4a6e"), TEAL)
    zzz(772, 636, 0.8, C("bfe3ee"))
    boat(896, 700, 0.5, C("4a6e8a"), RED)
    zzz(952, 618, 0.65, C("bfe3ee"))
    boat(800, 884, 1.05, RED_DARK, C("e8a13c"))
    zzz(906, 716, 1.1, CREAM)
    zzz(954, 664, 0.8, C("bfe3ee"))

    # soft vignette corners
    for (cx, cy) in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        cv.ellipse_alpha(cx, cy, 330, 330, NAVY_TOP, 0.18)

    return cv


def write_png(cv, path):
    # downsample 2x2 -> 1024x1024
    raw = bytearray()
    px = cv.px
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4)
            raw.append((px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4)
            raw.append((px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        size = write_png(draw(), out)
    except OSError:
        out = "entry.png"
        size = write_png(draw(), out)
    print(f"wrote {out} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
