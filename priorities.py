#!/usr/bin/env python3
"""Rank upgrades for a build by measuring them in Path of Building's engine.

For each candidate upgrade (one good gear roll: +30% cold res, +60 life, ...) it adds the roll to the
build, recalculates with PoB, and ranks by how much tougher (or stronger) the build gets. It also
tests each upgrade again at the endgame resist penalty.

Usage:  python3 priorities.py builds/mybuild.txt
"""
import json
import sys
import xml.etree.ElementTree as ET

import engine
from pob_decode import HERE, load_xml

HIT_TYPES = ("Physical", "Fire", "Cold", "Lightning", "Chaos")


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


def plan(xml, base):
    """The what-if builds to measure, given the build's own engine result.
    Returns (state for finish(), list of build XMLs for the engine)."""
    season = json.loads((HERE / "season.json").read_text())
    root = ET.fromstring(xml)
    is_minion = root.find(".//MinionStat") is not None
    cands = candidates(base["player"], is_minion, season["upgrade_rolls"], season["resist_cap"])
    # Same tests again at the endgame resist penalty, to see what still matters later
    end_xml = engine.with_config(xml, "resistancePenalty", season["endgame_resist_penalty"])
    now_jobs = [xml] + [engine.with_custom_mods(xml, mods) for _, _, mods in cands]
    end_jobs = [end_xml] + [engine.with_custom_mods(end_xml, mods) for _, _, mods in cands]
    state = {"cands": cands, "now": len(now_jobs), "is_minion": is_minion, "season": season}
    return state, now_jobs + end_jobs


def analyse(xml):
    # Recalculate the base too, so before/after come from the same engine run
    state, jobs = plan(xml, engine.calculate([xml])[0])
    return finish(state, engine.calculate(jobs))


def finish(state, results):
    """Rank the upgrades from the engine results of plan()'s builds."""
    cands, n, is_minion, season = state["cands"], state["now"], state["is_minion"], state["season"]
    base, variants = results[0], results[1:n]
    end_base, end_variants = results[n], results[n + 1:]

    ranked = []
    for (cat, label, _), r, er in zip(cands, variants, end_variants):
        if cat == "defence":
            gain = toughness_gain(base["player"], r["player"])
            end_gain = toughness_gain(end_base["player"], er["player"])
            detail = (f"effective HP {base['player']['TotalEHP']:,.0f} → {r['player']['TotalEHP']:,.0f}; "
                      + ", ".join(f"max {t.lower()} hit {base['player'][f'{t}MaximumHitTaken']:,.0f} → "
                                  f"{r['player'][f'{t}MaximumHitTaken']:,.0f}"
                                  for t in HIT_TYPES
                                  if round(r['player'][f'{t}MaximumHitTaken']) != round(base['player'][f'{t}MaximumHitTaken'])))
            what = "tougher"
        else:
            b, n = base["companion"]["dps"], r["companion"]["dps"]
            gain = (n / b - 1) * 100 if b else 0.0
            eb, en = end_base["companion"]["dps"], er["companion"]["dps"]
            end_gain = (en / eb - 1) * 100 if eb else 0.0
            detail = f"total DPS of all your skills {b:,.0f} → {n:,.0f}"
            what = "more damage"
        ranked.append({"category": cat, "label": label, "gain": gain, "endgame_gain": end_gain,
                       "what": what, "detail": detail})
    ranked.sort(key=lambda x: x["gain"], reverse=True)
    defence = [r for r in ranked if r["category"] == "defence"]
    offence = [r for r in ranked if r["category"] == "offence"]
    endgame = {el: end_base["player"].get(f"{el}Resist", 0) for el in ("Fire", "Cold", "Lightning", "Chaos")}
    return {"defence": defence, "offence": offence, "is_minion": is_minion,
            "endgame_resists": endgame, "endgame_penalty": season["endgame_resist_penalty"]}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    if not engine.available():
        print("PoB engine not set up (see README: vendor/ + LuaJIT).")
        return 1
    a = analyse(load_xml(argv[1]))
    for title, rows in (("SURVIVE: one good roll each, measured in PoB", a["defence"]),
                        ("DAMAGE: one good roll each, measured in PoB", a["offence"])):
        print(f"\n{title}\n")
        for i, r in enumerate(rows, 1):
            print(f"{i}. {r['label']}: +{r['gain']:.1f}% {r['what']} now, +{r['endgame_gain']:.1f}% at endgame")
            print(f"   {r['detail']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
