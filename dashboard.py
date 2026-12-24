#!/usr/bin/env python3
"""Build a one-page HTML dashboard from a Path of Building (PoE2) export.

Usage:
  python3 dashboard.py builds/mybuild.txt          # writes builds/mybuild.html
  python3 dashboard.py builds/mybuild.txt --open   # ...and opens it in the browser
"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

from concurrent.futures import ThreadPoolExecutor

import crafting
import engine
import gems_report
import items_report
import priorities
import summary
import tree_report
from pob_decode import HERE, checks, fmt, load_xml, parse_item, stats

DEF_WORDS = ("maximum Life", "maximum Energy Shield", "Resistance", "all Elemental")
ARMOUR_SLOTS = ("Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Ring 3", "Belt")


def analyse_all(xml, on_partial=None):
    """Upgrade priorities plus the item, tree and gem analysis in PoB's engine (~1 min in all).

    Items and priorities come first (~15 s); if on_partial is given it gets that result before the
    passive tree and gems are measured. Two engine processes at a time keeps memory use near 2 GB."""
    with ThreadPoolExecutor(2) as pool:
        pr = pool.submit(priorities.analyse, xml)
        part = pool.submit(engine.full_report, xml, "items")
        result = finish_items(xml, pr.result(), part.result())
    if on_partial:
        on_partial(result)
    with ThreadPoolExecutor(2) as pool:  # ~0.8 GB each; phase one has finished, so memory is free again
        tree = pool.submit(engine.full_report, xml, "tree")
        gems = pool.submit(engine.full_report, xml, "gems")
        return finish_rest(result, xml, tree.result(), gems.result())


def finish_items(xml, pr, data):
    """Items, upgrade rules and crafting, from the priorities and the engine's 'items' report."""
    items = items_report.analyse(xml, data)
    raw = {i["slot"]: i for i in data["items"]}
    for it in items:
        it["rule"] = items_report.upgrade_rule(it, pr)
        it["craft"] = crafting.advise(it, raw.get(it["slot"], {}), data["base"])
    return {"priorities": pr, "items": items}


def finish_rest(result, xml, tree_data, gems_data):
    """Adds the passive tree and gem advice from the engine's 'tree' and 'gems' reports."""
    result["tree"] = tree_report.analyse(xml, tree_data)
    result["gems"] = gems_report.analyse(xml, gems_data)
    return result


MOD_LABELS = {  # label -> (text shown, chip style)
    "works": ("helps", "good"), "minor": ("small help", "neutral"), "no effect": ("does nothing", "warning"),
    "hurts": ("hurts", "critical"), "utility": ("utility, not measured", "neutral"),
    "surplus": ("spare spirit", "neutral"), "other skill": ("for skills you don't use", "warning"),
    "minion survival": ("keeps minions alive", "neutral"), "attribute": ("only for requirements", "warning"),
    "minion tough": ("minions survive more", "good"),
}
SUPPORT_STATUS = {"works": ("helps", "good"), "dead": ("does nothing", "warning"),
                  "unscored": ("not scored by PoB", "neutral"), "triggered": ("own damage, not counted", "neutral")}
VERDICTS = {"keep": ("Keep", "good", "✓"), "fix": ("Fix", "warning", "!"), "replace": ("Replace", "critical", "✕")}


def compact(n):
    n = float(n)
    if abs(n) >= 10_000:
        return f"{n / 1000:.1f}K"
    return fmt(n)


def tile(label, value, sub=""):
    return (f'<div class="tile"><div class="t-label">{escape(label)}</div>'
            f'<div class="t-value">{escape(value)}</div>'
            f'{f"<div class=t-sub>{escape(sub)}</div>" if sub else ""}</div>')


def status_for(value, cap):
    if value >= cap:
        return "good", "✓", "capped"
    if value >= cap - 25:
        return "warning", "!", f"{fmt(cap - value)}% short"
    return "critical", "✕", f"{fmt(cap - value)}% short"


