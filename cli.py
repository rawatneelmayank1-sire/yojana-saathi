import sys
from .session import step
from .facts import FACTS

TXT = {"en": ("ELIGIBLE", "NOT ELIGIBLE", "UNKNOWN"), "hi": ("पात्र", "अपात्र", "अभी पता नहीं"),
       "mr": ("पात्र", "अपात्र", "अजून माहीत नाही")}
DISCLAIMER = "Sample data, not official. Verify at the office before relying on this."


def show(r, lang):
    e, n, u = TXT[lang]
    for x in r["results"]:
        if x["status"] == "ELIGIBLE":
            print(f"  [{e}] {x['name']}: {x['benefit']}")
            print(f"        Documents: {', '.join(x['documents'])}")
            print(f"        How: {x['apply']}")
            print(f"        Source: {x['source']['name']} - {x['source']['clause']}" + ("" if x["verified"] else "  (NOT yet human-verified)"))
        elif x["status"] == "NOT_ELIGIBLE":
            print(f"  [{n}] {x['name']}  because: {'; '.join(x['failed_conditions'])}")
    left = [x["name"] for x in r["results"] if x["status"] == "UNKNOWN"]
    if left: print(f"  [{u}] {len(left)} scheme(s) still unknown")


def main(argv=None):
    argv = argv or sys.argv[1:]
    lang = argv[0] if argv and argv[0] in ("en", "hi", "mr") else "en"
    print("Yojana-Saathi (type facts about yourself, e.g. 'I am a woman aged 30, I have no bank account'. Ctrl-C to quit)")
    print(DISCLAIMER)
    facts, asked = {}, None
    text = input("> ")
    while True:
        r = step(facts, text, asked, lang)
        facts, asked = r["facts"], r["asked"]
        for n in r["notes"]:
            if n["kind"] == "not_understood": print("  Sorry, I did not understand that answer. Please answer the question below (e.g. yes/no or a number)."); continue
            print(f"  note: you said {n['fact']}={n['old']} earlier, now {n['new']} - using the new value")
        show(r, lang)
        if not asked:
            print("All schemes decided. " + DISCLAIMER); return
        text = input(f"\n? {r['question']}\n> ")


if __name__ == "__main__":
    main()
