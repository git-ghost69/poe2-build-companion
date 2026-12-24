#!/usr/bin/env python3
"""Rank upgrades for a build by measuring them in Path of Building's engine.

For each candidate upgrade (one good gear roll: +30% cold res, +60 life, ...) it adds the roll to the
build, recalculates with PoB, and ranks by how much tougher (or stronger) the build gets. It also
ranks gear slots by how little they give, so you know where to put the upgrade.

Usage:  python3 priorities.py builds/mybuild.txt
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

import engine
from pob_decode import HERE, load_xml, parse_item

HIT_TYPES = ("Physical", "Fire", "Cold", "Lightning", "Chaos")
DEF_SLOTS = ("Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Ring 3", "Belt")
ATTACK_WORDS = ("Attack", "Accuracy", "Critical Hit Chance")


def candidates(p, is_minion, rolls, cap):
    """(category, label, mod lines) to test. Only things that would actually help this build."""
    out = []
    for el in ("Fire", "Cold", "Lightning"):
        gap = cap - p.get(f"{el}Resist", 0)
        if gap > 0:
            n = min(rolls["resist"], round(gap))
            out.append(("defence", f"+{n}% {el.lower()} resistance", [f"+{n}% to {el} Resistance"]))
    if p.get("ChaosResist", 0) < cap:
        n = rolls["chaos_resist"]
        out.append(("defence", f"+{n}% chaos resistance", [f"+{n}% to Chaos Resistance"]))
    out.append(("defence", f"+{rolls['life']} maximum life", [f"+{rolls['life']} to maximum Life"]))
    if p.get("EnergyShield", 0) > 0:
        n = rolls["energy_shield"]
        out.append(("defence", f"+{n} maximum energy shield", [f"+{n} to maximum Energy Shield"]))
    n = rolls["damage_percent"]
    if is_minion:
        out.append(("offence", f"Minions deal {n}% increased damage", [f"Minions deal {n}% increased Damage"]))
    else:
        out.append(("offence", f"{n}% increased damage", [f"{n}% increased Damage"]))
    return out


def toughness_gain(base, new):
    """% increase in the biggest hit you can survive, for the damage type that improves most.

    A resist only helps against its own element, so averaging over all five types would bury it.
    """
    gains = [new[f"{t}MaximumHitTaken"] / base[f"{t}MaximumHitTaken"] - 1
             for t in HIT_TYPES if base.get(f"{t}MaximumHitTaken")]
    return max(gains) * 100 if gains else 0.0


def slot_audit(root, is_minion):
    """Each defensive slot's life / resist / ES contribution, weakest first."""
    items = {i.get("id"): i for i in root.iter("Item")}
    iset = root.find("Items/ItemSet")
    rows = []
    for slot in (iset.iter("Slot") if iset is not None else []):
        if slot.get("name") not in DEF_SLOTS or slot.get("itemId") in (None, "0"):
            continue
        it = items.get(slot.get("itemId"))
        if it is None:
            continue
        rarity, name, _, mods = parse_item(it.text or "")
        life = res = es = 0
        wasted = []
        for m in mods:
            if m.startswith(("Minions", "Allies")):
                continue
            if v := re.match(r"\+?(\d+) to maximum Life", m):
                life += int(v.group(1))
            elif v := re.match(r"\+?(\d+) to maximum Energy Shield", m):
                es += int(v.group(1))
            elif v := re.match(r"\+?(\d+)% to all Elemental Resistances", m):
                res += 3 * int(v.group(1))
            elif v := re.match(r"\+?(-?\d+)% to (Fire|Cold|Lightning|Chaos) Resistance", m):
                res += int(v.group(1))
            elif v := re.match(r"\+?(\d+)% to (\w+) and (\w+) Resistances", m):
                res += 2 * int(v.group(1))
            if is_minion and any(w in m for w in ATTACK_WORDS):
                wasted.append(m)
        rows.append({"slot": slot.get("name"), "item": name, "rarity": rarity,
                     "life": life, "res": res, "es": es, "wasted": wasted,
                     "score": life + es + 2 * res})
    return sorted(rows, key=lambda r: r["score"])


def analyse(xml):
    season = json.loads((HERE / "season.json").read_text())
    root = ET.fromstring(xml)
    is_minion = root.find(".//MinionStat") is not None

    # Recalculate the base too, so before/after come from the same engine run
    base_p = engine.calculate([xml])[0]["player"]
    cands = candidates(base_p, is_minion, season["upgrade_rolls"], season["resist_cap"])
    results = engine.calculate([xml] + [engine.with_custom_mods(xml, mods) for _, _, mods in cands])
    base, variants = results[0], results[1:]

    ranked = []
    for (cat, label, _), r in zip(cands, variants):
        if cat == "defence":
            gain = toughness_gain(base["player"], r["player"])
            detail = (f"effective HP {base['player']['TotalEHP']:,.0f} → {r['player']['TotalEHP']:,.0f}; "
                      + ", ".join(f"max {t.lower()} hit {base['player'][f'{t}MaximumHitTaken']:,.0f} → "
                                  f"{r['player'][f'{t}MaximumHitTaken']:,.0f}"
                                  for t in HIT_TYPES
                                  if round(r['player'][f'{t}MaximumHitTaken']) != round(base['player'][f'{t}MaximumHitTaken'])))
            what = "tougher"
        else:
            side = "minion" if is_minion else "player"
            b, n = base[side].get("CombinedDPS", 0), r[side].get("CombinedDPS", 0)
            gain = (n / b - 1) * 100 if b else 0.0
            detail = f"{'main minion' if is_minion else 'main skill'} DPS {b:,.0f} → {n:,.0f}"
            what = "more damage"
        ranked.append({"category": cat, "label": label, "gain": gain, "what": what, "detail": detail})
    ranked.sort(key=lambda x: x["gain"], reverse=True)
    defence = [r for r in ranked if r["category"] == "defence"]
    offence = [r for r in ranked if r["category"] == "offence"]
    slots = slot_audit(root, is_minion)
    look_for = [r["label"] for r in defence[:3]]
    actions = [f"Replace {s['slot']} ({s['item']}): gives {s['life']} life and {s['res']}% resists. "
               f"Look for: {', '.join(look_for)}." for s in slots[:3] if s["score"] < 60]
    return {"defence": defence, "offence": offence, "slots": slots, "actions": actions, "is_minion": is_minion}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    if not engine.available():
        print("PoB engine not set up (see README: vendor/ + LuaJIT).")
        return 1
    a = analyse(load_xml(argv[1]))
    print("DO THESE FIRST\n")
    for i, t in enumerate(a["actions"], 1):
        print(f"{i}. {t}")
    for title, rows in (("SURVIVE: one good roll each, measured in PoB", a["defence"]),
                        ("DAMAGE: one good roll each, measured in PoB", a["offence"])):
        print(f"\n{title}\n")
        for i, r in enumerate(rows, 1):
            print(f"{i}. {r['label']}: +{r['gain']:.1f}% {r['what']}")
            print(f"   {r['detail']}")
    print("\nWEAKEST GEAR SLOTS (replace these first)\n")
    for s in a["slots"][:5]:
        bits = f"life {s['life']}, resists {s['res']}%, ES {s['es']}"
        print(f"- {s['slot']}: {s['item']} — {bits}")
        for w in s["wasted"]:
            print(f"    wasted on a minion build: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
