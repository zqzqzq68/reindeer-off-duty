#!/usr/bin/env python3
"""One wordless picture: a reindeer asleep on duty, sleigh waiting.

Self-contained single file, standard library only. Draws at 2x with
scanline spans, box-downsamples to 1024x1024, writes a PNG.
"""
import math
import os
import struct
import zlib

SS = 2
OUT = 1024
W = OUT * SS
H = OUT * SS


def rgb(hexstr):
    return bytes((int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16)))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = color * n

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % len(p)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color)

    def rellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        pts = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.poly(pts, color)

    def line(self, pts, width, color):
        r = width / 2
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
            for s in range(steps + 1):
                t = s / steps
                self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def curve(self, p0, p1, p2, width, color):
        pts = []
        for i in range(41):
            t = i / 40
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        self.line(pts, width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        pts = []
        for i in range(41):
            t = math.radians(a0 + (a1 - a0) * i / 40)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.line(pts, width, color)


def lerp(c1, c2, t):
    return bytes(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def pine(c, x, y, s, dark, light):
    c.rect(x - 5 * s, y - 28 * s, 10 * s, 30 * s, rgb("#4a3220"))
    for i, (w, yy) in enumerate(((86, 0), (66, -52), (44, -100))):
        c.poly([(x - w * s / 2, y - 18 * s + yy * s),
                (x + w * s / 2, y - 18 * s + yy * s),
                (x, y - 78 * s + yy * s)], dark if i % 2 == 0 else light)
        c.poly([(x - 16 * s, y - 62 * s + yy * s), (x + 16 * s, y - 62 * s + yy * s),
                (x, y - 80 * s + yy * s)], rgb("#eaf4ff"))


def gift(c, x, y, w, h, body, ribbon):
    c.rect(x, y, w, h, body)
    c.rect(x + w / 2 - 5, y, 10, h, ribbon)
    c.rect(x, y + h / 2 - 5, w, 10, ribbon)
    c.ellipse(x + w / 2 - 13, y - 7, 14, 8, ribbon)
    c.ellipse(x + w / 2 + 13, y - 7, 14, 8, ribbon)


def bell(c, x, y, r=11):
    c.circle(x, y, r, rgb("#f2b83b"))
    c.circle(x - r * 0.35, y - r * 0.35, r * 0.32, rgb("#ffe9a8"))
    c.line([(x - r * 0.6, y + r * 0.45), (x + r * 0.6, y + r * 0.45)], 3, rgb("#9a6a14"))


def draw():
    c = Canvas()
    # --- night sky ---
    top, mid, low = rgb("#0b1d3f"), rgb("#173a6b"), rgb("#3d6f9e")
    for yy in range(H):
        t = yy / H
        col = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, low, (t - 0.5) * 2)
        c.span(yy, 0, W - 1, col)
    seed = 20261220

    def rnd():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        return seed / 2 ** 31

    for _ in range(190):
        x, y = rnd() * 1024, rnd() * 560
        if math.hypot(x - 852, y - 138) < 128:
            continue
        r = 1.4 + rnd() * 2.6
        c.circle(x, y, r, rgb("#ffffff") if rnd() > 0.3 else rgb("#ffe9a8"))
        if r > 3.2:
            c.line([(x - 9, y), (x + 9, y)], 2, rgb("#dcecff"))
            c.line([(x, y - 9), (x, y + 9)], 2, rgb("#dcecff"))
    # moon with a sleepy crescent shadow
    for r, col in ((112, "#27497a"), (96, "#35608f"), (80, "#f7ead0")):
        c.circle(852, 138, r, rgb(col))
    for x, y, r in ((824, 112, 13), (878, 168, 10), (858, 96, 7)):
        c.circle(x, y, r, rgb("#e4d3ae"))
    c.arc(838, 132, 26, 14, 15, 165, 5, rgb("#b49b6d"))  # closed moon eye

    # --- distant hills, pines, cottage ---
    c.ellipse(180, 690, 520, 210, rgb("#b9d4ee"))
    c.ellipse(880, 700, 520, 220, rgb("#a8c8e8"))
    pine(c, 52, 640, 1.5, rgb("#123c33"), rgb("#17503f"))
    pine(c, 130, 660, 1.1, rgb("#123c33"), rgb("#1a5a45"))
    pine(c, 972, 650, 1.4, rgb("#123c33"), rgb("#17503f"))
    pine(c, 620, 620, 0.8, rgb("#16453a"), rgb("#1c5c48"))
    # cottage, warm windows
    c.rect(86, 470, 128, 96, rgb("#6e4430"))
    c.poly([(70, 476), (230, 476), (150, 404)], rgb("#8e2f2f"))
    c.poly([(70, 476), (230, 476), (214, 458), (86, 458)], rgb("#f4f9ff"))
    c.rect(182, 408, 22, 44, rgb("#5a5a66"))
    for x, y, r in ((196, 388, 13), (208, 362, 17), (226, 332, 21)):
        c.circle(x, y, r, rgb("#cfdff2"))
    for x in (106, 162):
        c.rect(x, 500, 34, 38, rgb("#ffd66e"))
        c.line([(x + 17, 500), (x + 17, 538)], 4, rgb("#6e4430"))
        c.line([(x, 519), (x + 34, 519)], 4, rgb("#6e4430"))
    c.rect(136, 524, 28, 42, rgb("#4a2c1c"))

    # --- snowy ground ---
    c.rect(0, 640, 1024, 384, rgb("#eef6ff"))
    c.ellipse(512, 650, 640, 90, rgb("#f7fbff"))
    c.ellipse(300, 880, 420, 110, rgb("#dcecfb"))
    c.ellipse(820, 930, 380, 100, rgb("#e2effc"))
    for x, y in ((120, 760), (180, 800), (660, 840), (740, 880), (420, 930)):
        c.ellipse(x, y, 26, 8, rgb("#c9def4"))

    # ================= sleigh (right, waiting) =================
    c.ellipse(800, 742, 210, 30, rgb("#c4daf2"))          # shadow
    c.curve((612, 722), (800, 756), (992, 706), 13, rgb("#d99a2b"))  # runner
    c.arc(630, 700, 34, 30, 90, 300, 12, rgb("#d99a2b"))  # curled front
    for x in (690, 790, 900):
        c.line([(x, 668), (x - 8, 722)], 11, rgb("#b57a1e"))
    # gifts piled high in the back, clear of Santa
    gift(c, 690, 452, 84, 72, rgb("#2e7d5b"), rgb("#f2b83b"))
    gift(c, 772, 478, 70, 60, rgb("#31599e"), rgb("#e8eef7"))
    gift(c, 716, 396, 62, 54, rgb("#b03a5b"), rgb("#ffd66e"))
    # sleigh body
    c.poly([(648, 540), (880, 522), (862, 660), (700, 678), (652, 610)], rgb("#b3232e"))
    c.poly([(648, 540), (880, 522), (876, 560), (654, 578)], rgb("#d43a3a"))
    c.line([(660, 596), (862, 580)], 9, rgb("#f2b83b"))
    for x in (712, 782, 838):
        c.circle(x, 624, 13, rgb("#f2b83b"))
        c.circle(x, 624, 6, rgb("#b3232e"))
    # lantern on the front post, still lit for a trip not taken
    c.line([(656, 566), (640, 470)], 10, rgb("#6e4430"))
    for r, col in ((44, "#ffe9a8"), (32, "#ffd66e")):
        c.circle(638, 452, r, rgb(col))
    c.rect(618, 424, 40, 56, rgb("#3a3a44"))
    c.rect(626, 434, 24, 36, rgb("#ffdf8a"))
    c.circle(638, 452, 9, rgb("#fff6d8"))
    c.poly([(612, 426), (664, 426), (638, 402)], rgb("#3a3a44"))

    # ================= Santa (standing by, watch in hand) =================
    c.ellipse(922, 800, 86, 18, rgb("#c4daf2"))
    c.rect(884, 700, 30, 78, rgb("#8e1f28"))              # legs
    c.rect(926, 700, 30, 78, rgb("#8e1f28"))
    c.ellipse(892, 786, 30, 13, rgb("#2b2320"))           # boots
    c.ellipse(948, 780, 30, 13, rgb("#2b2320"))
    for r in (26, 40):                                    # tapping-foot arcs
        c.arc(962, 776, r, r * 0.55, -50, 55, 5, rgb("#9dbfdd"))
    c.rellipse(920, 618, 66, 104, 0, rgb("#c12730"))      # coat
    c.rect(858, 640, 124, 30, rgb("#2b2320"))              # belt
    c.rect(902, 644, 36, 22, rgb("#f2b83b"))
    c.rect(912, 650, 16, 10, rgb("#2b2320"))
    c.line([(920, 528), (920, 640)], 13, rgb("#f7f2e8"))  # coat trim
    c.line([(872, 566), (936, 622)], 34, rgb("#a81f28"))  # crossed arm
    c.line([(968, 566), (904, 624)], 34, rgb("#c12730"))
    c.circle(940, 620, 17, rgb("#f2c49b"))                 # hands
    c.circle(900, 622, 17, rgb("#f2c49b"))
    # pocket watch dangling from one hand
    c.curve((900, 630), (872, 672), (884, 706), 4, rgb("#9a6a14"))
    c.circle(888, 722, 25, rgb("#f2b83b"))
    c.circle(888, 722, 19, rgb("#fff8e6"))
    c.line([(888, 722), (888, 708)], 4, rgb("#2b2320"))
    c.line([(888, 722), (900, 728)], 4, rgb("#2b2320"))
    # head, beard, hat
    c.circle(920, 470, 52, rgb("#f2c49b"))
    c.poly([(868, 486), (972, 486), (958, 580), (920, 604), (882, 580)], rgb("#f7f2e8"))
    c.ellipse(920, 500, 40, 26, rgb("#f7f2e8"))
    c.circle(920, 486, 13, rgb("#e89a7a"))                 # nose
    c.circle(898, 462, 6, rgb("#2b2320"))                  # eyes glancing left
    c.circle(936, 462, 6, rgb("#2b2320"))
    c.line([(884, 444), (908, 438)], 7, rgb("#f7f2e8"))   # raised brows
    c.line([(932, 438), (956, 444)], 7, rgb("#f7f2e8"))
    c.circle(884, 488, 11, rgb("#f0a58e"))
    c.circle(956, 488, 11, rgb("#f0a58e"))
    c.arc(920, 512, 18, 10, 200, 340, 5, rgb("#b98a6d"))  # flat mouth in beard
    c.poly([(866, 448), (974, 448), (962, 372), (900, 360)], rgb("#c12730"))
    c.curve((962, 372), (1010, 392), (1002, 448), 30, rgb("#c12730"))
    c.rect(860, 434, 120, 26, rgb("#f7f2e8"))
    c.circle(1002, 458, 19, rgb("#f7f2e8"))

    # ================= the reindeer, fast asleep =================
    c.ellipse(452, 798, 300, 36, rgb("#c4daf2"))          # shadow
    # tail
    c.rellipse(684, 612, 42, 22, -38, rgb("#6e4525"))
    c.circle(712, 590, 17, rgb("#f2e4cf"))
    # far legs, folded
    c.line([(356, 724), (238, 756)], 40, rgb("#6e4525"))
    c.line([(596, 730), (706, 758)], 42, rgb("#6e4525"))
    # body
    c.rellipse(468, 652, 238, 118, -4, rgb("#8a5a33"))
    c.rellipse(468, 700, 196, 76, -4, rgb("#a06a3c"))
    c.rellipse(452, 728, 150, 48, -3, rgb("#e8d3ae"))     # belly
    for x, y, r in ((560, 590, 17), (618, 624, 13), (508, 574, 11), (656, 664, 10)):
        c.ellipse(x, y, r, r * 0.62, rgb("#f2e4cf"))      # spots
    # slipped saddle blanket, half off the back
    c.poly([(452, 548), (612, 566), (648, 668), (560, 700), (486, 640)], rgb("#1f6b4a"))
    c.poly([(452, 548), (612, 566), (622, 606), (472, 590)], rgb("#b3232e"))
    c.line([(560, 700), (648, 668)], 8, rgb("#f2b83b"))
    # near legs tucked under / stretched out in sleep
    c.line([(348, 742), (206, 782)], 44, rgb("#7c4f2b"))
    c.rellipse(188, 786, 30, 17, 8, rgb("#3a2a1e"))       # hoof
    c.line([(604, 752), (742, 788)], 46, rgb("#7c4f2b"))
    c.rellipse(762, 792, 31, 17, -6, rgb("#3a2a1e"))
    # gift sack used as a pillow
    c.ellipse(252, 672, 112, 62, rgb("#2e7d5b"))
    c.ellipse(252, 652, 96, 44, rgb("#359168"))
    gift(c, 150, 640, 54, 46, rgb("#b03a5b"), rgb("#ffd66e"))
    # neck and head resting on the sack
    c.line([(356, 624), (268, 566)], 104, rgb("#8a5a33"))
    # antlers (one bauble still hanging from a tine)
    for pts in ([(286, 478), (262, 398), (238, 330)],
                [(262, 398), (206, 368)], [(250, 362), (196, 352)],
                [(262, 398), (292, 344)]):
        c.line(pts, 15, rgb("#c9a876"))
    for pts in ([(330, 486), (340, 404), (366, 338)],
                [(340, 404), (398, 376)], [(352, 368), (408, 362)],
                [(340, 404), (312, 352)]):
        c.line(pts, 15, rgb("#b8945e"))
    c.line([(206, 368), (206, 396)], 4, rgb("#8a6a14"))
    c.circle(206, 414, 17, rgb("#c12730"))
    c.circle(199, 407, 5, rgb("#ffb3ab"))
    c.circle(398, 392, 14, rgb("#f2b83b"))
    # ear flopped over
    c.rellipse(322, 516, 44, 19, 34, rgb("#6e4525"))
    c.rellipse(322, 516, 28, 11, 34, rgb("#d9a37e"))
    # head
    c.rellipse(252, 556, 102, 72, 14, rgb("#96633a"))
    c.rellipse(176, 592, 62, 44, 16, rgb("#c99a68"))      # muzzle
    c.ellipse(196, 624, 40, 20, rgb("#e8d3ae"))           # chin on the sack
    for r, col in ((40, "#f6c9c2"), (30, "#ef8f86")):     # glowing nose
        c.circle(124, 578, r, rgb(col))
    c.circle(124, 578, 21, rgb("#d92b2b"))
    c.circle(116, 570, 6, rgb("#ffb3ab"))
    c.arc(176, 612, 26, 14, 20, 140, 5, rgb("#5a3a20"))   # contented mouth
    c.arc(252, 552, 30, 17, 15, 165, 7, rgb("#3a2a1e"))   # closed eye
    for dx in (-22, 0, 22):                               # lashes
        c.line([(252 + dx, 566), (248 + dx, 578)], 4, rgb("#3a2a1e"))
    c.arc(252, 522, 30, 13, 200, 330, 6, rgb("#6e4525"))  # brow
    c.circle(214, 596, 13, rgb("#e0a184"))                 # cheek
    # tiny Santa hat slipped onto one antler base
    c.poly([(296, 492), (352, 478), (330, 428)], rgb("#c12730"))
    c.line([(294, 494), (354, 480)], 13, rgb("#f7f2e8"))
    c.circle(332, 424, 11, rgb("#f7f2e8"))

    # --- harness: collar on, chest strap half done, loose end in snow ---
    c.arc(338, 592, 62, 76, -118, 128, 27, rgb("#c12730"))
    for x, y in ((292, 540), (282, 596), (300, 652), (340, 676)):
        bell(c, x, y, 12)
    c.line([(430, 560), (492, 668)], 24, rgb("#c12730"))  # strap across, stops short
    c.curve((492, 668), (540, 760), (612, 796), 20, rgb("#a81f28"))  # loose end
    c.rect(606, 780, 44, 34, rgb("#f2b83b"))               # open buckle in snow
    c.rect(616, 789, 24, 16, rgb("#eef6ff"))
    bell(c, 468, 622, 12)
    bell(c, 556, 758, 11)
    # slack reins in the foreground snow: attached to the sleigh,
    # sagging in a deep loop because nobody is pulling
    c.curve((340, 650), (520, 880), (664, 580), 8, rgb("#7a1f28"))
    c.curve((340, 666), (512, 910), (660, 600), 6, rgb("#93303a"))

    # --- alarm clock, snoozed, face down-ish in the snow ---
    c.ellipse(128, 856, 74, 16, rgb("#c4daf2"))
    c.circle(128, 812, 47, rgb("#31599e"))
    c.circle(128, 812, 38, rgb("#fff8e6"))
    for i in range(12):
        a = math.radians(i * 30)
        c.line([(128 + 30 * math.cos(a), 812 + 30 * math.sin(a)),
                (128 + 35 * math.cos(a), 812 + 35 * math.sin(a))], 4, rgb("#2b2320"))
    c.line([(128, 812), (128, 786)], 6, rgb("#2b2320"))
    c.line([(128, 812), (146, 824)], 6, rgb("#2b2320"))
    c.circle(128, 812, 6, rgb("#c12730"))
    c.circle(94, 764, 17, rgb("#f2b83b"))                  # bells
    c.circle(162, 764, 17, rgb("#f2b83b"))
    c.line([(104, 848), (92, 872)], 8, rgb("#31599e"))
    c.line([(152, 848), (164, 872)], 8, rgb("#31599e"))
    c.ellipse(128, 852, 52, 15, rgb("#f7fbff"))            # snow drift over base

    # --- sleep bubbles with little moons, no letters ---
    for x, y, r in ((86, 512, 17), (58, 452, 25), (78, 376, 36)):
        c.circle(x, y, r, rgb("#dcefff"))
        c.circle(x, y, r - 5, rgb("#bcd9f7"))
        c.circle(x + r * 0.18, y, r * 0.52, rgb("#f7ead0"))
        c.circle(x + r * 0.42, y - r * 0.14, r * 0.44, rgb("#bcd9f7"))
    for x, y, r in ((96, 612, 10), (74, 626, 13), (52, 644, 9)):  # snore puffs
        c.circle(x, y, r, rgb("#ffffff"))

    # --- falling snow + corner pine sprigs with ornaments ---
    for _ in range(150):
        x, y = rnd() * 1024, rnd() * 1024
        c.circle(x, y, 2 + rnd() * 3.4, rgb("#ffffff"))
    for sx in (0, 1024):
        d = 1 if sx == 0 else -1
        for i in range(5):
            c.line([(sx, 8 + i * 16), (sx + d * (150 - i * 22), 44 + i * 30)],
                   17, rgb("#17503f"))
        for x, y, col in ((58, 66, "#c12730"), (112, 40, "#f2b83b"), (34, 118, "#31599e")):
            c.circle(sx + d * x, y, 13, rgb(col))
            c.circle(sx + d * x - 4, y - 4, 4, rgb("#ffffff"))
    return c


def downsample(c):
    out = bytearray(OUT * OUT * 3)
    px = c.px
    for y in range(OUT):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * OUT * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return out


def png_bytes(pixels):
    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes(downsample(draw())))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
