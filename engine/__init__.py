"""Python wrapper around Path of Building's headless engine (engine/run.sh)."""
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

RUN = Path(__file__).resolve().parent / "run.sh"


def available():
    pob = RUN.parent.parent / "vendor" / "PathOfBuilding-PoE2" / "src" / "HeadlessWrapper.lua"
    return pob.exists() and (Path.home() / ".local/bin/luajit").exists()


def calculate(xml_texts):
    """Recalculate each build XML with PoB's engine. Returns [{'player': {...}, 'minion': {...}}, ...]."""
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for i, text in enumerate(xml_texts):
            f = Path(tmp) / f"build{i}.xml"
            f.write_text(text)
            files.append(str(f))
        res = subprocess.run([str(RUN), *files], capture_output=True, text=True, timeout=600)
        if res.returncode != 0:
            raise RuntimeError(f"PoB engine failed:\n{res.stderr[-2000:]}")
        return json.loads(res.stdout)


def with_custom_mods(xml_text, mod_lines):
    """Return a copy of the build XML with extra modifiers added via PoB's 'Custom modifiers' config."""
    root = ET.fromstring(xml_text)
    config = root.find("Config")
    active = config.get("activeConfigSet", "1")
    cset = config.find(f"ConfigSet[@id='{active}']")
    if cset is None:
        cset = config.find("ConfigSet")
    block = ET.SubElement(cset, "CustomModifierBlock", enabled="true", title="companion what-if")
    block.text = "\n".join(mod_lines)
    return ET.tostring(root, encoding="unicode")
