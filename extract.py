"""Rule-based fact extractor for English / Hindi / Marathi (Devanagari and Roman).
Deliberately NOT an LLM: deterministic and testable. An LLM front-end is on the roadmap;
it would have to pass the same tests."""
import re

DEV = str.maketrans("०१२३४५६७८९", "0123456789")
WORDNUM = {"एक": 1, "दोन": 2, "दो": 2, "तीन": 3, "चार": 4, "पाच": 5, "पांच": 5, "सहा": 6, "छह": 6,
           "सात": 7, "आठ": 8, "नऊ": 9, "नौ": 9, "दहा": 10, "दस": 10,
           "दीड": 1.5, "डेढ़": 1.5, "डेढ": 1.5, "अडीच": 2.5, "ढाई": 2.5, "साडेतीन": 3.5, "साडेचार": 4.5,
           "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10, "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5,
           "deed": 1.5, "dedh": 1.5, "adhich": 2.5, "dhai": 2.5}
NUM = r"(\d+(?:\.\d+)?|" + "|".join(sorted(map(re.escape, WORDNUM), key=len, reverse=True)) + r")"


def num(tok):
    return float(tok) if re.fullmatch(r"\d+(?:\.\d+)?", tok) else float(WORDNUM[tok.lower()])


def norm(text):
    t = text.translate(DEV).lower()
    return re.sub(r"(?<=\d),(?=\d)", "", t)  # 1,50,000 -> 150000; other commas separate clauses


CLAUSE = re.compile(r"[,;.।]|\band\b|\baur\b|और|आणि|\bbut\b")


def clauses(t):
    return [c for c in CLAUSE.split(t) if c.strip()]


NEG = r"(?:नाही|नहीं|नही|नको|nahi|nahin|\bno\b|\bnot\b|without|don'?t|do not|doesn'?t|haven'?t|never)"


def flag(t, pos_kw):
    """True if keyword present un-negated, False if negated in the same clause, else None."""
    for c in clauses(t):
        if re.search(pos_kw, c):
            return not re.search(NEG, c)
    return None


def extract(text):
    t = norm(text)
    f = {}
    CHILD = r"daughter|son\b|child|baby|मुलगी|मुलगा|बेटी|बेटा|बच्चा|बाळ"
    self_t = " , ".join(c for c in clauses(t) if not re.search(CHILD, c))
    m = (re.search(r"(\d{1,3})\s*(?:years?|yrs?|साल|वर्षांचा|वर्षांची|वर्षे|वर्ष|वर्षीय|varsh\w*|saal|sal\b)", self_t)
         or re.search(r"(?:\bage[d]?\b|umar|umr|उम्र|वय|vay)\s*(?:is|hai|आहे|है|:)?\s*(\d{1,3})", self_t)
         or re.search(r"(?:\bi am|\bi'm|\bmain|मैं|\bmi\b|मी)\s+(\d{1,3})\b(?!\s*(?:acre|एकर|एकड़|lakh|लाख|hectare|हेक्टर))", self_t))
    if m and 0 < int(m.group(1)) < 120: f["age"] = int(m.group(1))
    if re.search(r"\b(woman|female|girl|lady)\b|महिला|स्त्री|aurat|mahila|\bbai\b|बाई", t): f["gender"] = "female"
    elif re.search(r"\b(man|male|boy)\b|पुरुष|purush|आदमी|aadmi", t): f["gender"] = "male"
    m = re.search(NUM + r"\s*(hectares?|हेक्टर|हेक्टेयर)", t)
    acres = None
    mh = re.search(r"(?:साडे|साढ़े|साढे|saade|sade)\s*" + NUM + r"\s*(?:acres?|एकर|एकड़|ekar)", t)
    if mh: acres = num(mh.group(1)) + 0.5
    elif re.search(r"\b(?:half|आधा|अर्धा|aadha)\s*(?:acre|एकर|एकड़|ekar)", t): acres = 0.5
    elif m: acres = num(m.group(1)) * 2.471
    else:
        m = re.search(NUM + r"\s*(?:acres?|एकर|एकड़|ekar|acre)", t)
        if m: acres = num(m.group(1))
    if acres is not None: f["land_acres"] = round(acres, 2)
    elif re.search(r"(no|zero|नाही|नहीं|nahi)\s*(land|जमीन|जमिन|ज़मीन|शेती|zameen)|(land|जमीन|जमिन|ज़मीन|zameen)\s*(नाही|नहीं|nahi|nahin)|भूमिहीन|भूमीहीन|landless", t):
        f["land_acres"] = 0
    inc = re.search(r"income|उत्पन्न|आमदनी|कमाई|\bआय\b|कमाते|कमवतो|salary|कमाता", t)
    if inc:
        m = re.search(NUM + r"\s*(?:lakh|lac|लाख|लाखा)", t)
        if m: f["income_annual"] = int(num(m.group(1)) * 100000)
        else:
            m = re.search(NUM + r"\s*(?:thousand|hajar|हजार|हज़ार|k\b)", t)
            if m: f["income_annual"] = int(num(m.group(1)) * 1000)
    b = flag(t, r"bank account|bank khata|बँक खाते|बैंक खाता|बैंक अकाउंट|खाता|खाते")
    if b is not None: f["has_bank_account"] = b
    b = flag(t, r"income tax|itr|आयकर|इनकम टैक्स|इन्कम टॅक्स")
    if b is not None: f["income_tax_payer"] = b
    b = flag(t, r"\bbpl\b|below poverty|गरीबी रे|गरिबी रे|गरीबी रेखा")
    if b is not None: f["below_poverty_line"] = b
    b = flag(t, r"pregnan|गर्भवती|गरोदर")
    if b is not None: f["is_pregnant"] = b
    b = flag(t, r"breastfeed|lactat|स्तनपान")
    if b is not None: f["is_lactating"] = b
    b = flag(t, r"\blpg\b|gas connection|गॅस कनेक्शन|गैस कनेक्शन")
    if b is not None: f["has_lpg"] = b
    b = flag(t, r"pension|पेंशन|निवृत्तिवेतन")
    if b is not None and re.search(r"govt|government|सरकारी|शासकीय", t): f["govt_pensioner"] = b
    for c in clauses(t):
        if re.search(r"daughter|girl child|मुलगी|बेटी", c):
            if re.search(NEG, c):
                f["has_girl_child_under_10"] = False
            else:
                m = re.search(r"(\d{1,2})\s*(?:years?|yrs?|साल|वर्षांची|वर्षे|वर्ष|saal)", c)
                f["has_girl_child_under_10"] = (int(m.group(1)) < 10) if m else True
            break
    return f


YES = {"yes", "y", "yeah", "haan", "han", "ha", "ho", "hoy", "हो", "होय", "हाँ", "हां", "हा", "जी"}
NO = {"no", "n", "nope", "nahi", "nahin", "nai", "नाही", "नहीं", "नही", "नको"}


def answer_to(fact, text, ftype):
    """Interpret a direct answer to the question we just asked."""
    t = norm(text).strip(" .!?")
    toks = set(re.findall(r"[\w\u0900-\u097f']+", t))
    if ftype == "bool":
        if toks & YES and not toks & NO: return True
        if toks & NO: return False
        return None
    if ftype == "num":
        m = re.search(NUM, t)
        if m: return num(m.group(1))
        if toks & NO and fact == "land_acres": return 0
        return None
    if ftype == "str":
        r = extract(t).get(fact)
        if r: return r
    return None
