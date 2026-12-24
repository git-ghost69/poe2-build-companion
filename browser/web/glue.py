"""The browser page's calls into the companion's Python (run by Pyodide).

The page runs PoB's engine in Web Workers and passes the JSON it prints to these functions, which
use the same code as the laptop tool (priorities, dashboard, ...) and return the dashboard HTML.
Order: to_xml -> first_page -> plan -> priorities_done -> items_done -> all_done.
"""
import json

import dashboard
import pob_decode
import priorities

state = {}


def to_xml(text):
    """A PoB build code, or a build's XML, as XML."""
    text = text.strip()
    return text if text.startswith("<") else pob_decode.decode(text)


def first_page(xml):
    """Stats PoB already saved in the build, shown while the engine measures."""
    return dashboard.build_page(xml, analysis="Measuring your build in PoB's engine…")


def plan(xml, base_json):
    """What-if builds for the upgrade priorities, given the build's own engine result."""
    plan_state, jobs = priorities.plan(xml, json.loads(base_json)[0])
    state["plan"] = plan_state
    return json.dumps(jobs)


def priorities_done(results_json):
    state["priorities"] = priorities.finish(state["plan"], json.loads(results_json))


def items_done(xml, items_json):
    state["result"] = dashboard.finish_items(xml, state["priorities"], json.loads(items_json))
    return dashboard.build_page(xml, analysis={
        **state["result"], "pending": "Still measuring your passive tree and gems…"})


def all_done(xml, tree_json, gems_json):
    result = dashboard.finish_rest(state["result"], xml, json.loads(tree_json), json.loads(gems_json))
    return dashboard.build_page(xml, analysis=result)
