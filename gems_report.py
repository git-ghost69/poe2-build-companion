#!/usr/bin/env python3
"""Skill and support gem value, measured in Path of Building's engine.

For each skill group on your active weapon set: what the whole skill is worth (disable it), what each
support is worth (disable it), what one more gem level is worth, and which unused support would do
better in the weakest support's socket. Damage = total DPS of every skill you run, so minions,
totems, traps, offerings and banners all count.

Usage:  python3 gems_report.py builds/mybuild.txt
"""
import sys

import engine
from items_report import loss, minion_loss
from pob_decode import load_xml

DEAD = 0.2      # % : a support below this adds nothing PoB can measure
SWAP_MIN = 2.0  # % : a swap must beat the current support by this much to be suggested
LEVEL_MIN = 2.0  # % : a level-up worth mentioning
# Supports whose benefit PoB doesn't score (it assumes full uptime/coverage, or the effect is survival/utility)
UNSCORED = ("Duration", "Magnified Area", "Conservation", "Sacrificial Lamb", "Last Gasp", "Fortress",
            "Profanity", "Splash")


def analyse(xml, data=None):
    data = data or engine.full_report(xml)
    base = data["base"]
    triggered = set(data.get("triggered", []))
    groups = []
    for g in data["gems"]:
        gd, gg = loss(base, g["disabled"])
        supports = []
        for s in g["supports"]:
            d, dmg = loss(base, s["result"])
            mn = minion_loss(base, s["result"])
            d = max(d, mn)  # a support that keeps your minions alive counts as defence
            if s["name"] in triggered:
                status = "triggered"
            elif max(d, dmg) < DEAD and any(w in s["name"] for w in UNSCORED):
                status = "unscored"
            elif max(d, dmg) < DEAD:
                status = "dead"
            else:
                status = "works"
            supports.append({"name": s["name"], "defence": d, "damage": dmg, "minion": mn, "status": status})
        swap_options = []
        if g.get("swaps"):
            worst = next(s for s in g["supports"] if s["index"] == g["swapSlot"])
            current = base["dps"]
            for opt in sorted(g["swaps"], key=lambda s: -s["dps"]):
                gain = (opt["dps"] / current - 1) * 100 if current else 0
                if gain >= SWAP_MIN:
                    swap_options.append({"out": worst["name"], "in": opt["name"], "gain": gain})
        level = None
        if g.get("levelUp"):
            lg = -loss(base, g["levelUp"]["result"])[1]
            if lg >= LEVEL_MIN:
                level = {"from": g["levelUp"]["from"], "gain": lg}
        groups.append({"skill": g["active"], "label": g["label"], "defence": gd, "damage": gg,
                       "worth": max(gd, gg), "supports": supports, "swap": None, "level": level,
                       "_options": swap_options})
    # Each suggested support only once, in the group where it gains most (a curse or penetration
    # support helps everything, so it would otherwise top every group's list)
    offers = sorted(((o["gain"], i, o) for i, g in enumerate(groups) for o in g["_options"]), key=lambda x: -x[0])
    used = set()
    for gain, i, o in offers:
        if groups[i]["swap"] is None and o["in"] not in used:
            groups[i]["swap"] = o
            used.add(o["in"])
    for g in groups:
        del g["_options"]
    groups.sort(key=lambda g: -g["worth"])
    return {"groups": groups, "triggered": sorted(triggered), "total_dps": base["dps"]}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    r = analyse(load_xml(argv[1]))
    print(f"Total DPS across all skills: {r['total_dps']:,.0f}  (not counted: {', '.join(r['triggered']) or 'none'})")
    for g in r["groups"]:
        print(f"\n{g['skill']}: worth {g['damage']:.1f}% of your damage, {g['defence']:.1f}% toughness")
        for s in g["supports"]:
            print(f"   [{s['status']:9}] {s['name']}  dmg {s['damage']:+.1f}%")
        if g["swap"]:
            print(f"   → swap {g['swap']['out']} for {g['swap']['in']}: +{g['swap']['gain']:.1f}% total damage")
        if g["level"]:
            print(f"   → one more gem level: +{g['level']['gain']:.1f}% total damage")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
