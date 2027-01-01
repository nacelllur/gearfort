#!/usr/bin/env python3
"""Generate the Gearfort pack icon: pure-stdlib pixel art (no Pillow).

Art direction: 90s Dwarf Fortress pixel aesthetic -- chunky pixels, limited
earthy palette (stone grey, brass gold, ember orange, moss green), dithered
shading, blocky "GEARFORT" stone title.

Outputs (created next to this repo's art/ directory):
  art/gearfort-icon.png      128x128 native pixel grid
  art/gearfort-icon-512.png  4x nearest-neighbour upscale
  art/gearfort-icon.svg      same pixels as vector rects (run-length merged)

Run:  py -3.11 tools/generate_icon.py
"""
from __future__ import annotations

import pathlib
import struct
import zlib

W = H = 128

# ---------------------------------------------------------------- palette ---
DARK = (23, 18, 14)        # near-black brown, frame / outlines
SKY_LO = (34, 26, 19)      # lower sky band
MTN_FAR = (43, 38, 33)
MTN_NEAR = (53, 48, 42)
MTN_EDGE = (69, 64, 57)
STONE = (87, 81, 74)
MORTAR = (64, 59, 53)
STONE_L = (107, 101, 92)
STONE_D = (58, 54, 48)
GROUND = (58, 53, 47)
GROUND_L = (74, 69, 63)
BRASS = (181, 138, 60)
BRASS_L = (217, 178, 95)
BRASS_D = (122, 92, 37)
FIRE_DEEP = (194, 87, 26)
FIRE = (224, 122, 31)
FIRE_HI = (255, 200, 90)
FIRE_TOP = (255, 210, 122)
SKIN = (217, 160, 102)
BEARD = (181, 101, 29)
TUNIC = (76, 90, 58)
METAL = (122, 115, 106)
METAL_HI = (154, 147, 138)
WOOD = (107, 74, 43)
BLUE = (74, 90, 122)

