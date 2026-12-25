"""Original pixel art for Tome of Exile, in a dark-fantasy style: a heavy knight, a hooded sorcerer, a gaunt
undead, a bonfire, a wall torch and the pixel tome emblem. Each sprite is a list of frames; each frame is
rows of palette letters ('.' = clear).

Drawn from scratch for this project: generic dark-fantasy archetypes, no game's characters or sprites copied.
Colours come from the Rosy 42 palette by PineappleOnPizza (lospec.com/palette-list/rosy-42).
Used by theme.py (the animated corridor scene) and tools/make_art.py (emblem, icon, share card).
"""
import json

PALETTE = {
    "k": "#14182e",  # outline (deep navy)
    "1": "#283540", "2": "#404973", "3": "#686f99", "4": "#a3a7c2", "5": "#dfe0e8",  # steel ramp
    "c": "#7d3833", "C": "#3b2027", "b": "#ab5130", "B": "#52333f",  # cape, leather
    "y": "#f0b541", "Y": "#cf752b",  # gold
    "h": "#291d2b", "H": "#3d2936", "p": "#4b1d52", "P": "#692464",  # sorcerer hood / robe
    "s": "#4fa4b8", "S": "#92e8c0", "W": "#f5ffe8",  # soul glow
    "u": "#404973", "U": "#686f99", "a": "#a3a7c2", "e": "#ff5277",  # undead: ashen flesh, glowing eyes
    "g": "#2f5753", "G": "#3b7d4f",  # rot
    "F": "#ffee83", "O": "#f0b541", "R": "#ff8933", "D": "#e64539", "E": "#ad2f45",  # fire
    "l": "#52333f", "L": "#3b2027", "r": "#3a3f5e", "q": "#2b2b45",  # logs, stones
    "n": "#7d3833", "m": "#cf752b",  # torch wood, bracket
    "x": "#f0b541", "X": "#ab5130", "z": "#ffee83",  # tome gold
    "t": "#dfe0e8", "T": "#a3a7c2", "v": "#686f99",  # tome pages
}

KNIGHT = [[
    "........................",
    "..........kkkkk.........",
    ".........k23332k........",
    "........k2344432k.......",
    "........k2345432k.......",
    "........k2kkkkk2k.......",
    "........k2344432k.......",
    "........k1233321k.......",
    "......kkCk12221kkk......",
    ".....kcCk234443k3k......",
    "....kccCk234543k34k.....",
    "....kccCk123432k34k.....",
    "....kccCkk12321k3kk.....",
    "....kccCk2BbbbB2kyyk....",
    "....kccCCk23332k.k5k....",
    "....kccCck2k1k2k.k5k....",
    ".....kcCck23k32k.k5k....",
    ".....kcCck2k.k2k.k5k....",
    "......kCk.k2k.k2k.k4k...",
    ".......k..k2k.k2k..kk...",
    "..........k3k..k3k......",
    ".........k23k..k32k.....",
    ".........k122k.k221k....",
    ".........kkkkk.kkkkk....",
], [
    "........................",
    "........................",
    "..........kkkkk.........",
    ".........k23332k........",
    "........k2344432k.......",
    "........k2345432k.......",
    "........k2kkkkk2k.......",
    "........k2344432k.......",
    "......kkk1233321kkk.....",
    ".....kcCk12221k3k.......",
    "....kccCk234443k34k.....",
    "....kccCk234543k34k.....",
    "....kccCk123432k3kk.....",
    "....kccCkk12321kyyk.....",
    "....kccCk2BbbbB2k5k.....",
    "....kccCCk23332k.k5k....",
    ".....kcCck2k1k2k.k5k....",
    ".....kcCck23k32k.k5k....",
    "......kCck2k.k2k.k4k....",
    ".......kk.k2k.k2k.kk....",
    "..........k3kk3k........",
    "..........k23k32k.......",
    "..........k12k21k.......",
    "..........kkkkkkk.......",
]]

