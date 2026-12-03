#!/usr/bin/env python3
"""Draw Thursday 3 December 2026's world news as a 1024x1024 newspaper
front page and write it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR).

Pure standard library: the picture is painted into an RGB buffer with
hand-rolled drawing helpers, text is set in a small 5x7 bitmap font, and
the PNG file is encoded by hand (zlib + struct). No network, no assets,
no input files: every story is baked in as a constant, so two runs write
byte-identical files.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (247, 243, 234)
INK = (26, 26, 26)
RED = (179, 35, 27)
NAVY = (31, 58, 95)
TEAL = (94, 190, 175)
AQUA = (127, 212, 193)
GREY = (118, 114, 106)
LIGHT = (233, 227, 214)
WHITE = (255, 255, 255)
GOLD = (198, 154, 54)

# 5x7 bitmap font. Each glyph is seven rows of five bits, "1" = ink.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}


class Canvas:
    """An RGB pixel buffer with tiny filled-shape and bitmap-text helpers."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour * (width * height))

    def put(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, colour)

    def hline(self, x, y, w, colour, thick=1):
        self.rect(x, y, w, thick, colour)

    def vline(self, x, y, h, colour, thick=1):
        self.rect(x, y, thick, h, colour)

    def border(self, x, y, w, h, colour, thick=2):
        """A rectangular frame; the interior is left untouched."""
        self.rect(x, y, w, thick, colour)
        self.rect(x, y + h - thick, w, thick, colour)
        self.rect(x, y, thick, h, colour)
        self.rect(x + w - thick, y, thick, h, colour)

    def line(self, x0, y0, x1, y1, colour):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.put(x, y, colour)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, colour)

    def ring(self, cx, cy, r, colour, thick=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - thick) ** 2 < d <= r * r:
                    self.put(xx, yy, colour)

    def text(self, x, y, string, colour, scale=2):
        cx = x
        for ch in string.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, colour)
            cx += 6 * scale
        return cx

    def text_width(self, string, scale=2):
        return len(string) * 6 * scale

    def centred(self, y, string, colour, scale=2):
        x = (self.width - self.text_width(string, scale)) // 2
        return self.text(x, y, string, colour, scale)


def wrap(text, max_chars):
    """Greedy word wrap; returns a list of lines no longer than max_chars."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            trial = (line + " " + word).strip()
            if len(trial) <= max_chars:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


def draw_train(canvas, x, y, w, h):
    """Kim's armoured train: green engine, carriages, rails, red star."""
    rail_y = y + h - 18
    canvas.rect(x, rail_y, w, 5, INK)
    canvas.rect(x, rail_y + 10, w, 3, INK)
    for sx in range(x + 8, x + w - 8, 26):
        canvas.rect(sx, rail_y + 5, 12, 5, INK)
    body_y = y + 22
    body_h = h - 22 - 24
    # Three carriages, the middle one the leader's car.
    car_w = (w - 16) // 3
    for i in range(3):
        cx = x + 8 + i * car_w
        canvas.rect(cx, body_y, car_w - 6, body_h, (46, 110, 58))
        canvas.rect(cx, body_y, car_w - 6, 8, (30, 80, 42))
        for wx in range(cx + 10, cx + car_w - 16, 26):
            canvas.rect(wx, body_y + 18, 16, 16, (255, 244, 200))
        wheel_y = body_y + body_h - 2
        for wx in (cx + 12, cx + car_w - 22):
            canvas.disc(wx, wheel_y + 6, 7, INK)
            canvas.disc(wx, wheel_y + 6, 3, GREY)
    # Red star on the middle carriage.
    mx = x + 8 + car_w + (car_w - 6) // 2
    my = body_y + body_h // 2
    canvas.disc(mx, my, 11, RED)
    canvas.text(mx - 9, my - 7, "*", WHITE, 2)
    # Chimney smoke.
    for i, (sx, sy, r) in enumerate(((x + w - 30, y + 4, 6),
                                    (x + w - 44, y - 2, 8),
                                    (x + w - 60, y - 8, 10))):
        canvas.disc(sx, sy + 12, r, (210, 205, 195))


