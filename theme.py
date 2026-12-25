"""The dashboard's look: dark stone, parchment panels, gold serif headings, drifting embers.

All art is original and drawn in code (SVG noise textures, CSS gradients, a canvas for the embers):
no Grinding Gear Games assets. The emblem (assets/emblem.svg) is original too. Fonts: Cinzel for headings
and Alegreya for text (both SIL Open Font License, assets/OFL-*.txt), embedded in the page so nothing is
fetched from elsewhere.

Used by dashboard.py (laptop, phone and the website's dashboard) and, through browser/build_site.sh,
by the website's paste page (theme.css, embers.js).
"""
import base64
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
FONTS = [("Cinzel", "cinzel.woff2"), ("Alegreya", "alegreya.woff2")]
NAME = "Tome of Exile"
TAGLINE = "build advice for Path of Exile 2"


def _svg(body, size=240):
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}'>{body}</svg>"
    return "url(\"data:image/svg+xml," + svg.replace("#", "%23").replace("<", "%3C").replace(">", "%3E") + "\")"


# Fine grain: light flecks, and dark mottling, for stone
GRAIN = _svg("<filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/>"
             "<feColorMatrix values='0 0 0 0 1  0 0 0 0 .92  0 0 0 0 .8  0 0 0 .07 0'/></filter>"
             "<rect width='100%' height='100%' filter='url(#g)'/>")
MOTTLE = _svg("<filter id='m'><feTurbulence type='fractalNoise' baseFrequency='.01' numOctaves='4' stitchTiles='stitch'/>"
              "<feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.1 0 0 0 -.42'/></filter>"
              "<rect width='100%' height='100%' filter='url(#m)'/>", 600)
# Parchment: brown speckle plus long fibres
PARCH = _svg("<filter id='p'><feTurbulence type='fractalNoise' baseFrequency='.03 .5' numOctaves='2' stitchTiles='stitch'/>"
             "<feColorMatrix values='0 0 0 0 .35  0 0 0 0 .24  0 0 0 0 .1  0 0 0 .16 0'/></filter>"
             "<rect width='100%' height='100%' filter='url(#p)'/>"
             "<filter id='s'><feTurbulence type='fractalNoise' baseFrequency='.6' numOctaves='2' stitchTiles='stitch'/>"
             "<feColorMatrix values='0 0 0 0 .3  0 0 0 0 .2  0 0 0 0 .08  0 0 0 .22 0'/></filter>"
             "<rect width='100%' height='100%' filter='url(#s)'/>")


def font_face():
    out = ""
    for family, file in FONTS:
        path = ASSETS / file
        if path.exists():  # otherwise the fallback fonts in --head / --serif are used
            data = base64.b64encode(path.read_bytes()).decode()
            out += (f"@font-face{{font-family:'{family}';font-weight:400 900;font-display:swap;"
                    f"src:url(data:font/woff2;base64,{data}) format('woff2')}}\n")
    return out


def emblem_uri():
    path = ASSETS / "emblem.svg"
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode() if path.exists() else ""


def _corners(color, size=22):
    """Four filigree corner flourishes as CSS background layers (with their positions and sizes)."""
    curl = (f"<g fill='none' stroke='{color}' stroke-width='1.3' stroke-linecap='round'>"
            "<path d='M1.5 23V8Q1.5 1.5 8 1.5H23'/><path d='M5.5 16Q5.5 5.5 16 5.5'/></g>"
            f"<path d='M9 6.5L11.5 9L9 11.5L6.5 9Z' fill='{color}'/>")
    turns = ["", "scale(-1,1) translate(-24,0)", "scale(1,-1) translate(0,-24)", "scale(-1,-1) translate(-24,-24)"]
    layers = ", ".join(_svg(f"<svg viewBox='0 0 24 24'><g transform='{t}'>{curl}</g></svg>"[len("<svg viewBox='0 0 24 24'>"):-6], 24)
                       for t in turns)
    pos = "5px 5px, right 5px top 5px, left 5px bottom 5px, right 5px bottom 5px"
    return layers, pos, ", ".join([f"{size}px {size}px"] * 4)


