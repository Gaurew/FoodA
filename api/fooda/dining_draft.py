"""Deterministic choice parsing, draft updates, and final cart validation."""

from dataclasses import dataclass
import re
from typing import Literal

from pydantic import BaseModel, Field

from .catalog import DemoCatalog, MenuItem
from .voice_menu import select_voice_menu
from .voice_menu_names import contains, latin_word, name_words, resolve_menu_names
from .voice_turns import FINALIZE_REQUEST, normalize_turn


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
    r"(?:i|we) (?:want|would like)|give (?:me|us)|let's (?:get|have))\s+"
    r"|\s+(?:(?:cart (?:mein|me|में) )?add (?:kar dijiye|kar do|karo|कर दीजिए|कर दो|करो)|de dijiye|de do|chahiye|le lete hain|ले लेते हैं|दे दीजिए|दे दो|चाहिए|ले लेंगे)$"
)
CORRECT = re.compile(
    r"^(?:actually )?(?:make (?:that|it)|change (?:that|it) to)\s+" + NUMBER + r"(?:\s+" + NUMBER + r"\s+mild)?$"
)
CONTEXT_NAMES = {"it", "that", "that one", "this", "this one", "it to cart", "ye", "yeh", "यह", "ये", "इसको", "वही"}


CHOICE_JOIN = re.compile(r"\s+(?:and(?: also)?|plus|aur|और)\s+|\s*,\s*(?:(?:and(?: also)?|plus|aur|और)\s+)?")
BOTH_CHOICES = re.compile(
    r"(?:both(?: (?:of )?(?:these|those|them|dishes))?|this and that|these two|those two|"
    r"yeh? aur voh?|dono|ये और वो|यह और वह|दोनों)"
)
CART_SUFFIX = re.compile(r"\s+(?:please|to (?:the |my |our )?cart)$")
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


def _orderable(item: MenuItem) -> bool:
    return item.available is not False and item.price_rupees is not None


def _supports_mild(item: MenuItem, mild: int) -> bool:
    return mild == 0 or any(modifier.id == "mild" and modifier.price_rupees == 0 for modifier in item.modifiers)


def is_choice_phrase(text: str) -> bool:
    return bool(CHOOSE.search(text) or PORTION.match(text))


def _needs_dish_names(text: str) -> bool:
    return bool(CHOOSE.search(text) and (
        CHOICE_JOIN.search(text) or BOTH_CHOICES.fullmatch(CART_SUFFIX.sub("", CHOOSE.sub("", text)))
    ))


def quantity(value: str | None) -> int:
    if value is None:
        return 1
    return int(value) if value.isdecimal() else QUANTITIES[value]


def _parse_draft_choices(
    catalog: DemoCatalog, text: str, draft: list[DraftLine], focused_dish: str, previous_reply: str,
) -> list[CartEdit]:
    normalized = normalize_turn(text)
    available = {item.id: item for item in catalog.items if _orderable(item)}
    correction = CORRECT.fullmatch(normalized)
    last = draft[-1] if draft else None
    if correction and last and last.item_id in available:
        count = quantity(correction[1])
        mild = quantity(correction[2]) if correction[2] else min(last.mild, count)
        if 1 <= count <= 20 and mild <= count and _supports_mild(available[last.item_id], mild):
            return [CartEdit(item_id=last.item_id, quantity=count, operation="set", mild=mild)]
        return []

    text = " , ".join(normalize_turn(part) for part in text.split(",")).strip()
    for prefix in ("yes ", "हाँ ", "mujhe ", "मुझे "):
        text = text.removeprefix(prefix).lstrip(" ,")
    dish_text, commands = CHOOSE.subn("", text)
    dish_text = CART_SUFFIX.sub("", dish_text)
    if not commands and not PORTION.match(dish_text):
        return []

    if commands and BOTH_CHOICES.fullmatch(dish_text) and previous_reply:
        matches = resolve_menu_names(catalog, previous_reply, allow_fuzzy=False)
        if len(matches) == 2 and matches.keys() <= available.keys():
            return [CartEdit(item_id=item_id, quantity=1) for item_id in matches]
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
        name = line[amount.end():] if amount else line
        words = name_words(name)
        romanized = tuple(latin_word(word) for word in words)
        matches = [
            item for item in catalog.items
            if any(name_words(alias) in (words, romanized) for alias in (item.name, *item.aliases))
        ]
        if commands and name in CONTEXT_NAMES and focused_dish in available:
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
        if len(items) != 1 or not _orderable(items[0]):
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
        quantity, mild = change.quantity, change.mild
        if previous and change.operation == "add":
            quantity += previous.quantity
            mild += previous.mild
        if quantity > 20 or (previous is None and len(draft) >= 20):
            return None
        draft[change.item_id] = DraftLine(item_id=change.item_id, quantity=quantity, mild=mild)
    return draft


def _draft_matches_preferences(catalog: DemoCatalog, item_id: str, user_turns: list[str]) -> bool:
    compatible, _ = select_voice_menu(catalog, user_turns, name_matches={item_id: "exact"})
    return any(item.id == item_id for item in compatible)


def _can_finalize_draft(catalog: DemoCatalog, lines: list[DraftLine], user_turns: list[str]) -> bool:
    by_id = {item.id: item for item in catalog.items}
    return all(
        (item := by_id.get(line.item_id)) is not None
        and _orderable(item) and line.mild <= line.quantity and _supports_mild(item, line.mild)
        and _draft_matches_preferences(catalog, line.item_id, user_turns)
        for line in lines
    )


@dataclass(frozen=True)
class DraftDecision:
    kind: Literal["menu", "updated", "removed", "finalized", "empty", "blocked", "overflow", "clarify"]
    lines: tuple[DraftLine, ...] = ()
    affected: tuple[str, ...] = ()


def decide_draft(
    catalog: DemoCatalog, text: str, *, lines: list[DraftLine], diner_turns: list[str],
    assistant_turns: list[str], focused_dish: str, ordering_blocked: bool, dietary_hold: bool,
) -> DraftDecision:
    normalized = normalize_turn(text)
    question = "?" in text
    if not question and (FINALIZE_CHOICES.fullmatch(normalized) or FINALIZE_REQUEST.fullmatch(normalized)):
        draft = list({line.item_id: line for line in lines}.values())
        if not draft:
            return DraftDecision("empty")
        if ordering_blocked or not _can_finalize_draft(catalog, draft, diner_turns):
            return DraftDecision("blocked")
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
            return DraftDecision("removed", tuple(line for line in lines if line.item_id != removed), (removed,))

    changes = []
    if not ordering_blocked and not dietary_hold:
        previous = assistant_turns[-1] if assistant_turns else ""
        if not question:
            changes = _parse_draft_choices(catalog, text, lines, focused_dish, previous)
        if not changes:
            changes = _spoken_choices(catalog, text, assistant_turns, focused_dish)
    affected = tuple(dict.fromkeys(change.item_id for change in changes))
    if changes and all(_draft_matches_preferences(catalog, item_id, diner_turns) for item_id in affected):
        draft = _update_draft(lines, changes)
        if draft is None:
            return DraftDecision("overflow")
        return DraftDecision("updated", tuple(draft.values()), affected)
    if not ordering_blocked and (_is_spoken_selection(text) or (not question and _needs_dish_names(normalized))):
        return DraftDecision("clarify")
    return DraftDecision("menu", affected=affected)