def resist_row(name, value, cap, scale_max):
    st, icon, note = status_for(value, cap) if name != "Chaos" else (
        ("good", "✓", "not negative") if value >= 0 else ("critical", "✕", "negative"))
    width = max(0.0, min(value, scale_max)) / scale_max * 100
    cap_pos = cap / scale_max * 100
    tip = f"{name} resistance {fmt(value)}% (cap {cap}%) — {note}"
    return (f'<div class="meter-row" title="{escape(tip)}" tabindex="0">'
            f'<div class="m-name">{name}</div>'
            f'<div class="m-track"><div class="m-fill {st}" style="width:{width:.1f}%"></div>'
            f'<div class="m-cap" style="left:{cap_pos:.1f}%"></div></div>'
            f'<div class="m-fig"><span class="badge {st}">{icon}</span> {fmt(value)}% '
            f'<span class="muted">{escape(note)}</span></div></div>')


def spirit_meter(total, free):
    used = total - free
    pct = used / total * 100 if total else 0
    st = "critical" if free < 0 else "accent"
    return (f'<div class="tile wide" title="Spirit: {fmt(used)} reserved of {fmt(total)}, {fmt(free)} free" tabindex="0">'
            f'<div class="t-label">Spirit</div><div class="t-value">{fmt(free)} <span class="muted small">free of {fmt(total)}</span></div>'
            f'<div class="m-track thin"><div class="m-fill {st}" style="width:{min(pct, 100):.1f}%"></div></div>'
            f'<div class="t-sub">{fmt(used)} reserved</div></div>')


def priorities_html(pr):
    """Upgrade priorities section (from priorities.analyse)."""
    if pr is None:
        return ""
    top = max([r["gain"] for r in pr["defence"] + pr["offence"]] + [1])  # one scale for both panels

    def bars(rows):
        return "".join(
            f'<div class="meter-row" title="{escape(r["detail"])}" tabindex="0">'
            f'<div class="m-name wide-name">{escape(r["label"])}</div>'
            f'<div class="m-track"><div class="m-fill accent" style="width:{max(r["gain"], 0) / top * 100:.1f}%"></div></div>'
            f'<div class="m-fig">+{r["gain"]:.1f}% {escape(r["what"])}'
            f'<div class="muted small">endgame: +{r["endgame_gain"]:.1f}%</div></div></div>' for r in rows)

    return (f'<div class="two"><div class="panel"><b>Survive</b> <span class="muted small">one good roll each, measured in PoB</span>'
            f'{bars(pr["defence"])}</div>'
            f'<div class="panel"><b>Damage</b> <span class="muted small">one good roll each, measured in PoB</span>'
            f'{bars(pr["offence"])}</div></div>'
            f'<div class="legend">"Tougher" = biggest hit you can survive, for the damage type it helps most. "Endgame" = same test at the endgame resist penalty. Hover a row for exact numbers.</div>')


def item_cards(items):
    cards = []
    for it in items:
        word, style, icon = VERDICTS[it["verdict"]]
        mods = "".join(
            f'<li><span class="chip {MOD_LABELS[m["label"]][1]}">{MOD_LABELS[m["label"]][0]}</span> {escape(m["text"])}'
            + (f' <span class="muted small">{m["affix"]}</span>' if m["affix"] else "") + "</li>"
            for m in it["mods"])
        lose = ""
        if it["verdict"] == "replace" and it["would_lose"]:
            lose = ('<div class="small lose"><b>If you replace it, you lose:</b> '
                    + escape("; ".join(it["would_lose"])) + "</div>")
        opens = ""
        if it["rarity"] == "Rare" and (it["open_prefixes"] or it["open_suffixes"]):
            opens = (f'<div class="small muted">Open slots: {it["open_prefixes"]} prefix, '
                     f'{it["open_suffixes"]} suffix (room to add a mod)</div>')
        rule = it.get("rule")
        if rule:
            wanted = ", ".join(rule["wanted"]) or "stats from the upgrade priorities"
            if rule["easy"]:
                when = f"any {it['slot'].lower().rstrip(' 12')} with {wanted} is already better."
            elif rule["keep"]:
                when = (f"a new one has <b>{escape('; '.join(rule['keep']))}</b> (or you've covered them elsewhere) "
                        f"<b>plus</b> any of: {escape(wanted)}.")
            else:
                when = f"a new one has any of: {escape(wanted)}."
            ignore = (f'<div class="muted">Don\'t pay extra for: {escape("; ".join(rule["ignore"]))}</div>'
                      if rule["ignore"] else "")
            lose += (f'<div class="small rule"><b>Upgrade when</b> {when if not rule["easy"] else escape(when)} '
                     f'<span class="muted">{escape(rule["worth"])}</span>{ignore}</div>')
        if it.get("craft"):
            steps = "".join(
                f'<li>{escape(st["text"])}'
                + (f'<div class="muted">Best you could hit: {escape("; ".join(st["could_get"]))}</div>' if st["could_get"] else "")
                + '</li>' for st in it["craft"]["steps"])
            lose += f'<div class="small rule craft"><b>Crafting</b><ul>{steps}</ul></div>'
        cards.append(
            f'<div class="card"><div class="c-head"><span class="slot">{escape(it["slot"])}</span>'
            f'<span class="verdict {style}"><span class="badge {style}">{icon}</span> {word}</span></div>'
            f'<b>{escape(it["name"])}</b> <span class="muted small">{escape(it["rarity"])}</span>'
            f'<div class="small">{escape(it["why"][0].upper() + it["why"][1:])}.</div>'
            f'<div class="small muted">Without it: −{max(it["defence"], 0):.1f}% toughness, '
            f'−{max(it["damage"], 0):.1f}% damage'
            + (f', −{it["minion"]:.1f}% minion toughness' if it.get("minion", 0) >= 0.2 else "")
            + f'</div>{opens}<ul class="mods">{mods}</ul>{lose}</div>')
    return "".join(cards)


