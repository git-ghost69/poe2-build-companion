#!/usr/bin/env python3
"""Measure the example build once in PoB's engine and save the results for the website.

The site's "Try an example build" page is drawn from examples/infernalist-60.json at build time
(browser/build_site.sh), so it always uses the current look without running the engine there.
Rerun after a new season or analysis change:  python3 tools/make_example.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dashboard  # noqa: E402

XML = ROOT / "examples" / "infernalist-60.xml"


def main():
    xml = XML.read_text()
    result = dashboard.analyse_all(xml)
    out = XML.with_suffix(".json")
    out.write_text(json.dumps(result, indent=1, sort_keys=True))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
