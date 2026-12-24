#!/usr/bin/env python3
"""Live dashboard: watches Path of Building's Builds folder and refreshes when you save.

Usage:
  python3 watch.py                 # watch PoB's default Builds folder, open the dashboard
  python3 watch.py <folder>        # watch another folder of saved .xml builds

In PoB: Import (items & skills) -> Ctrl+S. The dashboard updates within a few seconds.
"""
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import engine
from dashboard import analyse_all, build_page

DEFAULT = Path.home() / "Applications/PathOfBuilding-PoE2/Builds"
OUT = Path(__file__).resolve().parent / "builds" / "live.html"


def newest(folder):
    files = list(folder.rglob("*.xml"))
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else DEFAULT
    if not folder.is_dir():
        print(f"No such folder: {folder}")
        return 1
    print(f"Watching {folder}  →  {OUT}   (Ctrl+C to stop)")
    seen, opened = None, False
    while True:
        f = newest(folder)
        if f:
            key = (f, f.stat().st_mtime)
            if key != seen:
                seen = key
                try:
                    xml = f.read_text()
                    note = f"Live · {f.stem} · updated {datetime.now():%H:%M:%S}"
                    calc = engine.available()
                    # Show the new stats right away, then add priorities once PoB has measured them
                    OUT.write_text(build_page(xml, live_note=note,
                                              analysis="Measuring items, passives and gems in PoB's engine… (about 1–2 minutes)" if calc else None))
                    print(note)
                    if calc:
                        OUT.write_text(build_page(xml, live_note=note, analysis=analyse_all(xml)))
                        print("  item report and upgrade priorities updated")
                except Exception as e:  # half-written save etc.: retry next tick
                    print(f"Could not read {f.name} yet: {e}")
                    seen = None
                if not opened:
                    subprocess.Popen(["xdg-open", str(OUT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    opened = True
        time.sleep(2)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except KeyboardInterrupt:
        pass
