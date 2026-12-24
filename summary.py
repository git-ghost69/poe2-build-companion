"""Plain-English summary and action list, built from the stats, upgrade priorities and item report."""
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


def narrative(xml, p, m, pr, items, season):
    root = ET.fromstring(xml)
    b = root.find("Build").attrib
    cap = season["resist_cap"]
    asc = b.get("ascendClassName")
    who = f"{asc if asc and asc != 'None' else b.get('className')}, level {b.get('level')}"
    skill = main_skill(root)
    paras = []

    if m:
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


def actions(pr, items):
    """Numbered to-do list: replace weak items, fix items with dead mods, in that order."""
    look_for = ", ".join(r["label"] for r in (pr or {}).get("defence", [])[:3])
    out = []
    for i in (items or []):
        if i["verdict"] == "replace":
            lose = [t for t in i["would_lose"]]
            out.append(f"Replace your {i['slot'].lower()} ({i['name'].split(' — ')[0]}). "
                       + (f"Look for {look_for}. " if look_for else "")
                       + (f"Make sure the new one also covers: {'; '.join(lose)}." if lose else "It gives you nothing you'd miss."))
    for i in (items or []):
        if i["verdict"] == "fix":
            dead = [m for m in i["mods"] if m["label"] in ("no effect", "hurts") and m["kind"] == "explicit"]
            out.append(f"Keep your {i['slot'].lower()} ({i['name'].split(' — ')[0]}) but reroll "
                       + "; ".join(f"{m['text']} ({m['affix'] or 'mod'})" for m in dead) + ".")
    return out