def pct(x):
    return f"{x:+.1f}%"


def node_li(n, extra=""):
    return (f'<li><b>{escape(n["name"])}</b> <span class="muted small">{n["points"]} pt'
            f'{", " + n["kind"] if n["kind"] in ("keystone", "notable") else ""}</span>{extra}'
            f'<div class="small muted">{escape("; ".join(n["stats"]))}</div></li>')


def tree_html(t):
    refund = "".join(node_li(n, f' <span class="chip warning">does nothing</span>') for n in t["refund"]) \
        or '<li class="muted">None: every point you spent does something.</li>'
    explain = "".join(node_li(n, f' <span class="chip neutral">{escape(why)}</span>') for n, why in t["explain"])
    def best(rows, key, word):
        out = []
        for c in rows:
            per = f" ({c[key] / c['points']:.1f}%/pt)" if c["points"] > 1 else ""
            warn = (' <span class="chip warning">keystone: changes how your build works, read it first</span>'
                    if c["kind"] == "keystone" else "")
            out.append(node_li(c, f' <span class="chip good">{c[key]:+.1f}% {word}{per}</span>{warn}'))
        return "".join(out) or '<li class="muted">Nothing within 3 points.</li>'
    return (f'<div class="cards two"><div class="card"><b>Points doing nothing</b>'
            f'<div class="legend">Removed in PoB with everything hanging off it: no change to toughness or total damage. Refund these first.</div>'
            f'<ul class="nodes">{refund}</ul></div>'
            f'<div class="card"><b>Best next points (within 3 points of your tree)</b>'
            f'<div class="legend">Toughness</div><ul class="nodes">{best(t["best_defence"], "defence", "tougher")}</ul>'
            f'<div class="legend">Damage</div><ul class="nodes">{best(t["best_damage"], "damage", "damage")}</ul>'
            + (f'<div class="legend">Minion toughness</div><ul class="nodes">{best(t["best_minion"], "minion", "minions tougher")}</ul>'
               if t.get("best_minion") else "") + '</div></div>'
            f'<details class="inner"><summary>Low value but kept for a reason ({len(t["explain"])})</summary>'
            f'<ul class="nodes">{explain}</ul></details>')


