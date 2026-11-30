"""Resolve spoken menu names without relying on the language model."""

import re
import unicodedata
from difflib import SequenceMatcher

from .catalog import DemoCatalog


NAME_WORD = re.compile(r"[a-z0-9]+|[\u0900-\u0963\u0966-\u097f]+")
HINDI_CONSONANTS = dict(zip(
    "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहड़ढ़",
    "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h d r dh rh".split(),
))
HINDI_VOWELS = dict(zip("अआइईउऊएऐओऔऑऋािीुूेैोौॉृंँः", "a a i i u u e ai o au o ri a i i u u e ai o au o ri n n h".split()))
HINDI_SYLLABLE = re.compile(r"([" + "".join(HINDI_CONSONANTS) + r"])़?([ािीुूेैोौॉृ्])?")


def latin_word(word: str) -> str:
    def syllable(match: re.Match[str]) -> str:
        vowel = match[2]
        inherent_a = "a" if match.end() < len(word) else ""
        return HINDI_CONSONANTS[match[1]] + (HINDI_VOWELS.get(vowel, "") if vowel else inherent_a)

    latin = HINDI_SYLLABLE.sub(syllable, word)
    return "".join(HINDI_VOWELS.get(character, character) for character in latin)


def name_words(text: str) -> tuple[str, ...]:
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(character for character in text if not ("\u0300" <= character <= "\u036f"))
    return tuple(NAME_WORD.findall(text))


def contains(words: tuple[str, ...], phrase: tuple[str, ...]) -> bool:
    return bool(phrase) and any(
        words[start:start + len(phrase)] == phrase for start in range(len(words) - len(phrase) + 1)
    )


def one_typo_or_equal(left: str, right: str) -> bool:
    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) > len(right):
        left, right = right, left
    for index, (first, second) in enumerate(zip(left, right)):
        if first == second:
            continue
        if len(left) < len(right):
            return left[index:] == right[index + 1:]
        return (
            left[index + 1:] == right[index + 1:]
            or left[index:index + 2] == right[index:index + 2][::-1]
            and left[index + 2:] == right[index + 2:]
        )
    return True


def resolve_menu_names(catalog: DemoCatalog, text: str, *, allow_fuzzy: bool = True) -> dict[str, str]:
    words = name_words(text)
    if not words:
        return {}
    romanized = tuple(latin_word(word) for word in words)
    names = {
        item.id: [name_words(name) for name in (item.name, *item.aliases)]
        for item in catalog.items
    }
    matches = {
        item_id: "exact" for item_id, aliases in names.items()
        if any(contains(words, alias) for alias in aliases)
    }
    if romanized != words:
        matches.update({
            item_id: "hindi" for item_id, aliases in names.items()
            if item_id not in matches and any(contains(romanized, alias) for alias in aliases)
        })
    if matches or not allow_fuzzy:
        return matches

    scores: dict[str, float] = {}
    for item_id, aliases in names.items():
        for alias in aliases:
            name = " ".join(alias)
            if len(name) < 6:
                continue
            for start in range(len(romanized) - len(alias) + 1):
                phrase = romanized[start:start + len(alias)]
                if any(
                    not left.isascii() or not one_typo_or_equal(left, right)
                    or (len(alias) == 1 and left[0] != right[0])
                    for left, right in zip(phrase, alias)
                ):
                    continue
                # Require each word in a multiword name to be similar.
                ratios = [SequenceMatcher(None, left, right).ratio() for left, right in zip(phrase, alias)]
                if min(ratios) < 0.75:
                    continue
                score = sum(ratios) / len(ratios)
                threshold = 0.83 if len(alias) == 1 and len(name) <= 7 else 0.88
                if score >= threshold:
                    scores[item_id] = max(score, scores.get(item_id, 0))
    if not scores:
        return {}
    best = max(scores.values())
    ranked = sorted(scores, key=scores.__getitem__, reverse=True)
    return {item_id: "fuzzy" for item_id in ranked[:3] if best - scores[item_id] <= 0.04}
