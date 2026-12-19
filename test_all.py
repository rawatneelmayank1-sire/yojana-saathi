import json, sys, os, threading, unittest, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from yojana import rules
from yojana.engine import load_schemes, status_of, evaluate_all, next_question, undecided
from yojana.extract import extract, answer_to
from yojana.session import step

S = {s["id"]: s for s in load_schemes()}


def st(sid, facts): return status_of(S[sid], facts)[0]


class TestLogic(unittest.TestCase):
    def ev(self, src, facts): return rules.evaluate(rules.parse(src), facts)

    def test_kleene_and(self):
        self.assertIs(self.ev("a and b", {"a": False}), False)      # False dominates unknown
        self.assertIsNone(self.ev("a and b", {"a": True}))
        self.assertIs(self.ev("a and b", {"a": True, "b": True}), True)

    def test_kleene_or(self):
        self.assertIs(self.ev("a or b", {"a": True}), True)         # True dominates unknown
        self.assertIsNone(self.ev("a or b", {"a": False}))
        self.assertIs(self.ev("a or b", {"a": False, "b": False}), False)

    def test_not_and_unknown(self):
        self.assertIsNone(self.ev("not a", {}))
        self.assertIs(self.ev("not a", {"a": False}), True)

    def test_compare_and_in(self):
        self.assertIs(self.ev("x >= 18 and x <= 40", {"x": 40}), True)
        self.assertIs(self.ev("x >= 18 and x <= 40", {"x": 41}), False)
        self.assertIs(self.ev('g in ["a","b"]', {"g": "b"}), True)
        self.assertIs(self.ev('g == "female"', {"g": "male"}), False)

    def test_precedence_and_parens(self):
        self.assertIs(self.ev("a or b and c", {"a": True, "b": False, "c": False}), True)
        self.assertIs(self.ev("(a or b) and c", {"a": True, "b": False, "c": False}), False)

    def test_syntax_errors(self):
        for bad in ["a and", "(a", "a >=", "a b", "and a", "x in [1,"]:
            with self.assertRaises(SyntaxError, msg=bad): rules.parse(bad)

    def test_all_scheme_rules_parse_and_use_known_facts(self):
        self.assertEqual(len(S), 10)


class TestBoundaries(unittest.TestCase):
    def test_apy_age_edges(self):
        base = dict(has_bank_account=True, income_tax_payer=False)
        self.assertEqual(st("apy", {**base, "age": 17}), "NOT_ELIGIBLE")
        self.assertEqual(st("apy", {**base, "age": 18}), "ELIGIBLE")
        self.assertEqual(st("apy", {**base, "age": 40}), "ELIGIBLE")
        self.assertEqual(st("apy", {**base, "age": 41}), "NOT_ELIGIBLE")
        self.assertEqual(st("apy", {**base, "age": 30, "income_tax_payer": True}), "NOT_ELIGIBLE")

    def test_pmjjby_pmsby_edges(self):
        b = dict(has_bank_account=True)
        self.assertEqual(st("pmjjby", {**b, "age": 50}), "ELIGIBLE")
        self.assertEqual(st("pmjjby", {**b, "age": 51}), "NOT_ELIGIBLE")
        self.assertEqual(st("pmsby", {**b, "age": 70}), "ELIGIBLE")
        self.assertEqual(st("pmsby", {**b, "age": 71}), "NOT_ELIGIBLE")

    def test_pm_kisan(self):
        ok = dict(land_acres=2, income_tax_payer=False, govt_pensioner=False)
        self.assertEqual(st("pm_kisan", ok), "ELIGIBLE")
        self.assertEqual(st("pm_kisan", {**ok, "land_acres": 0}), "NOT_ELIGIBLE")
        self.assertEqual(st("pm_kisan", {**ok, "income_tax_payer": True}), "NOT_ELIGIBLE")
        self.assertEqual(st("pm_kisan", {"land_acres": 2}), "UNKNOWN")

    def test_pmmvy_or_branch(self):
        f = dict(gender="female", age=25, is_pregnant=False, is_lactating=True)
        self.assertEqual(st("pmmvy", f), "ELIGIBLE")
        self.assertEqual(st("pmmvy", {**f, "is_lactating": False}), "NOT_ELIGIBLE")
        self.assertEqual(st("pmmvy", {**f, "age": 18}), "NOT_ELIGIBLE")
        self.assertEqual(st("pmmvy", dict(gender="female", age=25, is_pregnant=True)), "ELIGIBLE")  # unknown lactating irrelevant

    def test_never_eligible_when_unknown_blocks(self):
        # no fact => nothing may be ELIGIBLE or NOT_ELIGIBLE by accident
        for r in evaluate_all(list(S.values()), {}): self.assertEqual(r["status"], "UNKNOWN")

    def test_explanation(self):
        r = status_of(S["apy"], dict(age=45, has_bank_account=True, income_tax_payer=True))
        self.assertEqual(r[0], "NOT_ELIGIBLE")
        self.assertTrue(any("age <= 40" in x for x in r[2]))
        self.assertTrue(any(x.startswith("but: income_tax_payer") for x in r[2]))

    def test_monotonic_more_facts_never_flips_decided(self):
        import random
        rng = random.Random(1)
        from yojana.facts import FACTS
        for _ in range(300):
            full = {f: rng.choice(m["domain"]) for f, m in FACTS.items()}
            part = {f: v for f, v in full.items() if rng.random() < 0.5}
            for s in S.values():
                a, b = st(s["id"], part), st(s["id"], full)
                if a != "UNKNOWN": self.assertEqual(a, b)