SORCERER = [[
    "........................",
    ".........kkkkk..........",
    "........khHHHhk.........",
    ".......khHpppHhk........",
    "......khHppppppHk.......",
    "......khpkkkkkkpk.......",
    "......khpkSkkSkkk.......",
    "......khpkkkkkkk........",
    ".....khHpkkkkkkk.....kk.",
    ".....khHppkkkkpk....kSWk",
    "....khHPpppppppPk...kSSk",
    "....khHPpppppppPkk...kk.",
    "....khHPBbBbBbBPaUk..k..",
    "....khHPpppppppPkkk.kk..",
    "....khHPpppppppPk..kk...",
    "....khHPpppppppPk.kk....",
    "....khHPpppppppPkkk.....",
    "....khHPpppppppPk.......",
    "....khHPPpppppPPk.......",
    "...khhHPPPpppPPPk.......",
    "...khhHHPPPPPPPPHk......",
    "...khhhHHHHHHHHHHk......",
    "....khhhhhhhhhhhhk......",
    ".....kkkkkkkkkkkk.......",
], [
    "........................",
    ".........kkkkk..........",
    "........khHHHhk.........",
    ".......khHpppHhk........",
    "......khHppppppHk.......",
    "......khpkkkkkkpk.......",
    "......khpkSkkSkkk....kk.",
    "......khpkkkkkkk....kSSk",
    ".....khHpkkkkkkk....kSWk",
    ".....khHppkkkkpk.....kk.",
    "....khHPpppppppPk....k..",
    "....khHPpppppppPkk..kk..",
    "....khHPBbBbBbBPaUkkk...",
    "....khHPpppppppPkkk.....",
    "....khHPpppppppPk.......",
    "....khHPpppppppPk.......",
    "....khHPpppppppPk.......",
    "....khHPpppppppPk.......",
    "....khHPPpppppPPk.......",
    "...khhHPPPpppPPPk.......",
    "...khhHHPPPPPPPPHk......",
    "...khhhHHHHHHHHHHk......",
    "....khhhhhhhhhhhhk......",
    ".....kkkkkkkkkkkk.......",
]]

UNDEAD = [[
    "........................",
    "..........kkkk..........",
    ".........kUUUak.........",
    "........kuUUUUak........",
    "........kukekeUk........",
    "........kuUUUUUk........",
    "........kkuukuuk........",
    ".........kukukk.........",
    "........kgkuuk..........",
    ".......kgGgGgGk.........",
    "...kk.kgGgggGGk.........",
    "..k4kkkugGgGgkuk........",
    ".k4kUUukgGgGgkuuk.......",
    "..kk.kkkgggGgkkUak......",
    ".k3k...kgGgGgk.kak......",
    "k3k....kgggggk.kk.......",
    "kk.....kBbBbBk..........",
    ".......kBk.kBk..........",
    "......kBk..kBk..........",
    "......kuk...kuk.........",
    ".....kuk....kuk.........",
    ".....kUk....kUk.........",
    "....kkUk....kUkk........",
    "....kkkk....kkkk........",
], [
    "........................",
    "........................",
    "..........kkkk..........",
    ".........kUUUak.........",
    "........kuUUUUak........",
    "........kukekeUk........",
    "........kuUUUUUk........",
    "........kkuukuuk........",
    ".........kukukk.........",
    "........kgkuuk..........",
    "...kk..kgGgGgGk.........",
    "..k4kkkgGgggGGk.........",
    ".k4kUUukgGgGgkuk........",
    "..kk.kkkgGgGgkuuk.......",
    ".k3k...kgggGgkkUak......",
    "k3k....kgGgGgk.kak......",
    "kk.....kgggggk.kk.......",
    ".......kBbBbBk..........",
    ".......kBk.kBk..........",
    ".......kuk.kuk..........",
    "......kuk...kuk.........",
    "......kUk...kUk.........",
    ".....kkUk...kUkk........",
    ".....kkkk...kkkk........",
]]

