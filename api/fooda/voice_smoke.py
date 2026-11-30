"""Local LiveKit console harness for the hosted voice candidate."""

import re
import sys
from os import environ

from livekit.agents import Agent, AgentServer, AgentSession, JobContext, RunContext, cli, function_tool, llm
from livekit.agents.voice.events import UserInputTranscribedEvent
from livekit.plugins import sarvam, silero

from .catalog import DemoCatalog, load_fixture
from .diner_voice import greeting as diner_greeting
from .voice_languages import MENU_KEYTERMS, VOICE_CATALOG, detect_opening_language, speaker_for
from .voice_menu import NO_SPINACH, avoids_fish, select_voice_menu, spinach_caveat, suggest_with_fish_caveat, voice_menu_json
from .voice_menu_names import resolve_menu_names
from .voice_prompt import VOICE_EXAMPLES, VOICE_PROMPT
from .voice_turns import (
    ADD_NAMED_DISH, ALLERGY, CHICKEN_PREFERENCE, CHOOSE_DISH_QUESTIONS, FEEDBACK_FOLLOWUP, FEEDBACK_QUESTION,
    FINALIZE_REQUEST, NO_CHICKEN, PRICE_QUESTION, QUANTITY_ONLY, RECOMMENDATION, SALES_PROMPT,
    SELECTION_REQUEST, SOUP_CRAVING, STAFF_FOR_ALLERGY, STAFF_TO_ORDER, STOP_REPEATING,
    STOP_REPEATING_REPLY, THINKING_FILLER, WAIT_REQUEST,
    avoids_chicken, normalize_turn, read_back_choice, recommend_without_chicken,
)


server = AgentServer()
SENTENCE_END = re.compile(r"(?<=[!?।])|(?<=\.)(?=\s)")
GREETINGS = {
    "en-IN": "Hi, I'm FoodA, your AI dining assistant. I'm here if you'd like help with the menu.",
    "hi-IN": "नमस्ते, मैं FoodA हूँ, आपका ए आई सहायक। मेन्यू के बारे में कुछ पूछना हो, तो बताइए।",
    "hinglish": "नमस्ते, मैं FoodA हूँ, आपका AI dining assistant। Menu के बारे में कुछ पूछना हो, तो बताइए।",
    "rajasthani": "राम राम सा। म्हूं FoodA, थारो ए आई सहायक। मेन्यू री बात पूछणी हो तो बतावो सा।",
}


def load_voice_catalog() -> DemoCatalog:
    catalog = environ.get("FOODA_CATALOG", "demo").strip().lower()
    if catalog == "demo" or catalog == "izipizi":
        return load_fixture(catalog)
    raise SystemExit("Set FOODA_CATALOG to demo or izipizi in the root .env. Keep one catalog line.")


def configured_language() -> str | None:
    language = environ.get("FOODA_VOICE_LANGUAGE", "auto").strip()
    if language == "auto":
        return None
    if language not in VOICE_CATALOG:
        raise SystemExit(f"FOODA_VOICE_LANGUAGE must be auto or one of: {', '.join(VOICE_CATALOG)}")
    return language


async def without_sales_prompts(chunks):
    pending = ""
    async for chunk in chunks:
        if isinstance(chunk, str):
            pending += chunk
        elif chunk.delta is not None and chunk.delta.content:
            pending += chunk.delta.content
            if chunk.delta.tool_calls or chunk.delta.role or chunk.delta.extra or chunk.usage:
                yield chunk.model_copy(update={"delta": chunk.delta.model_copy(update={"content": None})})
        else:
            yield chunk
        sentences = SENTENCE_END.split(pending)
        pending = sentences.pop()
        for sentence in sentences:
            if not SALES_PROMPT.search(sentence):
                yield sentence
    if pending and not SALES_PROMPT.search(pending):
        yield pending


def create_session() -> AgentSession:
    stt_model = environ.get("FOODA_SARVAM_STT_MODEL", "saaras:v4")
    tts_model = environ.get("FOODA_SARVAM_TTS_MODEL", "bulbul:v4-flash")
    preferred_language = configured_language()
    language = preferred_language or "hinglish"
    profile = VOICE_CATALOG[language]
    pause = float(environ.get("FOODA_VOICE_PAUSE_SECONDS", "0.9"))
    interruption = float(environ.get("FOODA_VOICE_INTERRUPT_SECONDS", "0.30"))

    return AgentSession(
        max_tool_steps=1,
        vad=silero.VAD.load(min_speech_duration=0.08, min_silence_duration=0.4),
        turn_handling={
            "turn_detection": "vad",
            "endpointing": {"min_delay": pause, "max_delay": max(2.5, pause)},
            "interruption": {
                "enabled": True, "mode": "vad", "min_duration": interruption,
                "min_words": 1, "resume_false_interruption": True,
            },
            "preemptive_generation": {"enabled": False},
        },
        stt=sarvam.STT(
            model=stt_model,
            language=(profile.stt_language or language) if preferred_language else "unknown",
            mode="codemix",
            keyterms=MENU_KEYTERMS if stt_model == "saaras:v4" else None,
        ),
        llm=sarvam.LLM(
            model=environ.get("FOODA_SARVAM_LLM_MODEL", "sarvam-105b"),
        ),
        tts=sarvam.TTS(
            model=tts_model,
            target_language_code=profile.tts_language,
            speaker=speaker_for(language, tts_model),
            pace=float(environ.get("FOODA_VOICE_PACE", "0.98")),
            min_buffer_size=35,
        ),
    )


