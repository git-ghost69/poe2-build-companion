"""Bundle the files the browser engine needs into one gzip file (site/engine.pack.gz).

Format, after gunzip: 4-byte little-endian length N, N bytes of JSON [[path, size], ...], then the
file contents back to back. Paths are absolute in the engine's in-memory file system:
  /pob/src/...        PoB's code and data (no export scripts, newest passive tree only,
                      pictures as empty placeholders: the engine only checks they exist)
  /pob/runtime/lua/   PoB's Lua libraries (dkjson, xml, ...)
  /app/engine/*.lua   our analysis scripts
  /app/compat.lua     LuaJIT compatibility for the browser Lua

Usage: python3 browser/pack.py <out file>
"""
import gzip
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POB = ROOT / "vendor" / "PathOfBuilding-PoE2"
IMAGES = (".png", ".jpg", ".jpeg", ".webp")


def pob_files():
    trees = sorted(d.name for d in (POB / "src/TreeData").iterdir() if d.is_dir() and d.name[0].isdigit())
    newest = trees[-1]
    for top in ("src", "runtime/lua"):
        for dp, dirs, files in os.walk(POB / top):
            parts = Path(dp).relative_to(POB).parts
            if top == "src" and len(parts) >= 2 and parts[1] == "Export":
                dirs[:] = []
                continue
            if (top == "src" and len(parts) >= 3 and parts[1] == "TreeData"
                    and parts[2][0].isdigit() and parts[2] != newest):
                dirs[:] = []
                continue
            for f in sorted(files):
                path = Path(dp) / f
                lower = f.lower()
                picture = lower.endswith(IMAGES) or ".dds" in lower
                yield "/pob/" + path.relative_to(POB).as_posix(), b"" if picture else path.read_bytes()


def our_files():
    for f in sorted((ROOT / "engine").glob("*.lua")):
        yield f"/app/engine/{f.name}", f.read_bytes()
    yield "/app/compat.lua", (ROOT / "browser" / "compat.lua").read_bytes()


def main(out):
    entries = list(pob_files()) + list(our_files())
    index = json.dumps([[p, len(b)] for p, b in entries]).encode()
    raw = struct.pack("<I", len(index)) + index + b"".join(b for _, b in entries)
    Path(out).write_bytes(gzip.compress(raw, 9))
    print(f"{len(entries)} files, {len(raw) / 1048576:.1f} MB → {Path(out).stat().st_size / 1048576:.1f} MB gzip")


if __name__ == "__main__":
    main(sys.argv[1])
