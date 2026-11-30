"""Resolve explicit diner choices into validated review-cart edits."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from .catalog import DemoCatalog, MenuItem
from .voice_menu import select_voice_menu
from .voice_menu_names import contains, latin_word, name_words, resolve_menu_names
from .voice_turns import FINALIZE_REQUEST, ORDER_PLACEMENT, normalize_turn


class DraftLine(BaseModel):
    item_id: str = Field(min_length=1, max_length=150)
    quantity: int = Field(ge=1, le=20)
    mild: int = Field(default=0, ge=0, le=20)


class CartEdit(BaseModel):
    item_id: str
    quantity: int
    operation: Literal["add", "set"] = "add"
    mild: int = 0


QUANTITIES = dict(zip(
    "one two three four five six seven eight nine ten ek do teen char paanch एक दो तीन चार पाँच पांच".split(),
    [*range(1, 11), *range(1, 6), *range(1, 6), 5],
))
NUMBER = r"(\d+|" + "|".join(QUANTITIES) + ")"
CHOOSE = re.compile(
    r"^(?:(?:please )?add|i(?:'ll| will) (?:have|take)|(?:we'll|we will) (?:have|take)|"
    r"(?:i|we) (?:want|would like)(?: to (?:order|have))?|give (?:me|us)|let's (?:get|have|order))\s+"
    r"|\s+(?:(?:(?:cart|menu|कार्ट|मेनू|मेन्यू) (?:mein|me|में) )?add (?:kar ?dijiye|kar ?do|karo|कर ?दीजिए|कर ?दो|करो)|de dijiye|de do|chahiye|le lete hain|ले लेते हैं|दे दीजिए|दे दो|चाहिए|ले लेंगे)$"
)
CORRECT = re.compile(
    r"^(?:actually )?(?:make (?:that|it)|change (?:that|it) to)\s+" + NUMBER + r"(?:\s+" + NUMBER + r"\s+mild)?$"
)
CORRECT_HINGLISH = re.compile(
    r"^(?:(?:अच्छा|achha|ठीक है|okay) )?" + NUMBER + r" (?:कर दीजिए|कर दो|कर दें|kar dijiye|kar do)$"
)
MILD_REQUEST = re.compile(r"(?:please )?(?:make|keep) " + NUMBER + r"(?: of (?:them|those)| bowls?)? mild")
RELATIVE_QUANTITY = re.compile(
    r"(?:(?:please )?add )?" + NUMBER + r" more(?: (.+))?|"
    r"(?:(?:please )?(?:remove|take off) )" + NUMBER + r"(?: (.+))?"
)
CONTEXT_NAMES = {"it", "that", "that one", "this", "this one", "it to cart", "ye", "yeh", "यह", "ये", "इसको", "इसे", "उसको", "उसे", "वही"}
DIRECT_ADD = re.compile(r"^(?:please )?add |\badd (?:kar ?dijiye|kar ?do|karo|कर ?दीजिए|कर ?दो|करो)$")


CHOICE_JOIN = re.compile(r"\s+(?:and(?: also)?|plus|aur|और)\s+|\s*,\s*(?:(?:and(?: also)?|plus|aur|और)\s+)?")
BOTH_CHOICES = re.compile(
    r"(?:both(?: (?:of )?(?:these|those|them|dishes))?|this and that|these two|those two|"
    r"yeh? aur voh?|dono|ये और वो|यह और वह|दोनों)"
)
GROUP_CHOICES = re.compile(r"these|those|them|these dishes|those dishes|all (?:three|of (?:these|those|them))|ये सब|इनको|इन्हें|इन दोनों को|सब|yeh? sab")
DECLINE_AND_REVIEW = re.compile(r"(?:no|nahi|नहीं) (?:ये |yeh? )?(?:बस |bas )?(?:that's it|that's all|इतना ही)")
CART_SUFFIX = re.compile(r"\s+(?:please|to (?:the |my |our )?cart)$")
ADD_DESTINATION = re.compile(r"\s+(?:to|in) (?:the |my |our )?(?:cart|menu)$")
ADD_PREFIX = re.compile(r"^(?P<polite>(?:can|could|would) you )?(?:please )?add ")
ADD_HINGLISH = re.compile(
    r"\s+(?P<destination>(?:cart|menu|कार्ट|मेनू|मेन्यू) (?:mein|me|में) )?"
    r"(?:(?:add|ऐड|एड) (?:kar ?dijiye|kar ?do|karo|कर ?दीजिए|कर ?दीजिये|कर ?दो|करो|कर दें|करते हैं|कर लेते हैं)|"
    r"(?:डाल|जोड़|जोड़) (?:दीजिए|दें|दो))$"
)
PORTION = re.compile(r"(?:" + NUMBER + r"|(?:a|an))\s+(?:(?:bowls?|portions?|orders?)\s+(?:of\s+)?)?")
MILD_PORTION = re.compile(r"(?:,|\s)\s*" + NUMBER + r"\s+mild$")


SPOKEN_ADD = re.compile(r"(?:^|(?<= ))add (?:karte hain|kar lete hain|करते हैं|कर लेते हैं)(?: |$)")
SPOKEN_JOIN = re.compile(r"\s+(?:and|aur|और)\s+|(?<=\?)\s+")
PRIOR_ITEM = re.compile(
    r"^(?:that|the|it|voh?|woh|वो|वह|उसको)(?= |$)(?: (?:one|dish|thing|again|ek|एक|वाला))*$"
)
CHICKEN_REFERENCE = re.compile(r"^(?:that|the) chicken (?:dish|thing|one)(?: again)?$")
# Keep this fallback restricted to affirmative clauses and caption variants of catalog names.
QUESTION_PREFIX = re.compile(r"^(?:can|could|would|should|shall|do|does|kya|क्या) ")
NEGATED_CHOICE = re.compile(r"\b(?:don't|do not|not|no|nahi)\b|नहीं|मत ")

FINALIZE_CHOICES = re.compile(
    r"^(?:(?:yes|haan|okay|ok|हाँ|ठीक है) )?(?:"
    r"(?:please )?add (?:these|those|everything|all (?:of )?that|my choices|our choices) to (?:the|my|our) cart"
    r"|finali[sz]e (?:that|these|my choices|our choices|the order)"
    r"|(?:i'm|we're|we are|i am) ready to (?:order|finali[sz]e)"
    r"|that's (?:all|everything)(?: for now)?"
    r"|(?:bas )?itna hi|बस इतना ही|(?:sab|ye sab|yeh sab|सब|ये सब) (?:cart (?:mein|me|में) )?add (?:kar do|karo|कर दो|करो)"
    r")(?: now| please)?$"
)
REMOVE_CHOICE = re.compile(r"^(?:actually )?(?:remove|skip|drop|forget) (?:the )?(.+?)(?: please)?$")


def orderable(item: MenuItem) -> bool:
    return item.available is not False and item.price_rupees is not None


def listed_mild(item: MenuItem) -> bool:
    return any(modifier.id == "mild" and modifier.price_rupees == 0 for modifier in item.modifiers)


def _supports_mild(item: MenuItem, mild: int) -> bool:
    return mild == 0 or listed_mild(item) or item.id == "soup_noodles_tori_paitan_ramen"


def _needs_dish_names(text: str) -> bool:
    return bool(CHOOSE.search(text) and (
        CHOICE_JOIN.search(text) or BOTH_CHOICES.fullmatch(CART_SUFFIX.sub("", CHOOSE.sub("", text)))
    ))


def quantity(value: str | None) -> int:
    if value is None:
        return 1
    return int(value) if value.isdecimal() else QUANTITIES[value]


def _explicit_add(selection: str, question: bool) -> str | None:
    selection = selection.removesuffix(" please")
    if (prefix := ADD_PREFIX.match(selection)) and (not question or prefix["polite"]):
        return ADD_DESTINATION.sub("", selection[prefix.end():])
    if not question and (suffix := ADD_HINGLISH.search(selection)):
        return selection[:suffix.start()]
    return None


def _contains_compact_name(item: MenuItem, compact: str) -> bool:
    words = name_words(item.name)
    return any(
        "".join(words[start:end]) == compact
        for start in range(len(words))
        for end in range(start + 1, len(words) + 1)
    )


def _short_name_edits(catalog: DemoCatalog, target: str, offered_ids: list[str]) -> list[CartEdit]:
    parts = CHOICE_JOIN.split(target)
    if len(parts) > 4 or NEGATED_CHOICE.search(target):
        return []
    edits = []
    for part in parts:
        part = ADD_PREFIX.sub("", part)
        part = re.sub(r"^(?:the|this|that|yeh?|ये|यह|वो) ", "", part)
        portion = PORTION.match(part)
        count = quantity(portion[1]) if portion else 1
        name = part[portion.end():] if portion else part
        words = name_words(re.sub(r" (?:drinks?|dish(?:es)?|bowls?)$", "", name))
        romanized = tuple(latin_word(word) for word in words)
        compact = "".join(romanized)
        if not 1 <= count <= 20 or len(compact) < 6:
            return []
        exact = [
            item for item in catalog.items
            if any(name_words(alias) in (words, romanized) for alias in (item.name, *item.aliases))
        ]
        matches = exact or [item for item in catalog.items if _contains_compact_name(item, compact)]
        if len(matches) > 1:
            matches = [item for item in matches if item.id in offered_ids]
        if len(matches) != 1 or not orderable(matches[0]):
            return []
        edits.append(CartEdit(item_id=matches[0].id, quantity=count))
    return edits


def _parse_draft_choices(
    catalog: DemoCatalog, text: str, draft: list[DraftLine], focused_dish: str,
) -> list[CartEdit]:
    normalized = normalize_turn(text)
    available = {item.id: item for item in catalog.items if orderable(item)}
    correction = CORRECT.fullmatch(normalized)
    hinglish_correction = CORRECT_HINGLISH.fullmatch(normalized)
    last = next((line for line in draft if line.item_id == focused_dish), None)
    if not focused_dish and len(draft) == 1:
        last = draft[0]
    if change := MILD_REQUEST.fullmatch(normalized):
        count = quantity(change[1])
        if last and last.item_id in available and count <= last.quantity and _supports_mild(available[last.item_id], count):
            return [CartEdit(item_id=last.item_id, quantity=last.quantity, operation="set", mild=count)]
        return []
    if change := RELATIVE_QUANTITY.fullmatch(normalized):
        target = change[2] or change[4]
        if target:
            matches = resolve_menu_names(catalog, re.sub(r" bowls?$", "", target), allow_fuzzy=False)
            last = next((line for line in draft if len(matches) == 1 and line.item_id in matches), None)
        if last and last.item_id in available:
            count = last.quantity + (quantity(change[1]) if change[1] else -quantity(change[3]))
            if 0 <= count <= 20:
                return [CartEdit(item_id=last.item_id, quantity=count, operation="set", mild=min(last.mild, count))]
        return []
    if (correction or hinglish_correction) and last and last.item_id in available:
        count = quantity((correction or hinglish_correction)[1])
        mild = quantity(correction[2]) if correction and correction[2] else min(last.mild, count)
        if 1 <= count <= 20 and mild <= count and _supports_mild(available[last.item_id], mild):
            return [CartEdit(item_id=last.item_id, quantity=count, operation="set", mild=mild)]
        return []

    text = " , ".join(normalize_turn(part) for part in text.split(",")).strip()
    for prefix in ("yes ", "हाँ ", "mujhe ", "मुझे "):
        text = text.removeprefix(prefix).lstrip(" ,")
    # Resolve each repeated bilingual command against its own dish and quantity.
    dish_text, commands = CHOOSE.subn("", text)
    dish_text = CART_SUFFIX.sub("", dish_text)
    if not commands and not PORTION.match(dish_text):
        return []

    def parse(line: str) -> CartEdit | None:
        line = CHOOSE.sub("", CART_SUFFIX.sub("", line.strip()))
        mild = MILD_PORTION.search(line)
        mild_count = quantity(mild[1]) if mild else 0
        if mild:
            line = line[:mild.start()].rstrip(" ,")
        amount = PORTION.match(line)
        count = quantity(amount[1]) if amount else 1
        if not 1 <= count <= 20 or mild_count > count:
            return None
        name = re.sub(r" bowls?$", "", line[amount.end():] if amount else line)
        words = name_words(name)
        romanized = tuple(latin_word(word) for word in words)
        matches = [
            item for item in catalog.items
            if any(name_words(alias) in (words, romanized) for alias in (item.name, *item.aliases))
        ]
        if commands and normalize_turn(name) in CONTEXT_NAMES and focused_dish in available:
            matches = [available[focused_dish]]
        if len(matches) != 1 or matches[0].id not in available or not _supports_mild(matches[0], mild_count):
            return None
        return CartEdit(item_id=matches[0].id, quantity=count, mild=mild_count)

    whole = parse(dish_text)
    if whole:
        return [whole]
    parts = CHOICE_JOIN.split(dish_text)
    edits = []
    for index, part in enumerate(parts):
        if MILD_PORTION.fullmatch(" " + part) and index:
            continue
        if index + 1 < len(parts) and MILD_PORTION.fullmatch(" " + parts[index + 1]):
            part += " " + parts[index + 1]
        edit = parse(part)
        if edit is None:
            return []
        edits.append(edit)
    return edits if 1 < len(edits) <= 4 else []


def _spoken_choices(catalog: DemoCatalog, text: str, history: list[str], focused_dish: str) -> list[CartEdit]:
    clauses = SPOKEN_JOIN.split(text)
    if not any(SPOKEN_ADD.search(normalize_turn(part)) for part in clauses) and not (
        re.match(r"^(?:please )?add ", normalize_turn(text)) and len(clauses) == 1
    ):
        return []

    def names_in(phrase: str) -> list[MenuItem]:
        # Match singular/plural variants and distinctive partial names such as “garlic chicken”.
        exact = resolve_menu_names(catalog, phrase, allow_fuzzy=False)
        if exact:
            return [item for item in catalog.items if item.id in exact]
        words = tuple(word.removesuffix("s") for word in name_words(phrase))
        matches: list[tuple[int, MenuItem]] = []
        for item in catalog.items:
            name = tuple(word.removesuffix("s") for word in name_words(item.name))
            for length in range(len(name), 1, -1):
                if any(contains(words, name[start:start + length]) for start in range(len(name) - length + 1)):
                    matches.append((length, item))
                    break
        longest = max((length for length, _ in matches), default=0)
        return [item for length, item in matches if length == longest]

    recent = next((items[0] for reply in reversed(history) if len(items := names_in(reply)) == 1), None)
    edits = []
    for part in clauses:
        normalized = normalize_turn(part)
        if part.rstrip().endswith("?"):
            # A confirmation aside like “the garlic chicken, right?” can ground the next clause.
            items = names_in(part)
            if items:
                recent = items[0] if len(items) == 1 else None
            continue
        command = SPOKEN_ADD.search(normalized)
        if command:
            target = normalized[:command.start()].strip()
        elif normalized.startswith("add "):
            target = normalized.removeprefix("add ")
        else:
            continue
        if QUESTION_PREFIX.search(normalized) or NEGATED_CHOICE.search(normalized):
            return []
        items = names_in(target)
        if not items:
            focus = next((item for item in catalog.items if item.id == focused_dish), None)
            if PRIOR_ITEM.fullmatch(target):
                items = [item] if (item := recent or focus) else []
            elif CHICKEN_REFERENCE.fullmatch(target):
                items = [item] if (item := recent or focus) and "chicken" in name_words(item.name) else []
        if len(items) != 1 or not orderable(items[0]):
            return []
        amounts = re.findall(r"(?:^|\s)" + NUMBER + r"(?=\s|$)", target)
        count = quantity(amounts[-1]) if amounts else 1
        if not 1 <= count <= 20:
            return []
        edits.append(CartEdit(item_id=items[0].id, quantity=count))
        recent = items[0]
    return edits


def _is_spoken_selection(text: str) -> bool:
    return bool(SPOKEN_ADD.search(normalize_turn(text)))


def _update_draft(lines: list[DraftLine], changes: list[CartEdit]) -> dict[str, DraftLine] | None:
    draft = {line.item_id: line for line in lines}
    for change in changes:
        previous = draft.pop(change.item_id, None)
        if change.operation == "set" and change.quantity == 0:
            continue
        quantity, mild = change.quantity, change.mild
        if previous and change.operation == "add":
            quantity += previous.quantity
            mild += previous.mild
        if quantity > 20 or (previous is None and len(draft) >= 20):
            return None
        draft[change.item_id] = DraftLine(item_id=change.item_id, quantity=quantity, mild=mild)
    return draft


def _draft_matches_preferences(catalog: DemoCatalog, item_id: str, user_turns: list[str]) -> bool:
    compatible, _ = select_voice_menu(catalog, user_turns, name_matches={item_id: "exact"}, for_cart=True)
    return any(item.id == item_id for item in compatible)


def _can_finalize_draft(catalog: DemoCatalog, lines: list[DraftLine], user_turns: list[str]) -> bool:
    by_id = {item.id: item for item in catalog.items}
    return all(
        (item := by_id.get(line.item_id)) is not None
        and orderable(item) and line.mild <= line.quantity and _supports_mild(item, line.mild)
        and _draft_matches_preferences(catalog, line.item_id, user_turns)
        for line in lines
    )


# The request controls the direction and count. The model only resolves the target.
TOOL_QUANTITY = re.compile(
    r"(?:please )?(?P<verb>bump|increase|decrease|reduce|cut) (?:the quantity of )?(?P<target>.+?) "
    r"(?P<mode>to|by) " + NUMBER + r"(?: bowls?)?"
)


@dataclass(frozen=True)
class DraftDecision:
    kind: Literal["menu", "updated", "removed", "finalized", "empty", "blocked", "unavailable", "overflow", "clarify"]
    lines: tuple[DraftLine, ...] = ()
    affected: tuple[str, ...] = ()
    edits: tuple[CartEdit, ...] = ()


def decide_draft(
    catalog: DemoCatalog, text: str, *, lines: list[DraftLine], diner_turns: list[str],
    assistant_turns: list[str], focused_dish: str, ordering_blocked: bool, dietary_hold: bool,
    resolved_item: str = "", offered_dish_ids: list[str] | None = None,
    earlier_offer_ids: list[str] | None = None,
    confirm_short_names: Callable[[list[CartEdit]], bool] | None = None,
) -> DraftDecision:
    normalized = normalize_turn(text)
    question = "?" in text
    previous = assistant_turns[-1] if assistant_turns else ""
    selection = re.sub(r"^(?:yes|okay|ok|हाँ|हां|ठीक है|अच्छा|achha|ठीक है|okay)(?: तो| to)? ", "", normalized)
    explicit_add = _explicit_add(selection, question)
    choice, command_count = (explicit_add, 1) if explicit_add else CHOOSE.subn("", selection)
    choice = CART_SUFFIX.sub("", CART_SUFFIX.sub("", choice))
    group_selection = bool(command_count and (GROUP_CHOICES.fullmatch(choice) or BOTH_CHOICES.fullmatch(choice)))
    checkout = FINALIZE_CHOICES.fullmatch(normalized) or FINALIZE_REQUEST.fullmatch(normalized) or DECLINE_AND_REVIEW.fullmatch(normalized)
    if (not question or explicit_add) and (group_selection or checkout):
        draft = list({line.item_id: line for line in lines}.values())
        if ordering_blocked or dietary_hold:
            return DraftDecision("blocked")
        use_offer = group_selection or (not draft and ORDER_PLACEMENT.fullmatch(normalized))
        if use_offer:
            offered = list(dict.fromkeys(offered_dish_ids)) if offered_dish_ids is not None else list(
                resolve_menu_names(catalog, previous, allow_fuzzy=False)
            )
            if BOTH_CHOICES.fullmatch(choice) and len(offered) == 1 and earlier_offer_ids and len(earlier_offer_ids) == 1:
                offered = list(dict.fromkeys(earlier_offer_ids + offered))
            expected = 2 if BOTH_CHOICES.fullmatch(choice) else 3 if "three" in choice else len(offered)
            minimum = 2 if group_selection else 1
            if minimum <= len(offered) <= 3 and len(offered) == expected:
                existing = {line.item_id for line in draft}
                edits = tuple(CartEdit(item_id=item_id, quantity=1) for item_id in offered if item_id not in existing)
                updated = _update_draft(draft, list(edits))
                if updated is None:
                    return DraftDecision("overflow")
                if _can_finalize_draft(catalog, list(updated.values()), diner_turns):
                    return DraftDecision("finalized", tuple(updated.values()), edits=edits)
                return DraftDecision("unavailable")
            if not checkout:
                return DraftDecision("clarify")
        if group_selection and not checkout and not draft:
            return DraftDecision("clarify")
        if not draft:
            return DraftDecision("empty")
        if not _can_finalize_draft(catalog, draft, diner_turns):
            return DraftDecision("unavailable")
        return DraftDecision("finalized", tuple(draft))

    remove = REMOVE_CHOICE.fullmatch(normalized)
    if remove and not question:
        name = name_words(remove[1])
        draft_ids = {line.item_id for line in lines}
        matches = [
            dish.id for dish in catalog.items if dish.id in draft_ids
            and any(name_words(alias) == name for alias in (dish.name, *dish.aliases))
        ]
        if len(matches) == 1:
            removed = matches[0]
            return DraftDecision("removed", tuple(line for line in lines if line.item_id != removed), (removed,), (
                CartEdit(item_id=removed, quantity=0, operation="set"),
            ))

    if explicit_add and (ordering_blocked or dietary_hold):
        return DraftDecision("blocked")

    changes = []
    shortened_names = False
    if not ordering_blocked and not dietary_hold:
        if not question:
            changes = _parse_draft_choices(catalog, text, lines, focused_dish)
            tool_request = TOOL_QUANTITY.fullmatch(normalized)
            if not changes and tool_request and not NEGATED_CHOICE.search(normalized):
                current = next((line for line in lines if line.item_id == resolved_item), None)
                named = resolve_menu_names(catalog, tool_request["target"], allow_fuzzy=False)
                if current and (set(named) == {resolved_item} or (
                    not named and (tool_request["target"] in CONTEXT_NAMES and resolved_item == focused_dish
                                   or len(lines) == 1 and tool_request["target"] in {"the bowl", "the quantity", "the total", "it", "that"})
                )):
                    amount = quantity(tool_request[4])
                    negative = tool_request["verb"] in {"decrease", "reduce", "cut"}
                    count = amount if tool_request["mode"] == "to" else current.quantity + (-amount if negative else amount)
                    if 0 < count <= 20 and (count <= current.quantity if negative else count >= current.quantity):
                        changes = [CartEdit(item_id=current.item_id, quantity=count, operation="set", mild=min(current.mild, count))]
        if not changes:
            changes = _spoken_choices(catalog, text, assistant_turns, focused_dish)
        if not changes and explicit_add:
            changes = _parse_draft_choices(catalog, "add " + choice, lines, focused_dish)
        if not changes and command_count and (explicit_add or not question):
            changes = _short_name_edits(catalog, choice, offered_dish_ids or [])
            shortened_names = bool(changes)
    affected = tuple(dict.fromkeys(change.item_id for change in changes))
    if changes and all(_draft_matches_preferences(catalog, item_id, diner_turns) for item_id in affected):
        draft = _update_draft(lines, changes)
        if draft is None:
            return DraftDecision("overflow")
        if len(affected) == 1 and affected[0] not in draft:
            return DraftDecision("removed", tuple(draft.values()), affected, tuple(changes))
        if shortened_names and confirm_short_names and not confirm_short_names(changes):
            return DraftDecision("clarify")
        return DraftDecision("updated", tuple(draft.values()), affected, tuple(changes))
    if not ordering_blocked and (explicit_add or _is_spoken_selection(text) or (not question and (
        _needs_dish_names(normalized) or DIRECT_ADD.search(normalized) or CORRECT.fullmatch(normalized) or CORRECT_HINGLISH.fullmatch(normalized)
        or MILD_REQUEST.fullmatch(normalized) or RELATIVE_QUANTITY.fullmatch(normalized)
        or TOOL_QUANTITY.fullmatch(normalized)
        or CHOOSE.search(normalized) and CHOOSE.sub("", normalized) in CONTEXT_NAMES
    ))):
        return DraftDecision("clarify")
    return DraftDecision("menu", affected=affected)