DIAMOND = _svg("<path d='M5 0L10 5L5 10L0 5Z' fill='%23c9a253'/><circle cx='5' cy='5' r='1.6' fill='%23f1d78f'/>", 10).replace("%2523", "%23")


# Colours and textures shared by every page
BASE = """
:root { color-scheme:dark;
  --stone:#15110e; --slab:#1e1915; --slab-hi:#2a221b; --line:#4d3d25; --gold:#d6b05f; --gold-hi:#f1d78f; --gold-lo:#8d6a2e;
  --ink:#e8dcc4; --ink2:#a9997e; --accent:#e0b660; --track:#2f2820; --bg:rgba(0,0,0,.28);
  --good:#4caf3f; --def:#79cf63; --warning:#e9a92a; --serious:#e07a45; --critical:#d9473d;
  --head:'Cinzel','Trajan Pro',Georgia,serif;
  --serif:'Alegreya','Iowan Old Style','Palatino Linotype','Book Antiqua',Palatino,Georgia,serif; }
* { box-sizing:border-box }
[hidden] { display:none !important }
html { background:var(--stone) }
body { margin:0; color:var(--ink); font:16px/1.5 var(--serif); font-variant-numeric:lining-nums;
  background:radial-gradient(ellipse at 50% 0%, rgba(120,70,30,.16), transparent 60%),
    radial-gradient(ellipse at 50% 120%, rgba(0,0,0,.6), transparent 70%), %MOTTLE%, %GRAIN%, var(--stone) }
html.embedded, html.embedded body { background:transparent }
a { color:var(--accent) } a:hover { color:var(--gold-hi) }
:focus-visible { outline:2px solid var(--gold); outline-offset:2px }
.gold { font-family:var(--head); color:var(--gold); text-shadow:0 1px 0 #000, 0 0 18px rgba(214,140,50,.25) }
@supports (-webkit-background-clip:text) {
  .gold { background:linear-gradient(180deg,var(--gold-hi) 0%,var(--gold) 45%,var(--gold-lo) 100%); -webkit-background-clip:text;
    background-clip:text; color:transparent; text-shadow:none; filter:drop-shadow(0 1px 0 #000) drop-shadow(0 0 10px rgba(214,140,50,.18)) } }
.slab, .tile, .card, details:not(.inner) > summary { background:%GRAIN%, linear-gradient(180deg,var(--slab-hi),var(--slab) 45%);
  border:1px solid var(--line); border-radius:3px;
  box-shadow:inset 0 1px 0 rgba(255,220,160,.07), inset 0 -1px 0 rgba(0,0,0,.5), 0 3px 10px rgba(0,0,0,.45) }
.parch, .panel { --gold:#7a5a1e; --ink:#2b2016; --ink2:#5f4a30; --line:#a98d5c; --accent:#7d2114; --track:#bda983; --bg:rgba(110,80,30,.1);
  --good:#2f6f20; --def:#2f6f20; --warning:#8c5a00; --serious:#9a4a1c; --critical:#9b2219;
  color:var(--ink); background:radial-gradient(ellipse at 50% 50%, rgba(255,245,215,.35), transparent 70%), %PARCH%, #d8c59c;
  border:1px solid #6e5532; border-radius:2px;
  box-shadow:inset 0 0 28px rgba(110,70,20,.45), inset 0 0 3px rgba(60,35,10,.6), 0 4px 14px rgba(0,0,0,.6) }
.parch a:hover, .panel a:hover { color:#4e1209 }
.parch .badge.warning, .panel .badge.warning { color:#fff }
.card { background:%CG%, %GRAIN%, linear-gradient(180deg,var(--slab-hi),var(--slab) 45%);
  background-position:%CPOS%, 0 0, 0 0; background-size:%CSIZE%, auto, auto; background-repeat:no-repeat, no-repeat, no-repeat, no-repeat, repeat, no-repeat;
  border-top-color:var(--gold-lo) }
.panel, .parch { background:%CP%, radial-gradient(ellipse at 50% 50%, rgba(255,245,215,.35), transparent 70%), %PARCH%, #d8c59c;
  background-position:%CPOS%, 0 0, 0 0, 0 0; background-size:%CSIZE%, auto, auto, auto;
  background-repeat:no-repeat, no-repeat, no-repeat, no-repeat, no-repeat, repeat, no-repeat }
.frame { background:%CF%, %GRAIN%, linear-gradient(180deg,var(--slab-hi),var(--slab) 45%);
  background-position:%CPOS2%, 0 0, 0 0; background-size:%CSIZE2%, auto, auto; background-repeat:no-repeat, no-repeat, no-repeat, no-repeat, repeat, no-repeat }
.ornament { display:flex; align-items:center; gap:12px }
.ornament::before, .ornament::after { content:""; flex:1; height:10px }
.ornament::before { background:%DIAMOND% right center / 10px 10px no-repeat, linear-gradient(90deg,transparent,var(--gold-lo)) left center / calc(100% - 13px) 1px no-repeat }
.ornament::after { background:%DIAMOND% left center / 10px 10px no-repeat, linear-gradient(90deg,var(--gold-lo),transparent) right center / calc(100% - 13px) 1px no-repeat }
canvas.embers { position:fixed; inset:0; width:100%; height:100%; pointer-events:none; z-index:0 }
@media (forced-colors: active) { canvas.embers { display:none } }
"""

