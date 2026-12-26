"""Synthetic multilingual fixtures for the question-generation tests.

Each language has a two-sentence passage about a river and one question with four options and an
explanation. They are short and simple on purpose. They have NOT been reviewed by native speakers and
are not product content: they only exercise script, structure and routing checks, never grammar or meaning.
"""

from __future__ import annotations

import json

# code -> (passage, prompt, options, answer_index, explanation)
FIXTURES: dict[str, tuple[str, str, list[str], int, str]] = {
    "en": (
        "The river flows through the village. Farmers use its water to grow rice.",
        "What do farmers grow with the river's water?",
        ["Rice", "Wheat", "Tea", "Cotton"],
        0,
        "The passage says farmers use the water to grow rice.",
    ),
    "hi": (
        "नदी गाँव के बीच से बहती है। किसान इसके पानी से धान उगाते हैं।",
        "किसान नदी के पानी से क्या उगाते हैं?",
        ["धान", "गेहूँ", "चाय", "कपास"],
        0,
        "पाठ के अनुसार किसान नदी के पानी से धान उगाते हैं।",
    ),
    "ta": (
        "ஆறு கிராமத்தின் வழியே ஓடுகிறது. விவசாயிகள் அதன் நீரால் நெல் விளைவிக்கிறார்கள்.",
        "விவசாயிகள் ஆற்றின் நீரால் எதை விளைவிக்கிறார்கள்?",
        ["நெல்", "கோதுமை", "தேயிலை", "பருத்தி"],
        0,
        "பத்தியின்படி விவசாயிகள் நெல் விளைவிக்கிறார்கள்.",
    ),
    "te": (
        "నది గ్రామం గుండా ప్రవహిస్తుంది. రైతులు దాని నీటితో వరి పండిస్తారు.",
        "రైతులు నది నీటితో ఏమి పండిస్తారు?",
        ["వరి", "గోధుమ", "తేయాకు", "పత్తి"],
        0,
        "పాఠం ప్రకారం రైతులు వరి పండిస్తారు.",
    ),
    "kn": (
        "ನದಿ ಹಳ್ಳಿಯ ಮೂಲಕ ಹರಿಯುತ್ತದೆ. ರೈತರು ಅದರ ನೀರಿನಿಂದ ಭತ್ತ ಬೆಳೆಯುತ್ತಾರೆ.",
        "ರೈತರು ನದಿಯ ನೀರಿನಿಂದ ಏನು ಬೆಳೆಯುತ್ತಾರೆ?",
        ["ಭತ್ತ", "ಗೋಧಿ", "ಚಹಾ", "ಹತ್ತಿ"],
        0,
        "ಪಾಠದ ಪ್ರಕಾರ ರೈತರು ಭತ್ತ ಬೆಳೆಯುತ್ತಾರೆ.",
    ),
    "ml": (
        "നദി ഗ്രാമത്തിലൂടെ ഒഴുകുന്നു. കർഷകർ അതിലെ വെള്ളം കൊണ്ട് നെല്ല് വിളയിക്കുന്നു.",
        "കർഷകർ നദിയിലെ വെള്ളം കൊണ്ട് എന്താണ് വിളയിക്കുന്നത്?",
        ["നെല്ല്", "ഗോതമ്പ്", "തേയില", "പരുത്തി"],
        0,
        "പാഠമനുസരിച്ച് കർഷകർ നെല്ല് വിളയിക്കുന്നു.",
    ),
    "bn": (
        "নদীটি গ্রামের মধ্য দিয়ে বয়ে গেছে। কৃষকেরা এর জল দিয়ে ধান চাষ করে।",
        "কৃষকেরা নদীর জল দিয়ে কী চাষ করে?",
        ["ধান", "গম", "চা", "তুলা"],
        0,
        "পাঠ অনুসারে কৃষকেরা ধান চাষ করে।",
    ),
    "mr": (
        "नदी गावातून वाहते. शेतकरी तिच्या पाण्याने भात पिकवतात.",
        "शेतकरी नदीच्या पाण्याने काय पिकवतात?",
        ["भात", "गहू", "चहा", "कापूस"],
        0,
        "उताऱ्यानुसार शेतकरी भात पिकवतात.",
    ),
    "gu": (
        "નદી ગામમાંથી વહે છે. ખેડૂતો તેના પાણીથી ડાંગર ઉગાડે છે.",
        "ખેડૂતો નદીના પાણીથી શું ઉગાડે છે?",
        ["ડાંગર", "ઘઉં", "ચા", "કપાસ"],
        0,
        "પાઠ મુજબ ખેડૂતો ડાંગર ઉગાડે છે.",
    ),
    "pa": (
        "ਨਦੀ ਪਿੰਡ ਵਿੱਚੋਂ ਲੰਘਦੀ ਹੈ। ਕਿਸਾਨ ਇਸ ਦੇ ਪਾਣੀ ਨਾਲ ਝੋਨਾ ਉਗਾਉਂਦੇ ਹਨ।",
        "ਕਿਸਾਨ ਨਦੀ ਦੇ ਪਾਣੀ ਨਾਲ ਕੀ ਉਗਾਉਂਦੇ ਹਨ?",
        ["ਝੋਨਾ", "ਕਣਕ", "ਚਾਹ", "ਕਪਾਹ"],
        0,
        "ਪਾਠ ਅਨੁਸਾਰ ਕਿਸਾਨ ਝੋਨਾ ਉਗਾਉਂਦੇ ਹਨ।",
    ),
    "or": (
        "ନଦୀ ଗାଁ ଭିତର ଦେଇ ବହୁଛି। ଚାଷୀମାନେ ଏହାର ପାଣିରେ ଧାନ ଚାଷ କରନ୍ତି।",
        "ଚାଷୀମାନେ ନଦୀର ପାଣିରେ କଣ ଚାଷ କରନ୍ତି?",
        ["ଧାନ", "ଗହମ", "ଚା", "କପା"],
        0,
        "ପାଠ ଅନୁସାରେ ଚାଷୀମାନେ ଧାନ ଚାଷ କରନ୍ତି।",
    ),
}

CODES = list(FIXTURES)


def passage(code: str) -> str:
    return FIXTURES[code][0]


def question_json(code: str, count: int = 1) -> str:
    _, prompt, options, index, explanation = FIXTURES[code]
    item = {"prompt": prompt, "options": options, "answer_index": index, "explanation": explanation}
    return json.dumps({"questions": [item] * count}, ensure_ascii=False)
