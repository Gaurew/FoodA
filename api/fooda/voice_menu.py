"""Select a small set of catalog facts for a console reply."""

import json
import re

from .catalog import DemoCatalog, MenuItem, izipizi_sample_recommendations
from .voice_menu_names import resolve_menu_names
from .voice_turns import CHICKEN_INGREDIENT, RECOMMENDATION, avoids_chicken, normalize_turn


MENU_MATCH_LIMIT = 6
MENU_WORD = re.compile(r"[a-z0-9]+")
MENU_STOP_WORDS = set(
    "about add all and any are can could did does feel for from give had has have how its just like may menu "
    "more need one only out please should some something tell than that the their them then there these they "
    "this those today too try two very want was were what when where which who will with would you your "
    "aur hai hain kar karo kaha kya mein mujhe tha woh yeh recommend recommends recommendation recommendations interesting unusual ".split()
)
MENU_SYNONYMS = {
    "रामेन": "ramen", "रैमेन": "ramen", "उडोन": "udon", "नूडल्स": "noodles",
    "soupy": "soup broth", "creamy": "cream creamy", "ramyeon": "ramen",
    "पालक": "spinach", "sojo": "soju", "whisky": "whiskey", "wisky": "whiskey",
    "comfort": "comforting creamy broth", "comforting": "comforting creamy broth",
}
MENU_SYNONYM = re.compile(r"(?<!\w)(?:" + "|".join(MENU_SYNONYMS) + r")(?!\w)")
NO_FISH = re.compile(
    r"\b(?:no|without|avoid|don't (?:want|eat)|do not (?:want|eat)) fish\b|"
    r"(?:fish|मछली|फिश) नहीं"
)
FISH_OKAY = re.compile(r"\bfish is (?:fine|okay|ok)\b|(?:fish|मछली|फिश) चलेग[ाी]")
FISH_INGREDIENT = re.compile(r"\b(?:fish|anchov(?:y|ies)|bonito|salmon|tuna|dashi|hamachi|yellowtail|snapper)\b", re.I)
MENU_OVERVIEW = re.compile(r"what (?:do you have|is available)|available है|मेन्यू|menu options")
DIM_SUM = re.compile(r"\bdim[ -]?(?:sum|sim)s?\b|डिम\s*स[मं]")
WHISKY = re.compile(r"\b(?:whisky|whiskey|wisky)\b|व्हिस्की")
SOJU = re.compile(r"\b(?:soju|sojo)\b|सोजू")
DRINKS = re.compile(r"\b(?:drinks?|beverages?|something to drink|peene ke liye)\b|ड्रिंक्स?|पीने के लिए|पीने का मन")
ORDINAL = re.compile(r"(?:(?:the )?(?:first|second|third) (?:one|option)|पहला वाला|दूसरा वाला)")
VEGETARIAN_PREFERENCE = re.compile(
    r"\b(?:i am|i'm|i eat only|only|main|mein) (?:a )?(?:vegetarian|veg)\b|"
    r"(?:मैं|सिर्फ) (?:vegetarian|veg|शाकाहारी)\b|शाकाहारी हूँ"
)
VEGETARIAN_LABELS = {"vegetarian", "vegan"}
NON_VEGETARIAN = re.compile(r"\b(?:non[ -]?veg(?:etarian)?|apart from veg)\b|नॉन[ -]?वेज|मांसाहारी")
MEAT_OR_SEAFOOD = re.compile(r"\b(?:chicken|duck|pork|lamb|buff|beef|fish|prawns?|shrimp|calamari)\b", re.I)
VEGETARIAN_CRAVING = re.compile(
    r"\b(?:vegetarian|veg|vegan)\b|शाकाहारी"
)
NO_SPINACH = re.compile(r"\b(?:no|without|skip) spinach\b|(?:spinach|पालक).{0,35}(?:नहीं चाहिए|nahi chahiye)")
DRINK_CATEGORIES = {
    "asian highballs", "beer", "black bear boba", "brandy", "cocktails", "coffee cocktails",
    "gin", "kopi", "liqueurs & choya", "manual brews", "matcha & tea house", "rum", "sake",
    "single malt & pure malt", "smoothies", "soft beverages", "soju", "tequila & mezcal",
    "tonics & restoratives", "vodka", "whiskey",
}
SPIRIT_QUERY_WORDS = {
    "about", "any", "available", "can", "could", "drink", "drinks", "does", "give", "have",
    "had", "like", "list", "menu", "option", "options", "order", "please", "price", "recommend",
    "show", "some", "something", "then", "there", "this", "that", "try", "want", "what",
    "which", "with", "would", "you", "your", "kuch", "chahiye", "kar", "dete",
    "soju", "sojo", "whisky", "whiskey", "wisky",
}
FISH_ALTERNATIVE = {
    "en-IN": "{dish} lists {ingredient}. Please check with staff about fish in the broth or sauces.",
    "hi-IN": "{dish} में {ingredient} दिया है। Broth या sauce में मछली के बारे में स्टाफ़ से पूछ लें।",
    "hinglish": "{dish} में {ingredient} है। Broth या sauces में fish है या नहीं, staff से पूछ लें।",
    "rajasthani": "{dish} में {ingredient} लिख्यो है सा। Broth या sauces में माछली री बात स्टाफ सूं पूछ लीजो सा।",
}
SPINACH_CAVEAT = {
    "en-IN": "The menu doesn't list spinach in {dish}. Please check with the staff before ordering.",
    "hi-IN": "{dish} की सामग्री में पालक का ज़िक्र नहीं है। ऑर्डर से पहले स्टाफ़ से पूछ लें।",
    "hinglish": "{dish} की ingredient list में पालक नहीं लिखा है। Order से पहले staff से confirm कर लें।",
}


