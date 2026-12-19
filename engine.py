"""Eligibility engine: evaluates schemes, explains, and picks the next best question."""
import json, os
from . import rules
from .facts import FACTS

HERE = os.path.dirname(__file__)


def load_schemes(path=None):
    with open(path or os.path.join(HERE, "schemes.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    out = []
    for s in data["schemes"]:
        s = dict(s); s["ast"] = rules.parse(s["rule"])
        for f in rules.facts_used(s["ast"]):
            if f not in FACTS: raise ValueError(f"scheme {s['id']} uses unknown fact {f}")
        out.append(s)
    return out


def status_of(scheme, facts):
    trace = []
    v = rules.evaluate(scheme["ast"], facts, trace)
    st = "UNKNOWN" if v is None else ("ELIGIBLE" if v else "NOT_ELIGIBLE")
    missing = sorted({t[2] for t in trace if t[1] is None}) if v is None else []
    failed = []  # blocking conditions: leaves that are False (or True under a NOT)
    for text, val, name, pol in trace:
        if val is None: continue
        if pol and val is False: failed.append(f"needs: {text}")
        elif (not pol) and val is True: failed.append(f"but: {text}")
    return st, missing, failed


def evaluate_all(schemes, facts):
    res = []
    for s in schemes:
        st, missing, failed = status_of(s, facts)
        res.append(dict(id=s["id"], name=s["name"], status=st, missing=missing,
                        failed_conditions=failed if st == "NOT_ELIGIBLE" else [],
                        benefit=s["benefit"], documents=s["documents"], apply=s["apply"],
                        source=s["source"], verified=s["verified"], rule=s["rule"]))
    return res


def undecided(schemes, facts):
    return sum(1 for s in schemes if status_of(s, facts)[0] == "UNKNOWN")


def next_question(schemes, facts):
    """Information-gain style choice: ask the fact whose answer (averaged over its sample
    domain) settles the largest number of still-UNKNOWN schemes. None if nothing left."""
    before = undecided(schemes, facts)
    if before == 0: return None
    cands = set()
    for s in schemes:
        st, missing, _ = status_of(s, facts)
        if st == "UNKNOWN": cands.update(missing)
    best, best_score = None, -1.0
    for f in sorted(cands):
        dom = FACTS[f]["domain"]
        gain = sum(before - undecided(schemes, {**facts, f: v}) for v in dom) / len(dom)
        if gain > best_score: best, best_score = f, gain
    return best


def fixed_order_question(schemes, facts):
    """Baseline: a plain questionnaire in schema order (stops once everything is decided)."""
    if undecided(schemes, facts) == 0: return None
    for f in FACTS:
        if f not in facts: return f
    return None
