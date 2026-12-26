"""The look: a grim pixel dungeon. Near-black stone, worn iron frames, aged vellum, a pixel font for headings,
sparse embers, and an animated corridor where a knight and an occultist hold off starving ghouls by firelight.

All art is original and drawn in code (pixelart.py sprites, SVG bricks and borders, canvas animation):
no Grinding Gear Games assets, and no other game's characters or sprites. Fonts: Pixelify Sans for headings, Silkscreen for numbers (its digits are clearer)
and Alegreya for reading (all SIL Open Font License, assets/OFL-*.txt), embedded so nothing is fetched elsewhere.

Used by dashboard.py (laptop, phone and the website's dashboard) and, through browser/build_site.sh,
by the website's pages (theme.css, embers.js, scene.js).
"""
import base64
import random
from pathlib import Path

import pixelart

ASSETS = Path(__file__).resolve().parent / "assets"
FONTS = [("Pixelify Sans", "pixelify.woff2"), ("Silkscreen", "silkscreen-bold.woff2"), ("Alegreya", "alegreya.woff2")]
NAME = "Tome of Exile"
TAGLINE = "build advice for Path of Exile 2"


def _uri(svg):
    return "url(\"data:image/svg+xml," + svg.replace("#", "%23").replace("<", "%3C").replace(">", "%3E") + "\")"


def _pixels(w, h, rects, scale):
    """A crisp pixel-art SVG: rects are (x, y, w, h, colour) in pixel units, drawn `scale` times bigger."""
    body = "".join(f"<rect x='{x}' y='{y}' width='{rw}' height='{rh}' fill='{c}'/>" for x, y, rw, rh, c in rects)
    return _uri(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w * scale}' height='{h * scale}' "
                f"shape-rendering='crispEdges'>{body}</svg>")


def _bricks():
    """A 32 x 16 tile of dungeon bricks (two courses, the second offset), with a few chips and cracks."""
    mortar, face, top, low = "#050407", "#141317", "#1c1a20", "#0d0c10"
    rects = [(0, 0, 32, 16, mortar)]
    for row, xs in ((0, (0, 16)), (8, (-8, 8, 24))):
        for x in xs:
            x0, w = max(x, 0), min(x + 15, 32) - max(x, 0)
            rects += [(x0, row, w, 7, face), (x0, row, w, 1, top), (x0, row + 6, w, 1, low)]
    rnd = random.Random(7)
    for _ in range(14):  # chips and speckles so the wall isn't flat
        rects.append((rnd.randrange(32), rnd.randrange(16), 1, 1, rnd.choice(("#232027", "#0a090c", "#19171c"))))
    return _pixels(32, 16, rects, 3)


def _border(outline, hi, lo):
    """A pixel window border for border-image: stepped corners, light top-left bevel, dark bottom-right."""
    grid = [".kkkk.", "khhhhk", "kh..lk", "kh..lk", "kllllk", ".kkkk."]
    colours = {"k": outline, "h": hi, "l": lo}
    rects = [(x, y, 1, 1, colours[c]) for y, row in enumerate(grid) for x, c in enumerate(row) if c != "."]
    return _pixels(6, 6, rects, 1)


def _diamond(colour, light):
    rects = [(2, 0, 1, 1, colour), (1, 1, 3, 1, colour), (0, 2, 5, 1, colour), (1, 3, 3, 1, colour), (2, 4, 1, 1, colour),
             (2, 2, 1, 1, light)]
    return _pixels(5, 5, rects, 2)


def _arrow(colour):
    rects = [(0, 0, 1, 5, colour), (1, 1, 1, 3, colour), (2, 2, 1, 1, colour)]
    return _pixels(3, 5, rects, 2)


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