def draw_columns(canvas, x, y, w, h):
    """A parliament hall: pediment, columns, steps."""
    canvas.rect(x, y, w, 10, NAVY)
    for i in range(5):
        cx = x + 14 + i * ((w - 28) // 4)
        canvas.rect(cx, y + 14, 10, h - 34, NAVY)
        canvas.rect(cx - 3, y + 10, 16, 5, NAVY)
        canvas.rect(cx - 3, y + h - 24, 16, 5, NAVY)
    canvas.rect(x, y + h - 18, w, 5, NAVY)
    canvas.rect(x + 6, y + h - 12, w - 12, 5, NAVY)
    canvas.rect(x + 12, y + h - 6, w - 24, 5, NAVY)


def draw_church(canvas, x, y, w, h):
    """A small church with a cross, smoke rising from its roof."""
    canvas.rect(x + w // 4, y + h // 3, w // 2, 2 * h // 3, (232, 220, 200))
    for i in range(3):
        canvas.line(x + w // 4 - 6 + i * 4, y + h // 3,
                    x + w // 2, y + 6, RED)
        canvas.line(x + 3 * w // 4 + 6 - i * 4, y + h // 3,
                    x + w // 2, y + 6, RED)
    canvas.rect(x + w // 2 - 2, y - 6, 4, 16, INK)
    canvas.rect(x + w // 2 - 8, y - 2, 16, 4, INK)
    canvas.rect(x + w // 2 - 8, y + 2 * h // 3, 16, h // 3, INK)
    canvas.disc(x + w // 2 + 16, y + 4, 5, (150, 150, 150))
    canvas.disc(x + w // 2 + 24, y - 4, 7, (150, 150, 150))


def draw_swatch(canvas, x, y, w, h):
    """Pantone's Aqua Splash: a big turquoise swatch with wave lines."""
    canvas.rect(x, y, w, h, AQUA)
    canvas.border(x, y, w, h, INK, 2)
    for i in range(4):
        yy = y + 14 + i * 12
        for xx in range(x + 6, x + w - 6):
            if (xx + yy) % 24 < 12:
                canvas.put(xx, yy, TEAL)
                canvas.put(xx, yy + 1, TEAL)
    canvas.rect(x + 4, y + h - 22, w - 8, 16, WHITE)
    canvas.text(x + 6, y + h - 19, "14-4812", INK, 2)


def draw_ballot(canvas, x, y, w, h):
    """A ballot box with a ticked paper going in."""
    canvas.rect(x + w // 6, y + h // 3, 2 * w // 3, 2 * h // 3, NAVY)
    canvas.rect(x + w // 6, y + h // 3, 2 * w // 3, 8, RED)
    canvas.rect(x + w // 4, y + 6, w // 2, h // 3, WHITE)
    canvas.border(x + w // 4, y + 6, w // 2, h // 3, INK, 2)
    canvas.line(x + w // 4 + 8, y + h // 6, x + w // 2 - 4, y + h // 4 + 4, RED)
    canvas.line(x + w // 2 - 4, y + h // 4 + 4, x + 3 * w // 4 - 8, y + 8, RED)


def story_block(canvas, x, y, w, kicker, headline, body, art=None):
    """One boxed story: red kicker, headline, wrapped body, optional art."""
    canvas.text(x, y, kicker, RED, 2)
    hy = y + 20
    head_lines = wrap(headline, max(8, (w - 4) // 18))
    for line in head_lines:
        canvas.text(x, hy, line, INK, 3)
        hy += 24
    body_y = hy + 6
    if art is not None:
        art_w = 92
        art(canvas, x + w - art_w, body_y - 4, art_w, 76)
        body_w = w - art_w - 12
    else:
        body_w = w
    max_chars = max(8, body_w // 12)
    by = body_y
    for line in wrap(body, max_chars):
        canvas.text(x, by, line, INK, 2)
        by += 16
    return by


def build():
    c = Canvas(WIDTH, HEIGHT, PAPER)

    # ---- Masthead -------------------------------------------------------
    c.hline(28, 20, WIDTH - 56, INK, 4)
    c.centred(34, "THE WORLD IN ONE DAY", INK, 5)
    c.text(28, 84, "NO. 337", GREY, 2)
    c.centred(84, "THURSDAY 3 DECEMBER 2026", RED, 3)
    c.text(WIDTH - 28 - c.text_width("ONE DAY, ONE PAGE", 2), 84,
           "ONE DAY, ONE PAGE", GREY, 2)
    c.hline(28, 116, WIDTH - 56, INK, 3)
    c.hline(28, 122, WIDTH - 56, INK, 1)

    # ---- Lead story: Kim's state visit ----------------------------------
    ly = 138
    c.text(28, ly, "LEAD  -  CHINA", RED, 2)
    hy = ly + 22
    c.text(28, hy, "KIM ROLLS HOME AFTER", INK, 4)
    c.text(28, hy + 32, "FIRST STATE VISIT TO CHINA", INK, 4)
    lead_body = (
        "North Korea's Kim Jong Un wraps up his first formal state visit to "
        "Beijing, where Xi Jinping gave him the red carpet and 'unwavering "
        "support'. His armoured train carries him home on Thursday after "
        "talks that put Pyongyang back at the centre of the region's "
        "diplomacy.")
    by = hy + 72
    for line in wrap(lead_body, 56):
        c.text(28, by, line, INK, 2)
        by += 16
    draw_train(c, 700, hy - 6, 296, 150)

    # ---- Divider ---------------------------------------------------------
    c.hline(28, 372, WIDTH - 56, INK, 3)

    # ---- Four more stories, two columns ----------------------------------
    left_x, right_x = 28, 524
    col_w = 472
    y1 = 388
    y2 = 586
    story_block(c, left_x, y1, col_w,
                "ISRAEL  -  COALITION TALKS",
                "BENNETT BLOCKS MINORITY GOVERNMENT",
                "Naftali Bennett refuses to join a minority government "
                "relying on the Joint List, narrowing Gadi Eisenkot's path to "
                "ousting Benjamin Netanyahu. Eisenkot has until 6 December.",
                art=draw_ballot)
    story_block(c, right_x, y1, col_w,
                "INDIA  -  PARLIAMENT",
                "RAJYA SABHA TAKES UP 850-SEAT BILL",
                "India's upper house debates the Delimitation Bills passed "
                "by the Lok Sabha on Tuesday: 850 seats in parliament and a "
                "33% quota for women from 2029.",
                art=draw_columns)
    story_block(c, left_x, y2, col_w,
                "VATICAN  -  WEST BANK",
                "POPE CONDEMNS CHURCH ATTACKS",
                "Pope Leo calls settler arson attacks on two West Bank "
                "churches 'racist' after fires at Taybeh and Aboud damaged "
                "the churches and a priest's car. Israel pledges funds to "
                "rebuild.",
                art=draw_church)
    story_block(c, right_x, y2, col_w,
                "CULTURE  -  COLOUR OF THE YEAR",
                "PANTONE'S 'AQUA SPLASH' OPENS IN MIAMI",
                "The 2027 Colour of the Year, a washed-out turquoise "
                "numbered 14-4812, goes on show at the Rubell Museum as Art "
                "Basel Miami opens.",
                art=draw_swatch)

    # ---- Ticker ------------------------------------------------------------
    ty = 776
    c.rect(28, ty, WIDTH - 56, 168, NAVY)
    c.text(44, ty + 12, "ALSO TODAY", GOLD, 2)
    ticker = (
        "Mauritania boat toll reaches 224  -  UN chief urges action on "
        "Lebanon report  -  Record rain floods Los Angeles  -  India-New "
        "Zealand Test series ends 0-0  -  Brent crude tops $96  -  Sinner "
        "may miss Roland Garros  -  Hasina 'ready to risk death' to return "
        "on 16 Dec  -  Oxford word of the year: 'slopaganda'  -  US Air "
        "Force cloud breached  -  UN chief race: Espinosa quits, Nusseibeh "
        "gains ground")
    by = ty + 38
    for line in wrap(ticker, 76):
        c.text(44, by, line, WHITE, 2)
        by += 17

    # ---- Footer ------------------------------------------------------------
    c.hline(28, 962, WIDTH - 56, INK, 2)
    c.centred(974, "THURSDAY 3 DECEMBER 2026  -  THE WORLD IN ONE DAY",
              GREY, 2)
    return c


def png_bytes(canvas):
    """Encode the canvas as a deterministic PNG (filter 0, level 9)."""
    raw = bytearray()
    row_bytes = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        start = y * row_bytes
        raw += canvas.pixels[start:start + row_bytes]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(build()))
    print("wrote", path)


if __name__ == "__main__":
    main()
