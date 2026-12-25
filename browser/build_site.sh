#!/usr/bin/env bash
# Assemble the browser version into browser/site/ (a static site: any web server or GitHub Pages).
# Needs Emscripten: source ~/Applications/emsdk/emsdk_env.sh
# Test locally: python3 -m http.server -d browser/site 8770   then open http://localhost:8770
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$HERE")"
SITE="$HERE/site"
"$HERE/build.sh" web
rm -rf "$SITE"; mkdir -p "$SITE/py/engine" "$SITE/py/assets"
cp "$HERE/.build/web/lua.js" "$HERE/.build/web/lua.wasm" "$SITE/"
cp "$HERE/web/index.html" "$HERE/web/app.js" "$HERE/web/worker.js" "$SITE/"
python3 "$HERE/pack.py" "$SITE/engine.pack.gz"
# The paste page shares the dashboard's look (theme.py): stone, parchment, gold headings, embers
(cd "$ROOT" && python3 -c "import theme; open('$SITE/theme.css','w').write(theme.css(dashboard=False)); open('$SITE/embers.js','w').write(theme.EMBERS_JS); open('$SITE/scene.js','w').write(theme.SCENE_JS)")
python3 "$HERE/licenses.py" "$SITE/licenses.html"   # every bundled project's licence
cp "$ROOT/assets/emblem.svg" "$ROOT/assets/og.png" "$ROOT/assets/apple-touch-icon.png" "$SITE/"
# "Try an example build": the saved results (tools/make_example.py) drawn in the current look
(cd "$ROOT" && python3 -c "
import json, dashboard
xml = open('examples/infernalist-60.xml').read()
page = dashboard.build_page(xml, analysis=json.load(open('examples/infernalist-60.json')), banner='Example build · level 60 Infernalist')
open('$SITE/example.html', 'w').write(page)")
# The companion's own Python, unchanged, plus the page's glue
PY=(dashboard.py pob_decode.py priorities.py items_report.py tree_report.py gems_report.py crafting.py summary.py pixelart.py theme.py season.json assets/pixelify.woff2 assets/silkscreen-bold.woff2 assets/alegreya.woff2 assets/emblem.svg)
for f in "${PY[@]}"; do cp "$ROOT/$f" "$SITE/py/$f"; done
cp "$ROOT/engine/__init__.py" "$SITE/py/engine/__init__.py"
cp "$HERE/web/glue.py" "$SITE/py/glue.py"
python3 -c "import json,sys; print(json.dumps(sys.argv[1:]))" "${PY[@]}" engine/__init__.py glue.py > "$SITE/py/files.json"
du -sh "$SITE"