def gems_html(g):
    cards = []
    for x in g["groups"]:
        sups = []
        for s in x["supports"]:
            text, style = SUPPORT_STATUS[s["status"]]
            amount = ""
            if s["status"] == "works":
                bits = [f'{s["damage"]:.1f}% damage'] if s["damage"] >= 0.2 else []
                bits += [f'{s["minion"]:.1f}% minion toughness'] if s.get("minion", 0) >= 0.2 else []
                amount = f' <span class="small">({", ".join(bits) or "small"})</span>'

            sups.append(f'<li><span class="chip {style}">{text}</span> {escape(s["name"])}{amount}</li>')
        sups = "".join(sups) or '<li class="muted">no supports</li>'
        tips = ""
        if x["swap"]:
            tips += (f'<div class="small rule"><b>Swap</b> {escape(x["swap"]["out"])} → <b>{escape(x["swap"]["in"])}</b>: '
                     f'{x["swap"]["gain"]:+.1f}% total damage</div>')
        if x["level"]:
            tips += (f'<div class="small rule"><b>Level it up</b> (now {x["level"]["from"]}): '
                     f'{x["level"]["gain"]:+.1f}% total damage per level</div>')
        worth = (f'worth {x["damage"]:.0f}% of your damage' if x["worth"] >= 0.5
                 else "no measured damage or toughness (fine if it's utility: curses, triggers, movement)")
        cards.append(f'<div class="card"><div class="c-head"><b>{escape(x["skill"])}</b></div>'
                     f'<div class="small muted">{worth}</div><ul class="mods">{sups}</ul>{tips}</div>')
    note = (f'Total damage across all skills: {g["total_dps"]:,.0f} DPS.'
            + (f' Not counted: {", ".join(g["triggered"])} (triggered damage PoB assumes happens nonstop).' if g["triggered"] else ""))
    return f'<div class="legend">{escape(note)}</div><div class="cards" style="margin-top:8px">{"".join(cards)}</div>'


