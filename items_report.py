#!/usr/bin/env python3
"""Per-item and per-mod value, measured in Path of Building's engine.

For every equipped item (active weapon set, armour, jewellery) it removes each mod in turn, and then
the whole item, recalculates with PoB, and measures what the build loses. That gives each mod a
label (works / minor / no effect / hurts / utility) and each item a verdict (keep / fix / replace).

Usage:  python3 items_report.py builds/mybuild.txt
"""
import re
import sys

import engine
from pob_decode import load_xml

HIT_TYPES = ("Physical", "Fire", "Cold", "Lightning", "Chaos")
UTILITY_WORDS = ("Movement Speed", "Rarity", "Light Radius", "Mana Regeneration", "maximum Mana", "Charm",
                 "Flask", "Stun", "Energy Shield Recharge", "Life per enemy killed", "Life per Enemy Hit",
                 "Regenerat", "Recovery", "Thorns")
OTHER_SKILL_WORDS = ("Spell", "Cast Speed", "Projectile", "Damage")  # helps skills other than the measured main skill

WORKS, MINOR, NONE, HURTS = 1.0, 0.2, 0.2, -1.0  # % thresholds


def loss(base, new):
    """(defence loss %, damage loss %) going from base to new (engine snapshots). Positive = worse.

    Defence: the hit type that changes most. Damage: total DPS of every skill the build runs."""
    d = [1 - new["hits"][k] / base["hits"][k] for k in base["hits"] if base["hits"].get(k)]
    defence = (max(d) if max(d) > 0 else min(d)) * 100 if d else 0.0
    damage = (1 - new["dps"] / base["dps"]) * 100 if base["dps"] else 0.0
    return defence, damage


def minion_loss(base, new):
    """Minion toughness loss % (main minion's biggest survivable hit, type that changes most)."""
    b, n = base.get("minionHits") or {}, new.get("minionHits") or {}
    d = [1 - n[k] / b[k] for k in b if b.get(k) and n.get(k)]
    return (max(d) if max(d) > 0 else min(d)) * 100 if d else 0.0


def label(defence, damage, text, minion=0.0):
    v = max(defence, damage)
    if v >= WORKS:
        return "works"
    if minion >= WORKS:
        return "minion tough"  # measured: your minions survive bigger hits
    if min(defence, damage) <= HURTS and v < MINOR:
        return "hurts"
    if v >= MINOR:
        return "minor"
    if text.startswith(("Minions have", "Minions Revive", "Minions gain")) and any(
            w in text for w in ("Resist", "Life", "Revive", "Armour", "Evasion", "Energy Shield", "Block")):
        return "minion survival"  # keeps minions alive; PoB's numbers here only track your own survival
    if "Spirit" in text:
        return "surplus"      # you have spare spirit; matters once you reserve more
    if any(w in text for w in OTHER_SKILL_WORDS) and "Attack" not in text:
        return "other skill"  # damage for skills you don't use (yet)
    if re.fullmatch(r"\+\d+ to (Strength|Dexterity|Intelligence|all Attributes)", text):
        return "attribute"  # no damage/defence, but may be holding up a gem or gear requirement
    return "utility" if any(w in text for w in UTILITY_WORDS) else "no effect"


def analyse(xml, data=None):
    """data: engine.full_report(xml) if already run (it also has the tree and gem results)."""
    data = data or engine.full_report(xml)
    base = data["base"]
    report = []
    for it in data["items"]:
        rarity = it["rarity"].title()
        item_def, item_dmg = loss(base, it["unequipped"])
        item_min = minion_loss(base, it["unequipped"])
        mods = []
        for m in it["mods"]:
            d, g = loss(base, m["result"])
            mn = minion_loss(base, m["result"])
            mods.append({"text": m["text"], "kind": m["kind"], "affix": m["affix"],
                         "defence": d, "damage": g, "minion": mn, "label": label(d, g, m["text"], mn)})
        r = verdict(it["slot"], it["name"].replace(", ", " — "), rarity, item_def, item_dmg, mods,
                    (it["openPrefixes"], it["openSuffixes"]), item_min)
        report.append(r)
    order = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt"]
    report.sort(key=lambda r: order.index(r["slot"]) if r["slot"] in order else 99)
    return report


def verdict(slot, name, rarity, item_def, item_dmg, mods, open_slots, item_min=0.0):
    works = [m for m in mods if m["label"] in ("works", "minor", "utility", "surplus", "other skill",
                                                "minion survival", "minion tough")]
    dead = [m for m in mods if m["label"] in ("no effect", "hurts", "attribute") and m["kind"] == "explicit"]
    value = max(item_def, item_dmg, item_min)
    if rarity == "Unique":
        v = "keep" if value >= 3 else "replace"
        why = ("pulls its weight" if v == "keep" else "gives your build very little") + "; uniques can't be rerolled"
    elif value < 3 and len([m for m in mods if m["label"] in ("works", "minion tough")]) <= 1 and not any(
            m["label"] == "other skill" for m in mods):
        v, why = "replace", "gives your build very little; not worth crafting on"
    elif dead:
        v, why = "fix", (f"{len(works)} mod(s) worth keeping, {len(dead)} doing nothing "
                         f"({'; '.join(m['text'] for m in dead)}): reroll those, keep the item")
    else:
        v, why = "keep", "nothing wasted"
    return {"slot": slot, "name": name, "rarity": rarity, "defence": item_def, "damage": item_dmg, "minion": item_min,
            "verdict": v, "why": why, "mods": mods, "open_prefixes": open_slots[0], "open_suffixes": open_slots[1],
            "would_lose": [m["text"] for m in works]}


def upgrade_rule(item, priorities):
    """How to recognise a better item for this slot: what it must keep, what makes it better, what to ignore."""
    keep = [m["text"] for m in item["mods"] if m["label"] in ("works", "minor", "minion tough")]
    ignore = [m["text"] for m in item["mods"] if m["label"] in ("no effect", "hurts", "other skill")]
    short = lambda label: re.sub(r"^\+?\d+%? ", "", label).replace("resistance", "res").replace("maximum ", "")
    wanted = [short(r["label"]) for r in (priorities or {}).get("defence", [])[:3] if r["gain"] >= 3]
    wanted += [short(r["label"]) for r in (priorities or {}).get("offence", [])[:1] if r["gain"] >= 3]
    lost = max(item["defence"], item["damage"])
    worth = (f"Worth {item['defence']:.0f}% of your toughness, {item['damage']:.0f}% of your damage"
             + (f", {item['minion']:.0f}% of your minions' toughness" if item.get("minion", 0) >= 1 else "") + "."
             if max(lost, item.get("minion", 0)) >= 1 else "Adds almost nothing right now.")
    return {"keep": keep, "wanted": wanted, "ignore": ignore, "worth": worth, "easy": item["verdict"] == "replace"}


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