def menu_words(text: str) -> set[str]:
    text = DIM_SUM.sub("dimsum", text)
    text = MENU_SYNONYM.sub(lambda match: MENU_SYNONYMS[match[0]], text)
    return {word for word in MENU_WORD.findall(text) if len(word) >= 3} - MENU_STOP_WORDS


def requested_categories(text: str) -> set[str]:
    if WHISKY.search(text):
        return {"whiskey"}
    if SOJU.search(text):
        return {"soju"}
    if DRINKS.search(text):
        return DRINK_CATEGORIES
    if DIM_SUM.search(text):
        return {"dim sum and bao"}
    return set()


def avoids_fish(user_turns: list[str]) -> bool:
    for turn in reversed(user_turns):
        normalized = normalize_turn(turn)
        if NO_FISH.search(normalized):
            return True
        if FISH_OKAY.search(normalized):
            break
    return False


def listed_fish(item: MenuItem) -> str | None:
    return next((ingredient for ingredient in item.ingredients if FISH_INGREDIENT.search(ingredient)), None)


def select_voice_menu(
    catalog: DemoCatalog, user_turns: list[str], previous_reply: str = "",
    *, name_matches: dict[str, str] | None = None,
    preference_turns: list[str] | None = None,
    broad_food_options: bool = False,
    for_cart: bool = False,
) -> tuple[list[MenuItem], list[dict[str, str]]]:
    normalized_turns = [normalize_turn(turn) for turn in user_turns]
    latest = normalized_turns[-1] if normalized_turns else ""
    recent_turns = " ".join(normalized_turns[-4:])
    query = NO_FISH.sub("", re.sub(r"not too spicy", "mild", recent_turns))
    preference_turns = user_turns if preference_turns is None else preference_turns
    preferences = [normalize_turn(turn) for turn in preference_turns]
    exclude_fish = avoids_fish(preference_turns)
    exclude_chicken = avoids_chicken(preference_turns)
    focus = menu_words(re.sub(r"not too spicy", "mild", NO_FISH.sub("", latest)))
    background = menu_words(query)
    vegetarian = any(VEGETARIAN_PREFERENCE.search(turn) for turn in preferences)
    non_vegetarian = bool(NON_VEGETARIAN.search(latest))
    vegetarian = vegetarian and not non_vegetarian
    exclude_spinach = any(NO_SPINACH.search(turn) for turn in preferences)
    current_category = requested_categories(latest)
    if not current_category and RECOMMENDATION.search(latest):
        for earlier in reversed(normalized_turns[-4:-1]):
            current_category = requested_categories(earlier)
            if current_category:
                break

    spirit_name_words = set()
    if SOJU.search(latest) or WHISKY.search(latest):
        spirit_name_words = focus - SPIRIT_QUERY_WORDS

    if ORDINAL.fullmatch(latest):
        name_matches = resolve_menu_names(catalog, previous_reply, allow_fuzzy=False)
    elif name_matches is None:
        name_matches = resolve_menu_names(catalog, latest)
    if not name_matches and not non_vegetarian and (RECOMMENDATION.search(latest) or re.search(r"\b(?:something|anything|kuch)\b|कुछ", latest)):
        vegetarian |= bool(VEGETARIAN_CRAVING.search(latest))
    catalog_categories = {item.category.casefold() for item in catalog.items if item.category}
    current_category &= catalog_categories
    drink_request = bool(current_category and current_category <= DRINK_CATEGORIES)
    if non_vegetarian and name_matches and all(match == "fuzzy" for match in name_matches.values()):
        name_matches = {}
    if not for_cart and drink_request and name_matches:
        name_matches = {item.id: name_matches[item.id] for item in catalog.items if item.id in name_matches
                        and (item.category or "").casefold() in DRINK_CATEGORIES}
    conflicts: list[dict[str, str]] = []
    scored: list[tuple[int, MenuItem]] = []
    broad_candidates = []

    for item in catalog.items:
        if name_matches and item.id not in name_matches:
            continue
        if not name_matches and item.available is False:
            continue
        category = (item.category or "").casefold()
        if not for_cart and non_vegetarian and not drink_request and (category in DRINK_CATEGORIES
            or category == "izi deals" or VEGETARIAN_LABELS.intersection(item.attributes)
            or not (category.startswith("non veg") or MEAT_OR_SEAFOOD.search(" ".join((item.name, *item.ingredients))))):
            continue
        if vegetarian and category not in DRINK_CATEGORIES and not VEGETARIAN_LABELS.intersection(item.attributes):
            continue
        names = {normalize_turn(name) for name in (item.name, *item.aliases)}
        name_words = menu_words(" ".join(names))
        if spirit_name_words and not name_matches and (
            not spirit_name_words.intersection(name_words)
            or (category not in current_category and not current_category.intersection(name_words))
        ):
            continue
        if current_category and not name_matches and not spirit_name_words and category not in current_category:
            continue
        category_words = menu_words(category)
        listed_facts = " ".join((*item.attributes, *item.ingredients, item.description))
        if exclude_chicken and CHICKEN_INGREDIENT.search(f"{item.name} {listed_facts}"):
            continue
        facts = menu_words(normalize_turn(listed_facts))
        if exclude_spinach and "spinach" in facts:
            continue
        fish = listed_fish(item) if exclude_fish else None
        if not fish and category not in DRINK_CATEGORIES and item.available is not False:
            broad_candidates.append(item)
        latest_name = item.id in name_matches
        score = 100 * latest_name + 8 * len(focus & name_words) + 4 * len(background & name_words)
        score += 2 * len(background & (category_words | facts))
        if "ramen" in background and {"soup", "noodles"} <= category_words:
            score += 40
        elif {"soup", "broth"} & background and "soup" in category_words:
            score += 10
        if category in current_category:
            score += 1
        if not score:
            continue

        if fish:
            if latest_name or background & name_words:
                conflicts.append({"name": item.name, "listed_ingredient": fish})
            continue
        scored.append((score, item))

    scored.sort(key=lambda match: match[0], reverse=True)
    items = [item for _, item in scored[:MENU_MATCH_LIMIT]]
    if not items and not name_matches and not current_category and (broad_food_options or non_vegetarian):
        items = sorted(broad_candidates, key=lambda item: item.chef_specialty, reverse=True)[:3]
    if not items and not name_matches and not current_category and (RECOMMENDATION.search(latest) or MENU_OVERVIEW.search(latest)):
        items = [item for item in broad_candidates if item.chef_specialty][:3]

    return items, conflicts[:MENU_MATCH_LIMIT]


