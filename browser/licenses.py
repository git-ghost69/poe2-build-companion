"""Write the site's licences page: every third-party part the site ships, with its licence text.

Usage: python3 browser/licenses.py <out file>   (run by build_site.sh after build.sh has fetched luautf8)
"""
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# (name, what it does here, source link, licence name, licence text file or None for link only, licence link)
PARTS = [
    ("Path of Building Community (PoE2)", "The calculation engine and game data, run unmodified in your browser. "
     "Its licence file also covers the libraries it bundles (dkjson, base64, xml and others).",
     "https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2", "MIT and others, listed in full",
     ROOT / "vendor/PathOfBuilding-PoE2/LICENSE.md", None),
    ("pob-web", "Its patched Lua and the LuaJIT compatibility shims this site's engine starts from.",
     "https://github.com/atty303/pob-web", "MIT", HERE / "licenses/pob-web.txt", None),
    ("Lua 5.2", "The language PoB's engine runs in, built for the browser from pob-web's copy (github.com/atty303/lua).",
     "https://www.lua.org", "MIT", HERE / "licenses/lua.txt", None),
    ("luautf8", "Unicode text functions for the engine.", "https://github.com/starwing/luautf8", "MIT",
     HERE / ".build/luautf8/LICENSE", None),
    ("Pixelify Sans", "The pixel heading font, built into the pages.", "https://github.com/eifetx/Pixelify-Sans",
     "SIL Open Font License 1.1", ROOT / "assets/OFL-PixelifySans.txt", None),
    ("Silkscreen", "The pixel font for numbers, built into the pages.", "https://github.com/googlefonts/silkscreen",
     "SIL Open Font License 1.1", ROOT / "assets/OFL-Silkscreen.txt", None),
    ("Alegreya", "The text font, built into the pages.", "https://github.com/huertatipografica/Alegreya",
     "SIL Open Font License 1.1", ROOT / "assets/OFL-Alegreya.txt", None),
    ("Rosy 42 palette", "The colours the pixel art is drawn from. By PineappleOnPizza, shared on Lospec.",
     "https://lospec.com/palette-list/rosy-42", "Shared on Lospec for pixel art; credited here", None,
     "https://lospec.com/palette-list/rosy-42"),
    ("Pyodide", "Runs the companion's Python in your browser. Loaded from the jsDelivr CDN, not copied here.",
     "https://pyodide.org", "Mozilla Public License 2.0", None, "https://github.com/pyodide/pyodide/blob/main/LICENSE"),
]

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Licences · Tome of Exile</title>
<link rel="icon" href="emblem.svg" type="image/svg+xml">
<link rel="stylesheet" href="theme.css">
<style>
  main {{ position:relative; z-index:1; max-width:860px; margin:0 auto; padding:28px 24px 40px }}
  h1 {{ font-size:30px; margin:0 0 6px; font-weight:700; letter-spacing:.04em }}
  h2 {{ font:600 17px var(--head); color:var(--gold); letter-spacing:.06em; margin:0 0 4px }}
  section {{ padding:16px 20px; margin:14px 0 }}
  .muted {{ color:var(--ink2) }} .small {{ font-size:13px }}
  pre {{ white-space:pre-wrap; font:12px/1.45 ui-monospace,monospace; color:var(--ink); background:rgba(0,0,0,.35);
    border:1px solid var(--line); padding:12px; margin:10px 0 0; max-height:420px; overflow:auto }}
  summary {{ cursor:pointer; color:var(--accent); margin-top:8px }}
  @media (max-width:640px) {{ main {{ padding:16px 12px 28px }} h1 {{ font-size:24px }} section {{ padding:14px }} }}
</style>
</head>
<body>
<main>
<p class="small"><a href="./">← Back to Tome of Exile</a></p>
<h1 class="gold">Licences</h1>
<p class="muted">Tome of Exile is free software: © 2026 git-ghost69, licensed under the
<a href="https://github.com/git-ghost69/poe2-build-companion/blob/main/LICENSE">GNU Affero General Public License v3.0</a>.
The complete source code of this site is at <a href="https://github.com/git-ghost69/poe2-build-companion">github.com/git-ghost69/poe2-build-companion</a>.</p>
<p class="muted">It is built on these projects, each under its own licence:</p>
{parts}
<p class="muted small">The look of this site and its pixel art are original and drawn in code: no Grinding Gear Games art, logos, icons or fonts, and no other game's characters or sprites.
This product isn't affiliated with or endorsed by Grinding Gear Games in any way.</p>
</main>
<script src="embers.js"></script>
</body>
</html>
"""


def section(name, what, url, licence, text_file, licence_url):
    if text_file is not None:
        body = f"<details><summary>Show the licence text</summary><pre>{escape(text_file.read_text())}</pre></details>"
    else:
        body = f'<a href="{escape(licence_url)}">Read the licence</a>'
    return (f'<section class="slab"><h2>{escape(name)}</h2><div class="muted small">{escape(licence)} · '
            f'<a href="{escape(url)}">{escape(url.split("//")[1])}</a></div><p>{escape(what)}</p>{body}</section>')


def main(out):
    Path(out).write_text(PAGE.format(parts="\n".join(section(*p) for p in PARTS)))


if __name__ == "__main__":
    main(sys.argv[1])
