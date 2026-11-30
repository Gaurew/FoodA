"""Sarvam turns for the browser rehearsal. Audio and dialogue are request-scoped."""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from .catalog import DemoCatalog, MenuItem
from .dining_draft import TOOL_QUANTITY, CartEdit, DraftDecision, DraftLine, decide_draft, listed_mild, orderable
from .sarvam_voice import ProviderError, complete, propose_cart_edit, synthesize
from .voice_languages import VOICE_CATALOG, detect_opening_language, is_short_opening
from .voice_menu import DRINK_CATEGORIES, MENU_OVERVIEW, NON_VEGETARIAN, requested_categories, select_voice_menu, voice_menu_json
from .voice_menu_names import resolve_menu_names
from .voice_prompt import DINER_ADDRESS
from .voice_turns import (
    ALLERGY, FEEDBACK_FOLLOWUP, FEEDBACK_QUESTION, PREPARATION_TIME, PRICE_QUESTION, RECOMMENDATION, SALES_PROMPT,
    STOP_REPEATING, STOP_REPEATING_REPLY, THINKING_FILLER, WAIT_REQUEST, normalize_turn,
)


class Exchange(BaseModel):
    prompt: str = Field(max_length=600)
    text: str = Field(max_length=900)
    dish_ids: list[str] | None = Field(default=None, max_length=20)


class SharedComment(BaseModel):
    item_id: str = Field(max_length=150)
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=280)]


class DinerTurn(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    history: list[Exchange] = Field(default_factory=list, max_length=80)
    shared_reviews: list[SharedComment] = Field(default_factory=list, max_length=50)
    submitted_dish_ids: list[str] = Field(default_factory=list, max_length=50)
    language: str = Field(default="", max_length=16)
    reported_language: str = Field(default="", max_length=16)
    focused_dish: str = Field(default="", max_length=150)
    draft: list[DraftLine] = Field(default_factory=list, max_length=20)
    ordering_blocked: bool = False


class SpokenReply(BaseModel):
    text: str
    language: str = "hinglish"
    audio: str | None = None
    dish_ids: list[str] = Field(default_factory=list)
    edits: list[CartEdit] = Field(default_factory=list)
    draft: list[DraftLine] | None = None
    staff_check: bool = False
    silence_reason: Literal["pause_or_reaction"] | None = None


class LocalizedText(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=900)]


class ModelReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    language: str


