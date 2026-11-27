#!/usr/bin/env python3
"""Sum up 27 November 2026's world news in one image.

A deterministic, offline program that draws a newspaper front page
(1024x1024 PNG) with four verified stories from Friday 27 November 2026:

  1. Thanksgiving storm batters the US East Coast
  2. Trump tells Putin to pull back
  3. Kim Jong Un vows to expand North Korea's nuclear arsenal
  4. Zelenskyy warns of a new Russian mass strike

Only the Python standard library is used. The output is fully
deterministic: running the program twice produces identical bytes.

The PNG is written to MAKEFUN_OUTPUT_DIR when that environment
variable is set, otherwise to the current directory. A best-effort
copy is also attempted at /output/entry.png. Every write is guarded
so a read-only directory never makes the program fail.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (246, 241, 227)
INK = (17, 17, 17)
RED = (158, 27, 27)
BLUE = (31, 58, 110)
SLATE = (58, 74, 90)
YELLOW = (242, 183, 5)
AMBER = (214, 116, 6)

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 characters ('#' = ink).
# ---------------------------------------------------------------------------

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", "..#..", ".#..."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
}

BLANK = (".....", ".....", ".....", ".....", ".....", ".....", ".....")


# ---------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with small drawing primitives.
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)
        for y in range(height):
            for x in range(width):
                i = (y * width + x) * 3
                self.px[i] = bg[0]
                self.px[i + 1] = bg[1]
                self.px[i + 2] = bg[2]

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def rect(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        half = t // 2
        while True:
            self.fill_rect(x - half, y - half, t, t, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def circle(self, cx, cy, r, color, t=2):
        steps = max(24, int(2 * math.pi * r))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            x = int(round(cx + r * math.cos(a)))
            y = int(round(cy + r * math.sin(a)))
            self.fill_rect(x - t // 2, y - t // 2, t, t, color)

    def ellipse(self, cx, cy, rx, ry, rot_deg, color, t=2):
        rot = math.radians(rot_deg)
        cr = math.cos(rot)
        sr = math.sin(rot)
        steps = 360
        for i in range(steps):
            a = math.radians(i)
            px = rx * math.cos(a)
            py = ry * math.sin(a)
            x = int(round(cx + px * cr - py * sr))
            y = int(round(cy + px * sr + py * cr))
            self.fill_rect(x - t // 2, y - t // 2, t, t, color)

    def polygon(self, pts, color, t=2):
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            self.line(x0, y0, x1, y1, color, t)

    def fill_polygon(self, pts, color):
        ymin = min(y for _, y in pts)
        ymax = max(y for _, y in pts)
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x0 = int(math.ceil(xs[i]))
                x1 = int(xs[i + 1])
                self.fill_rect(x0, y, x1 - x0 + 1, 1, color)

    # -- text ---------------------------------------------------------------

    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def text(self, x, y, text, scale, color):
        cx = x
        for ch in text:
            glyph = FONT.get(ch, BLANK)
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale

    def text_centered(self, y, text, scale, color):
        x = (self.w - self.text_width(text, scale)) // 2
        self.text(x, y, text, scale, color)
        return x


# ---------------------------------------------------------------------------
# Text layout helpers.
# ---------------------------------------------------------------------------

def wrap_text(canvas, text, max_w, scale):
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if canvas.text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_headline(canvas, text, max_w):
    """Largest scale (6..3) whose headline wraps to at most two lines."""
    for scale in (6, 5, 4, 3):
        lines = wrap_text(canvas, text, max_w, scale)
        if len(lines) <= 2:
            return lines, scale
    return wrap_text(canvas, text, max_w, 3), 3


# ---------------------------------------------------------------------------
# Story icons (150x150 box at x0, y0).
# ---------------------------------------------------------------------------

def icon_storm(c, x0, y0):
    # Rain lines first (behind the cloud).
    for rx in (x0 + 18, x0 + 48, x0 + 108, x0 + 132):
        c.line(rx, y0 + 108, rx - 6, y0 + 128, BLUE, 3)
    # Cloud: three overlapping discs plus a base bar.
    c.fill_circle(x0 + 48, y0 + 62, 26, SLATE)
    c.fill_circle(x0 + 82, y0 + 50, 32, SLATE)
    c.fill_circle(x0 + 112, y0 + 64, 24, SLATE)
    c.fill_rect(x0 + 24, y0 + 62, 108, 28, SLATE)
    # Lightning bolt.
    bolt = [(x0 + 70, y0 + 92), (x0 + 90, y0 + 92), (x0 + 78, y0 + 114),
            (x0 + 92, y0 + 114), (x0 + 64, y0 + 148), (x0 + 74, y0 + 120),
            (x0 + 60, y0 + 120)]
    c.fill_polygon(bolt, YELLOW)


def icon_globe(c, x0, y0):
    cx, cy = x0 + 75, y0 + 72
    c.circle(cx, cy, 54, BLUE, 3)
    c.ellipse(cx, cy, 54, 20, 0, BLUE, 2)
    c.ellipse(cx, cy, 20, 54, 0, BLUE, 2)
    c.line(cx - 52, cy - 26, cx + 52, cy - 26, BLUE, 2)
    c.line(cx - 52, cy + 26, cx + 52, cy + 26, BLUE, 2)
    # A red arrow pulling back to the left.
    ax, ay = x0 + 138, y0 + 132
    c.line(ax, ay, x0 + 52, ay, RED, 4)
    head = [(x0 + 52, ay), (x0 + 68, ay - 10), (x0 + 68, ay + 10)]
    c.fill_polygon(head, RED)


def icon_atom(c, x0, y0):
    cx, cy = x0 + 75, y0 + 75
    for rot in (0, 60, 120):
        c.ellipse(cx, cy, 56, 20, rot, RED, 3)
    c.fill_circle(cx, cy, 11, INK)
    c.fill_circle(cx, cy, 5, YELLOW)


def icon_warning(c, x0, y0):
    tri = [(x0 + 75, y0 + 14), (x0 + 138, y0 + 128), (x0 + 12, y0 + 128)]
    c.polygon(tri, AMBER, 5)
    c.fill_rect(x0 + 70, y0 + 52, 10, 42, INK)
    c.fill_circle(x0 + 75, y0 + 110, 7, INK)


# ---------------------------------------------------------------------------
# Page composition.
# ---------------------------------------------------------------------------

STORIES = [
    {
        "kicker": "UNITED STATES",
        "headline": "THANKSGIVING STORM HITS US EAST COAST",
        "sub": "724,000 LOSE POWER; 400 FLIGHTS AXED; MACY'S PARADE POSTPONED",
        "icon": icon_storm,
    },
    {
        "kicker": "RUSSIA - UKRAINE",
        "headline": "TRUMP TO PUTIN: PULL BACK",
        "sub": "US PRESSES RUSSIA TO END UKRAINE WAR AFTER CHINA TALKS",
        "icon": icon_globe,
    },
    {
        "kicker": "NORTH KOREA",
        "headline": "KIM VOWS NUCLEAR EXPANSION",
        "sub": "PYONGYANG CALLS ITS NUCLEAR STATUS 'IRREVERSIBLE'",
        "icon": icon_atom,
    },
    {
        "kicker": "UKRAINE",
        "headline": "ZELENSKY WARNS OF NEW MASS STRIKE",
        "sub": "RUSSIA PLANNING FRESH ATTACK 'IN COMING DAYS'",
        "icon": icon_warning,
    },
]


def draw_story(c, top, story):
    block_h = 196
    text_x = 204
    text_w = 986 - text_x

    head_lines, head_scale = fit_headline(c, story["headline"], text_w)
    sub_lines = wrap_text(c, story["sub"], text_w, 2)
    kicker_h = 14
    head_h = len(head_lines) * 7 * head_scale + (len(head_lines) - 1) * 8
    sub_h = len(sub_lines) * 14 + (len(sub_lines) - 1) * 4
    total = kicker_h + 10 + head_h + 10 + sub_h
    y = top + (block_h - total) // 2

    # Icon box.
    c.rect(34, top + 23, 150, 150, INK, 2)
    story["icon"](c, 34, top + 23)

    # Kicker with a red underline.
    c.text(text_x, y, story["kicker"], 2, RED)
    c.hline(text_x, y + 17, c.text_width(story["kicker"], 2), RED, 2)
    y += kicker_h + 10

    # Headline, one or two large lines.
    for line in head_lines:
        c.text(text_x, y, line, head_scale, INK)
        y += 7 * head_scale + 8
    y += 2

    # Sub-line, one short sentence.
    for line in sub_lines:
        c.text(text_x, y, line, 2, INK)
        y += 18


def build_page():
    c = Canvas(W, H, PAPER)

    # Double outer border.
    c.rect(10, 10, W - 20, H - 20, INK, 3)
    c.rect(18, 18, W - 36, H - 36, INK, 1)

    # Masthead.
    c.text_centered(30, "THE WORLD IN ONE PAGE", 7, INK)
    c.hline(40, 96, W - 80, INK, 3)
    c.hline(40, 102, W - 80, INK, 1)

    # Dateline.
    c.text_centered(114, "FRIDAY, 27 NOVEMBER 2026  -  FOUR STORIES THAT SHAPED THE DAY",
                    2, INK)
    c.hline(40, 138, W - 80, INK, 1)

    # Four stories.
    tops = [150, 346, 542, 738]
    for i, story in enumerate(STORIES):
        if i > 0:
            c.hline(40, tops[i] - 3, W - 80, INK, 1)
        draw_story(c, tops[i], story)

    # Footer.
    c.hline(40, 942, W - 80, INK, 1)
    c.text_centered(956, "SOURCES: NDTV / THE STANDARD / THE HINDU / CNN / AP",
                    2, INK)
    return c


# ---------------------------------------------------------------------------
# PNG encoding (zlib + struct, no timestamps: fully deterministic).
# ---------------------------------------------------------------------------

def png_bytes(canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def write_png(data):
    """Write entry.png to every usable target; never raise on failure."""
    targets = []
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        targets.append(os.path.join(out_dir, "entry.png"))
    targets.append(os.path.join(os.getcwd(), "entry.png"))
    targets.append("/output/entry.png")
    wrote_any = False
    for path in targets:
        try:
            with open(path, "wb") as f:
                f.write(data)
            print("wrote " + path)
            wrote_any = True
        except OSError as exc:
            print("skip " + path + ": " + str(exc))
    return wrote_any


def main():
    data = png_bytes(build_page())
    write_png(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
