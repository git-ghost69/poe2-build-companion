#!/usr/bin/env python3
"""Draw the pixel emblem (assets/emblem.svg) and, with headless Chromium, the home-screen icon and the
link-preview card (assets/apple-touch-icon.png, assets/og.png). Rerun after changing pixelart.py or theme.py.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pixelart  # noqa: E402
import theme  # noqa: E402

ASSETS = ROOT / "assets"


def sprite(name, frame, scale, style=""):
    return pixelart.svg(name, frame, scale).replace("<svg ", f'<svg style="{style}" ', 1)


def main():
    pixelart.check()
    (ASSETS / "emblem.svg").write_text(pixelart.svg("tome", 0, 1).replace(
        "<svg ", '<svg role="img" aria-label="Tome of Exile emblem" ', 1).replace(' width="32" height="32"', ""))
    css = theme.css(dashboard=False)
    floor = 'position:absolute;bottom:0'
    og = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}
html,body{{width:1200px;height:630px;overflow:hidden;margin:0}}
.frame{{position:absolute;left:40px;top:34px;width:1120px;height:400px;display:flex;align-items:center;gap:44px;padding:0 60px}}
h1{{font-size:104px;margin:0;line-height:1;font-weight:700}}
.sub{{font:700 30px var(--head);color:var(--gold-lo);margin:10px 0 22px;letter-spacing:.08em;text-transform:uppercase;text-shadow:2px 2px 0 #000}}
.lead{{font-size:31px;color:var(--ink)}}
.ground{{position:absolute;left:0;right:0;bottom:0;height:150px;background:linear-gradient(0deg,#1a1626 0 30px,#0b0d18 30px 36px,transparent 36px)}}
</style></head><body>
<div class="frame">{sprite("tome", 0, 8, "flex:none")}<div><h1 class="gold">Tome of Exile</h1>
<div class="sub">Build advice</div><div class="lead">Paste a Path of Building code. See what to fix first.<br>Free · runs in your browser.</div></div></div>
<div class="ground"></div>
{sprite("torch", 0, 5, "position:absolute;left:80px;bottom:120px")}{sprite("torch", 2, 5, "position:absolute;right:80px;bottom:120px")}
{sprite("knight", 0, 5, "position:absolute;left:300px;bottom:30px")}
{sprite("bonfire", 0, 5, "position:absolute;left:530px;bottom:30px")}
{sprite("sorcerer", 0, 5, "position:absolute;left:720px;bottom:30px")}
{sprite("undead", 0, 5, "position:absolute;left:930px;bottom:30px")}
</body></html>"""
    icon = f"""<!DOCTYPE html><html><head><style>{css}html,body{{width:180px;height:180px;overflow:hidden;margin:0}}
body{{display:grid;place-items:center;background:#151827}}</style></head><body>{sprite("tome", 0, 5)}</body></html>"""
    chrome = shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("chromium-browser")
    if not chrome:
        print("emblem.svg written; no Chromium found for the PNGs")
        return
    with tempfile.TemporaryDirectory() as tmp:
        for name, html, size in (("og.png", og, "1200,630"), ("apple-touch-icon.png", icon, "180,180")):
            page = Path(tmp) / (name + ".html")
            page.write_text(html)
            subprocess.run([chrome, "--headless=new", f"--user-data-dir={tmp}/profile", "--hide-scrollbars",
                            f"--screenshot={ASSETS / name}", f"--window-size={size}", page.as_uri()],
                           check=True, capture_output=True)
    print("wrote emblem.svg, og.png, apple-touch-icon.png")


if __name__ == "__main__":
    main()