# 5x7 pixel font, only the letters of GEARFORT
FONT = {
    "G": [".###.", "#...#", "#....", "#..##", "#...#", "#...#", ".###."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
}


class Canvas:
    def __init__(self, w: int, h: int, bg=DARK):
        self.w, self.h = w, h
        self.px = [[bg for _ in range(w)] for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def get(self, x, y):
        return self.px[y][x]

    def rect(self, x0, y0, x1, y1, c):
        """Inclusive fill."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def dither(self, x0, y0, x1, y1, ca, cb):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, ca if (x + y) % 2 == 0 else cb)

    def line_h(self, y, x0, x1, c):
        self.rect(x0, y, x1, y, c)


def lcg(seed):
    state = seed
    while True:
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        yield state


def stone_texture(cv, x0, y0, x1, y1, base=STONE, seed=7):
    """Blocky masonry: mortar courses, staggered seams, speckles."""
    cv.rect(x0, y0, x1, y1, base)
    rnd = lcg(seed)
    row = 0
    y = y0
    while y <= y1:
        y1r = min(y + 7, y1)
        # mortar course
        cv.line_h(y, x0, x1, MORTAR)
        # staggered vertical seams
        off = 0 if row % 2 == 0 else 4
        x = x0 + off
        while x <= x1:
            for yy in range(y, y1r + 1):
                cv.set(x, yy, MORTAR)
            x += 8
        # speckles
        for _ in range(((x1 - x0 + 1) * (y1r - y + 1)) // 6):
            sx = x0 + next(rnd) % (x1 - x0 + 1)
            sy = y + next(rnd) % (y1r - y + 1)
            if sx > x0 and sy > y:
                cv.set(sx, sy, STONE_L if next(rnd) % 2 else STONE_D)
        y = y1r + 1
        row += 1


def fill_ridge(cv, points, color, bottom=H - 1, edge=None):
    """Fill a jagged mountain silhouette below a polyline."""
    for i in range(len(points) - 1):
        (xa, ya), (xb, yb) = points[i], points[i + 1]
        for x in range(xa, xb + 1):
            t = (x - xa) / (xb - xa) if xb != xa else 0
            y = round(ya + (yb - ya) * t)
            for yy in range(y, bottom + 1):
                cv.set(x, yy, color)
    if edge:
        for i in range(len(points) - 1):
            (xa, ya), (xb, yb) = points[i], points[i + 1]
            for x in range(xa, xb + 1):
                t = (x - xa) / (xb - xa) if xb != xa else 0
                cv.set(x, round(ya + (yb - ya) * t), edge)


def merlons(cv, x0, x1, ytop, ybot, base=STONE, seed=3):
    """Crenellated battlement strip: merlons of width 6, gap 3."""
    stone_texture(cv, x0, ybot, x1, ybot, base, seed)  # keep base solid first
    x = x0
    while x + 5 <= x1:
        stone_texture(cv, x, ytop, x + 5, ybot, base, seed + x)
        x += 9


def gear(cv, cx, cy, r, teeth=8):
    """Brass gear with dark outline, ring body, teeth and hub hole."""
    r_in = max(3, r - 4)

    def ring(ri, ro, color):
        for y in range(cy - ro - 3, cy + ro + 4):
            for x in range(cx - ro - 3, cx + ro + 4):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if ri * ri <= d2 <= ro * ro:
                    cv.set(x, y, color)

    ring(r_in - 1, r + 1, DARK)          # outline
    ring(r_in, r, BRASS)                 # body
    # top-light shading on the ring
    for y in range(cy - r - 1, cy):
        for x in range(cx - r - 1, cx + r + 2):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if r_in * r_in <= d2 <= r * r and (x + y) % 3 == 0:
                cv.set(x, y, BRASS_L)
    # teeth
    import math
    for i in range(teeth):
        a = (2 * math.pi * i) / teeth
        tx = cx + round((r + 2) * math.cos(a))
        ty = cy + round((r + 2) * math.sin(a))
        cv.rect(tx - 1, ty - 1, tx + 1, ty + 1, BRASS)
        cv.set(tx, ty - 1, BRASS_L)
        cv.set(tx - 1, ty, DARK if i % 2 else BRASS_D)
    # hub hole
    for y in range(cy - r_in + 2, cy + r_in - 1):
        for x in range(cx - r_in + 2, cx + r_in - 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= (r_in - 3) ** 2:
                cv.set(x, y, DARK)
    ring(r_in - 1, r_in - 1, BRASS_D)


def draw_title(cv, text, x0, y0, scale=2):
    """Blocky stone letters with dark outline and drop shadow."""
    total = len(text) * (5 * scale + scale) - scale
    x = (W - total) // 2
    # shadow pass
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.rect(x + gx * scale + 1, y0 + gy * scale + 1,
                            x + gx * scale + scale, y0 + gy * scale + scale,
                            BRASS_D)
        x += 6 * scale
    # outline pass
    x = (W - total) // 2
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            cv.rect(x + (gx + dx) * scale if dx >= 0 else x + gx * scale + dx * scale,
                                    y0 + (gy + dy) * scale if dy >= 0 else y0 + gy * scale + dy * scale,
                                    x + (gx + dx) * scale + scale - 1 if dx >= 0 else x + gx * scale + dx * scale + scale - 1,
                                    y0 + (gy + dy) * scale + scale - 1 if dy >= 0 else y0 + gy * scale + dy * scale + scale - 1,
                                    DARK)
        x += 6 * scale
    # fill pass (light top rows, warm gold bottom rows for a chiselled look)
    x = (W - total) // 2
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    c = BRASS_L if gy < 3 else (201, 158, 78)
                    cv.rect(x + gx * scale, y0 + gy * scale,
                            x + gx * scale + scale - 1, y0 + gy * scale + scale - 1, c)
        x += 6 * scale
    return x


def build() -> Canvas:
    cv = Canvas(W, H, DARK)

    # ---- sky: flat dark with a dithered lower band ------------------------
    cv.rect(3, 3, W - 4, H - 4, DARK)
    cv.dither(3, 56, W - 4, 70, DARK, SKY_LO)
    cv.rect(3, 71, W - 4, H - 4, SKY_LO)

    # ---- mountains --------------------------------------------------------
    far = [(3, 62), (14, 48), (24, 56), (34, 44), (46, 54), (58, 40),
           (70, 52), (84, 46), (96, 56), (108, 46), (124, 58)]
    near = [(3, 76), (18, 66), (30, 72), (44, 62), (56, 70), (68, 60),
            (82, 68), (96, 62), (110, 70), (124, 66)]
    fill_ridge(cv, far, MTN_FAR, edge=MTN_EDGE)
    fill_ridge(cv, near, MTN_NEAR, edge=MTN_EDGE)

    # ---- fortress wall ----------------------------------------------------
    wall_x0, wall_x1 = 8, 119
    merlons(cv, wall_x0, wall_x1, 88, 91, seed=11)
    stone_texture(cv, wall_x0, 92, wall_x1, 116, seed=21)
    # wall base shadow
    cv.line_h(116, wall_x0, wall_x1, STONE_D)

    # ---- keep / tower -----------------------------------------------------
    tx0, tx1 = 46, 82
    merlons(cv, tx0, tx1, 56, 59, seed=31)
    stone_texture(cv, tx0, 60, tx1, 91, seed=41)
    # right-side shading (dithered)
    for y in range(60, 92):
        for x in range(76, tx1 + 1):
            if (x + y) % 2 == 0:
                cv.set(x, y, STONE_D)
    # lit windows
    for wx in (53, 65):
        cv.rect(wx, 70, wx + 2, 73, DARK)
        cv.rect(wx, 71, wx + 2, 73, FIRE)
        cv.set(wx + 1, 72, FIRE_HI)
    # arrow slit
    cv.rect(78, 66, 78, 72, DARK)

    # chimney + smoke
    stone_texture(cv, 74, 44, 80, 59, seed=51)
    cv.line_h(44, 74, 80, MORTAR)
    for (sx, sy) in [(77, 42), (76, 40), (78, 38), (75, 36), (77, 34),
                     (74, 33), (76, 31), (73, 30)]:
        cv.set(sx, sy, MTN_NEAR)
        cv.set(sx + 1, sy, MTN_FAR)

    # steam pipe down the right side of the keep
    cv.rect(86, 64, 88, 91, STONE_D)
    cv.rect(86, 64, 86, 91, STONE_L)
    cv.rect(86, 74, 88, 75, BRASS_D)

    # ---- forge gate -------------------------------------------------------
    gate = []
    for y in range(98, 117):
        if y == 98:
            gate.append((y, 60, 67))
        elif y == 99:
            gate.append((y, 58, 69))
        else:
            gate.append((y, 56, 71))
    for y, x0, x1 in gate:                      # dark arch outline
        cv.rect(x0 - 1, y, x1 + 1, y, MORTAR)
    for y, x0, x1 in gate:                      # fire glow, bright at floor
        if y <= 101:
            c = FIRE_DEEP
        elif y <= 106:
            c = FIRE
        elif y <= 112:
            c = FIRE_HI
        else:
            c = FIRE_TOP
        cv.rect(x0, y, x1, y, c)
    # arch stones around the opening
    cv.rect(54, 98, 55, 116, STONE_L)
    cv.rect(72, 98, 73, 116, STONE)
    # anvil silhouette in the glow
    cv.rect(60, 110, 67, 111, FIRE_DEEP)
    cv.rect(61, 112, 65, 113, FIRE_DEEP)
    cv.rect(59, 114, 68, 115, FIRE_DEEP)
    cv.rect(66, 109, 69, 110, FIRE_DEEP)  # horn

    # ---- ground -----------------------------------------------------------
    cv.rect(3, 117, W - 4, H - 4, GROUND)
    cv.line_h(117, 3, W - 4, GROUND_L)
    rnd = lcg(99)
    for _ in range(140):
        x = 3 + next(rnd) % (W - 6)
        y = 118 + next(rnd) % (H - 122)
        cv.set(x, y, GROUND_L if next(rnd) % 2 else STONE_D)

    # ---- gears (industrial face) -----------------------------------------
    gear(cv, 25, 103, 11, teeth=8)
    gear(cv, 104, 101, 13, teeth=10)

    # ember spill from the forge onto the yard
    for y in range(117, 122):
        density = (122 - y) * 2  # fades with distance
        for x in range(54, 74):
            if (x * 7 + y * 13) % 16 < density:
                cv.set(x, y, GROUND if (x + y) % 2 else FIRE_DEEP)

    # ---- dwarf ------------------------------------------------------------
    dx, dy = 42, 107
    cv.rect(dx + 1, dy, dx + 5, dy, METAL)          # helmet crown
    cv.rect(dx, dy + 1, dx + 6, dy + 1, METAL)
    cv.set(dx + 1, dy + 1, METAL_HI)
    cv.rect(dx + 1, dy + 2, dx + 5, dy + 2, SKIN)   # face
    cv.set(dx + 2, dy + 2, DARK)                    # eyes
    cv.set(dx + 4, dy + 2, DARK)
    cv.rect(dx, dy + 3, dx + 6, dy + 3, BEARD)      # beard
    cv.rect(dx + 1, dy + 4, dx + 5, dy + 4, BEARD)
    cv.rect(dx + 1, dy + 5, dx + 5, dy + 6, TUNIC)  # tunic
    cv.rect(dx, dy + 5, dx, dy + 6, TUNIC)          # arms
    cv.rect(dx + 6, dy + 5, dx + 6, dy + 6, TUNIC)
    cv.set(dx, dy + 6, SKIN)
    cv.set(dx + 6, dy + 6, SKIN)
    cv.rect(dx + 1, dy + 7, dx + 2, dy + 8, STONE_D)  # legs
    cv.rect(dx + 4, dy + 7, dx + 5, dy + 8, STONE_D)
    cv.rect(dx + 1, dy + 9, dx + 2, dy + 9, DARK)     # boots
    cv.rect(dx + 4, dy + 9, dx + 5, dy + 9, DARK)
    # pickaxe in right hand
    for i, (px, py) in enumerate([(dx + 7, dy + 5), (dx + 8, dy + 4),
                                  (dx + 9, dy + 3), (dx + 10, dy + 2)]):
        cv.set(px, py, WOOD)
    cv.rect(dx + 9, dy + 1, dx + 11, dy + 1, METAL)
    cv.rect(dx + 10, dy, dx + 11, dy, METAL)
    cv.set(dx + 9, dy, METAL_HI)

    # ---- title ------------------------------------------------------------
    draw_title(cv, "GEARFORT", 0, 9, scale=2)

    # ---- frame + rivets ---------------------------------------------------
    cv.rect(0, 0, W - 1, 1, DARK)
    cv.rect(0, H - 2, W - 1, H - 1, DARK)
    cv.rect(0, 0, 1, H - 1, DARK)
    cv.rect(W - 2, 0, W - 1, H - 1, DARK)
    cv.rect(2, 2, W - 3, 2, BRASS_D)
    cv.rect(2, H - 3, W - 3, H - 3, BRASS_D)
    cv.rect(2, 2, 2, H - 3, BRASS_D)
    cv.rect(W - 3, 2, W - 3, H - 3, BRASS_D)
    for rx, ry in [(4, 4), (W - 6, 4), (4, H - 6), (W - 6, H - 6)]:
        cv.rect(rx, ry, rx + 1, ry + 1, BRASS)
        cv.set(rx, ry, BRASS_L)

    # title must sit above the sky: redraw is unnecessary (drawn last), but
    # the frame line at y=2..3 never reaches the title rows (y >= 9).
    return cv


# ----------------------------------------------------------------- output ---
def write_png(path: pathlib.Path, cv: Canvas, scale: int = 1):
    rows = []
    for row in cv.px:
        out = bytearray()
        for c in row:
            for _ in range(scale):
                out += bytes(c)
        for _ in range(scale):
            rows.append(b"\x00" + bytes(out))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", cv.w * scale, cv.h * scale, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def write_svg(path: pathlib.Path, cv: Canvas):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cv.w} {cv.h}" '
        f'width="{cv.w}" height="{cv.h}" shape-rendering="crispEdges">',
        f'<rect width="{cv.w}" height="{cv.h}" fill="rgb{DARK}"/>',
    ]
    # greedy 2D rectangle merge to keep the file small
    visited = [[False] * cv.w for _ in range(cv.h)]
    for y in range(cv.h):
        for x in range(cv.w):
            if visited[y][x]:
                continue
            c = cv.px[y][x]
            run = 1
            while x + run < cv.w and not visited[y][x + run] and cv.px[y][x + run] == c:
                run += 1
            hgt = 1
            grow = True
            while grow and y + hgt < cv.h:
                for k in range(run):
                    if visited[y + hgt][x + k] or cv.px[y + hgt][x + k] != c:
                        grow = False
                        break
                if grow:
                    hgt += 1
            for dy in range(hgt):
                for dx in range(run):
                    visited[y + dy][x + dx] = True
            parts.append(f'<rect x="{x}" y="{y}" width="{run}" height="{hgt}" '
                         f'fill="rgb{c}"/>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    art = root / "art"
    art.mkdir(exist_ok=True)
    cv = build()
    write_png(art / "gearfort-icon.png", cv, scale=1)
    write_png(art / "gearfort-icon-512.png", cv, scale=4)
    write_svg(art / "gearfort-icon.svg", cv)
    print(f"wrote {art / 'gearfort-icon.png'} "
          f"({W}x{H}), gearfort-icon-512.png, gearfort-icon.svg")


if __name__ == "__main__":
    main()