# Colours, textures and pixel chrome shared by every page
BASE = """
:root { color-scheme:dark;
  --stone:#09080b; --slab:#121115; --slab-hi:#19171d; --line:#322e36; --gold:#c29a55; --gold-hi:#e2cf9f; --gold-lo:#7d5c2c;
  --ink:#d6cfbf; --ink2:#8e877a; --accent:#c9a15a; --track:#1f1c22; --bg:rgba(0,0,0,.35); --soul:#5fb3c4; --blood:#9b2217;
  --good:#5f8f3c; --def:#8fbf6a; --warning:#c9962e; --serious:#c4561c; --critical:#c8392b;
  --head:'Pixelify Sans','Courier New',monospace; --num:'Silkscreen','Pixelify Sans',monospace;
  --serif:'Alegreya','Iowan Old Style','Palatino Linotype','Book Antiqua',Palatino,Georgia,serif;
  --inset:%B_INSET%; --btn:%B_BTN%; --btn2:%B_SLAB%; }
* { box-sizing:border-box }
[hidden] { display:none !important }
html { background:var(--stone) }
body { margin:0; color:var(--ink); font:16px/1.5 var(--serif); font-variant-numeric:lining-nums;
  background:radial-gradient(ellipse at 50% 0%, rgba(150,40,20,.10), transparent 55%),
    radial-gradient(ellipse at 50% 50%, transparent 30%, rgba(2,2,3,.85) 100%), %BRICKS% repeat, var(--stone);
  background-attachment:scroll }
html.embedded, html.embedded body { background:transparent }
a { color:var(--accent) } a:hover { color:var(--gold-hi) }
:focus-visible { outline:3px solid var(--gold); outline-offset:2px }
.num { font-family:var(--num) }
.gold { font-family:var(--head); color:var(--gold-hi); text-shadow:3px 3px 0 #3d0809, 0 0 14px rgba(155,34,23,.35) }
.pixel { border:6px solid transparent; border-image:%B_SLAB% 2 / 6px stretch; background-clip:padding-box }
.slab, .tile, .card, details:not(.inner) > summary { border:6px solid transparent; border-image:%B_SLAB% 2 / 6px stretch;
  background:linear-gradient(180deg,var(--slab-hi),var(--slab) 60%) padding-box; filter:drop-shadow(4px 4px 0 rgba(0,0,0,.6)) }
.parch, .panel { --gold:#5e2c0c; --gold-hi:#5e2c0c; --ink:#1c140d; --ink2:#4a3a2a; --line:#8a7553; --accent:#7a1c12; --track:#a89272; --bg:rgba(60,35,15,.12);
  --good:#2c5c1a; --def:#2c5c1a; --warning:#7a5000; --serious:#86400f; --critical:#8f1d14;
  color:var(--ink); border:6px solid transparent; border-image:%B_PARCH% 2 / 6px stretch;
  background:radial-gradient(ellipse at 50% 40%, #cfbf9a, #b9a47b 65%, #95805a) padding-box;
  box-shadow:inset 0 0 26px rgba(40,22,8,.45); filter:drop-shadow(4px 4px 0 rgba(0,0,0,.6)) }
.parch a:hover, .panel a:hover { color:#3d0809 }
.parch .badge.warning, .panel .badge.warning { color:#fff }
.frame { border:9px solid transparent; border-image:%B_GOLD% 2 / 9px stretch;
  background:linear-gradient(180deg,#16141a,#0d0c10 70%) padding-box; filter:drop-shadow(6px 6px 0 rgba(0,0,0,.7)) }
.ornament { display:flex; align-items:center; gap:12px }
.ornament::before, .ornament::after { content:""; flex:1; height:10px }
.ornament::before { background:%DIAMOND% right center / 10px 10px no-repeat,
  repeating-linear-gradient(90deg,var(--gold-lo) 0 6px,transparent 6px 9px) left center / calc(100% - 14px) 3px no-repeat }
.ornament::after { background:%DIAMOND% left center / 10px 10px no-repeat,
  repeating-linear-gradient(90deg,var(--gold-lo) 0 6px,transparent 6px 9px) right center / calc(100% - 14px) 3px no-repeat }
canvas.embers { position:fixed; inset:0; width:100%; height:100%; pointer-events:none; z-index:0; image-rendering:pixelated }
canvas.scene { display:block; width:100%; image-rendering:pixelated; image-rendering:crisp-edges }
.corridor { position:relative; z-index:1; height:186px; margin:0 auto; border-top:6px solid #040306; border-bottom:6px solid #040306;
  background:linear-gradient(180deg, rgba(0,0,0,.6), transparent 45%), linear-gradient(90deg, rgba(0,0,0,.7), transparent 18%, transparent 82%, rgba(0,0,0,.7)),
    linear-gradient(0deg, #100e12 0 18px, #050407 18px 21px, transparent 21px), %BRICKS% repeat, #0d0c10;
  image-rendering:pixelated }
.corridor canvas { position:absolute; inset:0; height:100% }
@media (forced-colors: active) { canvas.embers, .corridor { display:none } }
"""

