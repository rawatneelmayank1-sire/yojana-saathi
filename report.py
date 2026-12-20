"""Run tests + evaluation, write RESULTS.md and splice a table into README.md."""
import re, subprocess, sys, platform

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

rc, out = run([sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py", "-v"])
if rc != 0:
    print(out); sys.exit("tests failed")
n_tests = int(re.search(r"Ran (\d+) tests", out).group(1))
rc, out = run([sys.executable, "-m", "yojana.evaluate"])
if rc != 0:
    print(out); sys.exit("evaluation failed")
R = dict(re.findall(r"^RES (\w+)=(.*)$", out, re.M))

table = f"""| What was measured | Result |
|---|---|
| Unit tests (logic, boundaries, extraction, server) | **{n_tests} passed** |
| Schemes in the knowledge base (sample data) | {R['static_schemes']} |
| Static analysis: rule profiles checked (incl. boundary values) | {R['static_profiles_checked']} |
| Rules that can never be satisfied / are always true | **{R['static_unsatisfiable_or_tautological']}** |
| Extraction on 20 mixed EN/HI/MR sentences: exact match | {R['extract_exact_match']}/{R['extract_sentences']} (precision {R['extract_precision']}, recall {R['extract_recall']}) |
| Questions to decide all schemes, fixed questionnaire (mean, {R['q_profiles']} random profiles) | {R['q_fixed_mean']} of {R['q_facts_total']} |
| Questions to decide all schemes, information-gain selector (mean) | **{R['q_infogain_mean']}** ({R['q_reduction_pct']}% fewer) |
| Decisions identical to full-information answer | all {R['q_profiles']} profiles (asserted) |
| Rule evaluation speed | {R['eval_us_per_scheme']} microseconds per scheme |

_Measured on: Python {platform.python_version()}, {platform.system()} {platform.machine()}._
"""
open("RESULTS.md", "w", encoding="utf-8").write("# Results (auto-generated)\n\n" + table)
rd = open("README.md", encoding="utf-8").read()
new = re.sub(r"<!--RESULTS_START-->.*<!--RESULTS_END-->", lambda m: "<!--RESULTS_START-->\n" + table + "<!--RESULTS_END-->", rd, flags=re.S)
open("README.md", "w", encoding="utf-8").write(new)
print(table)
