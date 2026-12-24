#!/usr/bin/env python3
"""Crafting advice for rare items: how to get rid of a mod that does nothing and what you might get instead.

Odds of *removing* a given mod are exact (removal picks uniformly among the mods that can be removed).
What's *useful* is measured: every mod that can roll on the base at its item level was added (middle roll)
in Path of Building and the build recalculated. How *likely* each is, is rough: PoB's data has no real
spawn weights, so every possible mod is treated as equally common.

Currency behaviour (PoE2 1.0; check names in-game if a patch changed them):
  Exalted Orb      adds one random mod (needs an open prefix or suffix)
  Orb of Annulment removes one random mod; Omen of Sinistral / Dextral Annulment limits it to prefixes / suffixes
  Chaos Orb        removes one random mod and adds one random mod
Fractured mods can't be removed; corrupted items can't be changed at all.
"""
import re

MAX_AFFIX = 3  # rares: up to 3 prefixes and 3 suffixes

HELPS = 1.0  # % toughness, damage or minion toughness for a rolled mod to count as useful


def shape(text):
    """Mod text with the numbers taken out, to match an item's mod to its group."""
    return re.sub(r"\(?[\d.]+(?:-[\d.]+)?\)?", "#", text).strip().lower()


def advise(item, raw, base):
    """item: items_report entry; raw: the engine's entry for the same slot; base: the engine's base snapshot."""
    from items_report import loss, minion_loss
    if item["rarity"] != "Rare":
        return None
    if raw.get("corrupted"):
        return {"steps": [{"text": "It's corrupted, so it can't be crafted on. Replace it when a better one drops.",
                           "could_get": []}], "worth_it": False}
    pool = raw.get("canRoll")
    if not pool:
        return None
    have = {shape(m["text"]) for m in item["mods"]}
    sides = {"prefix": [g for g in pool["prefix"] if shape(g["text"]) not in have],
             "suffix": [g for g in pool["suffix"] if shape(g["text"]) not in have]}
    for v in sides.values():
        for g in v:
            r = g.get("result")
            if r:
                d, dmg = loss(base, r)
                g["gain"] = max(-d, -dmg, -minion_loss(base, r))
                g["what"] = max((("tougher", -d), ("damage", -dmg), ("minions tougher", -minion_loss(base, r))),
                                key=lambda x: x[1])[0]
            else:
                g["gain"], g["what"] = 0.0, ""
    useful = {k: sorted((g for g in v if g["gain"] >= HELPS), key=lambda g: -g["gain"]) for k, v in sides.items()}
    explicit = [m for m in item["mods"] if m["kind"] == "explicit"]
    fractured = set(raw.get("fractured") or [])
    count = {k: sum(1 for m in explicit if m["affix"] == k) for k in ("prefix", "suffix")}
    open_ = {k: MAX_AFFIX - count[k] for k in count}
    dead = [m for m in explicit if m["label"] in ("no effect", "hurts", "attribute") and m["text"] not in fractured]

    def odds(k_list):
        n = sum(len(sides[k]) for k in k_list)
        u = sum(len(useful[k]) for k in k_list)
        return (u, n)

    def best(k_list, n=3):
        gs = sorted((g for k in k_list for g in useful[k]), key=lambda g: -g["gain"])[:n]
        return [f"{g['text']} (+{g['gain']:.0f}% {g['what']})" for g in gs]

    steps = []  # each: {"text", "could_get"}
    free = [k for k in ("prefix", "suffix") if open_[k] > 0]
    if free:
        u, n = odds(free)
        steps.append({"text": f"Exalted Orb (no risk): it fills an open {' or '.join(free)} slot. "
                              f"Roughly {u} of {n} possible mods would help" + (f" ({u / n:.0%})." if n else "."),
                      "could_get": best(free)})
    for m in dead:
        side = m["affix"] or "mod"
        same_side = count.get(side, 0) - sum(1 for f in fractured if any(x["text"] == f and x["affix"] == side for x in explicit))
        total = len(explicit) - len(fractured)
        if same_side <= 0 or side not in sides:
            continue
        u, n = odds([side])
        text = (f"To remove {m['text']}: Orb of Annulment with an Omen of "
                f"{'Sinistral' if side == 'prefix' else 'Dextral'} Annulment hits it 1 time in {same_side} "
                f"(plain Annulment: 1 in {total}). Then Exalted Orb: roughly {u} of {n} possible {side}es would help.")
        if u == 0:
            text += " Nothing that can roll there helps, so this isn't worth the currency."
        if m["label"] == "attribute":
            text += " Check that you don't need the attribute for a gem or item requirement first."
        steps.append({"text": text, "could_get": best([side])})
    return {"steps": steps, "worth_it": any(st["could_get"] for st in steps)} if steps else None