class FoodAVoiceAgent(Agent):
    def __init__(self) -> None:
        self.language = configured_language()
        self.reported_language = ""
        super().__init__(instructions=VOICE_PROMPT)

    @function_tool
    async def search_menu(self, context: RunContext, query: str) -> str:
        """Look up a short dish name or craving in the current restaurant menu.

        Use this when the supplied menu facts do not answer the latest question.
        Keep the diner's wording and constraints. Exact names, Hindi-script names,
        and likely misspellings are supported.
        """
        catalog = load_voice_catalog()
        turns = [
            item.text_content or "" for item in context.session.history.items
            if isinstance(item, llm.ChatMessage) and item.role == "user"
        ]
        query = query[:240].strip()
        if not query:
            return voice_menu_json(catalog, [], [])
        matches = resolve_menu_names(catalog, query)
        items, conflicts = select_voice_menu(
            catalog, [*turns, query], name_matches=matches, preference_turns=turns,
        )
        latest = normalize_turn(turns[-1]) if turns else ""
        return voice_menu_json(
            catalog, items[:3], conflicts[:3], name_matches=matches,
            include_prices=bool(PRICE_QUESTION.search(latest)),
            include_demo_feedback=bool(RECOMMENDATION.search(latest) or FEEDBACK_QUESTION.search(latest)),
        )

    async def on_enter(self) -> None:
        self.session.on("user_input_transcribed", self.on_transcript)

    async def on_exit(self) -> None:
        self.session.off("user_input_transcribed", self.on_transcript)

    def on_transcript(self, event: UserInputTranscribedEvent) -> None:
        if event.is_final:
            self.reported_language = str(event.language or "")

    def select_language(self, text: str, reported: str = "") -> None:
        normalized = normalize_turn(text)
        if self.language is not None or WAIT_REQUEST.fullmatch(normalized) or THINKING_FILLER.fullmatch(normalized):
            return

        self.language = detect_opening_language(text, reported)
        if self.language is None:
            return

        tts = self.session.tts
        if isinstance(tts, sarvam.TTS):
            tts.update_options(
                target_language_code=VOICE_CATALOG[self.language].tts_language,
                speaker=speaker_for(self.language, tts.model),
            )

    async def on_user_turn_completed(self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage) -> None:
        self.select_language(new_message.text_content or "", self.reported_language)
        self.reported_language = ""

    async def llm_node(self, chat_ctx, tools, model_settings):
        user_turns = [
            item.text_content or "" for item in chat_ctx.items
            if isinstance(item, llm.ChatMessage) and item.role == "user"
        ]
        latest = user_turns[-1] if user_turns else ""
        normalized = normalize_turn(latest)
        if not normalized or WAIT_REQUEST.fullmatch(normalized) or THINKING_FILLER.fullmatch(normalized):
            return

        # Text input can bypass the spoken-turn hook.
        self.select_language(latest)
        if self.language is None:
            return

        language = self.language
        if STOP_REPEATING.search(normalized):
            yield STOP_REPEATING_REPLY.get(language, STOP_REPEATING_REPLY["en-IN"])
            return
        if language in STAFF_FOR_ALLERGY and ALLERGY.search(normalized):
            yield STAFF_FOR_ALLERGY[language]
            return
        if "?" not in latest and FINALIZE_REQUEST.fullmatch(normalized):
            yield STAFF_TO_ORDER.get(language, STAFF_TO_ORDER["en-IN"])
            return

        catalog = load_voice_catalog()
        if language in CHICKEN_PREFERENCE:
            if RECOMMENDATION.search(normalized) and avoids_chicken(user_turns):
                previously_suggested = " ".join(
                    (item.text_content or "").casefold() for item in chat_ctx.items
                    if isinstance(item, llm.ChatMessage) and item.role == "assistant"
                )
                yield recommend_without_chicken(catalog, language, previously_suggested)
                return
            if NO_CHICKEN.search(normalized):
                yield CHICKEN_PREFERENCE[language]
                return

        name_matches = resolve_menu_names(catalog, latest)
        quantity_only = QUANTITY_ONLY.fullmatch(normalized)
        named_add = language == "en-IN" and len(user_turns) == 1 and ADD_NAMED_DISH.fullmatch(normalized)
        if quantity_only or named_add:
            has_name = name_matches if named_add else any(
                resolve_menu_names(catalog, turn) for turn in user_turns[:-1]
            )
            if not has_name:
                if named_add:
                    yield "I couldn't find that dish on the menu."
                    return
                yield CHOOSE_DISH_QUESTIONS[language]
                return

        profile = VOICE_CATALOG[language]
        context = chat_ctx.copy()
        previous_reply = next(
            (item.text_content or "" for item in reversed(chat_ctx.items)
             if isinstance(item, llm.ChatMessage) and item.role == "assistant"),
            "",
        )
        if not name_matches and FEEDBACK_FOLLOWUP.fullmatch(normalized):
            name_matches = resolve_menu_names(catalog, previous_reply, allow_fuzzy=False)
            if not name_matches and len(user_turns) > 1:
                name_matches = resolve_menu_names(catalog, user_turns[-2])
        items, conflicts = select_voice_menu(catalog, user_turns, previous_reply, name_matches=name_matches)
        if items and NO_SPINACH.search(normalized):
            reply = spinach_caveat(items[0], language)
            if reply:
                yield reply
                return
        if not avoids_chicken(user_turns):
            reply = read_back_choice(catalog, language, normalized, {item["name"] for item in conflicts})
            if reply:
                yield reply
                return
        if avoids_fish(user_turns) and (RECOMMENDATION.search(normalized) or SOUP_CRAVING.search(normalized)):
            reply = suggest_with_fish_caveat(items, language, previous_reply)
            if reply:
                yield reply
                return
        examples = VOICE_EXAMPLES.get(language, "")
        if examples:
            context.add_message(
                role="system",
                content=f"Style examples only. Use the current menu facts for every reply.\n{examples}",
            )
        wants_price = bool(PRICE_QUESTION.search(normalized))
        price_instruction = (
            "Use listed prices in rupees and refer unlisted prices to staff."
            if wants_price else "Leave prices out of this reply."
        )
        menu_facts = voice_menu_json(
            catalog, items, conflicts, name_matches=name_matches, include_prices=wants_price,
            include_demo_feedback=bool(RECOMMENDATION.search(normalized) or FEEDBACK_QUESTION.search(normalized)),
        )
        context.add_message(
            role="system",
            content=(
                f"Reply in {profile.language}, using {profile.script}. "
                "For an unavailable or off-menu request, give its status in one sentence "
                "and stop. List alternatives only when the diner explicitly asks for them. "
                f"Restaurant: {catalog.restaurant.name}. {price_instruction} "
                "For a published snapshot, missing or null availability means current stock is unknown. "
                "Refer the diner to staff to confirm current stock. "
                "Published ingredient lists are partial. Always say 'not listed' for a missing "
                "ingredient. Never say an ingredient is absent just because the menu omits it. "
                "If a diner asks to avoid an ingredient, ask staff to verify before ordering. "
                "If the search tool also finds no match for an uncertain name, ask only for the "
                "name again. Keep earlier suggestions out of that reply. "
                f"Menu facts: {menu_facts}"
            ),
        )
        tool_already_used = False
        for item in reversed(chat_ctx.items):
            if isinstance(item, llm.ChatMessage) and item.role == "user":
                break
            if isinstance(item, llm.FunctionCallOutput) and item.name == "search_menu":
                tool_already_used = True
                break
        chunks = Agent.default.llm_node(
            self, context, [] if name_matches or tool_already_used else tools, model_settings,
        )
        if not SELECTION_REQUEST.search(normalized) or "?" in latest:
            chunks = without_sales_prompts(chunks)
        async for chunk in chunks:
            yield chunk

    async def tts_node(self, text, model_settings):
        # Typed turns can choose the profile inside llm_node. Open the synthesis
        # stream only after its first text arrives and the voice is configured.
        remaining = aiter(text)
        first = await anext(remaining, None)
        if first is None:
            return

        async def reply():
            yield first
            async for chunk in remaining:
                yield chunk

        async for frame in Agent.default.tts_node(self, reply(), model_settings):
            yield frame


def create_agent() -> Agent:
    return FoodAVoiceAgent()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    catalog = load_voice_catalog()
    print(f"FoodA menu: {catalog.restaurant.name}", flush=True)
    if catalog.restaurant.id == "izipizi_street_kalyani_nagar" or catalog.sample_feedback:
        print("Terminal rehearsal: any review notes and counts in this session are synthetic.", flush=True)
    session = create_session()
    agent = create_agent()
    await session.start(agent=agent, room=ctx.room)
    if agent.language is None:
        session.say(diner_greeting(catalog.restaurant.name))
    elif agent.language in GREETINGS:
        session.say(f"{catalog.restaurant.name}. {GREETINGS[agent.language]}")


if __name__ == "__main__":
    if "console" in sys.argv and not environ.get("SARVAM_API_KEY", "").strip():
        raise SystemExit("Set SARVAM_API_KEY in the root .env before starting the voice console.")
    cli.run_app(server)
