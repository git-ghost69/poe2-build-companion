#!/usr/bin/env python3
"""Live dashboard: watches Path of Building's Builds folder and refreshes when you save.

Usage:
  python3 watch.py                 # watch PoB's default Builds folder, open the dashboard
  python3 watch.py <folder>        # watch another folder of saved .xml builds

The dashboard is also served on your home network (port 8765) so you can open it on
your phone: the address is printed at start. Only the dashboard page is served.

In PoB: Import (items & skills) -> Ctrl+S. Stats update in seconds, items ~15 s later, tree and gems ~30 s after that.
"""
import http.server
import socket
import subprocess
import threading
import sys
import time
from datetime import datetime
from pathlib import Path

import engine
from dashboard import analyse_all, build_page

DEFAULT = Path.home() / "Applications/PathOfBuilding-PoE2/Builds"
OUT = Path(__file__).resolve().parent / "builds" / "live.html"
PORT = 8765


class Page(http.server.BaseHTTPRequestHandler):
    """Serves only the live dashboard (/) and its change stamp (/version)."""

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            body = OUT.read_bytes() if OUT.exists() else b"Waiting for the first save in Path of Building..."
            kind = "text/html; charset=utf-8"
        elif path == "/version":
            body = str(OUT.stat().st_mtime_ns if OUT.exists() else 0).encode()
            kind = "text/plain"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def lan_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.168.0.1", 9))  # picks the outgoing interface; sends nothing
        return s.getsockname()[0]


def serve():
    """Start the phone server; False if another watcher already has the port."""
    try:
        server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Page)
    except OSError:
        return False
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"On your phone (same Wi-Fi): http://{lan_address()}:{PORT}")
    return True


def newest(folder):
    files = list(folder.rglob("*.xml"))
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else DEFAULT
    if not folder.is_dir():
        print(f"No such folder: {folder}")
        return 1
    if not serve():
        # Already running (e.g. the desktop shortcut clicked twice): just show that one's page
        print(f"The live dashboard is already running: opening http://localhost:{PORT}")
        subprocess.Popen(["xdg-open", f"http://localhost:{PORT}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        time.sleep(3)
        return 0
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
                                              analysis="Measuring your items in PoB's engine… (about 15 seconds)" if calc else None))
                    print(note)
                    if calc:
                        def partial(r):
                            OUT.write_text(build_page(xml, live_note=note, analysis={
                                **r, "pending": "Still measuring your passive tree and gems… (under a minute more)"}))
                            print("  items and upgrade priorities updated")
                        OUT.write_text(build_page(xml, live_note=note, analysis=analyse_all(xml, partial)))
                        print("  passive tree and gems updated")
                except Exception as e:  # half-written save etc.: retry next tick
                    print(f"Could not read {f.name} yet: {e}")
                    seen = None
                if not opened:
                    subprocess.Popen(["xdg-open", str(OUT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                    opened = True
        time.sleep(2)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except KeyboardInterrupt:
        pass
