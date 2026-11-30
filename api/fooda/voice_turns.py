"""Handle a few unambiguous incomplete turns before the voice model sees the menu."""

import re

from .catalog import DemoCatalog


WAIT_REQUEST = re.compile(
    r"(?:please )?(?:wait(?: a (?:second|sec|moment|minute))?|hold on|"
    r"just (?:a|one) (?:second|sec|moment|minute)|one (?:moment|second|minute)|"
    r"give me a (?:second|minute|moment)|(?:1|एक) (?:minute|मिनट|second|सेकंड)|"
    r"रुको|रुकिए|रुको सा|रुकजो|थोड़ी देर)"
    r"(?: please| (?:i am|i'm) (?:still )?thinking| let me think|"
    r" मैं सोच रह[ाी] हूँ| मैं सोच रहा हूं| सा)?"
)
THINKING_FILLER = re.compile(r"(?:uh+|um+|erm+|hmm+|ah+|अ+|अह+|हम्म?)(?: (?:uh+|um+|erm+|hmm+|ah+|अ+|अह+|हम्म?))*")
PLACE_ORDER = (
    r"(?:let's |please )?(?:place|submit|send) (?:this|my|our|the) order|"
    r"(?:ये|यह|इस|ye|yeh|is) (?:order|ऑर्डर) (?:place )?"
    r"(?:करते हैं|कर देते हैं|कर दीजिए|कर दो|करना है|karte hain|kar dete hain|kar dijiye|kar do|karna hai|krna hia)"
)
ORDER_PLACEMENT = re.compile(r"(?:(?:okay|ok|yes|sure|हाँ|हां|haan|ठीक है) )?(?:" + PLACE_ORDER + r")(?: now| please)?")
FINALIZE_REQUEST = re.compile(
    r"(?:(?:okay|ok|yes|sure|हाँ|हां|haan|ठीक है) )?"
    r"(?:let's (?:finalize|place)(?: it)?|let's finalize the order|"
    + PLACE_ORDER + r"|"
    r"(?:final|finalize|फाइनल|order|ऑर्डर) (?:करते हैं|कर देते हैं|कर दो|करना है|"
    r"karte hain|kar dete hain|kar do|karna hai))(?: now| please)?"
)
STAFF_TO_ORDER = {
    "en-IN": "Please let the staff know your choices when you're ready to place the order.",
    "hi-IN": "ऑर्डर देने के लिए अपनी पसंद स्टाफ़ को बता दें।",
    "hinglish": "ठीक है। Order देने के लिए अपनी choices staff को बता दें।",
    "rajasthani": "ठीक है सा। ऑर्डर देण खातर स्टाफ नै बताय देवो।",
}
STOP_REPEATING = re.compile(
    r"(?:\b(?:please )?(?:stop repeating|(?:please )?(?:don't|do not) (?:keep )?repeat(?:ing)?)"
    r"(?: (?:the )?(?:menu|list|dishes|order|it))?|\b(?:menu|मेनू|मेन्यू) repeat (?:मत करो|mat karo)|"
    r"बार बार (?:menu|मेनू|मेन्यू|इसे) (?:repeat मत करो|मत दोहराओ))$"
)
STOP_REPEATING_REPLY = {
    "en-IN": "Got it.",
    "hi-IN": "ठीक है।",
    "hinglish": "ठीक है।",
    "rajasthani": "ठीक है सा।",
}
QUANTITY_ONLY = re.compile(
    r"(?:(?:i want|i would like|i'd like|give me|i'll have|"
    r"म्हाने|माने|बहाने|मुझे|हमें|मेरे को|हमको) )?"
    r"(?:\d+|one|two|three|four|five|six|एक|दो|तीन|चार|पाँच|पांच|छह)"
    r"(?: (?:bowls?|plates?|portions?|items?|कटोर[ाोेी]|बाउल|प्लेट|बर्तन))?"
)
ALLERGY = re.compile(r"\ballerg(?:y|ies|ic|en|ens)\b|एलर्जी|एलरजी")
ADD_NAMED_DISH = re.compile(r"(?:(?:can|could|would) you |please )?add (?:a|an|the) [\w'-]+(?: [\w'-]+){0,3}")
NO_CHICKEN = re.compile(
    r"\b(?:no|without|avoid|don't eat|do not eat|don't recommend) chicken\b|"
    r"(?:chicken|chikan|चिकन|चीकन) "
    r"(?:(?:nahi[n]?|nai|koni) khat[ai]|(?:नहीं|नही|नी|कोनी|कोन्या) खात[ाोीू])"
)
CHICKEN_OKAY = re.compile(
    r"\b(?:chicken is (?:fine|okay|ok)|i do eat chicken)\b|"
    r"(?:chicken|चिकन) (?:chalega|theek hai|चलेगा|ठीक है)"
)
RECOMMENDATION = re.compile(
    r"\b(?:recommend|suggest|alternatives?|something else|anything else|kuch (?:aur|or)|"
    r"what (?:should i|can i|(?:would|could|can) be good to) try|good to try|craving|in the mood for)\b|"
    r"कुछ और|काई और|क्या (?:try करूँ|ट्राई करूँ)|(?:दूज[ीाो]|दूसर[ीाे]) (?:डिश|dish)|सुझा|रिकमेंड|रिकमेन्ड|सजेस्ट"
)
PRICE_QUESTION = re.compile(
    r"\b(?:prices?|costs?|how much|under (?:rs|₹)?\s*\d|budget|kitn[aei] k[aei]|daam)\b|"
    r"₹|कीमत|दाम|कितन[ेाी] (?:का|की|के|रुपये|पैसे|है)|कितना पड़|कितर[ोाीे] (?:रो|री|रा)|\bkitar[oaie] (?:ro|ri|ra)\b"
)
FEEDBACK_QUESTION = re.compile(
    r"\b(?:reviews?|reviewed|feedback|popular|popularity|most liked|highest rated|"
    r"what (?:(?:do|did) )?people (?:say|think|recommend|like)|people's recommendations?)\b|"
    r"लोगों (?:को|ने)|लोग क्या|रिव्यू"
)
FEEDBACK_FOLLOWUP = re.compile(
    r"(?:और )?लोग क्या (?:बोल|कह) रहे हैं(?: कि .+)?|"
    r"(?:and )?what (?:do|did) people (?:say|think)(?: about (?:it|this(?: dish)?|that(?: dish)?))?"
)
SELECTION_REQUEST = re.compile(
    r"\b(?:i(?:'ll| will) (?:have|take|order)|i(?:'d| would) like to order|let's (?:get|order|take)|"
    r"(?:please )?add|order karna hai)\b|(?:ले लेते हैं|कर लेते हैं|चाहिए|ऑर्डर करना है|ये दे दो)"
)
SALES_PROMPT = re.compile(
    r"\b(?:would you like (?:me to )?(?:to )?(?:try|take|order|add|pick|choose|finalize|go with)|"
    r"which (?:one|dish|option) (?:would you like|do you want)|shall (?:i|we) (?:add|order|finalize)|"
    r"(?:you should|(?:you can )?go ahead and|just) (?:buy|order|add)|"
    r"(?:allow me to|let me) (?:add|order)|want to (?:add|order|share))\b|"
    r"^\s*(?:please )?(?:buy|order|add)\s+|"
    r"(?:कौन\s*सा|कौन\s*सी|कौनसा|कौनसी|इसे|इनमें से).{0,40}(?:लेना|try करना|(?:order|ऑर्डर) करना|लेंगे|चुनेंगे)|"
    r"(?:लेना|try करना|(?:order|ऑर्डर) करना|चुनना) चाहेंगे|(?:कौन\s*सा|कौनसा) लें|यही चाहिए या|"
    r"\b(?:kaun\s*sa|kaunsa|kaun\s*si|kaunsi|konsa|konsi|inmein se).{0,40}(?:lena|lenge|log[eai]|chahenge)\b|"
    r"\b(?:lena|order karna|try karna) chahenge\b",
    re.IGNORECASE,
)
SOUP_CRAVING = re.compile(r"\b(?:soupy|not too spicy|hot creamy)\b")
LOCK_CHOICE = re.compile(r"(?P<dish>.+?) (?:वाले |wala |wale )?lock (?:कर देते हैं|kar dete hain)(?P<rest>.*)")
PREPARATION_TIME = re.compile(r"बनने में|(?:prep|cook(?:ing)?) time|time (?:to|will it take to) (?:make|cook|prepare)")
CHICKEN_INGREDIENT = re.compile(r"\b(?:chicken|poultry)\b", re.IGNORECASE)
CHICKEN_ALTERNATIVES = {
    "en-IN": "Try {dish}.",
    "hi-IN": "आप {dish} आज़मा सकते हैं।",
    "hinglish": "{dish} try कर सकते हैं।",
    "rajasthani": "थां {dish} ले सको सा।",
}
CHECK_STOCK = {
    "en-IN": "Please check with staff for today's availability.",
    "hi-IN": "आज मिलेगा या नहीं, स्टाफ़ से पूछ लें।",
    "hinglish": "आज available है या नहीं, staff से पूछ लें।",
    "rajasthani": "आज मिलसी के नी, स्टाफ सूं पूछ लीजो सा।",
}
CHICKEN_PREFERENCE = {
    "en-IN": "Got it, I’ll skip chicken.",
    "hi-IN": "ठीक है, चिकन छोड़ देते हैं।",
    "hinglish": "ठीक है, chicken skip करते हैं।",
    "rajasthani": "ठीक है सा, चिकन छोड़ देवां।",
}
ASK_FOR_ALTERNATIVES = {
    "en-IN": "Please ask staff about other options.",
    "hi-IN": "दूसरे विकल्पों के लिए स्टाफ़ से पूछ लें।",
    "hinglish": "दूसरे options के लिए staff से पूछ लें।",
    "rajasthani": "दूजी डिश खातर स्टाफ सूं पूछ लीजो सा।",
}
PREP_TIME_REPLY = {
    "en-IN": "Staff can check the preparation time.",
    "hi-IN": "बनने का समय स्टाफ़ बता पाएँगे।",
    "hinglish": "Prep time staff बता पाएँगे।",
    "rajasthani": "बणण में कितणो टाइम लागसी, स्टाफ बता देवेला सा।",
}
ONE_PORTION_REPLY = {
    "en-IN": "One portion of {dish}.",
    "hi-IN": "{dish} की एक सर्विंग।",
    "hinglish": "{dish} का एक portion।",
    "rajasthani": "{dish} रो एक portion सा।",
}
STAFF_FOR_ALLERGY = {
    "en-IN": "Please check with the restaurant staff before ordering. I can't verify allergy safety here.",
    "hi-IN": "ऑर्डर करने से पहले स्टाफ़ से पूछ लें। मैं एलर्जी की सुरक्षा की पुष्टि नहीं कर सकता।",
    "hinglish": "Order करने से पहले staff से पूछ लें। मैं allergy safety confirm नहीं कर सकता।",
    "rajasthani": "ऑर्डर देवण सूं पैलां स्टाफ सूं पूछजो सा। एलर्जी री पक्की जानकारी म्हारे कने कोनी।",
}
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


