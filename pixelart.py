"""Original pixel art for Tome of Exile, in a grim dark-fantasy style: a battered knight with a greatsword,
a hooded occultist with a skull staff, a starved ghoul, a ritual pyre, an iron wall sconce and the chained
tome emblem.

The figures are built from simple shapes (ellipses, polygons, thick lines), then lit from above and shaded
with ordered dithering into short colour ramps, so they read as heavy, worn and shadowed rather than cute.
Each sprite is a list of frames; each frame is rows of palette letters ('.' = clear), as before.

Drawn from scratch for this project: generic dark-fantasy archetypes, no game's characters or sprites copied.
Used by theme.py (the animated corridor scene) and tools/make_art.py (emblem, icon, share card).
"""
import json
import math
import random

# Colour ramps, darkest first. Mostly near-black and bone; red, ice blue and moss used sparingly.
RAMPS = {
    "iron":   ["#0b0c10", "#171a21", "#272b34", "#3d424d", "#5d636e", "#8f959e"],
    "steel":  ["#191c23", "#353b45", "#626a76", "#9aa2ad", "#d6dce2"],
    "cloth":  ["#110709", "#230b0f", "#3a1115", "#56191a", "#742720"],
    "leather": ["#0e0a09", "#1f160e", "#352516", "#50381f"],
    "gold":   ["#251a0b", "#4e3916", "#7f6027", "#b38c43"],
    "robe":   ["#070609", "#100e15", "#1a1721", "#28232f", "#383143"],
    "bone":   ["#16130e", "#302b24", "#564f42", "#8a7f69", "#c2b696"],
    "flesh":  ["#0e100d", "#1c211a", "#30372b", "#4c5541", "#717a5e", "#9a9f80"],
    "rag":    ["#0f0d0a", "#1f1a14", "#332c21", "#4a4030"],
    "stone":  ["#0b0b0e", "#17181d", "#25262e", "#383943", "#4f505b"],
    "wood":   ["#0d0907", "#1d140e", "#302217", "#46321f"],
    "fire":   ["#2e0807", "#5e110c", "#931f12", "#c43b16", "#e46a1f", "#f5a23a", "#ffd98a"],
    "ice":    ["#0d2530", "#245e72", "#5fb3c4", "#bdeff5", "#f2fdff"],
    "blood":  ["#3d0809", "#7a1210", "#b8271c", "#f0533b"],
    "moss":   ["#0c160b", "#1c3018", "#325026", "#567a36"],
}
OUTLINE = "#040306"

_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&*+-/:;<=>?@^_~|()[]{},"
PALETTE, _KEY = {}, {}
for _name, _ramp in RAMPS.items():
    for _i, _hex in enumerate(_ramp):
        _c = _CHARS[len(PALETTE)]
        PALETTE[_c] = _hex
        _KEY[(_name, _i)] = _c
_KEY[("outline", 0)] = _CHARS[len(PALETTE)]
PALETTE[_KEY[("outline", 0)]] = OUTLINE

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


