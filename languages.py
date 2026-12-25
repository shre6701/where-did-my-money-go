"""The 11 languages Bulbul can speak: the voice, the test sentence, and how months and big numbers are written.

Months are matched by their first letters, because the ending changes with grammar and spelling.
"""

LANGUAGES = {
    "en": {"name": "English", "voice": "simran_en_customer",
           "sentence": "You paid ₹{amount} on {day} {month}.",
           "months": ("September", "October", "November"), "starts": ("sep", "oct", "nov"),
           "lakh": ("lakhs", "lakh"), "thousand": ("thousand",), "paise": ("paise", "paisa")},
    "hi": {"name": "Hindi", "voice": "aparna_hi_customer",
           "sentence": "आपने {day} {month} को ₹{amount} दिए।",
           "months": ("सितंबर", "अक्टूबर", "नवंबर"), "starts": ("सित", "अक्", "नव"),
           "lakh": ("लाख",), "thousand": ("हजार", "हज़ार"), "paise": ("पैसे", "पैसा")},
    "bn": {"name": "Bengali", "voice": "roopa_bn_conversational",
           "sentence": "আপনি {day} {month} ₹{amount} দিয়েছেন।",
           "months": ("সেপ্টেম্বর", "অক্টোবর", "নভেম্বর"), "starts": ("সেপ", "অক", "নভ"),
           "lakh": ("লাখ", "লক্ষ"), "thousand": ("হাজার",), "paise": ("পয়সা",)},
    "gu": {"name": "Gujarati", "voice": "pooja_gu_customer",
           "sentence": "તમે {day} {month}ના રોજ ₹{amount} ચૂકવ્યા.",
           "months": ("સપ્ટેમ્બર", "ઓક્ટોબર", "નવેમ્બર"), "starts": ("સપ", "(?:ઓ|ઑ)ક", "નવ"),
           "lakh": ("લાખ",), "thousand": ("હજાર",), "paise": ("પૈસા",)},
    "kn": {"name": "Kannada", "voice": "suchitra_kn_narration",
           "sentence": "ನೀವು {month} {day} ರಂದು ₹{amount} ಪಾವತಿಸಿದ್ದೀರಿ.",
           "months": ("ಸೆಪ್ಟೆಂಬರ್", "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್"), "starts": ("ಸೆಪ", "ಅಕ", "ನವ"),
           "lakh": ("ಲಕ್ಷ",), "thousand": ("ಸಾವಿರ", "ಸಾವಿರದ"), "paise": ("ಪೈಸೆ",)},
    "ml": {"name": "Malayalam", "voice": "sreejith_ml_customer",
           "sentence": "നിങ്ങൾ {month} {day}-ന് ₹{amount} അടച്ചു.",
           "months": ("സെപ്റ്റംബർ", "ഒക്ടോബർ", "നവംബർ"), "starts": ("സെപ", "ഒക", "നവ"),
           "lakh": ("ലക്ഷം", "ലക്ഷത്തി"), "thousand": ("ആയിരം", "ആയിരത്തി"), "paise": ("പൈസ",)},
    "mr": {"name": "Marathi", "voice": "mrunal_mr_narration",
           "sentence": "तुम्ही {day} {month} रोजी ₹{amount} दिले.",
           "months": ("सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर"), "starts": ("सप", "(?:ऑ|ओ)क", "नो"),
           "lakh": ("लाख",), "thousand": ("हजार",), "paise": ("पैसे",)},
    "od": {"name": "Odia", "voice": "ipsita_or_customer",
           "sentence": "ଆପଣ {day} {month}ରେ ₹{amount} ଦେଇଛନ୍ତି।",
           "months": ("ସେପ୍ଟେମ୍ବର", "ଅକ୍ଟୋବର", "ନଭେମ୍ବର"), "starts": ("ସେପ", "ଅକ", "ନଭ"),
           "lakh": ("ଲକ୍ଷ",), "thousand": ("ହଜାର",), "paise": ("ପଇସା",)},
    "pa": {"name": "Punjabi", "voice": "harpreet_pa_narration",
           "sentence": "ਤੁਸੀਂ {day} {month} ਨੂੰ ₹{amount} ਦਿੱਤੇ।",
           "months": ("ਸਤੰਬਰ", "ਅਕਤੂਬਰ", "ਨਵੰਬਰ"), "starts": ("ਸਤੰ", "ਅਕ", "ਨਵ"),
           "lakh": ("ਲੱਖ",), "thousand": ("ਹਜ਼ਾਰ", "ਹਜਾਰ"), "paise": ("ਪੈਸੇ",)},
    "ta": {"name": "Tamil", "voice": "gokul_ta_narration",
           "sentence": "நீங்கள் {month} {day} அன்று ₹{amount} செலுத்தினீர்கள்.",
           "months": ("செப்டம்பர்", "அக்டோபர்", "நவம்பர்"), "starts": ("செப", "அக", "நவ"),
           "lakh": ("லட்சம்", "லட்சத்து"), "thousand": ("ஆயிரம்", "ஆயிரத்து"), "paise": ("பைசா",)},
    "te": {"name": "Telugu", "voice": "kavitha_te_narration",
           "sentence": "మీరు {month} {day}న ₹{amount} చెల్లించారు.",
           "months": ("సెప్టెంబర్", "అక్టోబర్", "నవంబర్"), "starts": ("సెప", "అక", "నవ"),
           "lakh": ("లక్ష", "లక్షల"), "thousand": ("వేల", "వేలు", "వెయ్యి"), "paise": ("పైసలు", "పైసల")},
}
# These two voices only work on the default model. Any Hindi voice can read the other models' Malayalam and Odia.
DEFAULT_MODEL_ONLY = {"ml", "od"}
FALLBACK_VOICE = "aparna_hi_customer"
# The letters each language is written in
SCRIPTS = {"hi": "\u0900-\u097f", "mr": "\u0900-\u097f", "bn": "\u0980-\u09ff", "pa": "\u0a00-\u0a7f", "gu": "\u0a80-\u0aff", "od": "\u0b00-\u0b7f",
           "ta": "\u0b80-\u0bff", "te": "\u0c00-\u0c7f", "kn": "\u0c80-\u0cff", "ml": "\u0d00-\u0d7f"}
