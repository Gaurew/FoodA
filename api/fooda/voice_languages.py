"""FoodA's language and voice choices for the local ordering console."""

from dataclasses import dataclass
from os import environ
import re
import unicodedata


@dataclass(frozen=True)
class VoiceProfile:
    language: str
    tts_language: str
    speaker: str
    script: str
    cities: str
    stt_language: str | None = None


VOICE_CATALOG = {
    "en-IN": VoiceProfile("Indian English", "en-IN", "simran_en_customer", "Latin", "Across India"),
    "hi-IN": VoiceProfile("Hindi", "hi-IN", "simran_hi_assistant", "Devanagari", "Delhi, Jaipur, Lucknow"),
    "hinglish": VoiceProfile(
        "Hinglish", "hi-IN", "simran_enhi_customer", "Devanagari and Latin", "Delhi, Mumbai", stt_language="unknown"
    ),
    "rajasthani": VoiceProfile(
        "Rajasthani (Marwari)", "hi-IN", "simran_hi_assistant", "Devanagari", "Jodhpur, Pali, Barmer", stt_language="hi-IN"
    ),
    "mr-IN": VoiceProfile("Marathi", "mr-IN", "ishita_mr_conversational", "Devanagari", "Mumbai, Pune"),
    "gu-IN": VoiceProfile("Gujarati", "gu-IN", "bhavik_gu_conversation", "Gujarati", "Ahmedabad, Surat"),
    "pa-IN": VoiceProfile("Punjabi", "pa-IN", "anand_pa_customer", "Gurmukhi", "Amritsar, Ludhiana"),
    "bn-IN": VoiceProfile("Bengali", "bn-IN", "roopa_bn_conversational", "Bengali", "Kolkata"),
    "ta-IN": VoiceProfile("Tamil", "ta-IN", "gokul_ta_narration", "Tamil", "Chennai, Coimbatore"),
    "te-IN": VoiceProfile("Telugu", "te-IN", "kavitha_te_conversation", "Telugu", "Hyderabad, Visakhapatnam"),
    "kn-IN": VoiceProfile("Kannada", "kn-IN", "chaitra_kn_conversation", "Kannada", "Bengaluru, Mysuru"),
    "ml-IN": VoiceProfile("Malayalam", "ml-IN", "simran_enhi_customer", "Malayalam", "Kochi, Thiruvananthapuram"),
    "od-IN": VoiceProfile("Odia", "od-IN", "simran_enhi_customer", "Oriya", "Bhubaneswar, Cuttack"),
}
MENU_KEYTERMS = ["dim sum", "bao", "xiao long bao", "sea buckthorn", "ramen", "udon", "Tom Yum", "edamame", "soju", "whisky"]
DEFAULT_LANGUAGE = "en-IN"
SCRIPT_LANGUAGES = {
    profile.script.upper(): code for code, profile in VOICE_CATALOG.items()
    if profile.script not in {"Latin", "Devanagari", "Devanagari and Latin"}
}
LATIN_WORD = re.compile(r"[a-z]+", re.IGNORECASE)
SHORT_OPENINGS = {
    "hi", "hello", "hey", "yes", "no", "ok", "okay", "ram ram", "ram ram sa",
    "हेलो", "नमस्ते", "नमस्कार", "राम राम", "राम राम सा",
}


MARWARI = re.compile(
    r"(?<![\w\u0900-\u0963])(?:म्हाने|म्हार[ोीे]|थाने|थार[ोीे]|कांई|काई|कितर[ोाीे]|कोनी|घण[ोाीे]|"
    r"mhane|mhaane|mharo|thane|tharo|kaai|kitar[oaie]|koni|ghano)(?![\w\u0900-\u0963])",
    re.IGNORECASE,
)


def is_short_opening(text: str) -> bool:
    return text.strip().casefold().strip("!?.।, ").strip() in SHORT_OPENINGS


def detect_opening_language(text: str, reported_language: str = "") -> str | None:
    """Use the first meaningful turn. A greeting alone leaves the language open."""
    normalized = text.strip()
    letters = [char for char in normalized if char.isalpha()]
    if not letters or is_short_opening(normalized):
        return None

    reported = reported_language.casefold().split("-", 1)[0]
    if reported in {"raj", "mwr", "rajasthani", "marwari"} or (reported in {"", "hi", "en", "unknown"} and MARWARI.search(normalized)):
        return "rajasthani"
    if reported == "or":
        reported = "od"
    scripts = {unicodedata.name(char, "").split(" ", 1)[0] for char in letters}
    for script, code in SCRIPT_LANGUAGES.items():
        if script in scripts:
            return code
    if "DEVANAGARI" in scripts:
        if reported == "mr":
            return "mr-IN"
        return "hinglish" if LATIN_WORD.search(normalized) else "hi-IN"
    if scripts == {"LATIN"}:
        reported_code = f"{reported}-IN"
        if reported_code in VOICE_CATALOG:
            return reported_code
        return DEFAULT_LANGUAGE if reported in {"", "en", "unknown"} else None
    return None


def speaker_for(language: str, model: str) -> str:
    override = environ.get("FOODA_SARVAM_TTS_SPEAKER", "").strip()
    return override or ("simran" if model == "bulbul:v3" else VOICE_CATALOG[language].speaker)
