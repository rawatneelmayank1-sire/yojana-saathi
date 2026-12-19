"""Fact schema: type, sample domain (used for question selection + static analysis) and
questions in English / Hindi / Marathi (Hindi & Marathi wording: please have a native speaker review)."""

FACTS = {
    "age": dict(type="num", domain=[12, 19, 30, 45, 55, 65, 75],
        q=dict(en="How old are you (in years)?", hi="आपकी उम्र कितनी है (साल में)?", mr="तुमचे वय किती आहे (वर्षांत)?")),
    "gender": dict(type="str", domain=["female", "male"],
        q=dict(en="Are you male or female?", hi="आप पुरुष हैं या महिला?", mr="तुम्ही पुरुष आहात की महिला?")),
    "has_bank_account": dict(type="bool", domain=[True, False],
        q=dict(en="Do you have a bank account? (yes/no)", hi="क्या आपका बैंक खाता है? (हाँ/नहीं)", mr="तुमचे बँक खाते आहे का? (हो/नाही)")),
    "income_tax_payer": dict(type="bool", domain=[True, False],
        q=dict(en="Do you pay income tax? (yes/no)", hi="क्या आप आयकर भरते हैं? (हाँ/नहीं)", mr="तुम्ही आयकर भरता का? (हो/नाही)")),
    "land_acres": dict(type="num", domain=[0, 1, 4, 10],
        q=dict(en="How many acres of farmland are in your family's name? (0 if none)", hi="आपके परिवार के नाम कितने एकड़ खेती की ज़मीन है? (नहीं तो 0)", mr="तुमच्या कुटुंबाच्या नावावर किती एकर शेतजमीन आहे? (नसेल तर 0)")),
    "govt_pensioner": dict(type="bool", domain=[True, False],
        q=dict(en="Are you a retired government employee drawing a pension of Rs 10,000+/month? (yes/no)", hi="क्या आप सरकारी पेंशनर हैं (10,000+ रु/माह)? (हाँ/नहीं)", mr="तुम्ही सरकारी निवृत्तिवेतनधारक आहात का (१०,०००+ रु/महिना)? (हो/नाही)")),
    "below_poverty_line": dict(type="bool", domain=[True, False],
        q=dict(en="Is your family in the BPL (below poverty line) list? (yes/no)", hi="क्या आपका परिवार BPL सूची में है? (हाँ/नहीं)", mr="तुमचे कुटुंब BPL यादीत आहे का? (हो/नाही)")),
    "is_pregnant": dict(type="bool", domain=[True, False],
        q=dict(en="Are you pregnant? (yes/no)", hi="क्या आप गर्भवती हैं? (हाँ/नहीं)", mr="तुम्ही गर्भवती आहात का? (हो/नाही)")),
    "is_lactating": dict(type="bool", domain=[True, False],
        q=dict(en="Are you breastfeeding a baby? (yes/no)", hi="क्या आप शिशु को स्तनपान करा रही हैं? (हाँ/नहीं)", mr="तुम्ही बाळाला स्तनपान करता का? (हो/नाही)")),
    "has_girl_child_under_10": dict(type="bool", domain=[True, False],
        q=dict(en="Do you have a daughter below 10 years? (yes/no)", hi="क्या आपकी 10 साल से छोटी बेटी है? (हाँ/नहीं)", mr="तुम्हाला १० वर्षांखालील मुलगी आहे का? (हो/नाही)")),
    "has_lpg": dict(type="bool", domain=[True, False],
        q=dict(en="Does your household already have an LPG gas connection? (yes/no)", hi="क्या आपके घर में LPG गैस कनेक्शन है? (हाँ/नहीं)", mr="तुमच्या घरी LPG गॅस कनेक्शन आहे का? (हो/नाही)")),
    "secc_listed": dict(type="bool", domain=[True, False],
        q=dict(en="Is your family on the SECC/Ayushman Bharat beneficiary list? (yes/no)", hi="क्या आपका परिवार SECC/आयुष्मान भारत सूची में है? (हाँ/नहीं)", mr="तुमचे कुटुंब SECC/आयुष्मान भारत यादीत आहे का? (हो/नाही)")),
}