# The dashboard's own layout
DASHBOARD = """
main { position:relative; z-index:1; max-width:1200px; margin:0 auto; padding:24px }
h1 { font-size:28px; margin:0; font-weight:700; letter-spacing:.02em }
h2 { display:flex; align-items:center; justify-content:center; gap:14px; font:600 15px var(--head); letter-spacing:.16em; color:var(--gold); margin:36px 0 14px; text-shadow:0 1px 0 #000 }
h2::before, h2::after { content:""; flex:1; height:10px }
h2::before { background:%DIAMOND% right center / 10px 10px no-repeat, linear-gradient(90deg,transparent,var(--gold-lo)) left center / calc(100% - 13px) 1px no-repeat }
h2::after { background:%DIAMOND% left center / 10px 10px no-repeat, linear-gradient(90deg,var(--gold-lo),transparent) right center / calc(100% - 13px) 1px no-repeat }
.brand { display:flex; align-items:center; gap:10px; margin:0 0 18px; padding-bottom:12px; border-bottom:1px solid var(--line);
  font:700 16px var(--head); letter-spacing:.12em; color:var(--gold); text-decoration:none }
.brand img { width:30px; height:35px } .brand small { font:13px var(--serif); letter-spacing:0; color:var(--ink2); margin-left:4px }
html.embedded .brand { display:none }
.top { display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:8px }
.muted { color:var(--ink2) } .small { font-size:12.5px }
.panel { padding:16px 20px }
.flags ul { list-style:none; margin:0; padding:0; display:grid; gap:6px }
.badge { display:inline-grid; place-items:center; width:18px; height:18px; border-radius:50%; font:700 11px system-ui,sans-serif; color:#fff; vertical-align:-3px }
.badge.good { background:var(--good) } .badge.warning { background:var(--warning); color:#0b0b0b } .badge.critical { background:var(--critical) }
.tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:10px }
.tile { padding:12px 14px }
.tile.wide { grid-column:span 2 }
.t-label { color:var(--ink2); font:12px var(--head); letter-spacing:.06em } .t-value { font-size:24px; font-weight:700; color:var(--gold-hi); font-variant-numeric:lining-nums tabular-nums } .t-sub { color:var(--ink2); font-size:12px }
.meter-row { display:grid; grid-template-columns:90px 1fr 230px; gap:12px; align-items:center; padding:6px 0 }
.meter-row:focus { outline:2px solid var(--accent); outline-offset:2px; border-radius:2px }
.m-track { position:relative; height:12px; background:var(--track); border-radius:2px; box-shadow:inset 0 1px 2px rgba(0,0,0,.45) }
.m-track.thin { height:8px; margin:6px 0 4px }
.m-fill { height:100%; border-radius:2px; box-shadow:inset 0 1px 0 rgba(255,255,255,.18) }
.m-fill.good { background:var(--good) } .m-fill.warning { background:var(--warning) } .m-fill.critical { background:var(--critical) } .m-fill.accent { background:var(--gold) }
.m-cap { position:absolute; top:-4px; bottom:-4px; border-left:1.5px dashed var(--ink2) }
.cards { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:10px }
.card { padding:16px 20px }
.c-head { display:flex; justify-content:space-between; gap:8px; align-items:baseline; margin-bottom:4px; padding-bottom:4px; border-bottom:1px solid var(--line) }
.slot { font:600 12px var(--head); color:var(--gold); letter-spacing:.1em; text-transform:uppercase }
.rarity { font-size:11px; padding:1px 7px; border-radius:9px; border:1px solid var(--line) }
.r-unique { border-color:#c07a2c } .r-rare { border-color:#c9b23a } .r-magic { border-color:#5b7fd6 }
ul.mods, ul.sups { margin:8px 0 0; padding-left:18px; font-size:14px } ul.mods li { margin:2px 0 }
li.def { color:var(--def) }
.slot-note { margin-top:6px; font-size:12.5px }
.live { color:var(--def); margin-bottom:6px }
.note { display:inline-block; margin-bottom:8px; padding:2px 10px; border:1px solid var(--gold-lo); border-radius:2px; color:var(--gold); font:600 12px var(--head); letter-spacing:.1em; text-transform:uppercase }
.two { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:10px }
.wide-name { font-size:13px }
.two .meter-row { grid-template-columns:190px 1fr 140px }
ol.acts { margin:4px 0 0; padding-left:22px } ol.acts li { margin:6px 0 } ol.acts li::marker { font-family:var(--head); font-weight:700; color:#7d2114 }
details { margin:10px 0 }
summary { cursor:pointer; font:600 14px var(--head); letter-spacing:.06em; color:var(--gold); padding:11px 16px; list-style:none; position:relative; padding-left:34px }
summary::-webkit-details-marker { display:none }
summary::before { content:""; position:absolute; left:15px; top:50%; width:7px; height:7px; margin-top:-4px; border:solid var(--gold); border-width:0 1.5px 1.5px 0; transform:rotate(-45deg); transition:transform .15s }
details[open] > summary::before { transform:rotate(45deg); margin-top:-6px }
summary:hover { color:var(--gold-hi) }
details[open] > summary { margin-bottom:10px }
.story p { margin:0 0 9px; font-size:16px; line-height:1.6 } .story p:last-child { margin:0 }
.story p:first-child { display:flow-root }
.story p:first-child::first-letter { font:700 2.6em/0.9 var(--head); float:left; margin:4px 6px 0 0; color:#7d2114 }
.chip { display:inline-block; font:11px/1.6 system-ui,sans-serif; padding:0 6px; border-radius:8px; border:1px solid var(--line); color:var(--ink2); white-space:nowrap }
.chip.good { border-color:var(--good); color:var(--def) } .chip.warning { border-color:var(--warning) } .chip.critical { border-color:var(--critical); color:var(--critical) }
.verdict { font-size:12.5px; font-weight:600 }
.rule { margin-top:8px; padding:6px 8px; border-left:3px solid var(--gold-lo); background:var(--bg) }
.rule.craft { border-left-color:var(--warning) }
.rule ul, ul.nodes { margin:2px 0 4px; padding-left:18px } .r-row { margin-top:4px }
ul.nodes li { margin:6px 0 } .cards.two { grid-template-columns:repeat(auto-fit,minmax(340px,1fr)) }
details.inner { margin-top:8px }
details.inner > summary { font-size:12.5px; padding:6px 10px 6px 28px; background:none; border:0; box-shadow:none }
details.inner > summary::before { left:10px }
.lose { margin-top:8px; padding:6px 8px; border-left:3px solid var(--critical); background:var(--bg) }
.legend { font-size:12.5px; color:var(--ink2); margin-top:6px }
@media (max-width:640px) { main { padding:12px } h1 { font-size:22px } .panel { padding:14px } .chip { white-space:normal }
  .two .meter-row { grid-template-columns:1fr auto; grid-template-areas:"name fig" "bar bar"; row-gap:4px } .two .m-name { grid-area:name }
  .two .m-track { grid-area:bar } .two .m-fig { grid-area:fig; grid-column:auto; text-align:right } .cards, .cards.two { grid-template-columns:1fr }
  .two { grid-template-columns:1fr } .meter-row { grid-template-columns:70px 1fr } .m-fig { grid-column:1/-1 } .tile.wide { grid-column:span 1 } }
"""