def voice_menu_json(
    catalog: DemoCatalog, items: list[MenuItem], conflicts: list[dict[str, str]],
    *, name_matches: dict[str, str] | None = None, include_prices: bool = True,
    include_demo_feedback: bool = False,
) -> str:
    dish_fields = []
    for item in items:
        fields = item.model_dump(mode="json", exclude={"id"})
        if not include_prices:
            fields.pop("price_rupees")
            for modifier in fields["modifiers"]:
                modifier.pop("price_rupees")
        fields = {key: value for key, value in fields.items() if key in {"price_rupees", "available"} or value}
        if name_matches and item.id in name_matches:
            fields["name_match"] = name_matches[item.id]
        dish_fields.append(fields)

    feedback = []
    if include_demo_feedback:
        examples = {review.item_id: review.text for review in catalog.sample_feedback}
        summaries = izipizi_sample_recommendations() if catalog.restaurant.id == "izipizi_street_kalyani_nagar" else {}
        for item in items:
            if item.available is False:
                continue
            if item.id in summaries:
                sample = summaries[item.id]
                feedback.append({
                    "dish": item.name, "kind": "seeded_feedback", "text": sample.text,
                    "responses": sample.responses, "would_recommend": sample.would_recommend,
                })
            elif item.id in examples:
                feedback.append({"dish": item.name, "kind": "seeded_feedback", "text": examples[item.id]})
            if len(feedback) == 2:
                break

    return json.dumps(
        {
            "currency": catalog.currency,
            "categories": list(dict.fromkeys(item.category for item in items if item.category)),
            "matching_items": dish_fields,
            "known_conflicts": conflicts,
            **({"demo_feedback": feedback} if feedback else {}),
        },
        ensure_ascii=False, separators=(",", ":"),
    )


def suggest_with_fish_caveat(
    items: list[MenuItem], language: str, previous_reply: str,
) -> str | None:
    template = FISH_ALTERNATIVE.get(language)
    if template is None:
        return None
    for item in items:
        if item.available is False or item.name.casefold() in previous_reply.casefold():
            continue
        if item.ingredients and {"vegan", "vegetarian"}.intersection(item.attributes):
            ingredient = next(
                (value for value in item.ingredients if "broth" in value.casefold()), item.ingredients[0],
            )
            return template.format(dish=item.name, ingredient=ingredient)
    return None


def spinach_caveat(item: MenuItem, language: str) -> str | None:
    template = SPINACH_CAVEAT.get(language)
    if template and item.ingredients and item.available is not False and (item.category or "").casefold() not in DRINK_CATEGORIES:
        return template.format(dish=item.name)
    return None
