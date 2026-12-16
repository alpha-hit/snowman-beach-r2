#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller (round 2).

One original square picture, 1024x1024, drawn procedurally with the
standard library only and written as a PNG into MAKEFUN_OUTPUT_DIR.

Round-2 variants drafted in-session (round 1 was a vendor who is also his
own inventory; this round moves to a specific scene with a customer):
  A. Wide beach shot: tiny snowman, big cart, price sign, queue of crabs.
     Rejected: the face is too small -- the brief judges charm of face and
     pose, and a wide shot loses the joke at a glance.
  B. Medium close-up: big brave winking face, drooping carrot, straw boater
     sliding off, one twig arm giving a thumbs-up, the other offering a
     dripping pink cone to a small crab customer holding up a coin, cart
     with three flavour tubs beside him, thermometer in the sand with the
     red column at the top, puddle spreading under him. CHOSEN: joke reads
     instantly, face is large, the crab gives a specific story beat, and
     every prop (thermometer, puddle, drips, sweat) sells "pretending he
     is not melting" without any text.
  C. Snowman hiding inside the freezer cart, only his head poking out.
     Rejected: funny, but hides the pose and most of the melting body, so
     it reads as a head in a box rather than a seller on his first shift.
"""
import math
import os
import random
import struct
import zlib

SS = 2                      # supersample factor for anti-aliasing
W = H = 1024 * SS


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, x0, x1, y, col, alpha=1.0):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.buf[i:i + n * 3] = bytes(col) * n
        else:
            b = self.buf
            r, g, bl = col
            ia = 1.0 - alpha
            for k in range(i, i + n * 3, 3):
                b[k] = int(b[k] * ia + r * alpha)
                b[k + 1] = int(b[k + 1] * ia + g * alpha)
                b[k + 2] = int(b[k + 2] * ia + bl * alpha)

    def rect(self, x, y, w, h, col, alpha=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(x * SS, (x + w) * SS, yy, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(cx - dx, cx + dx, yy, col, alpha)

    def circle(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def polygon(self, pts, col, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(xs[i], xs[i + 1], yy, col, alpha)

    def capsule(self, x1, y1, x2, y2, r, col, alpha=1.0):
        x1, y1, x2, y2, r = x1 * SS, y1 * SS, x2 * SS, y2 * SS, r * SS
        lo_x, hi_x = int(min(x1, x2) - r), int(max(x1, x2) + r)
        lo_y, hi_y = int(min(y1, y2) - r), int(max(y1, y2) + r)
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1.0
        for yy in range(max(0, lo_y), min(H - 1, hi_y) + 1):
            # find x-extent of capsule on this row by scanning ends
            row = []
            for xx in range(max(0, lo_x), min(W - 1, hi_x) + 1):
                t = max(0.0, min(1.0, ((xx - x1) * dx + (yy - y1) * dy) / L2))
                px, py = x1 + t * dx, y1 + t * dy
                if (xx - px) ** 2 + (yy - py) ** 2 <= r * r:
                    row.append(xx)
            if row:
                self.span(row[0], row[-1], yy, col, alpha)

    def polyline(self, pts, r, col, alpha=1.0):
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                         r, col, alpha)

    def arc(self, cx, cy, r, a0, a1, thick, col, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
                cy + r * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.polyline(pts, thick, col, alpha)

    def gradient(self, y0, y1, top, bot):
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / max(1.0, y1 - y0)
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(0, W - 1, yy, col)


def lerp(a, b, t):
    return a + (b - a) * t


def draw():
    cv = Canvas()
    rng = random.Random(20261216)

    # ---- sky, sun, clouds -------------------------------------------------
    cv.gradient(0, 560, C("3ec6e0"), C("c9f2f7"))
    # sun top-right with rays
    sx, sy = 862, 138
    for i in range(12):
        a = i * math.pi / 6 + 0.2
        cv.capsule(sx + 92 * math.cos(a), sy + 92 * math.sin(a),
                   sx + 132 * math.cos(a), sy + 132 * math.sin(a),
                   11, C("ffd23f"), 0.85)
    cv.circle(sx, sy, 84, C("ffe066"))
    cv.circle(sx, sy, 70, C("ffec99"))
    # sun face: cheerful, oblivious
    cv.circle(sx - 24, sy - 8, 7, C("e8a13a"))
    cv.circle(sx + 24, sy - 8, 7, C("e8a13a"))
    cv.arc(sx, sy + 6, 30, 0.25, math.pi - 0.25, 6, C("e8a13a"))
    cv.circle(sx - 42, sy + 16, 11, C("ffb35c"), 0.7)
    cv.circle(sx + 42, sy + 16, 11, C("ffb35c"), 0.7)

    def cloud(cx, cy, s):
        for dx, dy, r in [(-52, 8, 34), (0, -12, 46), (54, 6, 36), (8, 14, 40)]:
            cv.circle(cx + dx * s, cy + dy * s, r * s, C("ffffff"), 0.95)
    cloud(170, 120, 1.0)
    cloud(520, 78, 0.7)
    cloud(700, 210, 0.55)
    # gulls
    for gx, gy, gs in [(120, 360, 0.8), (610, 120, 0.65)]:
        cv.arc(gx - 18 * gs, gy, 20 * gs, math.pi * 1.15, math.pi * 1.95, 4, C("2b6a7a"))
        cv.arc(gx + 18 * gs, gy, 20 * gs, math.pi * 1.05, math.pi * 1.85, 4, C("2b6a7a"))

    # ---- sea and sand ------------------------------------------------------
    cv.gradient(470, 640, C("1b9aaa"), C("5fd3c6"))
    for i in range(26):  # sparkle dashes on the water
        x = rng.uniform(20, 1000); y = rng.uniform(490, 615)
        cv.capsule(x, y, x + rng.uniform(24, 60), y, 3.5, C("e8fbff"), 0.65)
    cv.gradient(620, 1024, C("ffe3a3"), C("ffd27d"))
    # foam edge
    for x in range(0, 1025, 64):
        cv.ellipse(x + 20, 632 + 8 * math.sin(x / 90.0), 52, 13, C("ffffff"), 0.9)
    for _ in range(700):  # sand speckle
        x = rng.uniform(0, 1024); y = rng.uniform(650, 1020)
        cv.circle(x, y, rng.uniform(1.6, 3.4), C("e8b96a"), 0.55)

    # ---- beach umbrella, tilted, shade just missing him --------------------
    ux, uy = 196, 300
    cv.capsule(ux - 10, uy + 30, ux - 52, 790, 7, C("8a5a33"))
    for i in range(8):  # striped canopy wedges
        a0 = math.pi + i * math.pi / 8
        a1 = math.pi + (i + 1) * math.pi / 8
        pts = [(ux, uy)]
        for k in range(5):
            a = a0 + (a1 - a0) * k / 4
            pts.append((ux + 252 * math.cos(a), uy + 150 * math.sin(a) + 26))
        cv.polygon(pts, C("ef476f") if i % 2 == 0 else C("fff6ec"))
    cv.circle(ux, uy - 6, 13, C("ffd23f"))
    cv.ellipse(300, 812, 240, 34, C("d99a4e"), 0.35)   # umbrella shadow

    # ---- ice-cream cart (right) -------------------------------------------
    # canopy
    for i in range(6):
        x = 640 + i * 59
        cv.polygon([(x, 478), (x + 59, 478), (x + 48, 404), (x + 11, 404)],
                   C("06d6a0") if i % 2 == 0 else C("fff6ec"))
        cv.circle(x + 29, 478, 21, C("06d6a0") if i % 2 == 0 else C("fff6ec"))
    cv.capsule(660, 470, 660, 700, 8, C("7a4a21"))
    cv.capsule(972, 470, 972, 700, 8, C("7a4a21"))
    # cart body
    cv.rect(640, 640, 356, 190, C("fff1f2"))
    cv.rect(640, 640, 356, 26, C("ef476f"))
    cv.rect(640, 786, 356, 44, C("ffd6e0"))
    for i in range(5):  # scalloped trim
        cv.circle(676 + i * 72, 668, 20, C("ef476f"))
    # glass case with three tubs
    cv.rect(656, 540, 324, 104, C("bfeef7"))
    flavours = [C("ff8fab"), C("8ce8c3"), C("8a5a33")]
    for i, fl in enumerate(flavours):
        x = 676 + i * 104
        cv.rect(x, 586, 88, 52, C("e8eef2"))
        cv.ellipse(x + 44, 588, 44, 17, fl)
        cv.circle(x + 26, 580, 13, fl)
        cv.circle(x + 58, 578, 15, fl)
    cv.rect(656, 540, 324, 10, C("ffffff"), 0.8)
    # cone stack on the cart
    cv.rect(656, 524, 324, 8, C("ffffff"), 0.55)  # case top rim
    # big wheel + leg
    cv.circle(726, 862, 52, C("5b3a1e"))
    cv.circle(726, 862, 38, C("c98a4b"))
    cv.circle(726, 862, 12, C("5b3a1e"))
    for i in range(6):
        a = i * math.pi / 3
        cv.capsule(726, 862, 726 + 36 * math.cos(a), 862 + 36 * math.sin(a), 5, C("5b3a1e"))
    cv.capsule(940, 830, 962, 902, 9, C("7a4a21"))
    cv.ellipse(820, 918, 210, 26, C("d99a4e"), 0.4)

    # ---- thermometer stuck in the sand (red at the top) --------------------
    tx, ty = 128, 856
    cv.capsule(tx, ty - 150, tx, ty, 17, C("ffffff"))
    cv.capsule(tx, ty - 150, tx, ty, 17, C("9adbe8"), 0.35)
    cv.capsule(tx, ty - 138, tx, ty - 6, 8, C("ef2b2b"))
    cv.circle(tx, ty + 4, 26, C("ef2b2b"))
    cv.circle(tx - 8, ty - 4, 8, C("ff8a8a"))
    for i in range(5):
        cv.capsule(tx + 20, ty - 130 + i * 28, tx + 38, ty - 130 + i * 28, 4, C("7a4a21"))

    # ---- the snowman --------------------------------------------------------
    # spreading puddle
    cv.ellipse(430, 908, 268, 52, C("7fd8e8"), 0.85)
    cv.ellipse(430, 900, 220, 40, C("aee9f5"), 0.9)
    cv.ellipse(352, 892, 90, 16, C("ffffff"), 0.65)
    # base: wide, sagging, melting skirt
    cv.ellipse(430, 812, 196, 128, C("f4fbff"))
    cv.ellipse(430, 838, 210, 96, C("e3f2fa"))
    for dx, r in [(-196, 34), (-120, 42), (130, 40), (198, 30)]:
        cv.ellipse(430 + dx, 896, r, 20, C("eef8fd"))
    # middle
    cv.ellipse(424, 618, 150, 138, C("ffffff"))
    cv.ellipse(486, 660, 96, 104, C("dceef8"), 0.75)   # shaded side
    cv.ellipse(380, 566, 78, 84, C("ffffff"), 0.9)      # lit side
    # apron (mint, striped) over the middle
    cv.polygon([(336, 560), (516, 560), (548, 742), (308, 742)], C("06d6a0"))
    for i in range(5):
        x = 356 + i * 38
        cv.polygon([(x, 560), (x + 16, 560), (x + 22, 742), (x - 4, 742)],
                   C("ffffff"), 0.55)
    cv.rect(330, 548, 192, 26, C("049e77"))
    cv.rect(382, 668, 88, 56, C("049e77"))               # pocket
    cv.rect(382, 668, 88, 12, C("ffffff"), 0.6)
    # buttons above apron
    cv.circle(426, 522, 11, C("263238"))
    # head: slightly tilted/sagging to his left
    hx, hy = 418, 388
    cv.ellipse(hx, hy, 138, 128, C("ffffff"))
    cv.ellipse(hx + 62, hy + 40, 84, 88, C("dceef8"), 0.7)
    cv.ellipse(hx - 48, hy - 44, 70, 66, C("ffffff"), 0.95)
    cv.ellipse(hx - 18, hy + 108, 96, 34, C("eef8fd"))   # melting chin drip mass
    cv.ellipse(hx - 96, hy + 84, 30, 44, C("f4fbff"))    # cheek slump
    # straw boater sliding off, tilted
    cv.ellipse(hx + 66, hy - 108, 128, 34, C("f2c14e"))
    cv.ellipse(hx + 66, hy - 104, 128, 34, C("e0a83a"), 0.45)
    cv.polygon([(hx - 6, hy - 112), (hx + 138, hy - 128),
                (hx + 126, hy - 196), (hx + 8, hy - 184)], C("f7d774"))
    cv.polygon([(hx - 2, hy - 128), (hx + 134, hy - 144),
                (hx + 132, hy - 164), (hx + 2, hy - 150)], C("ef476f"))
    # face: one brave wink, one eye glancing at the dripping cone
    cv.arc(hx - 52, hy - 18, 24, math.pi * 1.08, math.pi * 1.92, 8, C("263238"))
    cv.circle(hx + 46, hy - 22, 15, C("263238"))
    cv.circle(hx + 52, hy - 28, 5, C("ffffff"))
    # raised hopeful eyebrows
    cv.arc(hx - 52, hy - 52, 26, math.pi * 1.15, math.pi * 1.85, 7, C("5b3a1e"))
    cv.arc(hx + 46, hy - 56, 26, math.pi * 1.15, math.pi * 1.85, 7, C("5b3a1e"))
    # carrot nose, drooping in the heat
    cv.polygon([(hx - 14, hy - 6), (hx + 168, hy + 52), (hx + 2, hy + 40)],
               C("f4842c"))
    cv.polygon([(hx + 126, hy + 38), (hx + 168, hy + 52), (hx + 122, hy + 44)],
               C("d96a1a"))
    cv.capsule(hx + 36, hy + 4, hx + 44, hy + 34, 5, C("d96a1a"))
    cv.capsule(hx + 78, hy + 16, hx + 84, hy + 42, 5, C("d96a1a"))
    cv.circle(hx + 170, hy + 66, 8, C("f4842c"))          # drip off the carrot tip
    cv.ellipse(hx + 170, hy + 84, 6, 10, C("f4842c"), 0.8)
    # wobbly brave smile
    mouth = [(hx - 56 + i * 8, hy + 58 + 34 * math.sin(i / 14 * math.pi))
             for i in range(15)]
    cv.polygon(mouth + [(hx + 56, hy + 58)], C("7a2e2e"))
    cv.ellipse(hx, hy + 84, 30, 13, C("ff8fab"))          # tongue
    cv.polyline(mouth, 7, C("263238"))
    # rosy cheeks
    cv.ellipse(hx - 92, hy + 42, 30, 19, C("ffb3c6"), 0.9)
    cv.ellipse(hx + 96, hy + 66, 26, 16, C("ffb3c6"), 0.85)
    # sweat drops flying
    for dx, dy, s in [(-168, -70, 1.0), (-188, 6, 0.8), (176, -44, 0.9), (158, 40, 0.7)]:
        x, y = hx + dx, hy + dy
        cv.polygon([(x, y - 26 * s), (x + 15 * s, y + 8 * s), (x - 15 * s, y + 8 * s)],
                   C("4cc9f0"))
        cv.circle(x, y + 8 * s, 15 * s, C("4cc9f0"))
        cv.circle(x - 5 * s, y + 2 * s, 5 * s, C("caf0f8"))
    # heat wavy lines rising off him
    # (heat is sold by the sweat drops, drips and thermometer instead)

    cv.polygon([(426, 528), (378, 504), (378, 552)], C("ef476f"))   # bowtie
    cv.polygon([(426, 528), (474, 504), (474, 552)], C("ef476f"))
    cv.circle(426, 528, 14, C("c9184a"))
    # left twig arm: big thumbs-up
    cv.polyline([(318, 600), (224, 520), (196, 430)], 13, C("6b4226"))
    cv.ellipse(198, 404, 45, 49, C("a8cfe0"))              # mitten outline
    cv.capsule(226, 386, 232, 322, 21, C("a8cfe0"))
    cv.circle(232, 318, 22, C("a8cfe0"))
    cv.ellipse(198, 404, 40, 44, C("ffffff"))              # snow mitten hand
    cv.ellipse(198, 404, 40, 44, C("dceef8"), 0.35)
    cv.capsule(226, 386, 232, 322, 17, C("ffffff"))        # thumb up
    cv.circle(232, 318, 18, C("ffffff"))
    for fx in (172, 198, 222):                             # curled finger bumps
        cv.circle(fx, 378, 17, C("ffffff"))
        cv.arc(fx, 378, 17, 0.15, math.pi - 0.15, 4, C("b8d8e8"))
    cv.ellipse(198, 452, 12, 20, C("cdeffb"))              # melting drip off hand
    # right twig arm offering the cone toward the crab
    cv.polyline([(528, 612), (612, 668), (664, 724)], 13, C("6b4226"))
    cv.capsule(664, 724, 700, 700, 9, C("6b4226"))
    cv.capsule(664, 724, 696, 742, 9, C("6b4226"))
    # the cone: pink scoop dripping hard
    cx0, cy0 = 690, 640
    cv.polygon([(cx0 - 42, cy0), (cx0 + 42, cy0), (cx0, cy0 + 108)], C("e0a458"))
    for i in range(4):
        cv.capsule(cx0 - 34 + i * 8, cy0 + 8 + i * 22, cx0 + 34 - i * 8,
                   cy0 + 8 + i * 22, 4, C("c9853e"))
    cv.circle(cx0, cy0 - 34, 52, C("ff8fab"))
    cv.circle(cx0 - 34, cy0 - 6, 30, C("ff8fab"))
    cv.circle(cx0 + 34, cy0 - 8, 28, C("ff8fab"))
    cv.circle(cx0 - 16, cy0 - 58, 16, C("ffc2d4"))
    cv.circle(cx0 + 4, cy0 - 92, 13, C("e63950"))          # cherry
    cv.capsule(cx0 + 4, cy0 - 102, cx0 + 20, cy0 - 124, 4, C("2d6a4f"))
    for dx, ln in [(-40, 52), (-8, 76), (30, 44)]:         # drips down the cone
        cv.capsule(cx0 + dx, cy0 + 6, cx0 + dx, cy0 + ln, 9, C("ff8fab"))
        cv.circle(cx0 + dx, cy0 + ln + 8, 10, C("ff8fab"))
    cv.circle(cx0 - 8, cy0 + 150, 9, C("ff8fab"), 0.9)     # falling drop

    # ---- crab customer with a coin, looking up ------------------------------
    kx, ky = 782, 884
    cv.ellipse(kx, ky + 44, 96, 18, C("d99a4e"), 0.45)
    for i, sgn in enumerate([-1, 1]):                      # legs
        for j in range(3):
            cv.polyline([(kx + sgn * 52, ky + 18 + j * 6),
                         (kx + sgn * (92 + j * 10), ky + 34 + j * 8),
                         (kx + sgn * (104 + j * 12), ky + 52)], 8, C("e4572e"))
    cv.ellipse(kx, ky, 72, 50, C("f27059"))
    cv.ellipse(kx, ky - 14, 58, 34, C("ff8c69"))
    cv.arc(kx, ky + 6, 34, 0.3, math.pi - 0.3, 6, C("a63d22"))   # smile
    for sgn in (-1, 1):                                    # eye stalks
        cv.capsule(kx + sgn * 24, ky - 38, kx + sgn * 30, ky - 84, 7, C("e4572e"))
        cv.circle(kx + sgn * 30, ky - 92, 17, C("ffffff"))
        cv.circle(kx + sgn * 24, ky - 98, 8, C("263238"))  # looking up-left at cone
        cv.circle(kx + sgn * 21, ky - 101, 3, C("ffffff"))
    cv.ellipse(kx - 48, ky + 16, 18, 12, C("ffb3a0"), 0.9)
    cv.ellipse(kx + 48, ky + 16, 18, 12, C("ffb3a0"), 0.9)
    # left claw raised holding a gold coin
    cv.polyline([(kx - 62, ky - 6), (kx - 108, ky - 52)], 13, C("e4572e"))
    cv.circle(kx - 118, ky - 66, 30, C("f27059"))
    cv.polygon([(kx - 118, ky - 66), (kx - 152, ky - 108), (kx - 104, ky - 96)],
               C("f27059"))
    cv.circle(kx - 128, ky - 124, 30, C("ffd23f"))
    cv.circle(kx - 128, ky - 124, 22, C("ffe066"))
    cv.circle(kx - 128, ky - 124, 10, C("e8a13a"))
    # right claw waving
    cv.polyline([(kx + 62, ky - 6), (kx + 106, ky - 44)], 13, C("e4572e"))
    cv.circle(kx + 116, ky - 58, 27, C("f27059"))
    cv.polygon([(kx + 116, ky - 58), (kx + 148, ky - 98), (kx + 102, ky - 88)],
               C("f27059"))

    # starfish + shells foreground
    def star(cx, cy, r, col):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        cv.polygon(pts, col)
        cv.circle(cx, cy, r * 0.18, C("ffffff"), 0.7)
    star(128, 946, 44, C("ff9f5a"))
    star(948, 968, 34, C("c77dff"))
    for x, y, col in [(252, 972, C("ffc8dd")), (560, 966, C("bde0fe"))]:
        cv.ellipse(x, y, 30, 20, col)
        for i in range(-2, 3):
            cv.capsule(x + i * 11, y - 16, x + i * 13, y + 14, 3, C("ffffff"), 0.7)

    return cv


def encode_png(cv):
    # box-downsample SS x SS -> 1024x1024
    out = bytearray(1024 * 1024 * 3)
    b = cv.buf
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (b[i0] + b[i0 + 3] + b[i1] + b[i1 + 3]) >> 2
            out[o + 1] = (b[i0 + 1] + b[i0 + 4] + b[i1 + 1] + b[i1 + 4]) >> 2
            out[o + 2] = (b[i0 + 2] + b[i0 + 5] + b[i1 + 2] + b[i1 + 5]) >> 2
            o += 3
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    return png


def main():
    png = encode_png(draw())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "output"
    os.makedirs(out_dir, exist_ok=True)
    for name in ("picture.png", "image.png", "output.png"):
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(png)
    print("wrote 1024x1024 picture.png (%d bytes) to %s" % (len(png), out_dir))


if __name__ == "__main__":
    main()