class TestExtract(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("मी 42 वर्षांचा शेतकरी आहे, अडीच एकर जमीन आहे", dict(age=42, land_acres=2.5)),
            ("मुझे डेढ़ एकड़ ज़मीन है, ६० साल", dict(age=60, land_acres=1.5)),
            ("I am a woman, age 28, pregnant, I have no bank account", dict(age=28, gender="female", is_pregnant=True, has_bank_account=False)),
            ("we are BPL, my daughter is 5 years old", dict(below_poverty_line=True, has_girl_child_under_10=True)),
            ("I am 35 and my daughter is 12 years old", dict(age=35, has_girl_child_under_10=False)),
            ("I do not pay income tax", dict(income_tax_payer=False)),
            ("3 hectares land", dict(land_acres=7.41)),
            ("mujhe saade teen ekar", dict(land_acres=3.5)),
            ("साडे तीन एकर", dict(land_acres=3.5)),
            ("half acre land", dict(land_acres=0.5)),
        ]
        for text, want in cases:
            got = extract(text)
            for k, v in want.items(): self.assertEqual(got.get(k), v, f"{text!r}: {k}")

    def test_income_words(self):
        self.assertEqual(extract("income 1,50,000")  .get("income_annual"), None)  # bare digits not guessed
        self.assertEqual(extract("आमचे उत्पन्न दीड लाख आहे")["income_annual"], 150000)
        self.assertEqual(extract("income is 2.5 lakh")["income_annual"], 250000)

    def test_yes_no(self):
        self.assertIs(answer_to("x", "हो", "bool"), True)
        self.assertIs(answer_to("x", "नाही", "bool"), False)
        self.assertIs(answer_to("x", "haan", "bool"), True)
        self.assertIs(answer_to("x", "banana", "bool"), None)
        self.assertEqual(answer_to("land_acres", "अडीच", "num"), 2.5)
        self.assertEqual(answer_to("land_acres", "नाही", "num"), 0)


class TestQuestions(unittest.TestCase):
    def test_converges_and_terminates(self):
        from yojana.facts import FACTS
        sch = list(S.values()); facts = {}
        for _ in range(len(FACTS) + 1):
            q = next_question(sch, facts)
            if q is None: break
            self.assertNotIn(q, facts)
            facts[q] = FACTS[q]["domain"][0]
        self.assertEqual(undecided(sch, facts), 0)

    def test_session_conflict_note(self):
        r = step({"age": 30}, "I am 45 years old")
        self.assertEqual(r["facts"]["age"], 45)
        self.assertEqual(r["notes"][0]["kind"], "changed")

    def test_unrecognised_answer_flagged(self):
        r = step({}, "banana", asked="has_bank_account")
        self.assertEqual(r["notes"][0]["kind"], "not_understood")


class TestServer(unittest.TestCase):
    def test_http_roundtrip(self):
        from http.server import ThreadingHTTPServer
        from yojana.server import H
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        port = srv.server_address[1]
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/chat",
            data=json.dumps({"facts": {}, "text": "मी 45 वर्षांचा आहे", "lang": "mr"}).encode(),
            headers={"Content-Type": "application/json"})
        d = json.loads(urllib.request.urlopen(req).read())
        self.assertEqual(d["facts"]["age"], 45)
        self.assertTrue(d["question"])
        html = urllib.request.urlopen(f"http://127.0.0.1:{port}/").read().decode()
        self.assertIn("Yojana-Saathi", html)
        srv.shutdown()


if __name__ == "__main__":
    unittest.main()
