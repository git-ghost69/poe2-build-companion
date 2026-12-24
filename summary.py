"""Plain-English summary and action list, built from the stats, upgrade priorities and item report."""
import re
import xml.etree.ElementTree as ET

ELEMENTS = ("Fire", "Cold", "Lightning")


def main_skill(root):
    """Name of the build's main skill (first gem of the main socket group)."""
    try:
        idx = int(root.find("Build").get("mainSocketGroup", "1"))
        sset = root.find("Skills/SkillSet")
        sset = sset if sset is not None else root.find("Skills")
        groups = [s for s in sset.iter("Skill") if any(g.get("nameSpec") for g in s.iter("Gem"))]
        return next(g.get("nameSpec") for g in groups[idx - 1].iter("Gem") if g.get("nameSpec"))
    except (StopIteration, IndexError, ValueError, AttributeError):
        return "your main skill"


def times_harder(res, cap):
    """How much more elemental damage you take at this resist than at the cap."""
    return (100 - res) / (100 - cap)


def narrative(xml, p, m, pr, items, season, gems=None):
    root = ET.fromstring(xml)
    b = root.find("Build").attrib
    cap = season["resist_cap"]
    asc = b.get("ascendClassName")
    who = f"{asc if asc and asc != 'None' else b.get('className')}, level {b.get('level')}"
    skill = main_skill(root)
    paras = []

    if gems and gems["groups"]:
        top = [g for g in gems["groups"] if g["damage"] >= 5][:4]
        paras.append(f"Your {who}, deals about {gems['total_dps']:,.0f} DPS counting every skill it runs"
                     + (". What each is worth (what you'd lose without it; buffs like offerings boost the others): "
                        + ", ".join(f"{g['skill']} {g['damage']:.0f}%" for g in top) if top else "") + ".")
    elif m:
        paras.append(f"Your {who}, is a minion build: {skill} does most of the killing at about "
                     f"{m.get('CombinedDPS', 0):,.0f} DPS.")
    else:
        paras.append(f"Your {who}, deals about {p.get('CombinedDPS', 0):,.0f} DPS with {skill}.")

    low = [(el, p.get(f"{el}Resist", 0)) for el in ELEMENTS if p.get(f"{el}Resist", 0) < cap]
    if low:
        worst = max(times_harder(r, cap) for _, r in low)
        res_txt = ", ".join(f"{el.lower()} {r:.0f}%" for el, r in low)
        txt = (f"The biggest problem is defence. Your resistances are {res_txt} (the cap is {cap}%), so those "
               f"hits land up to {worst:.1f}× harder than they would at the cap.")
        if pr and pr.get("endgame_resists"):
            e = pr["endgame_resists"]
            txt += (f" At endgame the resist penalty grows to {pr['endgame_penalty']}%, which would leave you at "
                    + ", ".join(f"{el.lower()} {e[el]:.0f}%" for el in ELEMENTS) + ", so fix this before then.")
        paras.append(txt)
    else:
        paras.append(f"Your elemental resistances are capped at {cap}%. Good.")

    if items:
        keep = sorted([i for i in items if i["verdict"] in ("keep", "fix")],
                      key=lambda i: max(i["defence"], i["damage"]), reverse=True)[:3]
        if keep:
            bits = [f"{i['slot'].lower()} ({i['name'].split(' — ')[0]}: "
                    + (f"{i['defence']:.0f}% of your toughness" if i["defence"] >= i["damage"]
                       else f"{i['damage']:.0f}% of your damage") + ")" for i in keep]
            paras.append("What's working: " + "; ".join(bits) + ". Don't replace these.")

    free = p.get("SpiritUnreserved", 0)
    if free >= 30:
        paras.append(f"You have {free:.0f} spirit unused, room for another minion or aura.")
    return paras


def more_narrative(tree, gems):
    """Paragraphs on where the damage comes from and how well the passive points are spent."""
    paras = []
    if gems and gems["groups"]:
        dead = sum(1 for g in gems["groups"] for s in g["supports"] if s["status"] == "dead")
        swaps = [g for g in gems["groups"] if g["swap"]]
        if dead or swaps:
            paras.append(f"{dead} support gem(s) do nothing measurable, and {len(swaps)} skill(s) have a better support "
                         "available. See \u201cSkills and supports\u201d below.")
    if tree:
        if tree["refund"]:
            pts = sum(n["points"] for n in tree["refund"])
            paras.append(f"On the passive tree, about {pts} point(s) do nothing for this build ("
                         + ", ".join(sorted({n["name"] for n in tree["refund"]})) + "). Moving them is cheap value.")
        else:
            paras.append("Every passive point you've spent does something measurable.")
    return paras


def actions(pr, items, tree=None, gems=None):
    """Numbered to-do list, cheapest wins first within each kind: items, then gems, then tree."""
    look_for = ", ".join(r["label"] for r in (pr or {}).get("defence", [])[:3])
    out = []
    for i in (items or []):
        if i["verdict"] == "replace":
            lose = [t for t in i["would_lose"]]
            out.append(f"Replace your {i['slot'].lower()} ({i['name'].split(' — ')[0]}). "
                       + (f"Look for {look_for}. " if look_for else "")
                       + (f"Make sure the new one also covers: {'; '.join(lose)}." if lose else "It gives you nothing you'd miss."))
    for i in (items or []):
        if i["verdict"] == "fix" and i.get("craft") and not i["craft"]["worth_it"]:
            continue  # nothing that can roll there would help: not worth currency
        if i["verdict"] == "fix":
            dead = [m for m in i["mods"] if m["label"] in ("no effect", "hurts", "attribute") and m["kind"] == "explicit"]
            out.append(f"Keep your {i['slot'].lower()} ({i['name'].split(' — ')[0]}) but reroll "
                       + "; ".join(f"{m['text']} ({m['affix'] or 'mod'})" for m in dead) + "."
                       + (" Check your gem and gear attribute requirements before losing the attribute."
                          if any(m["label"] == "attribute" for m in dead) else "")
                       + (" Crafting steps and odds are on its card below." if i.get("craft") else ""))
    for i in (items or []):
        st = next((st for st in (i.get("craft") or {}).get("steps", []) if st["text"].startswith("Exalted Orb")), None)
        if st and st["could_get"] and i["verdict"] != "replace":
            odds = re.search(r"Roughly (\d+) of (\d+)", st["text"])
            out.append(f"Use an Exalted Orb on your {i['slot'].lower()} ({i['name'].split(' — ')[0]}): it has an open slot, "
                       f"so there's no risk, and roughly {odds.group(1)} in {odds.group(2)} results help"
                       f" (best: {st['could_get'][0]}).")
    for g in sorted((gems or {}).get("groups", []), key=lambda g: -(g["swap"] or {}).get("gain", 0)):
        if g["swap"]:
            out.append(f"In {g['skill']}, swap {g['swap']['out']} for {g['swap']['in']} "
                       f"({g['swap']['gain']:+.0f}% total damage).")
    lv = sorted((g for g in (gems or {}).get("groups", []) if g["level"]), key=lambda g: -g["level"]["gain"])
    if lv:
        out.append("Level up gems in this order: " + ", ".join(f"{g['skill']} ({g['level']['gain']:+.0f}% per level)" for g in lv[:4]) + ".")
    if tree and tree["refund"]:
        targets = [c["name"] for c in (tree["best_defence"][:2] + tree["best_damage"][:1]) if c["kind"] != "keystone"]
        out.append(f"Refund {', '.join(sorted({n['name'] for n in tree['refund']}))} on the passive tree"
                   + (f" and put the points toward {', '.join(targets)}." if targets else "."))
    return out
