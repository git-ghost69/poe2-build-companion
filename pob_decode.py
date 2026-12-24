#!/usr/bin/env python3
"""Turn a Path of Building (PoE2) export into a readable build summary.

Usage:
  python3 pob_decode.py builds/mybuild.txt     # file holding the export code
  python3 pob_decode.py build.xml              # a saved PoB build file
  python3 pob_decode.py --xml builds/x.txt     # just dump the decoded XML
  pbpaste | python3 pob_decode.py -            # code on stdin
"""
import base64
import json
import re
import sys
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent


def decode(code: str) -> str:
    code = re.sub(r"\s+", "", code)
    raw = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))
    return zlib.decompress(raw).decode("utf-8")


def load_xml(arg: str) -> str:
    text = sys.stdin.read() if arg == "-" else Path(arg).read_text()
    return text if text.lstrip().startswith("<") else decode(text)


def stats(root, tag):
    out = {}
    for s in root.iter(tag):
        out.setdefault(s.get("stat"), float(s.get("value")))  # first value wins
    return out


def fmt(n):
    return f"{n:,.0f}" if abs(n) >= 10 else f"{n:g}"


def resolve_rolls(line):
    """'{range:0.5}+(30-40) to Life' -> '+35 to Life' (PoB stores where in the range each mod rolled)."""
    m = re.search(r"\{range:([\d.]+)\}", line)
    r = float(m.group(1)) if m else 0.5  # PoB's default when no roll is stored
    line = re.sub(r"\{[^}]*\}", "", line)

    def pick(mt):
        a, b = mt.group(1), mt.group(2)
        v = float(a) + (float(b) - float(a)) * r
        return f"{v:.1f}" if "." in a + b else str(round(v))

    return re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", pick, line)


def parse_item(text):
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    rarity = lines[0].split(":", 1)[1].strip().title() if lines[0].startswith("Rarity:") else "?"
    name = lines[1:3] if rarity in ("Rare", "Unique") else lines[1:2]
    mods, in_mods = [], False
    for l in lines:
        if l.startswith("Implicits:"):
            in_mods = True
            continue
        if in_mods and not l.startswith("Grants Skill"):
            mods.append(resolve_rolls(l))
    base_stats = [l for l in lines if re.match(r"(Armour|Evasion|Energy Shield|Spirit|Quality|Item Level|Rune|Sockets):", l)]
    return rarity, " — ".join(name), base_stats, mods


def life_floor(level, table):
    floor = 0
    for lvl, val in table:
        if level >= lvl:
            floor = val
    return floor


def checks(build, p, m, season):
    flags = []
    cap = season["resist_cap"]
    for el in ("Fire", "Cold", "Lightning"):
        r = p.get(f"{el}Resist", 0)
        if r < cap:
            flags.append(f"{el} resist {fmt(r)}% — {fmt(cap - r)}% below the {cap}% cap")
    chaos = p.get("ChaosResist", 0)
    if chaos < season["chaos_resist_target"]:
        flags.append(f"Chaos resist {fmt(chaos)}% — negative chaos res")
    level = int(build.get("level", 0))
    pool = p.get("Life", 0) + p.get("EnergyShield", 0)
    floor = life_floor(level, season["life_by_level"])
    if pool < floor:
        flags.append(f"Life+ES {fmt(pool)} is low for level {level} (rule of thumb ≥ {fmt(floor)})")
    for attr in ("Str", "Dex", "Int"):
        if p.get(attr, 0) < p.get(f"Req{attr}", 0):
            flags.append(f"{attr} {fmt(p[attr])} below requirement {fmt(p['Req' + attr])} — some gear/gems disabled")
    if p.get("SpiritUnreserved", 0) < 0:
        flags.append("Spirit over-reserved")
    return flags


def summarize(xml: str) -> str:
    root = ET.fromstring(xml)
    season = json.loads((HERE / "season.json").read_text())
    b = root.find("Build").attrib
    p, m = stats(root, "PlayerStat"), stats(root, "MinionStat")
    out = []
    asc = b.get("ascendClassName")
    out.append(f"# {b.get('className')}{' / ' + asc if asc and asc != 'None' else ''} — level {b.get('level')}")

    pen = root.find(".//Input[@name='resistancePenalty']")
    out.append(f"Resist penalty in PoB config: {pen.get('number') if pen is not None else 'PoB default'}%"
               " (resists below already include it)")

    out.append("\n## Player")
    keys = [("Life", "Life"), ("EnergyShield", "Energy shield"), ("Mana", "Mana"), ("Spirit", "Spirit"),
            ("SpiritUnreserved", "Spirit unreserved"), ("Armour", "Armour"), ("Evasion", "Evasion"),
            ("FireResist", "Fire res %"), ("ColdResist", "Cold res %"), ("LightningResist", "Lightning res %"),
            ("ChaosResist", "Chaos res %"), ("TotalEHP", "Effective HP"),
            ("PhysicalMaximumHitTaken", "Max phys hit"), ("FireMaximumHitTaken", "Max fire hit"),
            ("ChaosMaximumHitTaken", "Max chaos hit"), ("CombinedDPS", "Player DPS (main skill)"),
            ("Str", "Str"), ("Dex", "Dex"), ("Int", "Int")]
    for k, label in keys:
        if k in p:
            out.append(f"- {label}: {fmt(p[k])}")
    if m:
        out.append("\n## Main minion")
        for k, label in [("CombinedDPS", "DPS"), ("Life", "Life"), ("Speed", "Attacks/sec")]:
            if k in m:
                out.append(f"- {label}: {fmt(m[k])}")

    out.append("\n## Skills (active gem + supports)")
    sset = root.find("Skills/SkillSet") if root.find("Skills/SkillSet") is not None else root.find("Skills")
    for sk in sset.iter("Skill"):
        gems = [g for g in sk.iter("Gem") if g.get("nameSpec")]
        if not gems:
            continue
        names = [f"{g.get('nameSpec')} (L{g.get('level')}{', Q' + g.get('quality') if g.get('quality') not in (None, '0') else ''}){'' if g.get('enabled') == 'true' else ' [off]'}" for g in gems]
        src = sk.get("slot") or sk.get("source") or ""
        out.append(f"- {names[0]}{' + ' + ', '.join(names[1:]) if names[1:] else ''}{'  ← ' + src if src else ''}")

    out.append("\n## Gear")
    items = {i.get("id"): i for i in root.iter("Item")}
    iset = root.find("Items/ItemSet")
    for slot in (iset.iter("Slot") if iset is not None else []):
        it = items.get(slot.get("itemId"))
        if it is None:
            continue
        rarity, name, base, mods = parse_item(it.text or "")
        out.append(f"### {slot.get('name')}: {name} ({rarity})")
        for line in base + mods:
            out.append(f"  - {line}")

    flags = checks(b, p, m, season)
    out.append("\n## Automatic flags")
    out += [f"- ⚠ {f}" for f in flags] or ["- none"]
    return "\n".join(out)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    dump = argv[1] == "--xml"
    xml = load_xml(argv[2] if dump else argv[1])
    print(xml if dump else summarize(xml))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