def css(dashboard=True):
    cg, pos, size = _corners("%238d6a2e", 18)
    cp, _, _ = _corners("%236e5532", 18)
    cf, pos2, size2 = _corners("%23c9a253", 26)
    out = font_face() + BASE + (DASHBOARD if dashboard else "")
    for k, v in {"%CG%": cg, "%CP%": cp, "%CF%": cf, "%CPOS%": pos, "%CSIZE%": size, "%CPOS2%": pos2.replace("5px", "8px"),
                 "%CSIZE2%": size2, "%DIAMOND%": DIAMOND, "%GRAIN%": GRAIN, "%MOTTLE%": MOTTLE, "%PARCH%": PARCH}.items():
        out = out.replace(k, v)
    return out


# Embers rising from the bottom of the window. Skipped when the visitor prefers less motion, paused in
# background tabs, and left to the outer page when the dashboard sits inside the website's frame.
EMBERS_JS = """(function () {
  if (window.top !== window || !window.matchMedia || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var c = document.createElement("canvas"); c.className = "embers"; c.setAttribute("aria-hidden", "true");
  document.body.insertBefore(c, document.body.firstChild);
  var g = c.getContext("2d"), dpr = Math.min(window.devicePixelRatio || 1, 2), W = 0, H = 0, sparks = [], last = 0;
  var sprite = document.createElement("canvas"); sprite.width = sprite.height = 32;
  var s = sprite.getContext("2d"), rg = s.createRadialGradient(16, 16, 0, 16, 16, 16);
  rg.addColorStop(0, "rgba(255,236,190,1)"); rg.addColorStop(.18, "rgba(255,170,70,.9)");
  rg.addColorStop(.45, "rgba(230,90,20,.35)"); rg.addColorStop(1, "rgba(200,50,10,0)");
  s.fillStyle = rg; s.fillRect(0, 0, 32, 32);
  function size() { W = innerWidth; H = innerHeight; c.width = W * dpr; c.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0); }
  function spark(anywhere) {
    return { x: Math.random() * W, y: anywhere ? Math.random() * H : H + 10, r: 2 + Math.random() * 5,
      vy: 12 + Math.random() * 30, sway: 6 + Math.random() * 16, ph: Math.random() * 6.3, f: .4 + Math.random() * 1.4,
      life: 0, max: 5 + Math.random() * 9 };
  }
  function frame(t) {
    if (document.hidden) { last = 0; requestAnimationFrame(frame); return; }
    var dt = last ? Math.min((t - last) / 1000, .1) : 0;
    if (last && dt < 1 / 40) { requestAnimationFrame(frame); return; }  // about 30 frames a second is plenty
    last = t;
    var want = Math.min(55, Math.round(W / 22));
    while (sparks.length < want) sparks.push(spark(sparks.length < want / 2 && !dt));
    g.clearRect(0, 0, W, H); g.globalCompositeOperation = "lighter";
    for (var i = sparks.length - 1; i >= 0; i--) {
      var p = sparks[i]; p.life += dt; p.y -= p.vy * dt; p.ph += p.f * dt;
      var x = p.x + Math.sin(p.ph) * p.sway, fade = Math.min(1, p.life / 1.2, (p.max - p.life) / 2);
      if (fade <= 0 || p.y < -20) { sparks.splice(i, 1); continue; }
      g.globalAlpha = fade * (.55 + .45 * Math.sin(p.ph * 5)) * .8;
      g.drawImage(sprite, x - p.r, p.y - p.r, p.r * 2, p.r * 2);
    }
    requestAnimationFrame(frame);
  }
  size(); addEventListener("resize", size); requestAnimationFrame(frame);
})();"""