def avoids_chicken(user_turns: list[str]) -> bool:
    for turn in reversed(user_turns):
        normalized = normalize_turn(turn)
        if NO_CHICKEN.search(normalized):
            return True
        if CHICKEN_OKAY.search(normalized):
            return False
    return False


def recommend_without_chicken(catalog: DemoCatalog, language: str, previously_suggested: str) -> str:
    for item in catalog.items:
        if item.available is False or item.name.casefold() in previously_suggested:
            continue
        if not {"vegetarian", "vegan"}.intersection(item.attributes) or not item.ingredients:
            continue
        if CHICKEN_INGREDIENT.search(" ".join((item.name, item.description, *item.ingredients))):
            continue

        reply = CHICKEN_ALTERNATIVES[language].format(dish=item.name)
        if item.available is None:
            reply += " " + CHECK_STOCK[language]
        return reply
    return ASK_FOR_ALTERNATIVES[language]


def read_back_choice(
    catalog: DemoCatalog, language: str, normalized: str, blocked_names: set[str],
) -> str | None:
    match = LOCK_CHOICE.fullmatch(normalized)
    if language not in ONE_PORTION_REPLY or not match:
        return None
    preparation_time = bool(PREPARATION_TIME.search(match["rest"]))
    if match["rest"] and not preparation_time:
        return None

    reference = f" {match['dish']} "
    items = [
        item for item in catalog.items
        if any(reference in f" {normalize_turn(name)} " for name in (item.name, *item.aliases))
    ]
    if len(items) != 1 or items[0].available is False or items[0].name in blocked_names:
        return None
    reply = ONE_PORTION_REPLY[language].format(dish=items[0].name)
    if preparation_time:
        reply += " " + PREP_TIME_REPLY[language]
    return reply