# The dashboard's own layout
DASHBOARD = """
main { position:relative; z-index:1; max-width:1200px; margin:0 auto; padding:24px }
h1 { font-size:30px; margin:0; font-weight:700; letter-spacing:.02em }
h2 { display:flex; align-items:center; justify-content:center; gap:14px; font:700 17px var(--head); letter-spacing:.12em; color:var(--gold);
  margin:36px 0 14px; text-shadow:2px 2px 0 #000; text-transform:uppercase }
h2::before, h2::after { content:""; flex:1; height:10px }
h2::before { background:%DIAMOND% right center / 10px 10px no-repeat,
  repeating-linear-gradient(90deg,var(--gold-lo) 0 6px,transparent 6px 9px) left center / calc(100% - 14px) 3px no-repeat }
h2::after { background:%DIAMOND% left center / 10px 10px no-repeat,
  repeating-linear-gradient(90deg,var(--gold-lo) 0 6px,transparent 6px 9px) right center / calc(100% - 14px) 3px no-repeat }
.brand { display:flex; align-items:center; gap:10px; margin:0 0 18px; padding-bottom:12px; border-bottom:3px dashed var(--line);
  font:700 18px var(--head); letter-spacing:.06em; color:var(--gold); text-decoration:none; text-shadow:2px 2px 0 #000 }
.brand img { width:40px; height:40px; image-rendering:pixelated } .brand small { font:14px var(--serif); letter-spacing:0; color:var(--ink2); margin-left:4px; text-shadow:none }
html.embedded .brand, html.embedded .corridor { display:none }
.top { display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:8px }
.muted { color:var(--ink2) } .small { font-size:13px }
.panel { padding:14px 18px }
.flags ul { list-style:none; margin:0; padding:0; display:grid; gap:6px }
.badge { display:inline-grid; place-items:center; width:18px; height:18px; font:700 12px var(--head); color:#fff; vertical-align:-3px;
  box-shadow:inset -2px -2px 0 rgba(0,0,0,.3), inset 2px 2px 0 rgba(255,255,255,.25) }
.badge.good { background:var(--good) } .badge.warning { background:var(--warning); color:#0b0b0b } .badge.critical { background:var(--critical) }
.tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:12px }
.tile { padding:8px 12px }
.tile.wide { grid-column:span 2 }
.t-label { color:var(--ink2); font:13px var(--head); letter-spacing:.04em } .t-value { font:700 23px/1.3 var(--num); color:var(--gold-hi); text-shadow:2px 2px 0 #000 }
.t-sub { color:var(--ink2); font-size:12.5px }
.meter-row { display:grid; grid-template-columns:90px 1fr 230px; gap:12px; align-items:center; padding:6px 0 }
.meter-row:focus { outline:3px solid var(--accent); outline-offset:2px }
.m-track { position:relative; height:12px; background:var(--track); box-shadow:inset 2px 2px 0 rgba(0,0,0,.35) }
.m-track.thin { height:8px; margin:6px 0 4px }
.m-fill { height:100%; background-image:repeating-linear-gradient(90deg, transparent 0 9px, rgba(0,0,0,.28) 9px 11px) !important;
  box-shadow:inset 0 2px 0 rgba(255,255,255,.28), inset 0 -2px 0 rgba(0,0,0,.25) }
.m-fill.good { background-color:var(--good) } .m-fill.warning { background-color:var(--warning) } .m-fill.critical { background-color:var(--critical) } .m-fill.accent { background-color:var(--gold) }
.m-cap { position:absolute; top:-4px; bottom:-4px; border-left:2px dashed var(--ink2) }
.cards { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:14px }
.card { padding:10px 14px }
.c-head { display:flex; justify-content:space-between; gap:8px; align-items:baseline; margin-bottom:4px; padding-bottom:4px; border-bottom:2px dashed var(--line) }
.slot { font:700 13px var(--num); color:var(--gold); letter-spacing:.04em; text-transform:uppercase; text-shadow:2px 2px 0 #000 }
.rarity { font-size:11px; padding:1px 7px; border:2px solid var(--line) }
.r-unique { border-color:#a8541e } .r-rare { border-color:#b8923e } .r-magic { border-color:#3f5f7a }
ul.mods, ul.sups { margin:8px 0 0; padding-left:18px; font-size:14.5px } ul.mods li { margin:2px 0 } ul.mods li::marker { content:"▪ "; color:var(--gold-lo) }
li.def { color:var(--def) }
.slot-note { margin-top:6px; font-size:13px }
.live { color:var(--def); margin-bottom:6px; font-family:var(--head) }
.note { display:inline-block; margin-bottom:8px; padding:3px 10px; border:3px solid var(--gold-lo); color:var(--gold); font:700 13px var(--head); letter-spacing:.08em; text-transform:uppercase; background:rgba(0,0,0,.35) }
.two { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-top:12px }
.wide-name { font-size:13.5px }
.two .meter-row { grid-template-columns:190px 1fr 140px }
ol.acts { margin:4px 0 0; padding-left:26px } ol.acts li { margin:6px 0 } ol.acts li::marker { font:700 15px var(--num); color:#7a1c12 }
details { margin:12px 0 }
summary { cursor:pointer; font:700 16px var(--head); letter-spacing:.04em; color:var(--gold); padding:8px 14px 8px 34px; list-style:none; position:relative; text-shadow:2px 2px 0 #000 }
summary::-webkit-details-marker { display:none }
summary::before { content:""; position:absolute; left:12px; top:50%; width:6px; height:10px; margin-top:-5px; background:%ARROW% center / 6px 10px no-repeat; transition:transform .1s steps(2) }
details[open] > summary::before { transform:rotate(90deg) }
summary:hover { color:var(--gold-hi) }
details[open] > summary { margin-bottom:12px }
.story p { margin:0 0 9px; font-size:16.5px; line-height:1.6 } .story p:last-child { margin:0 }
.story p:first-child { display:flow-root }
.story p:first-child::first-letter { font:700 2.7em/0.9 var(--head); float:left; margin:4px 8px 0 0; color:#7a1c12; text-shadow:3px 3px 0 rgba(0,0,0,.2) }
.chip { display:inline-block; font:12px/1.5 var(--head); padding:0 6px; border:2px solid var(--line); color:var(--ink2); white-space:nowrap }
.chip.good { border-color:var(--good); color:var(--def) } .chip.warning { border-color:var(--warning) } .chip.critical { border-color:var(--critical); color:var(--critical) }
.verdict { font:700 14px var(--head) }
.rule { margin-top:8px; padding:6px 8px; border-left:4px solid var(--gold-lo); background:var(--bg) }
.rule.craft { border-left-color:var(--soul) }
.rule ul, ul.nodes { margin:2px 0 4px; padding-left:18px } .r-row { margin-top:4px }
ul.nodes li { margin:6px 0 } .cards.two { grid-template-columns:repeat(auto-fit,minmax(340px,1fr)) }
details.inner { margin-top:8px }
details.inner > summary { font-size:13px; padding:4px 10px 4px 26px; background:none; border:0; filter:none; text-shadow:none }
details.inner > summary::before { left:8px }
.lose { margin-top:8px; padding:6px 8px; border-left:4px solid var(--critical); background:var(--bg) }
.legend { font-size:13px; color:var(--ink2); margin-top:6px }
main > .corridor { margin:40px -24px -24px }
@media (max-width:640px) { main { padding:12px } h1 { font-size:24px } .panel { padding:12px } .chip { white-space:normal }
  .two .meter-row { grid-template-columns:1fr auto; grid-template-areas:"name fig" "bar bar"; row-gap:4px } .two .m-name { grid-area:name }
  .two .m-track { grid-area:bar } .two .m-fig { grid-area:fig; grid-column:auto; text-align:right } .cards, .cards.two { grid-template-columns:1fr }
  .two { grid-template-columns:1fr } .meter-row { grid-template-columns:70px 1fr } .m-fig { grid-column:1/-1 } .tile.wide { grid-column:span 1 }
  main > .corridor { margin:32px -12px -12px; height:140px } }
"""


