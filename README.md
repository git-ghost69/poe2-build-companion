# Tome of Exile

*Build advice for Path of Exile 2* (repository name: poe2-build-companion).

Point it at a Path of Exile 2 build and see where it's weak. Reusable each season: update `season.json`
(and PoB itself), not the code.

**Try it in your browser:** https://git-ghost69.github.io/poe2-build-companion/ (paste a Path of Building
build code; nothing is uploaded).

## Tools

| Command | What it does |
|---|---|
| `python3 watch.py` | **Live dashboard.** Watches Path of Building's `Builds` folder; every time you save in PoB the page refreshes. Also served on your home Wi-Fi at `http://<laptop-ip>:8765` (printed at start) for your phone; it reloads itself on changes and keeps the sections you had open. |
| `python3 dashboard.py builds/<name>.txt --open` | One-off dashboard from an export code (or saved `.xml`): short summary, to-do list, then item-by-item and upgrade details. |
| `python3 items_report.py builds/<name>.txt` | Every item: remove each mod in PoB, recalculate → keep / fix / replace, which mods do nothing, and when a new item is an upgrade. |
| `python3 gems_report.py builds/<name>.txt` | Every skill and support: what it's worth, dead supports, the best unused support for the weakest socket, value of a gem level. |
| `python3 tree_report.py builds/<name>.txt` | Passive tree: points doing nothing (refund) and the best nodes within 3 points. |
| `python3 priorities.py builds/<name>.txt` | What one good roll (+30% res, +60 life, …) is worth now and at the endgame resist penalty. |
| `python3 pob_decode.py builds/<name>.txt` | Text summary with real mod rolls and automatic warnings. |
| `engine/run.sh <a.xml> [b.xml …]` | Recalculates builds with Path of Building's own engine (headless); `ENGINE_SCRIPT=analyse.lua` runs the full item/tree/gem analysis (~1–2 min). |

"Damage" everywhere is the total DPS of every skill on your active weapon set (minions, totems, traps, offerings, DoTs), from PoB's Full DPS. Damage a support triggers on its own (e.g. on-death explosions) is left out, because PoB assumes it happens nonstop.

Live workflow: change gear in game → in PoB, **Import** items & skills → **Ctrl+S** → dashboard updates: stats at once, items, crafting and priorities after ~20 s, passive tree and gems after ~70 s.

Crafting advice: every mod that can roll on a rare (PoB's mod data, by base and item level) is added in PoB and measured, so "what would help" is real; the odds of rolling it are rough because PoB has no real spawn weights. Removal odds (Annulment, with or without an Omen) are exact. `python3 tree_report.py`, `gems_report.py` and `items_report.py` print the same findings in the terminal.

## Setup (Linux)

- Path of Building PoE2 (Windows app, runs under Wine) for importing characters.
- For `engine/`: PoB2 source in `vendor/PathOfBuilding-PoE2` (same version as the app, e.g. `v0.27.0`),
  LuaJIT built from the commit PoB pins (needs compound assignment `+=`) in `~/.local/bin/luajit`,
  and `luarocks --local install luautf8`.

New season: download the new PoB release, re-clone `vendor/` at the matching tag, edit `season.json`.

## Credits

The calculation engine is [Path of Building Community (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2),
MIT licensed, © David Gowor and contributors. It's used unmodified from `vendor/`.

The browser version also uses:
- [pob-web](https://github.com/atty303/pob-web) (MIT): its patched Lua 5.2 ([atty303/lua](https://github.com/atty303/lua),
  based on [Lua](https://www.lua.org), MIT) and the LuaJIT compatibility shims that `browser/compat.lua` starts from.
- [luautf8](https://github.com/starwing/luautf8) (MIT).
- [Pyodide](https://pyodide.org) (MPL 2.0), loaded from the jsDelivr CDN.
- [Pixelify Sans](https://github.com/eifetx/Pixelify-Sans), [Silkscreen](https://github.com/googlefonts/silkscreen) and
  [Alegreya](https://github.com/huertatipografica/Alegreya) fonts
  (SIL Open Font License 1.1, `assets/OFL-*.txt`), embedded in the pages.

The look (`theme.py`: a retro pixel dungeon) and the pixel art (`pixelart.py`: knight, sorcerer, undead, bonfire,
torch, tome emblem) are original, drawn from scratch in colours from the [Rosy 42](https://lospec.com/palette-list/rosy-42)
palette by PineappleOnPizza. No other game's characters or sprites are copied. It uses no
Grinding Gear Games art, logos, icons or fonts: their terms reserve those, and fan tools mustn't look official.

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.

## Licence

Copyright (C) 2026 git-ghost69

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero
General Public License as published by the Free Software Foundation, version 3 (see `LICENSE`). It is
distributed WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
PARTICULAR PURPOSE. If you run a changed copy as a website, you must offer its visitors your source code.

Versions published before 2026-12-25 were released under the MIT licence. Contributions: see `CONTRIBUTING.md`.
The site's licences page (`browser/licenses.py`) lists every bundled project and its licence text.

## Browser version (`browser/`)

The same analysis as a static web page: paste a PoB build code, get the dashboard. Everything runs in the
visitor's browser (nothing is uploaded): PoB's engine as WebAssembly in Web Workers, the companion's Python
unchanged in [Pyodide](https://pyodide.org).

```bash
source ~/Applications/emsdk/emsdk_env.sh      # Emscripten, once per shell
browser/build_site.sh                         # -> browser/site/ (about 5 MB)
python3 -m http.server -d browser/site 8770   # open http://localhost:8770
```

- **Lua:** PoB uses LuaJIT's new syntax. `build.sh` builds pob-web's patched Lua 5.2 (MIT) plus
  `lparser.patch` (`continue`, `const`, `|a| -> expr`); `compat.lua` rewrites `?.` as files load. PoB's
  files are never edited. After a PoB update, check for newly used syntax and rerun `browser/tests/`.
- **Files:** `pack.py` bundles PoB's code and data (newest passive tree, no pictures) into `engine.pack.gz`.
- **Speed:** about 4 minutes for the Witch build with one worker (first results after about 1 minute);
  each engine run peaks near 1.5 GB, so two workers run at once only when the browser reports 8 GB+ of
  memory (`?workers=2` forces it). Results match the laptop tool.
- **Example build:** `tools/make_example.py` measures `examples/infernalist-60.xml` (its import ID removed) once and
  saves the results; `build_site.sh` draws them in the current look as `example.html`. Rerun it each season.
- **Look:** `theme.py` and `pixelart.py` (shared with the laptop and phone dashboards), `assets/` (fonts, emblem, share card;
  redraw with `tools/make_art.py`).
- **Publishing:** `.github/workflows/pages.yml` rebuilds the site and publishes it on GitHub Pages on every
  push to `main`. New season: bump `POB_TAG` there (and `season.json`).
