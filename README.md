# PoE2 Build Companion

Point it at a Path of Exile 2 build and see where it's weak. Reusable each season: update `season.json`
(and PoB itself), not the code.

## Tools

| Command | What it does |
|---|---|
| `python3 watch.py` | **Live dashboard.** Watches Path of Building's `Builds` folder; every time you save in PoB the page refreshes. |
| `python3 dashboard.py builds/<name>.txt --open` | One-off dashboard from an export code (or saved `.xml`): short summary, to-do list, then item-by-item and upgrade details. |
| `python3 items_report.py builds/<name>.txt` | Every item: remove each mod in PoB, recalculate → keep / fix / replace, and which mods do nothing. |
| `python3 priorities.py builds/<name>.txt` | What one good roll (+30% res, +60 life, …) is worth now and at the endgame resist penalty. |
| `python3 pob_decode.py builds/<name>.txt` | Text summary with real mod rolls and automatic warnings. |
| `engine/run.sh <a.xml> [b.xml …]` | Recalculates builds with Path of Building's own engine (headless); `ENGINE_SCRIPT=items.lua` runs the item report. |

Live workflow: change gear in game → in PoB, **Import** items & skills → **Ctrl+S** → dashboard updates.

## Setup (Linux)

- Path of Building PoE2 (Windows app, runs under Wine) for importing characters.
- For `engine/`: PoB2 source in `vendor/PathOfBuilding-PoE2` (same version as the app, e.g. `v0.27.0`),
  LuaJIT built from the commit PoB pins (needs compound assignment `+=`) in `~/.local/bin/luajit`,
  and `luarocks --local install luautf8`.

New season: download the new PoB release, re-clone `vendor/` at the matching tag, edit `season.json`.

## Credits

The calculation engine is [Path of Building Community (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2),
MIT licensed, © David Gowor and contributors. It's used unmodified from `vendor/`.