def build_page(xml, live_note="", analysis=None):
    root = ET.fromstring(xml)
    season = json.loads((HERE / "season.json").read_text())
    b = root.find("Build").attrib
    p, m = stats(root, "PlayerStat"), stats(root, "MinionStat")
    cap = season["resist_cap"]
    asc = b.get("ascendClassName")
    title = f"{b.get('className')}{' · ' + asc if asc and asc != 'None' else ''} — level {b.get('level')}"
    pen = root.find(".//Input[@name='resistancePenalty']")
    pen_txt = f"{pen.get('number')}%" if pen is not None else "PoB default"
    tree = root.find(".//Spec/URL")
    tree_url = tree.text.strip() if tree is not None and tree.text else ""

    # Warnings
    flags = checks(b, p, m, season)
    flag_html = "".join(f'<li><span class="badge critical">!</span> {escape(f)}</li>' for f in flags) \
        or '<li><span class="badge good">✓</span> No automatic warnings</li>'

    # Headline tiles
    tiles = [tile("Life", compact(p.get("Life", 0))),
             tile("Energy shield", compact(p.get("EnergyShield", 0))),
             tile("Mana", compact(p.get("Mana", 0))),
             spirit_meter(p.get("Spirit", 0), p.get("SpiritUnreserved", 0)),
             tile("Effective HP", compact(p.get("TotalEHP", 0))),
             tile("Armour", compact(p.get("Armour", 0))),
             tile("Evasion", compact(p.get("Evasion", 0)))]
    if m:
        tiles.append(tile("Main minion DPS", compact(m.get("CombinedDPS", 0)),
                          f"{compact(m.get('Life', 0))} minion life"))
    else:
        tiles.append(tile("Main skill DPS", compact(p.get("CombinedDPS", 0))))

    # Resists
    scale = cap + 15
    res_rows = "".join(resist_row(n, p.get(f"{n}Resist", 0), cap, scale) for n in ("Fire", "Cold", "Lightning", "Chaos"))
    hits = "".join(tile(f"Max {k.lower()} hit", compact(p.get(f"{k}MaximumHitTaken", 0)))
                   for k in ("Physical", "Fire", "Cold", "Lightning", "Chaos") if f"{k}MaximumHitTaken" in p)

    # Skills
    skill_cards = []
    sset = root.find("Skills/SkillSet") if root.find("Skills/SkillSet") is not None else root.find("Skills")
    for sk in sset.iter("Skill"):
        gems = [g for g in sk.iter("Gem") if g.get("nameSpec")]
        if not gems:
            continue
        main, sup = gems[0], gems[1:]
        src = sk.get("slot") or (sk.get("source") or "").split(":")[0] or "socketed"
        q = main.get("quality")
        sups = "".join(f"<li>{escape(g.get('nameSpec'))}</li>" for g in sup) or '<li class="muted">no supports</li>'
        skill_cards.append(
            f'<div class="card"><div class="c-head"><b>{escape(main.get("nameSpec"))}</b>'
            f'<span class="muted small">level {main.get("level")}{", " + q + "% quality" if q not in (None, "0") else ""}</span></div>'
            f'<div class="muted small">from {escape(src)}</div><ul class="sups">{sups}</ul></div>')

    # Gear
    items = {i.get("id"): i for i in root.iter("Item")}
    gear_cards = []
    iset = root.find("Items/ItemSet")
    for slot in (iset.iter("Slot") if iset is not None else []):
        it = items.get(slot.get("itemId"))
        if it is None:
            continue
        rarity, name, base, mods = parse_item(it.text or "")
        sname = slot.get("name")
        def_mods = [x for x in mods if any(w in x for w in DEF_WORDS) and not x.startswith(("Minions", "Allies"))]
        note = ""
        if sname in ARMOUR_SLOTS and not any("Resistance" in x for x in mods):
            note = '<div class="slot-note"><span class="badge warning">!</span> no resistances</div>'
        mod_li = "".join(f'<li class="{"def" if x in def_mods else ""}">{escape(x)}</li>' for x in mods)
        base_txt = " · ".join(escape(x) for x in base if not x.startswith(("Rune", "Sockets")))
        gear_cards.append(
            f'<div class="card"><div class="c-head"><span class="slot">{escape(sname)}</span>'
            f'<span class="rarity r-{rarity.lower()}">{escape(rarity)}</span></div>'
            f'<b>{escape(name)}</b><div class="muted small">{base_txt}</div>{note}<ul class="mods">{mod_li}</ul></div>')

    pending = isinstance(analysis, str)
    a = analysis if isinstance(analysis, dict) else {}
    pr, items = a.get("priorities"), a.get("items")
    paras = summary.narrative(xml, p, m, pr, items, season, a.get("gems"))
    tree_r, gems_r = a.get("tree"), a.get("gems")
    paras += summary.more_narrative(tree_r, gems_r)
    story = "".join(f"<p>{escape(t)}</p>" for t in paras)
    todo = summary.actions(pr, items, tree_r, gems_r)
    if todo:
        todo_html = '<ol class="acts">' + "".join(f"<li>{escape(t)}</li>" for t in todo) + "</ol>"
    elif pending:
        todo_html = f'<p class="muted">{escape(analysis)}</p>'
    elif items is not None:
        todo_html = "<p>Nothing urgent: every item is pulling its weight.</p>"
    else:
        todo_html = '<p class="muted">Set up the PoB engine (see README) to get item-by-item advice.</p>'
    analysed = {i["slot"] for i in items} if items else set()
    detail = ""
    if items:
        detail += (f'<details open><summary>Item by item: keep, fix or replace</summary>'
                   f'<div class="legend">Each mod was removed in PoB and the build recalculated. Crafting: every mod that can roll on the item was added in PoB to see what helps; the odds of rolling it are rough because the game\'s real mod weights aren\'t public. "Does nothing" = '
                   f'no change to toughness or total damage of all your skills.</div>'
                   f'<div class="cards" style="margin-top:8px">{item_cards(items)}</div></details>')
    if a.get("pending"):
        detail += f'<p class="muted">{escape(a["pending"])}</p>'
    if gems_r:
        detail += (f'<details open><summary>Skills and supports: what each is worth, what to swap</summary>'
                   f'{gems_html(gems_r)}</details>')
    if tree_r:
        detail += (f'<details open><summary>Passive tree: wasted points and best next points</summary>'
                   f'{tree_html(tree_r)}</details>')
    if pr:
        detail += (f'<details open><summary>Upgrade priorities: what one good roll is worth</summary>'
                   f'{priorities_html(pr)}</details>')

    tree_link = f'<a href="{escape(tree_url)}" target="_blank" rel="noopener">Open passive tree ↗</a>' if tree_url else ""
    return TEMPLATE.format(
        title=escape(title), penalty=escape(pen_txt), season=escape(season["season"]), cap=cap,
        flags=flag_html, tiles="".join(tiles), resists=res_rows, hits=hits,
        skills="".join(skill_cards), gear="".join(gear_cards), tree_link=tree_link,
        story=story, todo=todo_html, detail=detail,
        live=(LIVE_JS if live_note else ""),
        live_note=(f'<div class="live small">● {escape(live_note)}</div>' if live_note else ""))