BONFIRE = [[
    "........................",
    "...........D............",
    "..........DD............",
    "..........DRD.....D.....",
    ".........DRRD....DD.....",
    ".........DRRRD..DRD.....",
    "........DRROORDDRRD.....",
    ".......DRROOOORRRD......",
    ".......DROOFFOORRD......",
    "......DRROFFFFORRD......",
    "......DROOFFFFFORD......",
    "......DROFFFFFFFORD.....",
    "......DROFFFFFFFORD.....",
    ".......DROFFFFFORD......",
    "....lL.DROOFFOORD.Ll....",
    "...lLLlkDRROORRDklLLl...",
    "..qlLLLlkkDDDDkklLLLlq..",
    ".qrqllllllllllllllllqrq.",
    "qrrrqLlLLlllLlLLlLLqrrrq",
    "qrrrrqqqqqqqqqqqqqqrrrrq",
    ".qqqq..............qqqq.",
    "........................",
    "........................",
    "........................",
], [
    "........................",
    "............D...........",
    "......D.....DD..........",
    "......DD...DRD..........",
    ".......D..DRRD..........",
    ".......DDDRRRD..........",
    "......DRRRRORRD.........",
    "......DRROOOORRD........",
    ".......DROOFFOORD.......",
    "......DRROFFFFORRD......",
    "......DROOFFFFFORD......",
    "......DROFFFFFFFORD.....",
    "......DROFFFFFFFORD.....",
    ".......DROFFFFFORD......",
    "....lL.DROOFFOORD.Ll....",
    "...lLLlkDRROORRDklLLl...",
    "..qlLLLlkkDDDDkklLLLlq..",
    ".qrqllllllllllllllllqrq.",
    "qrrrqLlLLlllLlLLlLLqrrrq",
    "qrrrrqqqqqqqqqqqqqqrrrrq",
    ".qqqq..............qqqq.",
    "........................",
    "........................",
    "........................",
], [
    "........................",
    "........................",
    "...........D......D.....",
    "..........DD......DD....",
    "..........DRD....DRD....",
    ".........DRRD...DRRD....",
    ".........DRRRDDDRRD.....",
    "........DRROORRRRD......",
    ".......DRROOOOORD.......",
    "......DRROFFFFORRD......",
    "......DROOFFFFFORD......",
    "......DROFFFFFFFORD.....",
    "......DROFFFFFFFORD.....",
    ".......DROFFFFFORD......",
    "....lL.DROOFFOORD.Ll....",
    "...lLLlkDRROORRDklLLl...",
    "..qlLLLlkkDDDDkklLLLlq..",
    ".qrqllllllllllllllllqrq.",
    "qrrrqLlLLlllLlLLlLLqrrrq",
    "qrrrrqqqqqqqqqqqqqqrrrrq",
    ".qqqq..............qqqq.",
    "........................",
    "........................",
    "........................",
]]

TORCH = [[
    "...D....",
    "..DRD...",
    "..DRRD..",
    ".DROOD..",
    ".DROFRD.",
    ".DRFFRD.",
    "..DFFD..",
    "..kmmk..",
    "..knnk..",
    "..knnk..",
    "kkknnkkk",
    "kmmmmmmk",
    "..knnk..",
    "..knnk..",
    "..kmmk..",
    "...kk...",
], [
    "....D...",
    "...DRD..",
    "..DRRD..",
    "..DROOD.",
    ".DROFRD.",
    ".DRFFRD.",
    "..DFFD..",
    "..kmmk..",
    "..knnk..",
    "..knnk..",
    "kkknnkkk",
    "kmmmmmmk",
    "..knnk..",
    "..knnk..",
    "..kmmk..",
    "...kk...",
], [
    "..D.....",
    "..DRD...",
    ".DRRD...",
    ".DROOD..",
    ".DROFRD.",
    "DRFFFRD.",
    ".DFFFD..",
    "..kmmk..",
    "..knnk..",
    "..knnk..",
    "kkknnkkk",
    "kmmmmmmk",
    "..knnk..",
    "..knnk..",
    "..kmmk..",
    "...kk...",
]]

# The emblem: an open tome with a flame rising from its pages (32 x 32)
TOME = [[
    "................................",
    "...............D................",
    "..............DD................",
    ".............DRD.....D..........",
    ".............DRRD...DD..........",
    "............DRRRD..DRD..........",
    "............DRRORDDRRD..........",
    "...........DRROOORRRRD..........",
    "...........DROOFOORRD...........",
    "..........DRROFFFORRD...........",
    "..........DROFFFFFORD...........",
    "..........DROFFFFFFORD..........",
    "...........DROFFFFORD...........",
    "............DROOOORD............",
    "....kkkkkkk..DDDDDD..kkkkkkk....",
    "...kttttttTkk......kkTttttttk...",
    "..ktttttttttTkkkkkkTtttttttttk..",
    "..ktvvvvvttttTkkkkTttttvvvvvtk..",
    "..kttttttttttTkxxkTttttttttttk..",
    "..ktvvvvvvtttTkxxkTtttvvvvvvtk..",
    "..kttttttttttTkxxkTttttttttttk..",
    "..ktvvvvvttttTkxxkTttttvvvvvtk..",
    "..kttttttttttTkxxkTttttttttttk..",
    "..kttttttttttTkxxkTttttttttttk..",
    "..kkkkkkktttTTkxxkTTtttkkkkkkk..",
    "..kxxxxxxkkkkkkxxkkkkkkxxxxxxk..",
    "...kXxxxxxxxxxxxxxxxxxxxxxxXk...",
    "....kkkkkkkkkkkkkkkkkkkkkkkk....",
    "................................",
    "................................",
    "................................",
    "................................",
]]

SPRITES = {"knight": KNIGHT, "sorcerer": SORCERER, "undead": UNDEAD, "bonfire": BONFIRE, "torch": TORCH, "tome": TOME}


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
