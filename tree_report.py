#!/usr/bin/env python3
"""Passive tree return on investment, measured in Path of Building's engine.

Allocated nodes: each one is removed (with every node that only connects through it) and the build is
recalculated, so a node's value is what you'd lose by refunding it. Unallocated nodes up to 3 points
away are added (with their path) to find the best next points. Value per point = % gained or lost
in toughness or total damage (whichever is bigger), divided by points spent.

Usage:  python3 tree_report.py builds/mybuild.txt
"""
import sys

import engine
from items_report import label, loss, minion_loss
from pob_decode import load_xml

LOW = 0.5  # % per point: below this a node is barely pulling its weight


def kind(node):
    stats = " ".join(node["stats"])
    if node["type"] == "Keystone":
        return "keystone"
    if "Grants Skill" in stats:
        return "grants skill"
    if node["type"] == "Normal" and all(s.split(" to ")[-1] in ("Strength", "Dexterity", "Intelligence")
                                        for s in node["stats"]) and node["stats"]:
        return "attribute"
    return node["type"].lower()


def analyse(xml, data=None):
    data = data or engine.full_report(xml)
    base = data["base"]
    allocated, candidates = [], []
    for n in data["tree"]["allocated"]:
        d, g = loss(base, n["result"])
        mn = minion_loss(base, n["result"])
        text = "; ".join(n["stats"])
        allocated.append({**n, "kind": kind(n), "defence": d, "damage": g, "minion": mn, "value": max(d, g, mn),
                          "per_point": max(d, g, mn) / n["points"], "label": label(d, g, text, mn)})
    for n in data["tree"]["candidates"]:
        d, g = loss(base, n["result"])
        d, g, mn = -d, -g, -minion_loss(base, n["result"])  # adding: a "loss" below zero is a gain
        candidates.append({**n, "kind": kind(n), "defence": d, "damage": g, "minion": mn, "value": max(d, g, mn),
                           "per_point": max(d, g, mn) / n["points"]})

    refund, explain = [], []
    for n in sorted(allocated, key=lambda n: n["per_point"]):
        if n["per_point"] >= LOW:
            continue
        if n["kind"] == "grants skill":
            explain.append((n, "grants a skill; PoB can't measure it by removing the node"))
        elif n.get("ascendancy"):
            explain.append((n, "ascendancy point; can't be moved to the main tree"))
        elif n["kind"] == "attribute":
            explain.append((n, "attribute/pathing node; only refund if your gear and gems still meet requirements"))
        elif n["label"] in ("minion survival", "utility", "surplus"):
            explain.append((n, {"minion survival": "minion effect PoB doesn't score (revive speed, minions other than your main one)",
                                "utility": "quality-of-life effect PoB doesn't score",
                                "surplus": "spirit you aren't using yet"}[n["label"]]))
        else:
            refund.append(n)
    best = sorted((c for c in candidates if c["value"] >= 1), key=lambda c: c["per_point"], reverse=True)
    top = lambda c: max(("defence", "damage", "minion"), key=lambda k: c[k])
    best_def = [c for c in best if top(c) == "defence"][:6]
    best_dmg = [c for c in best if top(c) == "damage"][:6]
    best_min = [c for c in best if top(c) == "minion"][:6]
    spent = sum(1 for _ in allocated)
    return {"allocated": allocated, "refund": refund, "explain": explain, "best_defence": best_def,
            "best_damage": best_dmg, "best_minion": best_min, "spent": spent,
            "wasted_points": sum(1 for n in refund if n["points"] == 1) + sum(n["points"] for n in refund if n["points"] > 1)}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    t = analyse(load_xml(argv[1]))
    print("Points doing little or nothing (refund candidates):")
    for n in t["refund"]:
        print(f"  {n['name']} ({n['points']} pt) {n['per_point']:.2f}%/pt — {'; '.join(n['stats'])}")
    print("\nLow value but explained:")
    for n, why in t["explain"]:
        print(f"  {n['name']} — {why}")
    for title, rows in (("Best next points for toughness", t["best_defence"]), ("Best next points for damage", t["best_damage"]),
                        ("Best next points for minion toughness", t["best_minion"])):
        print(f"\n{title}:")
        for c in rows:
            print(f"  {c['name']} ({c['points']} pt, {c['kind']}) +{c['value']:.1f}% = {c['per_point']:.1f}%/pt — {'; '.join(c['stats'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