def css(dashboard=True):
    out = font_face() + BASE + (DASHBOARD if dashboard else "")
    for k, v in {"%BRICKS%": _bricks(), "%DIAMOND%": _diamond("#7a1c12", "#c8392b"), "%ARROW%": _arrow("#c29a55"),
                 "%B_SLAB%": _border("#040306", "#3a3640", "#0b0a0d"),
                 "%B_PARCH%": _border("#1c120a", "#d9caa6", "#5e4a2e"),
                 "%B_GOLD%": _border("#040306", "#77727c", "#1a181d"),
                 "%B_INSET%": _border("#040306", "#030204", "#2a272e"),
                 "%B_BTN%": _border("#040306", "#b8452f", "#2a0808")}.items():
        out = out.replace(k, v)
    return out


# Square embers drifting up the window. Skipped when the visitor prefers less motion, paused in background
# tabs, and left to the outer page when the dashboard sits inside the website's frame.
EMBERS_JS = """(function () {
  if (window.top !== window || !window.matchMedia || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var c = document.createElement("canvas"); c.className = "embers"; c.setAttribute("aria-hidden", "true");
  document.body.insertBefore(c, document.body.firstChild);
  var P = 3, g = c.getContext("2d"), W = 0, H = 0, sparks = [], last = 0;
  var COLS = ["#f5a23a", "#dc5f1b", "#a92e17", "#5e110c"];
  function size() { W = Math.ceil(innerWidth / P); H = Math.ceil(innerHeight / P); c.width = W; c.height = H; }
  function spark(anywhere) {
    return { x: Math.random() * W, y: anywhere ? Math.random() * H : H + 2, vy: 4 + Math.random() * 10, sway: 2 + Math.random() * 6,
      ph: Math.random() * 6.3, f: .4 + Math.random() * 1.4, life: 0, max: 5 + Math.random() * 9, s: Math.random() < .25 ? 2 : 1 };
  }
  function frame(t) {
    if (document.hidden) { last = 0; requestAnimationFrame(frame); return; }
    var dt = last ? Math.min((t - last) / 1000, .1) : 0;
    if (last && dt < 1 / 20) { requestAnimationFrame(frame); return; }  // a choppy 20 fps suits pixel art
    last = t;
    var want = Math.min(28, Math.round(W / 14));
    while (sparks.length < want) sparks.push(spark(sparks.length < want / 2 && !dt));
    g.clearRect(0, 0, W, H);
    for (var i = sparks.length - 1; i >= 0; i--) {
      var p = sparks[i]; p.life += dt; p.y -= p.vy * dt; p.ph += p.f * dt;
      var fade = Math.min(1, p.life / 1.2, (p.max - p.life) / 2);
      if (fade <= 0 || p.y < -4) { sparks.splice(i, 1); continue; }
      g.globalAlpha = fade > .5 ? 1 : fade > .25 ? .6 : .3;
      g.fillStyle = COLS[Math.min(3, Math.floor(p.life / p.max * 4))];
      g.fillRect(Math.round(p.x + Math.sin(p.ph) * p.sway), Math.round(p.y), p.s, p.s);
    }
    requestAnimationFrame(frame);
  }
  size(); addEventListener("resize", size); requestAnimationFrame(frame);
})();"""

