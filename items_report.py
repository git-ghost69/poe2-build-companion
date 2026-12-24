#!/usr/bin/env python3
"""Per-item and per-mod value, measured in Path of Building's engine.

For every equipped item (active weapon set, armour, jewellery) it removes each mod in turn, and then
the whole item, recalculates with PoB, and measures what the build loses. That gives each mod a
label (works / minor / no effect / hurts / utility) and each item a verdict (keep / fix / replace).

Usage:  python3 items_report.py builds/mybuild.txt
"""
import sys
import xml.etree.ElementTree as ET

import engine
from pob_decode import load_xml

HIT_TYPES = ("Physical", "Fire", "Cold", "Lightning", "Chaos")
UTILITY_WORDS = ("Movement Speed", "Rarity", "Light Radius", "Mana Regeneration", "maximum Mana", "Charm",
                 "Flask", "Stun", "Energy Shield Recharge", "Life per enemy killed", "Life per Enemy Hit",
                 "Regenerat", "Recovery", "Thorns")
OTHER_SKILL_WORDS = ("Spell", "Cast Speed", "Projectile", "Damage")  # helps skills other than the measured main skill

WORKS, MINOR, NONE, HURTS = 1.0, 0.2, 0.2, -1.0  # % thresholds


def loss(base, new, side):
    """(defence loss %, damage loss %) when going from base to new. Positive = build got worse."""
    d = [1 - new["player"][f"{t}MaximumHitTaken"] / base["player"][f"{t}MaximumHitTaken"]
         for t in HIT_TYPES if base["player"].get(f"{t}MaximumHitTaken")]
    defence = (max(d) if max(d) > 0 else min(d)) * 100 if d else 0.0
    b, n = base[side].get("CombinedDPS", 0), new[side].get("CombinedDPS", 0)
    damage = (1 - n / b) * 100 if b else 0.0
    return defence, damage


def label(defence, damage, text):
    v = max(defence, damage)
    if v >= WORKS:
        return "works"
    if min(defence, damage) <= HURTS and v < MINOR:
        return "hurts"
    if v >= MINOR:
        return "minor"
    if "Spirit" in text:
        return "surplus"      # you have spare spirit; matters once you reserve more
    if any(w in text for w in OTHER_SKILL_WORDS) and "Attack" not in text:
        return "other skill"  # helps a skill other than the main one, which is all PoB measures here
    return "utility" if any(w in text for w in UTILITY_WORDS) else "no effect"


def analyse(xml):
    root = ET.fromstring(xml)
    side = "minion" if root.find(".//MinionStat") is not None else "player"
    data = engine.item_report(xml)
    base = data["base"]
    report = []
    for it in data["items"]:
        rarity = it["rarity"].title()
        item_def, item_dmg = loss(base, it["unequipped"], side)
        mods = []
        for m in it["mods"]:
            d, g = loss(base, m["result"], side)
            mods.append({"text": m["text"], "kind": m["kind"], "affix": m["affix"],
                         "defence": d, "damage": g, "label": label(d, g, m["text"])})
        report.append(verdict(it["slot"], it["name"].replace(", ", " — "), rarity, item_def, item_dmg, mods,
                              (it["openPrefixes"], it["openSuffixes"])))
    order = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt"]
    report.sort(key=lambda r: order.index(r["slot"]) if r["slot"] in order else 99)
    return report


def verdict(slot, name, rarity, item_def, item_dmg, mods, open_slots):
    works = [m for m in mods if m["label"] in ("works", "minor", "utility", "surplus", "other skill")]
    dead = [m for m in mods if m["label"] in ("no effect", "hurts") and m["kind"] == "explicit"]
    value = max(item_def, item_dmg)
    if rarity == "Unique":
        v = "keep" if value >= 3 else "replace"
        why = ("pulls its weight" if v == "keep" else "gives your build very little") + "; uniques can't be rerolled"
    elif value < 3 and len([m for m in mods if m["label"] == "works"]) <= 1 and not any(
            m["label"] == "other skill" for m in mods):
        v, why = "replace", "gives your build very little; not worth crafting on"
    elif dead:
        v, why = "fix", (f"{len(works)} mod(s) worth keeping, {len(dead)} doing nothing "
                         f"({'; '.join(m['text'] for m in dead)}): reroll those, keep the item")
    else:
        v, why = "keep", "nothing wasted"
    return {"slot": slot, "name": name, "rarity": rarity, "defence": item_def, "damage": item_dmg,
            "verdict": v, "why": why, "mods": mods, "open_prefixes": open_slots[0], "open_suffixes": open_slots[1],
            "would_lose": [m["text"] for m in works]}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    for r in analyse(load_xml(argv[1])):
        print(f"\n{r['slot']}: {r['name']} ({r['rarity']}) → {r['verdict'].upper()} — {r['why']}")
        print(f"   removing it: -{r['defence']:.1f}% survivability, -{r['damage']:.1f}% damage"
              + (f"; open slots: {r['open_prefixes']} prefix, {r['open_suffixes']} suffix" if r["rarity"] == "Rare" else ""))
        for m in r["mods"]:
            tag = f"{m['kind']}{', ' + m['affix'] if m['affix'] else ''}"
            print(f"   [{m['label']:9}] {m['text']}  ({tag}; def {m['defence']:+.1f}%, dmg {m['damage']:+.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