class Pic:
    """A small canvas of shaded parts. Later parts are drawn on top of earlier ones."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.part = [[-1] * w for _ in range(h)]
        self.parts = []
        self.fixed = {}

    def _part(self, mat, lift=0.0, flat=None, round_=3.0):
        self.parts.append({"mat": mat, "lift": lift, "flat": flat, "round": round_})
        return len(self.parts) - 1

    def _put(self, x, y, pid):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.part[y][x] = pid

    def ellipse(self, cx, cy, rx, ry, mat, **k):
        pid = self._part(mat, **k)
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                    self._put(x, y, pid)

    def poly(self, pts, mat, **k):
        pid = self._part(mat, **k)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
            for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
                px, py, inside = x + .5, y + .5, False
                for i in range(len(pts)):
                    (x1, y1), (x2, y2) = pts[i], pts[i - 1]
                    if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                        inside = not inside
                if inside:
                    self._put(x, y, pid)

    def line(self, x0, y0, x1, y1, width, mat, **k):
        pid = self._part(mat, **k)
        r = width / 2
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1e-9
        for y in range(int(min(y0, y1) - r) - 1, int(max(y0, y1) + r) + 2):
            for x in range(int(min(x0, x1) - r) - 1, int(max(x0, x1) + r) + 2):
                px, py = x + .5, y + .5
                t = max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L2))
                if math.hypot(px - x0 - t * dx, py - y0 - t * dy) <= r:
                    self._put(x, y, pid)

    def dot(self, x, y, mat, level):
        """A fixed-colour pixel drawn over everything (eyes, glints, cracks)."""
        if 0 <= x < self.w and 0 <= y < self.h:
            self.fixed[(int(x), int(y))] = _KEY[(mat, level)]

    def render(self, light=(-.5, -.75, .45), ambient=.12, fade=.35, outline=True, rim=.3):
        w, h, part = self.w, self.h, self.part
        # distance (in pixels) from each pixel to the edge of its own part
        dist = [[0] * w for _ in range(h)]
        queue = []
        for y in range(h):
            for x in range(w):
                p = part[y][x]
                if p < 0:
                    continue
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if not (0 <= nx < w and 0 <= ny < h) or part[ny][nx] != p:
                        dist[y][x] = 1
                        queue.append((x, y))
                        break
        for x, y in queue:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and part[ny][nx] == part[y][x] and dist[ny][nx] == 0:
                    dist[ny][nx] = dist[y][x] + 1
                    queue.append((nx, ny))
        lx, ly, lz = light
        n = math.sqrt(lx * lx + ly * ly + lz * lz)
        lx, ly, lz = lx / n, ly / n, lz / n
        top = min((y for y in range(h) if any(v >= 0 for v in part[y])), default=0)

        def height(x, y, p):
            if not (0 <= x < w and 0 <= y < h) or part[y][x] != p:
                return 0.0
            return math.sqrt(min(dist[y][x], self.parts[p]["round"]))

        rows = []
        for y in range(h):
            row = []
            for x in range(w):
                if (x, y) in self.fixed:
                    row.append(self.fixed[(x, y)])
                    continue
                p = part[y][x]
                if p < 0:
                    near = outline and any(0 <= x + dx < w and 0 <= y + dy < h and part[y + dy][x + dx] >= 0
                                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    row.append(_KEY[("outline", 0)] if near else ".")
                    continue
                info = self.parts[p]
                ramp = RAMPS[info["mat"]]
                if info["flat"] is not None:
                    i = info["flat"]
                else:
                    gx = height(x + 1, y, p) - height(x - 1, y, p)
                    gy = height(x, y + 1, p) - height(x, y - 1, p)
                    nx_, ny_, nz_ = -gx, -gy, 1.1
                    nn = math.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
                    i = ambient + (1 - ambient) * max(0, (nx_ * lx + ny_ * ly + nz_ * lz) / nn)
                    i *= 1 - fade * (y - top) / max(1, h - top)
                    # a darker seam where a part on top meets this one
                    if any(0 <= x + dx < w and 0 <= y + dy < h and part[y + dy][x + dx] > p
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        i -= .22
                    i += info["lift"]
                    if x + 1 >= w or part[y][x + 1] < 0:
                        i += rim
                v = i * (len(ramp) - 1) + BAYER[y % 4][x % 4] / 16 - .3
                row.append(_KEY[(info["mat"], max(0, min(len(ramp) - 1, int(v))))])
            rows.append("".join(row))
        return rows


def _walk(frames, phase):
    return math.sin(2 * math.pi * phase / frames), abs(math.cos(math.pi * phase / frames * 2))


def knight(phase, frames=4):
    """A battered knight in a torn crimson cloak, greatsword held low. Faces right. 32x42."""
    p = Pic(32, 42)
    s, c = _walk(frames, phase)
    bob = 1 if phase % 2 else 0
    y0 = bob
    # torn cloak behind
    hem = [(4, 36), (6, 33), (7, 37), (9, 34), (11, 38), (13, 35), (14, 37)]
    p.poly([(11, 12 + y0), (16, 12 + y0), (15, 24 + y0)] + [(x - s, y + y0 * .5) for x, y in reversed(hem)] +
           [(8, 20 + y0)], "cloth", round_=2)
    # legs (back then front)
    p.line(14, 26 + y0, 14 - 3.5 * s, 38, 3.2, "iron", lift=-.12)
    p.line(16, 26 + y0, 16 + 3.5 * s, 38, 3.4, "iron")
    p.ellipse(14 - 3.5 * s + .5, 39.5, 2.4, 1.6, "leather", lift=-.1)
    p.ellipse(16 + 3.5 * s + 1, 39.5, 2.6, 1.6, "leather")
    # mail skirt and belt
    p.poly([(11, 23 + y0), (19, 23 + y0), (20, 29 + y0), (17, 28 + y0), (15, 30 + y0), (12, 28 + y0), (10, 29 + y0)],
           "rag", round_=2)
    p.line(11, 23.5 + y0, 19, 23.5 + y0, 1.6, "leather", flat=2)
    p.dot(15, 23 + y0, "gold", 2)
    # breastplate, hunched forward
    p.poly([(11, 13 + y0), (19, 12 + y0), (20, 17 + y0), (19, 23 + y0), (11, 23 + y0), (10, 17 + y0)], "iron",
           round_=4)
    for yy in (16, 19):
        p.dot(17, yy + y0, "iron", 5)
    # pauldrons
    p.ellipse(10.5, 14 + y0, 3, 2.6, "iron", lift=-.05)
    p.ellipse(19.5, 13.5 + y0, 3.2, 2.8, "iron", lift=.05)
    # great helm, slightly forward and down
    p.poly([(14, 4 + y0), (19, 3.5 + y0), (21, 6 + y0), (21, 11 + y0), (19, 12.5 + y0), (14, 12.5 + y0),
            (13, 9 + y0)], "iron", round_=3, lift=.05)
    for xx in range(16, 21):
        p.dot(xx, 8 + y0, "outline", 0)
    p.dot(19, 9 + y0, "outline", 0)
    p.dot(16, 5 + y0, "iron", 5)
    # front arm and gauntlet
    p.line(20, 15 + y0, 22, 22 + y0, 2.8, "iron", lift=.05)
    # greatsword, held low and forward, point near the floor
    hx, hy = 22.5, 22.5 + y0
    p.line(hx - 1.2, hy - 2.4, hx + .4, hy + .8, 1.8, "leather", flat=1)
    p.line(hx - 2.2, hy + 1.6, hx + 2.6, hy - .8, 1.6, "gold", lift=-.1)
    p.line(hx + .6, hy + 1.2, 30, 40, 2.2, "steel", lift=.1)
    p.ellipse(hx - 1.5, hy - 3, 1.1, 1.1, "gold", flat=1)
    return p.render()


def occultist(phase, frames=4):
    """A gaunt hooded occultist with a skull-topped staff and a cold blue flame. Faces right. 30x44."""
    p = Pic(30, 44)
    s, c = _walk(frames, phase)
    y0 = 1 if phase % 2 else 0
    # staff behind the robe's front edge
    p.line(22, 6 + y0, 22, 43, 1.6, "wood", lift=.1)
    # robe: tall, narrow shoulders, ragged hem that sways
    hem = [(6, 42), (8, 40), (10, 43), (12, 41), (14, 43), (16, 40), (18, 42), (20, 41)]
    p.poly([(12, 9 + y0), (17, 9 + y0), (19, 18 + y0), (20, 30)] + [(x + s * (1 if i % 2 else -1) * .6, y)
           for i, (x, y) in enumerate(reversed(hem))][::-1][::-1] + [(7, 30), (10, 18 + y0)], "robe", round_=4)
    # sash of old cloth
    p.line(10.5, 21 + y0, 18.5, 20 + y0, 1.4, "cloth", flat=2)
    p.line(17, 20.5 + y0, 16, 28 + y0, 1.2, "cloth", flat=1)
    # hood, pointed and drooping forward
    p.poly([(11, 10 + y0), (12, 4 + y0), (15, 1 + y0), (18, 3 + y0), (20, 7 + y0), (20, 12 + y0), (17, 13 + y0),
            (12, 13 + y0)], "robe", round_=3, lift=.08)
    # the face is a void with two cold eyes
    p.ellipse(17.2, 8.5 + y0, 2.2, 2.6, "robe", flat=0)
    p.dot(17, 8 + y0, "ice", 3)
    p.dot(19, 8 + y0, "ice", 2)
    # bony hand on the staff
    p.line(18, 14 + y0, 21.5, 17 + y0, 1.8, "robe", lift=.05)
    p.ellipse(22, 17 + y0, 1.4, 1.5, "bone", lift=.05)
    # skull on the staff
    p.ellipse(22, 4.5, 2.4, 2.2, "bone", lift=.1)
    p.dot(21, 4, "outline", 0)
    p.dot(23, 4, "outline", 0)
    p.dot(22, 6, "bone", 1)
    # cold flame above the skull
    rng = random.Random(phase * 7 + 3)
    for yy in range(0, 3):
        for xx in range(20, 25):
            d = abs(xx - 22) + (2 - yy) * .6
            if d < 2.2 and rng.random() < .85 - d * .25:
                p.dot(xx, yy, "ice", 3 if d < .8 else 2)
    return p.render()


def ghoul(phase, frames=4):
    """A starved ghoul, hunched, long-armed, ribs showing, red eyes. Faces right. 28x40."""
    p = Pic(28, 40)
    s, c = _walk(frames, phase)
    y0 = 1 if phase % 2 else 0
    # back arm, dangling long
    p.line(11, 17 + y0, 9 + s, 30 + y0, 2, "flesh", lift=-.15)
    # legs, bent and thin
    p.line(11, 26 + y0, 9 - 2 * s, 32, 2.4, "flesh", lift=-.12)
    p.line(9 - 2 * s, 32, 10 - 2.5 * s, 38.5, 2, "flesh", lift=-.12)
    p.line(14, 26 + y0, 16 + 2 * s, 32, 2.6, "flesh")
    p.line(16 + 2 * s, 32, 15 + 2.5 * s, 38.5, 2.2, "flesh")
    # rag around the hips
    p.poly([(9, 24 + y0), (16, 24 + y0), (17, 29 + y0), (15, 27 + y0), (13, 30 + y0), (11, 27 + y0), (9, 29 + y0)],
           "rag", round_=2)
    # torso, bent far forward, spine ridge on top
    p.poly([(8, 15 + y0), (13, 11 + y0), (18, 12 + y0), (19, 16 + y0), (16, 24 + y0), (9, 25 + y0)], "flesh",
           round_=3)
    for i, (xx, yy) in enumerate(((10, 13), (12, 12), (14, 11.5))):
        p.dot(xx, yy + y0, "flesh", 4)
    for k, yy in enumerate((16, 18, 20)):  # ribs, on the chest side
        for xx in range(14 - k, 18 - k):
            p.dot(xx, yy + y0, "flesh", 1)
    # head, low and thrust forward
    p.ellipse(20.5, 13.5 + y0, 3.2, 3, "flesh", lift=.08)
    p.line(20, 16 + y0, 23, 16.5 + y0, 1.6, "flesh", lift=-.05)  # jaw
    p.dot(21, 13 + y0, "blood", 3)
    p.dot(23, 13 + y0, "blood", 2)
    p.dot(22, 17 + y0, "bone", 4)
    p.dot(21, 17 + y0, "outline", 0)
    # stringy hair
    for xx, ln in ((18, 4), (19, 3)):
        for k in range(ln):
            p.dot(xx - k // 2 - 1, 12 + y0 + k, "rag", 1)
    # front arm, reaching
    p.line(17, 15 + y0, 22 - s, 23 + y0, 2.2, "flesh")
    p.line(22 - s, 23 + y0, 24 - s, 29 + y0, 1.8, "flesh")
    for k in range(3):
        p.dot(23 - s + k, 30 + y0, "bone", 3)
    return p.render()


def _flame(p, cx, base, width, height, phase, seed, mat="fire"):
    """A dithered flame: hottest low in the middle, licking upward with flicker."""
    rng = random.Random(seed * 31 + phase)
    ramp = len(RAMPS[mat])
    for y in range(int(base - height), int(base) + 1):
        t = (base - y) / height                          # 0 at the base, 1 at the tip
        wob = math.sin(y * .9 + phase * 2.1 + seed) * (1.2 * t)
        half = width * (1 - t) ** .8 * .5 + .4
        for x in range(int(cx - width), int(cx + width) + 1):
            d = abs(x + .5 - cx - wob) / half
            if d > 1 or (t > .55 and rng.random() < (t - .55) * 1.4 * d):
                continue
            heat = (1 - d) * .7 + (1 - t) * .55 + rng.random() * .2 - .3
            v = heat * (ramp - 1) + BAYER[y % 4][x % 4] / 16 - .5
            p.dot(x, y, mat, max(0, min(ramp - 1, int(v))))


def pyre(phase):
    """A ritual fire in a ring of stones and skulls. 30x26."""
    p = Pic(30, 26)
    p.line(6, 22, 24, 19, 2.6, "wood", lift=-.1)
    p.line(6, 19, 24, 22.5, 2.6, "wood")
    for x, y, r in ((3, 23, 2.6), (8, 24, 2.4), (21, 24, 2.5), (26.5, 23, 2.6)):
        p.ellipse(x, y, r, 2, "stone")
    p.ellipse(13, 23.5, 2.4, 2.2, "bone", lift=.05)
    p.ellipse(17.5, 23.8, 2.2, 2, "bone")
    for x, y in ((12, 23), (14, 23), (17, 23), (19, 23)):
        p.dot(x, y, "outline", 0)
    _flame(p, 15, 21, 11, 19, phase, 1)
    return p.render()


def sconce(phase):
    """An iron wall sconce with a guttering flame. 12x20."""
    p = Pic(12, 20)
    p.line(6, 12, 6, 19, 1.6, "iron")
    p.poly([(2.5, 10), (9.5, 10), (8, 13), (4, 13)], "iron", lift=.1)
    p.line(3, 15, 6, 18, 1, "iron", flat=2)
    _flame(p, 6, 10, 5, 9, phase, 4)
    return p.render()


def tome():
    """The emblem: a heavy tome bound in black leather and iron, chained shut, a red sigil burning on it. 40x40."""
    p = Pic(40, 40)
    # page block (right side, seen in slight perspective)
    p.poly([(31, 7), (35, 9), (35, 35), (31, 34)], "bone", lift=.05, round_=1)
    # cover
    p.poly([(6, 6), (31, 6), (32, 34), (7, 35)], "leather", round_=5, lift=.12)
    # spine ridges
    for y in (11, 19, 27):
        p.line(6, y, 9, y, 1.4, "leather", flat=3)
    # iron corners
    for pts in (((6, 6), (12, 6), (6, 12)), ((31, 6), (25, 6), (31.5, 12)), ((7, 35), (13, 35), (7, 29)),
                ((32, 34), (26, 34.5), (32, 28))):
        p.poly(list(pts), "iron", lift=.15, round_=2)
    # two iron straps with rivets, and a clasp on the fore-edge
    for y in (12, 29):
        p.line(5, y, 33, y, 2.6, "iron", lift=.12, round_=1)
        for x in (9, 16, 23, 30):
            p.dot(x, y - 1, "iron", 5)
    p.poly([(31, 17), (35, 17), (35, 24), (31, 24)], "iron", lift=.2, round_=2)
    p.dot(33, 20, "outline", 0)
    p.dot(33, 21, "outline", 0)
    # sigil: a burning ring around a slit-pupilled eye
    cx, cy = 19.5, 20.5
    for y in range(11, 31):
        for x in range(10, 30):
            d = math.hypot(x + .5 - cx, y + .5 - cy)
            if 6.2 <= d < 7.4:
                p.dot(x, y, "blood", 3 if BAYER[y % 4][x % 4] < 8 else 2)
            elif 7.4 <= d < 8.6 and BAYER[y % 4][x % 4] < 5:
                p.dot(x, y, "blood", 0)
    for x in range(14, 26):
        k = (x + .5 - cx) / 6
        dy = 3.2 * (1 - k * k)
        for y in range(int(cy - dy), int(cy + dy) + 1):
            edge = abs(y + .5 - cy) > dy - 1.2
            p.dot(x, y, "blood", 1 if edge else (3 if abs(x + .5 - cx) < 2.2 else 2))
    for y in range(int(cy - 2), int(cy + 2) + 1):
        p.dot(19, y, "outline", 0)
    p.dot(20, 19, "blood", 3)
    return p.render()


def skull(phase=0):
    """A skull lying on the floor, for the corridor. 10x9."""
    p = Pic(10, 9)
    p.ellipse(5, 4, 3.6, 3.4, "bone", lift=.05)
    p.line(3.5, 6.5, 6.5, 6.5, 2.2, "bone", lift=-.05)
    for x, y in ((3, 4), (4, 4), (6, 4), (7, 4), (5, 6)):
        p.dot(x, y, "outline", 0)
    return p.render()


SPRITES = {
    "skull": [skull()],
    "knight": [knight(i) for i in range(4)],
    "sorcerer": [occultist(i) for i in range(4)],
    "undead": [ghoul(i) for i in range(4)],
    "bonfire": [pyre(i) for i in range(4)],
    "torch": [sconce(i) for i in range(3)],
    "tome": [tome()],
}


def check():
    """Every frame of a sprite must be the same size and use known palette letters."""
    for name, frames in SPRITES.items():
        w, h = len(frames[0][0]), len(frames[0])
        for i, frame in enumerate(frames):
            assert len(frame) == h, f"{name} frame {i}: {len(frame)} rows, expected {h}"
            for j, row in enumerate(frame):
                assert len(row) == w, f"{name} frame {i} row {j}: {len(row)} wide, expected {w}: {row!r}"
                bad = set(row) - set(PALETTE) - {"."}
                assert not bad, f"{name} frame {i} row {j}: unknown colours {bad}"


def svg(name, frame=0, scale=1, background=None):
    """A sprite frame as a crisp SVG (one rect per run of same-coloured pixels)."""
    rows = SPRITES[name][frame]
    w, h = len(rows[0]), len(rows)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * scale}" height="{h * scale}" '
           'shape-rendering="crispEdges">']
    if background:
        out.append(f'<rect width="{w}" height="{h}" fill="{background}"/>')
    for y, row in enumerate(rows):
        x = 0
        while x < w:
            c = row[x]
            run = 1
            while x + run < w and row[x + run] == c:
                run += 1
            if c != ".":
                out.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="{PALETTE[c]}"/>')
            x += run
    out.append("</svg>")
    return "".join(out)


def js_data():
    return json.dumps({"palette": PALETTE, "sprites": {k: v for k, v in SPRITES.items() if k != "tome"}},
                      separators=(",", ":"))


if __name__ == "__main__":
    check()
    print("ok")