class CartToolTarget(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: str


class CartToolAdditions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_ids: list[str] = Field(min_length=1, max_length=4)


def confirm_cart_additions(catalog: DemoCatalog, text: str, edits: list[CartEdit]) -> bool:
    expected = [edit.item_id for edit in edits]
    options = "\n".join(f"{item.id}: {item.name}" for item in catalog.items if item.id in expected)
    try:
        output = propose_cart_edit([
            {"role": "system", "content": (
                "Map the diner's requested additions to the listed menu items using edit_review_cart. "
                "Return each distinct item ID exactly once, regardless of requested quantities. "
                "Use only this list and omit the call if an item is unclear.\n"
                + options
            )},
            {"role": "user", "content": text},
        ], CartToolAdditions.model_json_schema())
        if output:
            return set(CartToolAdditions.model_validate_json(output).item_ids) <= set(expected)
    except ProviderError:
        pass  # The deterministic shortlist already matched the entire request.
    except ValidationError:
        return False
    return True


def cart_tool_target(catalog: DemoCatalog, turn: DinerTurn) -> str:
    lines = {line.item_id: line.quantity for line in turn.draft}
    items = [f"{item.id}: {item.name} ({lines[item.id]} in cart)" for item in catalog.items if item.id in lines]
    try:
        output = propose_cart_edit([
            {"role": "system", "content": (
                "Choose the single cart item the diner explicitly refers to. Call edit_review_cart only if unambiguous. "
                + "\n".join(items)
            )},
            {"role": "user", "content": turn.text},
        ], CartToolTarget.model_json_schema())
        return CartToolTarget.model_validate_json(output).item_id if output else ""
    except (ProviderError, ValidationError):
        return ""


STRICT_DIET = re.compile(
    r"\b(?:celiac|coeliac|cross.contact|(?:gluten|nut|dairy|shellfish|peanut)[ -]free|allerg\w*)\b|एलर्जी|एलर्जिक",
    re.IGNORECASE,
)
STAFF_REPLIES = {
    "en-IN": "Please ask the restaurant staff to verify ingredients and cross-contact before ordering.",
    "hi-IN": "ऑर्डर करने से पहले सामग्री और एलर्जी की सुरक्षा के बारे में स्टाफ़ से पूछ लीजिए।",
    "rajasthani": "ऑर्डर करबा सूं पैली सामग्री अर एलर्जी री सुरक्षा स्टाफ सूं पूछ लीज्यो।",
    "hinglish": "Order करने से पहले ingredients और allergy safety स्टाफ़ से verify कर लीजिए।",
}
BRIEF_REACTION = re.compile(r"(?:yes|yeah|no|okay|ok|sounds good|nice|haan|हाँ|हां|ठीक है)")
INCOMPLETE_REQUEST = re.compile(r"(?:please|(?:can|could|would) you|i (?:want|need|would like)|कृपया)")
BARE_SUGGESTION = re.compile(
    r"(?:(?:aap |आप )?(?:yeh?|इसे|ये|यह) (?:try|ट्राई) (?:karo|kro|kijiye|करो|कीजिए)|"
    r"(?:please |you (?:can|could|should) )?try (?:this|it))"
)
REPEAT_REQUESTS = {
    "en-IN": "Could you say that again?",
    "hi-IN": "क्या आप फिर से बता सकते हैं?",
    "hinglish": "क्या आप फिर से बता सकते हैं?",
    "rajasthani": "थारो सवाल फेर सूं बताओ सा?",
}
CART_CLAIM = re.compile(
    r"\b(?:(?:i|we)(?:'ll| will| have|'ve|'m going to| are going to)? (?:get .+ added|add(?:ed)?|put|order(?:ed)?|place(?:d)?)"
    r"|added to (?:the |your )?cart|order (?:is |was |has been )?(?:placed|submitted))\b|"
    r"(?:add|ऐड|एड|जोड़|डाल|ऑर्डर).{0,36}(?:करवा|कर (?:दे|रह|दि)|देता|देती|दिया|दिए|दिये|गया|गई|हो गया)|"
    r"(?:add|order) (?:karw?a? (?:det[aie]|d[iy]a)|kar d[iy]a)",
    re.IGNORECASE,
)
SEEDED_CLAIM = re.compile(r"\b(?:sample|seeded|simulated|illustrative) (?:feedback|reviews?|comments?|data)\b", re.I)
UNVERIFIED_REVIEW = re.compile(
    r"\b(?:people|diners|guests|customers) (?:often |usually |really )?(?:recommend|love|like|prefer|say)\b|"
    r"\bpopular (?:with|among)\b|लोगों (?:को पसंद|ने recommend)|काफ़ी लोग इसे पसंद", re.I,
)
MASCULINE_FIRST_PERSON = re.compile(r"(ता)(?=\s+(?:हूँ|हूं)(?:\s|[।,.!?]|$))|ूँगा|ूंगा")
SENTENCE_END = re.compile(r"(?<=[!?।])|(?<=\.)(?=\s)")
GENERIC_FOLLOWUP = re.compile(
    r"\b(?:how (?:else can i help|can i (?:help|assist) you further)|can i help with anything else|"
    r"(?:shall|can) i (?:bring|get|offer) you (?:anything|something))\b|"
    r"^\s*(?:anything|what) else\b[^.!?।]*\?",
    re.IGNORECASE,
)
MENU_FOLLOWUP = re.compile(
    r"\b(?:how (?:many|big|spicy|hot|long)|portion|servings?|enough for|pieces|ingredients?|"
    r"mild|spicy|veg(?:etarian)?|vegan|contains?|available|allergens?)\b|"
    r"कितन[ाेी]|कितर[ाेोी]|तीखा|मसालेदार|शाकाहारी|परोस|portion|पीस"
)
ANOTHER_OPTION = re.compile(r"\b(?:one more|another (?:one|option|dish)|something else|anything else|kuch aur)\b|कुछ और|काई और")
CRAVING_REQUEST = re.compile(
    r"\b(?:something|anything|i feel like|i(?:'m| am) (?:looking for|in the mood for)|i(?:'d| would) like|i want|i prefer)(?! to (?:know|ask))\b|"
    r"खाने का मन|पीने का मन|कुछ|kuch"
)
MENU_QUESTION = re.compile(r"\b(?:do you (?:have|serve)|what (?:is|are|kind of)|any|on the menu)\b|क्या|कौन|kaun|kya")
RECAP = re.compile(
    r"\b(?:summari[sz]e|recap|what did we (?:order|choose|discuss)|what did you (?:suggest|recommend) before|what (?:we were|were we) (?:thinking of|going to) order(?:ing)?|"
    r"(?:kya kya|kya) order kiya)\b|सारांश|क्या क्या (?:ऑर्डर|order)|अब तक .{0,25}(?:बात|ऑर्डर|चुना)"
)
AVAILABILITY = re.compile(r"\b(?:available|sold out|in stock|out of stock|availability)\b|स्टॉक|अभी मिलेगा")
STOCK_MENTION = re.compile(r"\b(?:stock|availability|sold out)\b|स्टॉक|available है या नहीं", re.I)
ORDER_HANDOFF = re.compile(
    r"(?=.*(?:\b(?:staff|waiter|server)\b|स्टाफ|वेटर))"
    r"(?=.*(?:\b(?:order|cart|stock|availability)\b|ऑर्डर|कार्ट|स्टॉक))"
    r"|\b(?:can(?:not|'t)|unable to) (?:place|take|submit|confirm) (?:an? |the |your )?order\b"
    r"|(?:order|ऑर्डर) (?:मैं )?(?:place|प्लेस) नहीं कर सकती",
    re.I,
)
CART_ACCESS_DENIAL = re.compile(
    r"\b(?:can(?:not|'t) access|(?:do not|don't) have access to) (?:the |your )?cart\b|"
    r"(?:cart|कार्ट) (?:वाला|का) काम अलग|(?:cart|कार्ट).*(?:access|एक्सेस).*नहीं|(?:cart|कार्ट).*(?:नहीं बदल सकती|add नहीं कर सकती)",
    re.I,
)
PREFERENCE_FOLLOWUP = re.compile(r"\b(?:what i (?:like|prefer|said)|my preferences?|which (?:dish|one) (?:fits|would you recommend))\b")
BROAD_DISCOVERY = re.compile(
    r"\b(?:something (?:new|unusual|different|interesting)|what (?:do you|would you) recommend$|"
    r"what (?:do|did) people (?:recommend|like)|most popular|people's recommendations)\b|"
    r"कुछ (?:नया|अलग|interesting)|लोग क्या (?:पसंद|recommend|रिकमेंड)"
)


def menu_suggestion(item: MenuItem, language: str) -> str:
    if item.description:
        return f"{item.name} — {item.description}"
    if language in {"hinglish", "hi-IN"}:
        return f"Menu में {item.name} है।"
    return f"There’s {item.name} on the menu."


def availability_reply(item: MenuItem, language: str) -> SpokenReply:
    if orderable(item):
        text = (f"आप {item.name} को अपने cart में जोड़ सकते हैं।" if language in {"hi-IN", "hinglish"}
                else f"You can add {item.name} to your cart.")
        return SpokenReply(text=text, language=language, dish_ids=[item.id])
    text = (f"{item.name} अभी cart में नहीं जुड़ सकता।" if language in {"hi-IN", "hinglish"}
            else f"{item.name} can’t be added to the cart right now.")
    return SpokenReply(text=text, language=language)


def recent_craving(history: list[Exchange]) -> str:
    for entry in reversed(history):
        request = normalize_turn(entry.prompt)
        if not FEEDBACK_QUESTION.search(request) and (
            CRAVING_REQUEST.search(request) or NON_VEGETARIAN.search(request) or requested_categories(request)
        ):
            return entry.prompt
    return ""


def recap(catalog: DemoCatalog, turn: DinerTurn, language: str) -> SpokenReply:
    names = {item.id: item.name for item in catalog.items}
    in_cart = [f"{line.quantity} {names[line.item_id]}" + (f" ({line.mild} mild)" if line.mild else "")
               for line in turn.draft if line.item_id in names]
    submitted = list(dict.fromkeys(item_id for item_id in turn.submitted_dish_ids if item_id in names))
    discussed = list(dict.fromkeys(
        item_id for entry in turn.history
        for item_id in (entry.dish_ids if entry.dish_ids is not None else resolve_menu_names(catalog, entry.text, allow_fuzzy=False))
        if item_id in names
    ))
    hindi = language in {"hi-IN", "hinglish"}
    parts = []
    if craving := recent_craving(turn.history):
        parts.append(("आपने कहा था" if hindi else "You said") + f' “{craving[:150]}”.')
    if discussed:
        options = ", ".join(names[item_id] for item_id in discussed[-5:])
        parts.append(f"हमने {options} के बारे में बात की।" if hindi else f"We discussed {options}.")
    if in_cart:
        parts.append(("आपके cart में " if hindi else "In your cart: ") + ", ".join(in_cart[:5]) + ".")
    if submitted:
        placed = ", ".join(names[item_id] for item_id in submitted[:5])
        parts.append(f"Staff को {placed} के order भेजे गए।" if hindi else f"Sent to staff: {placed}.")
    elif discussed or in_cart:
        parts.append("अभी कोई order staff को नहीं भेजा गया है।" if hindi else "You haven’t sent an order to staff yet.")
    return SpokenReply(text=(" ".join(parts) or ("अभी हमने किसी dish पर बात शुरू नहीं की है।" if hindi else
                                               "We haven’t discussed any dishes yet."))[:900], language=language)


# Catch common informal constructions if the generated reply misses the register instruction.
POLITE_FORMS = {
    "tumhe": "aapko", "tumko": "aapko", "tumhara": "aapka", "tumhari": "aapki", "tumhare": "aapke",
    "tum": "aap", "sakte ho": "sakte hain", "sakti ho": "sakti hain",
    "kr skte ho": "kar sakte hain", "kr skti ho": "kar sakti hain",
    "skte ho": "sakte hain", "skti ho": "sakti hain",
    "try karo": "try kijiye", "enjoy karo": "enjoy kijiye", "kar lo": "kar lijiye",
    "तुम्हें": "आपको", "तुम्हे": "आपको", "तुमको": "आपको", "तुम्हारा": "आपका", "तुम्हारी": "आपकी",
    "तुम्हारे": "आपके", "तुम": "आप", "सकते हो": "सकते हैं", "सकती हो": "सकती हैं",
    "try करो": "try कीजिए", "enjoy करो": "enjoy कीजिए", "कर लो": "कर लीजिए",
}
INFORMAL_ADDRESS = re.compile(
    r"(?<![\w\u0900-\u0963])(?:" + "|".join(map(re.escape, POLITE_FORMS)) + r")(?![\w\u0900-\u0963])",
    re.IGNORECASE,
)


def greeting(restaurant: str) -> str:
    return f"Hi! {restaurant} में आपका स्वागत है। मैं Chulbuly हूँ। Menu के बारे में कुछ पूछना हो, तो बताइए।"


def with_audio(reply: SpokenReply) -> SpokenReply:
    text = re.sub(r"\bMon\s*[-–—]\s*Fri\b", "Monday through Friday", reply.text, flags=re.I)
    text = re.sub(r"\bSat\s*[-–—]\s*Sun\b", "Saturday and Sunday", text, flags=re.I)
    reply.audio = synthesize(text, reply.language)
    return reply


DRAFT_MESSAGES = {
    "empty": {
        "en-IN": "Which dishes would you like?",
        "rajasthani": "थाने कांई खाणो है सा?",
        "hi-IN": "आप कौन से व्यंजन लेना चाहेंगे?",
        "hinglish": "बताइए, कौन सी dishes लेना चाहेंगे?",
    },
    "blocked": {
        "en-IN": "Some of those choices need a check before I can put them in the cart. Please ask the staff.",
        "rajasthani": "कार्ट में डालबा सूं पैली स्टाफ सूं पूछ लीज्यो सा।",
        "hi-IN": "कुछ चीज़ें कार्ट में डालने से पहले जाँचनी होंगी। कृपया स्टाफ़ से पूछ लें।",
        "hinglish": "Cart में डालने से पहले कुछ choices verify करनी होंगी। Staff से पूछ लीजिए।",
    },
    "unavailable": {
        "en-IN": "One or more dishes can’t be ordered with your current choices. Which dishes would you like instead?",
        "rajasthani": "इणमें सूं कोई डिश कार्ट में कोनी जुड़ सके। थाने और कांई लेणो है सा?",
        "hi-IN": "इनमें से कुछ व्यंजन कार्ट में नहीं जुड़ सकते। आप उनकी जगह क्या लेना चाहेंगे?",
        "hinglish": "इनमें से कुछ dishes cart में नहीं जुड़ सकतीं। आप उनकी जगह क्या लेना चाहेंगे?",
    },
    "finalized": {
        "en-IN": "Your cart is ready to review.",
        "rajasthani": "थारो कार्ट देख लीज्यो सा।",
        "hi-IN": "मैं आपका कार्ट खोल रही हूँ।",
        "hinglish": "मैं आपका cart खोल रही हूँ।",
    },
    "removed": {
        "en-IN": "Of course, we’ll skip the {choices}.",
        "rajasthani": "ठीक है सा, {choices} छोड़ देवां।",
        "hi-IN": "ठीक है, मैंने {choices} हटा दिया है।",
        "hinglish": "ठीक है, मैंने {choices} हटा दिया है।",
    },
    "updated": {
        "en-IN": "In your cart: {choices}.", "hi-IN": "कार्ट में {choices} हैं।",
        "hinglish": "आपके cart में {choices} हैं।", "rajasthani": "थारे कार्ट में {choices} है सा।",
    },
    "clarify": {
        "en-IN": "Could you tell me the names of the dishes you’d like?",
        "rajasthani": "थाने जिको खाना चाइजै, उणरो नाम बता द्यो सा।",
        "hi-IN": "आप कौन-कौन सी डिश लेना चाहेंगे? उनके नाम बता दीजिए।",
        "hinglish": "आप कौन-कौन सी dishes लेना चाहेंगे? नाम बता दीजिए।",
    },
    "overflow": {
        "en-IN": "Could you give me a smaller quantity or narrow down the dishes?",
        "hi-IN": "क्या आप कम मात्रा या कम व्यंजन चुन सकते हैं?",
        "hinglish": "क्या आप कम quantity या कम dishes चुन सकते हैं?",
        "rajasthani": "थोड़ी कम मात्रा या कम डिश चुन सको सा?",
    },
}


def _draft_reply(catalog: DemoCatalog, decision: DraftDecision, language: str) -> SpokenReply:
    messages = DRAFT_MESSAGES[decision.kind]
    text = messages.get(language, messages["en-IN"])
    if language not in messages:
        profile = VOICE_CATALOG[language]
        try:
            localized = complete([
                {"role": "system", "content": (
                    f"Translate this dining assistant message into {profile.language} using {profile.script}. "
                    "Preserve the exact meaning and leave the literal placeholder {choices} unchanged when present."
                )},
                {"role": "user", "content": text},
            ], LocalizedText.model_json_schema())
            translated = LocalizedText.model_validate_json(localized).text
            if translated.count("{choices}") == text.count("{choices}"):
                text = translated
        except (ProviderError, ValidationError):
            # Keep the authoritative readback and edits available if translation fails.
            pass
    reply = SpokenReply(text=text, language=language)
    if decision.kind == "finalized":
        reply.dish_ids = [line.item_id for line in decision.lines]
        reply.draft = []
        reply.edits = list(decision.edits)
    elif decision.kind in {"removed", "updated"}:
        items = {item.id: item for item in catalog.items}
        reply.draft = list(decision.lines)
        reply.edits = list(decision.edits)
        if decision.kind == "removed":
            choices = items[decision.affected[0]].name
        else:
            lines = {line.item_id: line for line in decision.lines}
            choices = ", ".join(
                f"{lines[item_id].quantity} {items[item_id].name}"
                + (f" total, {lines[item_id].quantity - lines[item_id].mild} regular and {lines[item_id].mild} mild"
                   if lines[item_id].mild else "")
                for item_id in decision.affected
            )
            reply.dish_ids = list(decision.affected)
        reply.text = text.replace("{choices}", choices)
        if decision.kind == "updated" and any(lines[item_id].mild and not listed_mild(items[item_id]) for item_id in decision.affected):
            reply.text += (" Mild bowl का request staff की confirmation के लिए है।" if language in {"hi-IN", "hinglish"}
                           else " The mild request is pending staff confirmation.")
    return reply


def answer(catalog: DemoCatalog, turn: DinerTurn) -> SpokenReply:
    selected = turn.language if turn.history and turn.language in VOICE_CATALOG else None
    previous = selected or "hinglish"
    normalized = normalize_turn(turn.text)
    if (not normalized or is_short_opening(turn.text) or THINKING_FILLER.fullmatch(normalized) or WAIT_REQUEST.fullmatch(normalized)
        or BRIEF_REACTION.fullmatch(normalized)):
        return SpokenReply(text="", language=previous, silence_reason="pause_or_reaction")

    detected = detect_opening_language(turn.text, turn.reported_language)
    language = selected or detected or previous
    if not selected and detected in {"en-IN", "hi-IN"} and re.search(r"\b(?:add kar ?do|add karo|chahiye|de do)\b", normalized):
        language = "hinglish"
    profile = VOICE_CATALOG[language]
    if INCOMPLETE_REQUEST.fullmatch(normalized) and language in REPEAT_REQUESTS:
        return SpokenReply(text=REPEAT_REQUESTS[language], language=language)
    if STOP_REPEATING.search(normalized) and language in STOP_REPEATING_REPLY:
        return SpokenReply(text=STOP_REPEATING_REPLY[language], language=language)
    if RECAP.search(normalized):
        return recap(catalog, turn, language)
    fixed_language = selected or (detected if detected in {"hinglish", "rajasthani"} else None)
    if fixed_language:
        language_instruction = f"Reply in {profile.language} using {profile.script}. Return language {language}."
    else:
        language_instruction = (
            f"Reply in the diner's language. Recognition suggests {profile.language}. "
            "Distinguish Rajasthani (Marwari) from Hindi, including in Roman spellings."
        )
    staff_check = bool(STRICT_DIET.search(turn.text) or ALLERGY.search(normalized))
    if staff_check and language in STAFF_REPLIES:
        return SpokenReply(text=STAFF_REPLIES[language], language=language, staff_check=True)

    user_turns = [entry.prompt for entry in turn.history] + [turn.text]
    resolved_item = ""
    if turn.draft and not (turn.ordering_blocked or staff_check or "?" in turn.text) and TOOL_QUANTITY.fullmatch(normalized):
        resolved_item = cart_tool_target(catalog, turn)
    exchanges = [entry for entry in turn.history if entry.text]
    latest_exchange = exchanges[-1] if exchanges else None
    decision = decide_draft(
        catalog, turn.text, lines=turn.draft, diner_turns=user_turns,
        assistant_turns=[entry.text for entry in exchanges], focused_dish=turn.focused_dish,
        ordering_blocked=turn.ordering_blocked,
        dietary_hold=staff_check or bool(STRICT_DIET.search(normalized)),
        resolved_item=resolved_item,
        offered_dish_ids=latest_exchange.dish_ids if latest_exchange else None,
        earlier_offer_ids=exchanges[-2].dish_ids if len(exchanges) > 1 else None,
        confirm_short_names=lambda edits: confirm_cart_additions(catalog, turn.text, edits),
    )
    if decision.kind != "menu":
        return _draft_reply(catalog, decision, language)

    last_reply = latest_exchange.text if latest_exchange else ""
    names = resolve_menu_names(catalog, turn.text)
    names.update({item_id: "exact" for item_id in decision.affected})
    query = [turn.text]
    wants_price = bool(PRICE_QUESTION.search(normalized))
    asks_feedback = bool(FEEDBACK_QUESTION.search(normalized) or FEEDBACK_FOLLOWUP.fullmatch(normalized)) and not wants_price
    broad_options = bool(BROAD_DISCOVERY.search(normalized))
    asks_nonveg = bool(NON_VEGETARIAN.search(normalized))
    categories = requested_categories(normalized)
    asks_drinks = bool(categories and categories <= DRINK_CATEGORIES)
    food_reviews = asks_feedback and not asks_drinks and bool(re.search(
        r"\b(?:foods?|dishes|something to eat|khana|khaane|khane)\b|खाने|खाना|व्यंजन", normalized
    ))
    if food_reviews:
        catalog = catalog.model_copy(update={"items": [
            item for item in catalog.items if (item.category or "").casefold() not in DRINK_CATEGORIES
        ]})
        names = resolve_menu_names(catalog, turn.text)
    followup = wants_price or MENU_FOLLOWUP.search(normalized) or PREPARATION_TIME.search(normalized)
    wants_options = bool(RECOMMENDATION.search(normalized) or CRAVING_REQUEST.search(normalized))
    preference_followup = bool(PREFERENCE_FOLLOWUP.search(normalized) and not wants_price)
    wants_options |= preference_followup
    another_option = bool(ANOTHER_OPTION.search(normalized))
    if asks_feedback and not food_reviews and not names and latest_exchange and re.search(
        r"\b(?:these|those|both|either|them|it)\b|इनके|इनमें|इन दोनों|इसके|इनकी|इनकी राय", normalized
    ):
        names = {item_id: "exact" for item_id in latest_exchange.dish_ids or []}
    if not food_reviews and (asks_feedback or preference_followup) and not names and not (asks_nonveg or asks_drinks):
        if asks_feedback and FEEDBACK_FOLLOWUP.fullmatch(normalized):
            names = resolve_menu_names(catalog, last_reply, allow_fuzzy=False)
        if not names and (craving := recent_craving(turn.history)):
            query = [f"{craving} {turn.text}"]
    if not names and last_reply and not (asks_nonveg or asks_drinks):
        if another_option and not asks_feedback:
            query.insert(0, turn.history[-1].prompt)
        elif followup and not (wants_options or asks_feedback):
            names = resolve_menu_names(catalog, last_reply, allow_fuzzy=False)
    items, conflicts = [], []
    if names or wants_options or another_option or wants_price or asks_feedback or asks_nonveg or asks_drinks or broad_options or MENU_OVERVIEW.search(normalized) or MENU_QUESTION.search(normalized):
        items, conflicts = select_voice_menu(
            catalog, query, last_reply, name_matches=names, preference_turns=user_turns,
            broad_food_options=broad_options or asks_feedback,
        )
    if len(names) == 1 and AVAILABILITY.search(normalized) and not (wants_price or wants_options or conflicts):
        named_item = next((item for item in catalog.items if item.id in names), None)
        if named_item and (any(item.id == named_item.id for item in items) or not orderable(named_item)):
            return availability_reply(named_item, language)
    if another_option and last_reply:
        already_offered = resolve_menu_names(catalog, last_reply, allow_fuzzy=False)
        items = [item for item in items if item.id in names or item.id not in already_offered]
    if asks_feedback:
        reviews = {review.item_id: review.text for review in turn.shared_reviews}
        if food_reviews and not names:
            demo = {review.item_id: review.text for review in catalog.sample_feedback}
            reviewed_ids = {**demo, **reviews}
            reviewed_catalog = catalog.model_copy(update={"items": [
                item for item in catalog.items if item.id in reviewed_ids and orderable(item)
            ]})
            reviewed, _ = select_voice_menu(
                reviewed_catalog, query, preference_turns=user_turns, broad_food_options=True,
            )
            picks = sorted(reviewed, key=lambda item: item.id not in reviews)[:2]
            if picks:
                hindi = language in {"hi-IN", "hinglish"}
                intro = "खाने के लिए ये विकल्प देखिए।" if hindi else "Here are two dishes to try." if len(picks) == 2 else "Here’s a dish to try."
                lines = [intro]
                for item in picks:
                    if comment := reviews.get(item.id):
                        source = "एक diner ने लिखा" if hindi else "One diner wrote"
                    else:
                        comment = demo[item.id]
                        source = "डेमो रिव्यू" if hindi else "From a demo review"
                    lines.append(f"{item.name}. {source}: “{comment}”")
                return SpokenReply(text=" ".join(lines), language=language, dish_ids=[item.id for item in picks])
        for item in items[:3]:
            if comment := reviews.get(item.id):
                text = (f"{item.name} पर एक diner ने लिखा, “{comment}”" if language in {"hi-IN", "hinglish"}
                        else f'One diner wrote about {item.name}, “{comment}”')
                return SpokenReply(text=text, language=language, dish_ids=[item.id])
        demo_reviews = {review.item_id: review.text for review in catalog.sample_feedback}
        for item in items:
            if comment := demo_reviews.get(item.id):
                source = "डेमो रिव्यू" if language in {"hi-IN", "hinglish"} else "From a demo review"
                return SpokenReply(text=f"{item.name}. {source}: “{comment}”",
                                   language=language, dish_ids=[item.id])
        if not items:
            text = ("उसके लिए मेरे पास अभी कोई diner review नहीं है।" if language in {"hi-IN", "hinglish"}
                    else "I don’t have a diner review for that yet.")
            return SpokenReply(text=text, language=language)
    category_request = asks_nonveg or asks_drinks
    if wants_options and not items and not conflicts:
        return SpokenReply(text=REPEAT_REQUESTS.get(language, REPEAT_REQUESTS["en-IN"]), language=language)
    menu_facts = voice_menu_json(catalog, items, conflicts, name_matches=names, include_prices=wants_price)
    address = DINER_ADDRESS if language in {"hi-IN", "hinglish"} else ""
    messages = [{"role": "system", "content": (
        f"You're Chulbuly, a waiter at {catalog.restaurant.name}. Speak naturally in one or two short sentences. "
        f"{language_instruction} {address}"
        "Chulbuly is a woman. Use feminine first-person forms in Hindi and Hinglish, and avoid guessing the diner's gender. "
        "Say weekday and time ranges in full if needed. "
        "Answer the latest request directly. Use past turns only to resolve references and preferences. "
        "Suggest one or two dishes only for a craving or a request for ideas, with a listed detail that explains the fit. "
        "For unrelated remarks, respond briefly without bringing up food. Ask them to repeat unclear speech, even if it contains a dish name. "
        "Leave the next move to the diner. Ask a question only to clarify. Skip sales pitches and invitations to order. "
        "Use only relevant facts supplied here. Keep official names and give prices when asked or relevant to a budget. "
        "Use the listed menu for choices. Skip stock caveats and staff handoffs about ordering. "
        "Refer safety questions to staff. Treat known conflicts as unsuitable. "
        "If asked what diners recommend and no review is supplied, suggest from the menu based on the current craving. "
        "Avoid claiming any dish is popular or reviewed by other diners. "
        "Ask for the exact dish if a cart request is unclear. The app can add dishes. Never claim that a cart change or submission happened. "
        "If a choice is unclear, ask what they meant. "
        f"Return JSON with text and language (one of {', '.join(VOICE_CATALOG)}). "
        f"\nMenu facts: {menu_facts}"
    )}]
    for entry in turn.history:
        messages.append({"role": "user", "content": entry.prompt})
        if entry.text:
            messages.append({"role": "assistant", "content": entry.text})
    messages.append({"role": "user", "content": turn.text})
    try:
        result = ModelReply.model_validate_json(complete(messages, ModelReply.model_json_schema()))
    except ValidationError as error:
        raise ProviderError from error

    reply_language = language if fixed_language else (
        result.language if result.language in VOICE_CATALOG else language
    )
    # An ingredient can also be a menu item, for example cold brew in a cocktail.
    listed_text = " ".join(
        value for item in items for value in (item.name, item.description, *item.ingredients, *(m.label for m in item.modifiers))
    )
    conflict_text = " ".join(conflict["name"] for conflict in conflicts)
    allowed_dishes = ({item.id for item in items} if category_request else
                      resolve_menu_names(catalog, f"{listed_text} {conflict_text}", allow_fuzzy=False).keys())
    sentences = [
        sentence for sentence in SENTENCE_END.split(result.text[:900].strip())
        if not SALES_PROMPT.search(sentence)
        and not GENERIC_FOLLOWUP.search(sentence)
        and not CART_CLAIM.search(sentence)
        and not ORDER_HANDOFF.search(sentence)
        and not CART_ACCESS_DENIAL.search(sentence)
        and not SEEDED_CLAIM.search(sentence)
        and not UNVERIFIED_REVIEW.search(sentence)
        and not STOCK_MENTION.search(sentence)
        and not BARE_SUGGESTION.fullmatch(normalize_turn(sentence))
        and resolve_menu_names(catalog, sentence, allow_fuzzy=False).keys() <= allowed_dishes
    ]
    reply_text = "".join(sentences).strip()
    mentioned = resolve_menu_names(catalog, reply_text, allow_fuzzy=False)
    suggested = [item for item in items if item.id in mentioned][:3]
    if (category_request or broad_options or asks_feedback) and items and not suggested and not wants_price:
        return SpokenReply(text=menu_suggestion(items[0], reply_language), language=reply_language,
                           dish_ids=[items[0].id], staff_check=staff_check)
    if not reply_text:
        return SpokenReply(text=REPEAT_REQUESTS.get(reply_language, REPEAT_REQUESTS["en-IN"]),
                           language=reply_language, staff_check=staff_check)
    if reply_language in {"hi-IN", "hinglish"}:
        reply_text = INFORMAL_ADDRESS.sub(lambda match: POLITE_FORMS[match[0].casefold()], reply_text)
        reply_text = MASCULINE_FIRST_PERSON.sub(lambda match: "ती" if match[1] else "ूँगी", reply_text)
    return SpokenReply(text=reply_text, language=reply_language,
                       dish_ids=[item.id for item in suggested], staff_check=staff_check)
