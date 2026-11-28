"""Sum up 27 November 2026 world news in one image.

Pure-stdlib Python 3.13 program. It draws a newspaper front page
(1024x1024 PNG) with the day's biggest stories, verified against
multiple news sources for Friday 27 November 2026, and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Stories pictured (all happened / first reported 27 Nov 2026):
  1. EU summit in Brussels fails on budget and EUR 45bn Ukraine loan
  2. Houthi missile hits Aramco refinery in Jazan, 1 worker killed
  3. Russia launches 155 drones at Ukraine; 110 downed, 1 killed
  4. Hackers breach US Air Force flagship Cloud One platform
  5. New Zealand hung parliament: coalition 65 of 130, one short
  6. Israeli strikes kill 10 in Gaza, incl. senior Hamas official
Also today: Thanksgiving storm cuts power to 800,000 on the US East
Coast; Brent near $97; Karachi collapse kills 8; Spain votes Sunday;
Duterte trial opens Monday at the ICC; UN warns hunger to worsen.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

INK = (26, 26, 26)
PAPER = (250, 248, 242)
RED = (178, 34, 34)
GREY = (110, 110, 110)
WHITE = (255, 255, 255)
LIGHT = (232, 228, 218)

# ------------------------------------------------------------------ font
# 5x7 bitmap glyphs, drawn for this entry. '#' is ink, '.' is blank.
# Only the characters the page needs are defined.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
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
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
}

# ---------------------------------------------------------------- canvas
buf = bytearray(b"\xff" * (W * H * 3))
for i in range(0, W * H * 3, 3):
    buf[i] = PAPER[0]
    buf[i + 1] = PAPER[1]
    buf[i + 2] = PAPER[2]


def px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        buf[o] = color[0]
        buf[o + 1] = color[1]
        buf[o + 2] = color[2]


def rect(x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        buf[o:o + len(row)] = row


def hline(x, y, w, color, t=1):
    rect(x, y, w, t, color)


def vline(x, y, h, color, t=1):
    rect(x, y, t, h, color)


def disc(cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)


def ring(cx, cy, r, color, t=2):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        rect(cx - dx, cy + dy, t, 1, color)
        rect(cx + dx - t + 1, cy + dy, t, 1, color)


def line(x0, y0, x1, y1, color):
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy), 1)
    for i in range(steps + 1):
        px(x0 + round(dx * i / steps), y0 + round(dy * i / steps), color)


# ------------------------------------------------------------------- text
def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, color):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    rect(cx + gx * scale, y + gy * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def draw_centered(y, s, scale, color):
    draw_text((W - text_width(s, scale)) // 2, y, s, scale, color)


def wrap(s, max_chars):
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = word if not cur else cur + " " + word
    if cur:
        lines.append(cur)
    return lines


def paragraph(x, y, s, scale, color, max_chars, leading=4):
    for ln in wrap(s, max_chars):
        draw_text(x, y, ln, scale, color)
        y += 7 * scale + leading
    return y


# ------------------------------------------------------------------ icons
def icon_eu(x, y):
    ring(x + 48, y + 48, 40, INK, 3)
    for k in range(12):
        a = math.pi * 2 * k / 12 - math.pi / 2
        disc(x + 48 + int(27 * math.cos(a)), y + 48 + int(27 * math.sin(a)), 4, RED)


def icon_refinery(x, y):
    rect(x + 8, y + 44, 16, 52, INK)
    rect(x + 30, y + 28, 16, 68, INK)
    rect(x + 52, y + 56, 20, 40, INK)
    rect(x + 76, y + 16, 10, 80, INK)
    line(x + 81, y + 16, x + 72, y + 2, RED)
    line(x + 81, y + 16, x + 81, y + 0, RED)
    line(x + 81, y + 16, x + 90, y + 2, RED)
    disc(x + 81, y + 12, 5, RED)
    hline(x, y + 94, 96, INK, 3)


def icon_drone(x, y):
    line(x + 14, y + 14, x + 82, y + 82, INK)
    line(x + 82, y + 14, x + 14, y + 82, INK)
    for cx, cy in ((14, 14), (82, 14), (14, 82), (82, 82)):
        ring(x + cx, y + cy, 10, INK, 3)
    disc(x + 48, y + 48, 12, RED)
    rect(x + 38, y + 44, 20, 8, WHITE)


def icon_cloud(x, y):
    disc(x + 34, y + 52, 22, INK)
    disc(x + 58, y + 44, 26, INK)
    disc(x + 76, y + 58, 18, INK)
    rect(x + 12, y + 52, 72, 26, INK)
    rect(x + 38, y + 80, 22, 16, RED)
    ring(x + 49, y + 76, 7, RED, 3)


def icon_parliament(x, y):
    for row in range(3):
        for col in range(6 - row):
            sx = x + 14 + col * 13 + row * 6
            sy = y + 18 + row * 24
            c = RED if (row == 2 and col >= 2) else INK
            rect(sx, sy, 10, 10, c)
    hline(x + 8, y + 90, 80, INK, 3)


def icon_burst(x, y):
    for k in range(10):
        a = math.pi * k / 5 - math.pi / 2
        x1 = x + 48 + int(44 * math.cos(a))
        y1 = y + 48 + int(44 * math.sin(a))
        line(x + 48, y + 48, x1, y1, RED if k % 2 else INK)
    disc(x + 48, y + 48, 12, INK)
    disc(x + 48, y + 48, 6, RED)


# ------------------------------------------------------------------- page
M = 24
CW = W - 2 * M  # 976

# Masthead
draw_centered(20, "THE WORLD IN ONE DAY", 6, INK)
draw_centered(74, "FRIDAY 27 NOVEMBER 2026", 3, RED)
hline(M, 106, CW, INK, 4)
hline(M, 114, CW, INK, 2)

# Lead story
y = 128
draw_text(M, y, "BRUSSELS - EUROPE", 2, RED)
y += 22
draw_text(M, y, "EU SUMMIT FAILS ON UKRAINE CASH", 4, INK)
y += 40
y = paragraph(
    M, y,
    "After 12 hours of talks in Brussels, EU leaders ended their "
    "extraordinary summit with no deal on the 2028-2034 budget or an "
    "extra EUR 45bn loan for Ukraine. 24 of 27 states backed the loan; "
    "the decision moves to 17-18 December.",
    2, INK, 81)
hline(M, y + 6, CW, INK, 2)

# Grid of four stories, 2 x 2
CELL_W = 482
CELL_H = 168
GAP = 12
GRID_Y = y + 20
stories = [
    ("JAZAN - MIDDLE EAST", "HOUTHI MISSILE HITS SAUDI REFINERY",
     "A projectile struck Aramco's Jazan refinery, killing one Nepali "
     "worker and halting some operations. The Saudi-led coalition says "
     "it hit 50 Houthi targets in reply. Brent crude neared $97.",
     icon_refinery),
    ("KYIV - UKRAINE", "155 DRONES RAIN ON UKRAINE",
     "Russia launched 155 drones overnight; air defences downed 110, "
     "but strikes hit 27 sites and one man was killed in Zaporizhzhia. "
     "NATO jets scrambled over Estonia.",
     icon_drone),
    ("WASHINGTON - CYBER", "HACKERS BREACH US AIR FORCE CLOUD",
     "Attackers broke into the Air Force's flagship Cloud One platform, "
     "found during upgrade work. Cyber Command was called in; radar and "
     "missile data were put at risk.",
     icon_cloud),
    ("WELLINGTON - NEW ZEALAND", "NEW ZEALAND LEFT HUNG",
     "Final results give PM Luxon's coalition 65 of 130 seats - one "
     "short of a majority. The Opportunity Party, with seven seats, is "
     "now kingmaker.",
     icon_parliament),
]
for i, (kicker, head, body, icon) in enumerate(stories):
    cx = M + (i % 2) * (CELL_W + GAP)
    cy = GRID_Y + (i // 2) * (CELL_H + GAP)
    icon(cx, cy)
    tx = cx + 108
    draw_text(tx, cy + 2, kicker, 2, RED)
    paragraph(tx, cy + 20, head, 2, INK, 31, leading=3)
    paragraph(tx, cy + 62, body, 2, (60, 60, 60), 31, leading=3)

# Sixth story, full width
y = GRID_Y + 2 * CELL_H + GAP + 8
hline(M, y, CW, INK, 2)
y += 14
draw_text(M, y, "GAZA", 2, RED)
y += 20
draw_text(M, y, "ISRAELI STRIKES KILL 10 IN GAZA", 3, INK)
y += 30
y = paragraph(
    M, y,
    "Strikes across Gaza killed 10 Palestinians, hospital officials said, "
    "including senior Hamas official Khaled Abu Nada - the third senior "
    "Hamas figure killed since Tuesday.",
    2, INK, 81)
hline(M, y + 6, CW, INK, 2)

# Also today
y += 20
draw_text(M, y, "ALSO TODAY", 2, RED)
y += 22
also = [
    "THANKSGIVING STORM: POWER OUT FOR 800,000 ON US EAST COAST; MACY'S PARADE POSTPONED",
    "KARACHI BUILDING COLLAPSE KILLS 8; SPAIN VOTES SUNDAY IN SNAP ELECTION",
    "DUTERTE TRIAL OPENS MONDAY AT THE ICC; UN WARNS HUNGER TO WORSEN IN 16 HOTSPOTS",
    "WALL ST LOGS ITS BEST WEEK IN A YEAR AS BLACK FRIDAY BEGINS; CHINA STOCKS JUMP",
]
for item in also:
    y = paragraph(M + 16, y, "- " + item, 2, INK, 79, leading=3)

# Footer band
rect(0, 936, W, 88, INK)
draw_centered(952, "FRIDAY 27 NOVEMBER 2026", 2, WHITE)
draw_centered(978, "THE WORLD IN ONE DAY - MAKE.FUN", 2, (200, 200, 200))


# -------------------------------------------------------------------- png
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


raw = bytearray()
for yy in range(H):
    raw.append(0)
    raw += buf[yy * W * 3:(yy + 1) * W * 3]

ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", ihdr)
png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
png += chunk(b"IEND", b"")

out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "entry.png"), "wb") as f:
    f.write(png)
