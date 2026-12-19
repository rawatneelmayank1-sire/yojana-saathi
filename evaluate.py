"""Evaluation harness. Prints machine-readable lines starting with 'RES ' (parsed by report.py)."""
import itertools, random, statistics, sys, time
from . import rules
from .engine import load_schemes, status_of, undecided, next_question, fixed_order_question
from .extract import extract
from .facts import FACTS

SCH = load_schemes()


def res(k, v): print(f"RES {k}={v}")


# ---- 1. static analysis: can each rule be satisfied AND falsified? -----------------------------
def static_analysis():
    bad = []
    total_combos = 0
    for s in SCH:
        used = sorted(rules.facts_used(s["ast"]))
        th = rules.thresholds(s["ast"])
        vals = []
        for f in used:
            v = set(FACTS[f]["domain"])
            for t in th.get(f, ()): v |= {t - 1, t, t + 1}   # boundary values
            vals.append(sorted(v, key=str))
        sat = fal = False
        for combo in itertools.product(*vals):
            total_combos += 1
            r = rules.evaluate(s["ast"], dict(zip(used, combo)))
            sat |= r is True; fal |= r is False
        if not (sat and fal): bad.append(s["id"])
    res("static_schemes", len(SCH)); res("static_profiles_checked", total_combos)
    res("static_unsatisfiable_or_tautological", len(bad))


# ---- 2. extraction accuracy on a HELD-OUT set (written after the extractor was tuned) --------------
HELDOUT = [
    ("मी एक महिला आहे आणि माझे वय 31 वर्षे आहे", dict(gender="female", age=31)),
    ("मेरी उम्र 52 साल है और मेरे पास 3 एकड़ ज़मीन है", dict(age=52, land_acres=3)),
    ("I am a 26 year old man with no bank account", dict(age=26, gender="male", has_bank_account=False)),
    ("हमारे पास बैंक खाता है", dict(has_bank_account=True)),
    ("आमच्याकडे बँक खाते नाही", dict(has_bank_account=False)),
    ("I pay income tax every year", dict(income_tax_payer=True)),
    ("मी आयकर भरत नाही", dict(income_tax_payer=False)),
    ("we have 2 acres of land, we are BPL", dict(land_acres=2, below_poverty_line=True)),
    ("my wife is pregnant", dict(is_pregnant=True)),
    ("मैं गर्भवती हूं, उम्र 24 साल", dict(is_pregnant=True, age=24)),
    ("Age: 67, no land", dict(age=67, land_acres=0)),
    ("माझ्याकडे जमीन नाही", dict(land_acres=0)),
    ("mujhe saade teen ekar", dict(land_acres=3.5)),         # first run (before fix): wrongly gave 3.0
    ("I am 70", dict(age=70)),
    ("we do not have an LPG connection", dict(has_lpg=False)),
    ("आमच्या घरी गॅस कनेक्शन आहे", dict(has_lpg=True)),
    ("मेरी बेटी 8 साल की है", dict(has_girl_child_under_10=True)),
    ("my daughter is 15 years old", dict(has_girl_child_under_10=False)),
    ("मी 29 वर्षांची महिला आहे, स्तनपान करते", dict(age=29, gender="female", is_lactating=True)),
    ("half acre land", dict(land_acres=0.5)),                # first run (before fix): missed
]


def extraction_eval():
    tp = fp = fn = 0; exact = 0
    for text, want in HELDOUT:
        got = {k: v for k, v in extract(text).items() if k in FACTS}
        ok = got == want; exact += ok
        for k, v in want.items():
            if got.get(k) == v: tp += 1
            else: fn += 1
        for k, v in got.items():
            if want.get(k) != v: fp += 1
        if not ok: print(f"  MISS {text!r}: want {want} got {got}", file=sys.stderr)
    res("extract_sentences", len(HELDOUT)); res("extract_exact_match", exact)
    res("extract_precision", f"{tp / max(tp + fp, 1):.2f}"); res("extract_recall", f"{tp / max(tp + fn, 1):.2f}")


# ---- 3. questions needed: information-gain selector vs fixed questionnaire -------------------------
def run_dialog(profile, chooser):
    facts, asked = {}, 0
    while True:
        q = chooser(SCH, facts)
        if q is None: break
        facts[q] = profile[q]; asked += 1
    return asked, facts


def question_eval(n=300, seed=7):
    rng = random.Random(seed)
    ig, fx, all_ = [], [], len(FACTS)
    for _ in range(n):
        p = {f: rng.choice(m["domain"]) for f, m in FACTS.items()}
        a, fa = run_dialog(p, next_question); b, fb = run_dialog(p, fixed_order_question)
        # both must reach identical final decisions as full information
        for s in SCH:
            full = status_of(s, p)[0]
            assert status_of(s, fa)[0] == full and status_of(s, fb)[0] == full
        ig.append(a); fx.append(b)
    res("q_profiles", n); res("q_facts_total", all_)
    res("q_infogain_mean", f"{statistics.mean(ig):.2f}"); res("q_fixed_mean", f"{statistics.mean(fx):.2f}")
    res("q_infogain_max", max(ig)); res("q_fixed_max", max(fx))
    res("q_reduction_pct", f"{100 * (1 - statistics.mean(ig) / statistics.mean(fx)):.0f}")


def speed():
    t = time.perf_counter(); n = 2000
    for _ in range(n):
        for s in SCH: status_of(s, {"age": 30, "gender": "female"})
    res("eval_us_per_scheme", f"{(time.perf_counter() - t) / (n * len(SCH)) * 1e6:.1f}")


if __name__ == "__main__":
    static_analysis(); extraction_eval(); question_eval(); speed()