# Live pages reload themselves when the dashboard changes, keeping which sections are open.
# Served (phone): polls /version and reloads only on change. Opened as a file: reloads every 3 s.
LIVE_JS = """<script>
(function () {
  var KEY = "poe2-open";
  function sections() { return Array.prototype.slice.call(document.querySelectorAll("details")); }
  function name(d) { var s = d.querySelector("summary"); return s ? s.textContent.trim() : ""; }
  try {
    var open = JSON.parse(sessionStorage.getItem(KEY) || "null");
    if (open) sections().forEach(function (d) { if (name(d) in open) d.open = open[name(d)]; });
  } catch (e) {}
  function reload() {
    var open = {};
    sections().forEach(function (d) { open[name(d)] = d.open; });
    sessionStorage.setItem(KEY, JSON.stringify(open));
    location.reload();
  }
  if (location.protocol.indexOf("http") === 0) {
    var seen = null;
    setInterval(function () {
      fetch("version", {cache: "no-store"}).then(function (r) { return r.text(); }).then(function (v) {
        if (seen === null) seen = v; else if (v !== seen) reload();
      }).catch(function () {});
    }, 3000);
  } else {
    setTimeout(reload, 3000);
  }
})();
</script>"""

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
:root {{ --bg:#111214; --surface:#191919; --line:#2a2b2e; --ink:#efefef; --ink2:#9c9c9c; --accent:#3d8bfd; --track:#2b3440;
  --good:#0aac23; --warning:#fbb315; --serious:#f18a59; --critical:#dc3c3d; --def:#53c556; }}
@media (prefers-color-scheme: light) {{ :root {{ --bg:#f4f4f5; --surface:#fff; --line:#e3e3e6; --ink:#191919; --ink2:#666;
  --track:#dde7f5; --def:#006c10; }} }}
* {{ box-sizing:border-box }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif }}
main {{ max-width:1200px; margin:0 auto; padding:24px }}
h1 {{ font-size:24px; margin:0 }} h2 {{ font-size:15px; margin:28px 0 10px; color:var(--ink2); font-weight:600; letter-spacing:.02em }}
.top {{ display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:8px }}
a {{ color:var(--accent) }} .muted {{ color:var(--ink2) }} .small {{ font-size:12px }}
.panel {{ background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:14px 16px }}
.flags ul {{ list-style:none; margin:0; padding:0; display:grid; gap:6px }}
.badge {{ display:inline-grid; place-items:center; width:18px; height:18px; border-radius:50%; font-size:11px; font-weight:700; color:#fff }}
.badge.good {{ background:var(--good) }} .badge.warning {{ background:var(--warning); color:#0b0b0b }} .badge.critical {{ background:var(--critical) }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:10px }}
.tile {{ background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:12px 14px }}
.tile.wide {{ grid-column:span 2 }}
.t-label {{ color:var(--ink2); font-size:12px }} .t-value {{ font-size:22px; font-weight:600 }} .t-sub {{ color:var(--ink2); font-size:12px }}
.meter-row {{ display:grid; grid-template-columns:90px 1fr 230px; gap:12px; align-items:center; padding:6px 0 }}
.meter-row:focus {{ outline:2px solid var(--accent); outline-offset:2px; border-radius:4px }}
.m-track {{ position:relative; height:12px; background:var(--track); border-radius:6px }}
.m-track.thin {{ height:8px; margin:6px 0 4px }}
.m-fill {{ height:100%; border-radius:6px }}
.m-fill.good {{ background:var(--good) }} .m-fill.warning {{ background:var(--warning) }} .m-fill.critical {{ background:var(--critical) }} .m-fill.accent {{ background:var(--accent) }}
.m-cap {{ position:absolute; top:-4px; bottom:-4px; border-left:1.5px dashed var(--ink2) }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:10px }}
.card {{ background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:12px 14px }}
.c-head {{ display:flex; justify-content:space-between; gap:8px; align-items:baseline; margin-bottom:2px }}
.slot {{ font-size:12px; color:var(--ink2); text-transform:uppercase; letter-spacing:.05em }}
.rarity {{ font-size:11px; padding:1px 7px; border-radius:9px; border:1px solid var(--line) }}
.r-unique {{ border-color:#c07a2c }} .r-rare {{ border-color:#c9b23a }} .r-magic {{ border-color:#5b7fd6 }}
ul.mods, ul.sups {{ margin:8px 0 0; padding-left:18px }} ul.mods li {{ margin:2px 0 }}
li.def {{ color:var(--def) }}
.slot-note {{ margin-top:6px; font-size:12px }}
.live {{ color:var(--good); margin-bottom:6px }}
.two {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:10px }}
.wide-name {{ font-size:13px }}
.two .meter-row {{ grid-template-columns:190px 1fr 140px }}
ol.acts {{ margin:8px 0 0; padding-left:20px }} ol.acts li {{ margin:4px 0 }}
details {{ margin:10px 0 }}
summary {{ cursor:pointer; font-weight:600; padding:10px 14px; background:var(--surface); border:1px solid var(--line); border-radius:10px }}
details[open] > summary {{ margin-bottom:10px }}
.story p {{ margin:0 0 8px; font-size:15px; line-height:1.55 }} .story p:last-child {{ margin:0 }}
.chip {{ display:inline-block; font-size:11px; padding:0 6px; border-radius:8px; border:1px solid var(--line); color:var(--ink2); white-space:nowrap }}
.chip.good {{ border-color:var(--good); color:var(--def) }} .chip.warning {{ border-color:var(--warning) }} .chip.critical {{ border-color:var(--critical); color:var(--critical) }}
.verdict {{ font-size:12px; font-weight:600 }}
.rule {{ margin-top:8px; padding:6px 8px; border-left:3px solid var(--accent); background:var(--bg) }}
.rule.craft {{ border-left-color:var(--warning) }}
.rule ul, ul.nodes {{ margin:2px 0 4px; padding-left:18px }} .r-row {{ margin-top:4px }}
ul.nodes li {{ margin:6px 0 }} .cards.two {{ grid-template-columns:repeat(auto-fit,minmax(340px,1fr)) }}
details.inner {{ margin-top:8px }}
.lose {{ margin-top:8px; padding:6px 8px; border-left:3px solid var(--critical); background:var(--bg) }}
.legend {{ font-size:12px; color:var(--ink2); margin-top:6px }}
@media (max-width:640px) {{ main {{ padding:12px }} .chip {{ white-space:normal }} .two .meter-row {{ grid-template-columns:1fr auto; grid-template-areas:"name fig" "bar bar"; row-gap:4px }} .two .m-name {{ grid-area:name }} .two .m-track {{ grid-area:bar }} .two .m-fig {{ grid-area:fig; grid-column:auto; text-align:right }} .cards, .cards.two {{ grid-template-columns:1fr }} .two {{ grid-template-columns:1fr }} .meter-row {{ grid-template-columns:70px 1fr }} .m-fig {{ grid-column:1/-1 }} .tile.wide {{ grid-column:span 1 }} }}
</style></head>
<body><main>
{live_note}<div class="top"><h1>{title}</h1><div class="muted small">{tree_link}</div></div>
<div class="muted small">Season data: {season} · resist penalty in PoB: {penalty} (numbers below include it)</div>

<h2>THE SHORT VERSION</h2>
<div class="panel story">{story}</div>

<h2>WHAT TO DO NEXT</h2>
<div class="panel">{todo}</div>

<h2>DETAILS</h2>
{detail}

<details><summary>Stats and warnings</summary>
<div class="panel flags"><ul>{flags}</ul></div>
<div class="tiles" style="margin-top:10px">{tiles}</div>
<div class="panel" style="margin-top:10px">{resists}
<div class="legend">Dashed line = {cap}% cap. Hover or focus a row for details.</div></div>
<div class="legend" style="margin-top:12px">Biggest hit you can survive</div>
<div class="tiles" style="margin-top:6px">{hits}</div>
</details>

<details><summary>Skills</summary>
<div class="cards">{skills}</div>
</details>

<details><summary>Full gear list (every item, including swap weapons, flasks and charms)</summary>
<div class="legend">Green lines = life, energy shield or resistance mods.</div>
<div class="cards" style="margin-top:8px">{gear}</div>
</details>
</main>{live}</body></html>
"""


def main(argv):
    args = [a for a in argv[1:] if a != "--open"]
    if not args:
        print(__doc__)
        return 1
    src = Path(args[0])
    out = src.with_suffix(".html") if src.suffix != ".html" else src.with_name(src.stem + "-dash.html")
    xml = load_xml(args[0])
    analysis = None
    if engine.available():
        print("Measuring items, passives and gems in PoB's engine (about 1 minute)...")
        analysis = analyse_all(xml)
    out.write_text(build_page(xml, analysis=analysis))
    print(out)
    if "--open" in argv:
        subprocess.Popen(["xdg-open", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