# The corridor: sconces and a pyre light the stones; a knight patrols left of the fire and an occultist right
# of it; ghouls shamble in from both sides and fall when the knight strikes or a cold bolt hits.
# Draws into every <div class="corridor"><canvas class="scene"></canvas></div>. One still frame when the
# visitor prefers less motion; paused when off screen or in a background tab.
SCENE_JS = """(function () {
  var ART = %ART%;
  var still = !window.matchMedia || matchMedia("(prefers-reduced-motion: reduce)").matches;
  function bake(frame, flip) {
    var h = frame.length, w = frame[0].length, c = document.createElement("canvas"); c.width = w; c.height = h;
    var g = c.getContext("2d");
    for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
      var ch = frame[y][flip ? w - 1 - x : x]; if (ch === ".") continue;
      g.fillStyle = ART.palette[ch]; g.fillRect(x, y, 1, 1);
    }
    return c;
  }
  var S = {};
  Object.keys(ART.sprites).forEach(function (k) {
    S[k] = { r: ART.sprites[k].map(function (f) { return bake(f, false); }), l: ART.sprites[k].map(function (f) { return bake(f, true); }) };
  });
  function glow(R, col) {  // an ordered-dither pool of light
    var c = document.createElement("canvas"); c.width = c.height = R * 2; var g = c.getContext("2d"); g.fillStyle = col;
    var B = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
    for (var y = 0; y < R * 2; y++) for (var x = 0; x < R * 2; x++) {
      var d = Math.hypot(x - R + .5, y - R + .5) / R; if (d >= 1) continue;
      if (B[(y % 4) * 4 + (x % 4)] / 16 < (1 - d) * .75) g.fillRect(x, y, 1, 1);
    }
    return c;
  }
  var GLOW = { big: [glow(40, "rgba(220,95,27,.16)"), glow(37, "rgba(220,95,27,.16)")], small: [glow(20, "rgba(220,95,27,.13)"), glow(18, "rgba(220,95,27,.13)")] };

  function Scene(canvas) {
    this.c = canvas; this.g = canvas.getContext("2d"); this.t = 0; this.fx = []; this.foes = []; this.next = 2;
    this.resize();
  }
  Scene.prototype.resize = function () {
    var px = this.c.clientWidth < 600 ? 2 : 3;
    this.W = Math.max(120, Math.round(this.c.clientWidth / px)); this.H = Math.round(this.c.clientHeight / px);
    this.c.width = this.W; this.c.height = this.H; this.floor = this.H - 6;
    var W = this.W;
    this.fire = W * .5; this.torches = W < 260 ? [W * .14, W * .86] : [W * .1, W * .3, W * .7, W * .9];
    this.knight = this.knight || { x: W * .3, dir: 1, walk: 0, strike: 0 };
    this.sorc = this.sorc || { x: W * .64, dir: 1, walk: 0, cast: 0 };
    this.chains = [W * .2, W * .41, W * .63, W * .79].map(function (x, i) { return { x: x, len: 10 + (i * 7) % 15 }; });
    this.skulls = [W * .06, W * .38, W * .92].map(function (x, i) { return { x: x, flip: i % 2 }; });
    // patrol either side of the fire, never into it (the fire is 30 wide; the figures about 32)
    this.knight.max = Math.min(W * .42, this.fire - 34); this.knight.min = Math.min(W * .2, this.knight.max - 12);
    this.sorc.min = Math.max(W * .56, this.fire + 32); this.sorc.max = Math.max(Math.min(W * .7, W - 34), this.sorc.min + 6);
    this.knight.x = Math.max(this.knight.min, Math.min(this.knight.max, this.knight.x));
    this.sorc.x = Math.max(this.sorc.min, Math.min(this.sorc.max, this.sorc.x));
  };
  Scene.prototype.spawn = function () {
    var fromRight = Math.random() < .55;
    this.foes.push({ x: fromRight ? this.W + 4 : -30, dir: fromRight ? -1 : 1, v: 5 + Math.random() * 4, walk: 0, hp: 1 });
  };
  Scene.prototype.burst = function (x, y, col) {
    for (var i = 0; i < 14; i++) this.fx.push({ x: x + Math.random() * 12, y: y + Math.random() * 16, vx: (Math.random() - .5) * 20,
      vy: -10 - Math.random() * 20, life: .9, col: col[i % col.length] });
  };
  Scene.prototype.step = function (dt) {
    var self = this, W = this.W; this.t += dt;
    this.next -= dt; if (this.next <= 0 && this.foes.length < 2) { this.spawn(); this.next = 4 + Math.random() * 5; }
    [this.knight, this.sorc].forEach(function (h) {
      var threat = self.foes.filter(function (f) { return f.hp > 0 && (h === self.knight ? f.dir > 0 : f.dir < 0); })[0];
      if (threat && Math.abs(threat.x - h.x) < (h === self.knight ? 60 : 110)) {
        h.dir = threat.x > h.x ? 1 : -1; h.moving = false;
        if (h === self.knight && Math.abs(threat.x + 14 - (h.x + 16)) < 24 && h.strike <= 0) { h.strike = .35; threat.hp = 0;
          self.burst(threat.x + 6, self.floor - 24, ["#4c5541", "#717a5e", "#7a1210", "#b8271c"]); }
        if (h === self.sorc && h.cast <= 0 && !self.fx.some(function (f) { return f.bolt; })) { h.cast = .5;
          self.fx.push({ bolt: true, x: h.x + (h.dir > 0 ? 24 : 6), y: self.floor - 39, vx: 70 * h.dir, vy: 14, life: 3, target: threat }); }
      } else {
        h.moving = true; h.x += h.dir * 9 * dt;
        if (h.x > h.max) h.dir = -1; if (h.x < h.min) h.dir = 1;
      }
      h.walk += dt; h.strike -= dt; h.cast -= dt;
    });
    this.foes.forEach(function (f) { if (f.hp > 0) { f.x += f.dir * f.v * dt; f.walk += dt; } });
    this.foes = this.foes.filter(function (f) { return f.hp > 0 && f.x > -40 && f.x < W + 40; });
    this.fx.forEach(function (p) {
      p.life -= dt; p.x += p.vx * dt;
      if (p.bolt) { p.y = Math.min(self.floor - 22, p.y + p.vy * dt);
        if (p.target.hp > 0 && Math.abs(p.x - (p.target.x + 14)) < 4) { p.target.hp = 0; p.life = 0;
          self.burst(p.target.x + 6, self.floor - 24, ["#5fb3c4", "#245e72", "#717a5e", "#bdeff5"]); } }
      else { p.vy += 60 * dt; p.y += p.vy * dt; if (p.y > self.floor) { p.y = self.floor; p.vx *= .5; } }
    });
    this.fx = this.fx.filter(function (p) { return p.life > 0; });
  };
  Scene.prototype.draw = function () {
    var g = this.g, t = this.t, fl = this.floor, self = this;
    g.clearRect(0, 0, this.W, this.H); g.imageSmoothingEnabled = false;
    var flick = Math.floor(t * 7) % 2;
    this.torches.forEach(function (x, i) {
      var gl = GLOW.small[(flick + i) % 2]; g.drawImage(gl, Math.round(x - gl.width / 2 + 6), Math.round(fl - 44 - gl.height / 2));
      g.drawImage(S.torch.r[(Math.floor(t * 7) + i) % 3], Math.round(x), fl - 50);
    });
    // hanging chains and scattered skulls, fixed per corridor width
    this.chains.forEach(function (c) {
      var sway = Math.round(Math.sin(t * .8 + c.x) * .6);
      for (var y = 0; y < c.len; y++) { g.fillStyle = y % 3 === 2 ? "#0b0c10" : (y % 3 ? "#3d424d" : "#5d636e");
        g.fillRect(Math.round(c.x + (y > c.len / 2 ? sway : 0)), y, y % 3 === 1 ? 2 : 1, 1); }
    });
    this.skulls.forEach(function (k) { g.drawImage(k.flip ? S.skull.l[0] : S.skull.r[0], Math.round(k.x), fl - 7); });
    var gb = GLOW.big[flick]; g.drawImage(gb, Math.round(this.fire - gb.width / 2 + 15), Math.round(fl - 10 - gb.height / 2));
    g.drawImage(S.bonfire.r[Math.floor(t * 8) % S.bonfire.r.length], Math.round(this.fire), fl - 25);
    function actor(sprite, a, faceRightByDefault) {
      var right = a.dir > 0, set = (right === faceRightByDefault) ? sprite.r : sprite.l;
      var f = a.moving === false ? Math.floor(t * 1.6) % 2 : Math.floor(a.walk * 6) % set.length;
      g.drawImage(set[f], Math.round(a.x), fl - set[f].height + 2 + (a.strike > .2 || a.cast > .3 ? -1 : 0));
    }
    actor(S.knight, this.knight, true);
    if (this.knight.strike > 0) { g.fillStyle = "#d6dce2";
      var kx = Math.round(this.knight.x) + (this.knight.dir > 0 ? 30 : 1), ky = fl - 22;
      for (var i = 0; i < 6; i++) g.fillRect(kx + (this.knight.dir > 0 ? i : -i), ky - 6 + i * 2 - (i > 2 ? (i - 2) * 2 : 0), 1, 2); }
    actor(S.sorcerer, this.sorc, true);
    this.foes.forEach(function (f) { actor(S.undead, f, true); });
    this.fx.forEach(function (p) {
      if (p.bolt) { g.fillStyle = "#f2fdff"; g.fillRect(Math.round(p.x), Math.round(p.y), 2, 2); g.fillStyle = "#5fb3c4";
        g.fillRect(Math.round(p.x - 3 * Math.sign(p.vx)), Math.round(p.y), 2, 2); g.fillStyle = "#245e72";
        g.fillRect(Math.round(p.x - 6 * Math.sign(p.vx)), Math.round(p.y) + 1, 1, 1); }
      else { g.globalAlpha = Math.max(0, p.life); g.fillStyle = p.col; g.fillRect(Math.round(p.x), Math.round(p.y), 1, 1); g.globalAlpha = 1; }
    });
  };

  var scenes = [];
  document.querySelectorAll(".corridor canvas.scene").forEach(function (c) {
    var s = new Scene(c); s.visible = true; scenes.push(s);
    if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { s.visible = e[0].isIntersecting; }).observe(c);
  });
  if (!scenes.length) return;
  addEventListener("resize", function () { scenes.forEach(function (s) { s.resize(); }); });
  if (still) { scenes.forEach(function (s) { s.step(0); s.draw(); }); return; }
  var last = 0;
  (function loop(t) {
    var dt = last ? Math.min((t - last) / 1000, .1) : 0;
    if (!last || dt >= 1 / 20) {
      last = t;
      if (!document.hidden) scenes.forEach(function (s) { if (s.visible) { s.step(dt); s.draw(); } });
    }
    requestAnimationFrame(loop);
  })(0);
})();""".replace("%ART%", pixelart.js_data())

# The corridor's markup, for pages that want one
CORRIDOR = '<div class="corridor" aria-hidden="true"><canvas class="scene"></canvas></div>'
