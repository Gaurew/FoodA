"""Handle a few unambiguous incomplete turns before the voice model sees the menu."""

import re


WAIT_REQUEST = re.compile(
    r"(?:please )?(?:wait(?: a (?:second|sec|moment|minute))?|hold on|"
    r"just (?:a|one) (?:second|sec|moment|minute)|one (?:moment|second|minute)|"
    r"give me a (?:second|minute|moment)|(?:1|एक) (?:minute|मिनट|second|सेकंड)|"
    r"रुको|रुकिए|रुको सा|रुकजो|थोड़ी देर)"
    r"(?: please| (?:i am|i'm) (?:still )?thinking| let me think|"
    r" मैं सोच रह[ाी] हूँ| मैं सोच रहा हूं| सा)?"
)
QUANTITY_ONLY = re.compile(
    r"(?:(?:i want|i would like|i'd like|give me|i'll have|"
    r"म्हाने|माने|बहाने|मुझे|हमें|मेरे को|हमको) )?"
    r"(?:\d+|one|two|three|four|five|six|एक|दो|तीन|चार|पाँच|पांच|छह)"
    r"(?: (?:bowls?|plates?|portions?|items?|कटोर[ाोेी]|बाउल|प्लेट|बर्तन))?"
)
CHOOSE_DISH_QUESTIONS = {
    "en-IN": "Which dish would you like?",
    "hi-IN": "आप कौन-सी डिश लेना चाहेंगे?",
    "hinglish": "कौन-सी dish लेना चाहेंगे?",
    "rajasthani": "कुणसी डिश चावै सा?",
    "mr-IN": "तुम्हाला कोणता पदार्थ हवा आहे?",
    "gu-IN": "તમને કઈ વાનગી જોઈએ છે?",
    "pa-IN": "ਤੁਸੀਂ ਕਿਹੜਾ ਪਕਵਾਨ ਲੈਣਾ ਚਾਹੋਗੇ?",
    "bn-IN": "আপনি কোন পদটি চান?",
    "ta-IN": "உங்களுக்கு எந்த உணவு வேண்டும்?",
    "te-IN": "మీకు ఏ వంటకం కావాలి?",
    "kn-IN": "ನಿಮಗೆ ಯಾವ ತಿನಿಸು ಬೇಕು?",
    "ml-IN": "ഏത് വിഭവമാണ് വേണ്ടത്?",
    "od-IN": "ଆପଣ କେଉଁ ଖାଦ୍ୟ ଚାହାଁନ୍ତି?",
}


def normalize_turn(text: str) -> str:
    return " ".join(re.sub(r"[.,!?;:।]", " ", text.casefold().replace("’", "'")).split())
