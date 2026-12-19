"""One chat turn: text in -> updated facts, per-scheme results, next question. Stateless."""
from .engine import load_schemes, evaluate_all, next_question
from .extract import extract, answer_to
from .facts import FACTS

_SCHEMES = None


def schemes():
    global _SCHEMES
    if _SCHEMES is None: _SCHEMES = load_schemes()
    return _SCHEMES


def step(facts, text, asked=None, lang="en"):
    facts = dict(facts or {})
    notes = []
    new = extract(text) if text else {}
    if asked and asked in FACTS and asked not in new:
        a = answer_to(asked, text or "", FACTS[asked]["type"])
        if a is not None: new[asked] = a
    for k, v in new.items():
        if k in FACTS:
            if k in facts and facts[k] != v:
                notes.append(dict(kind="changed", fact=k, old=facts[k], new=v))
            facts[k] = v
    if asked and asked in FACTS and asked not in new and not new:
        notes.append(dict(kind="not_understood", fact=asked))
    results = evaluate_all(schemes(), facts)
    nq = next_question(schemes(), facts)
    return dict(facts=facts, understood=new, notes=notes, results=results, asked=nq,
                question=(FACTS[nq]["q"].get(lang) or FACTS[nq]["q"]["en"]) if nq else None)
