"""Local LiveKit console harness for the hosted voice candidate."""

from os import environ
import sys

from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli, function_tool, llm
from livekit.agents.voice.events import UserInputTranscribedEvent
from livekit.plugins import sarvam, silero

from .catalog import load_fixture
from .voice_languages import DEFAULT_LANGUAGE, VOICE_CATALOG, detect_opening_language
from .voice_turns import CHOOSE_DISH_QUESTIONS, QUANTITY_ONLY, WAIT_REQUEST, normalize_turn


server = AgentServer()


@function_tool
async def read_demo_menu() -> str:
    """Read the fictional menu, including prices, availability, and modifiers."""
    catalog = load_fixture()
    return catalog.model_dump_json(include={"currency", "items"})


def configured_language() -> str | None:
    language = environ.get("FOODA_VOICE_LANGUAGE", "auto").strip()
    if language == "auto":
        return None
    if language not in VOICE_CATALOG:
        raise SystemExit(f"FOODA_VOICE_LANGUAGE must be auto or one of: {', '.join(VOICE_CATALOG)}")
    return language


def speaker_for(language: str, model: str) -> str:
    override = environ.get("FOODA_SARVAM_TTS_SPEAKER", "").strip()
    return override or ("shubh" if model == "bulbul:v3" else VOICE_CATALOG[language].speaker)


def create_session() -> AgentSession:
    stt_model = environ.get("FOODA_SARVAM_STT_MODEL", "saaras:v4")
    tts_model = environ.get("FOODA_SARVAM_TTS_MODEL", "bulbul:v4-flash")
    preferred_language = configured_language()
    language = preferred_language or DEFAULT_LANGUAGE
    profile = VOICE_CATALOG[language]
    pause = float(environ.get("FOODA_VOICE_PAUSE_SECONDS", "1.75"))
    interruption = float(environ.get("FOODA_VOICE_INTERRUPT_SECONDS", "0.30"))
    items = load_fixture().items
    menu_terms = list(dict.fromkeys(
        [item.name for item in items if item.available]
        + [modifier.label.lower() for item in items if item.available for modifier in item.modifiers]
    ))[:12]

    return AgentSession(
        vad=silero.VAD.load(min_speech_duration=0.08, min_silence_duration=0.4),
        turn_handling={
            "turn_detection": "vad",
            "endpointing": {"min_delay": pause, "max_delay": max(2.5, pause)},
            "interruption": {
                "enabled": True, "mode": "vad", "min_duration": interruption,
                "min_words": 0, "resume_false_interruption": True,
            },
            "preemptive_generation": {"enabled": False},
        },
        stt=sarvam.STT(
            model=stt_model,
            language=(profile.stt_language or language) if preferred_language else "unknown",
            mode="codemix",
            keyterms=menu_terms if stt_model == "saaras:v4" else None,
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
        super().__init__(
            instructions=(
                "You are the FoodA AI assistant in a fictional restaurant voice test. "
                "Sound like a warm, attentive restaurant captain. Use the supplied menu facts "
                "and keep spoken replies to one or two sentences. For a direct order, go straight "
                "to a short readback. For a recommendation, offer up to two choices with one reason. "
                "Offer dishes only when asked for suggestions or given a craving. If the diner "
                "wants to order but the dish is missing or unclear, ask which dish without "
                "suggesting names. Mention only dishes in the menu. Keep suggestions separate "
                "from an order readback and never substitute a dish on the diner's behalf. "
                "Focus corrections on what changed. Never speak tool names. "
                "Read back the item and total quantity. If a variant is requested, say how "
                "many of that total have the variant, so it can't sound like an extra item. "
                "Modified portions count toward the total. For example, four bowls with one "
                "mild means three regular and one mild. A correction to the total preserves "
                "the quantity of each explicitly requested modifier. Skip prices unless asked. "
                "If a dish or modifier is ambiguous, ask one question before reading it back. "
                "If asked to place an order, explain that this test can only discuss a draft. "
                "Otherwise skip talk about the test itself. "
                "Refer strict dietary questions to staff if information is incomplete."
            ),
            tools=[read_demo_menu],
        )

    async def on_enter(self) -> None:
        self.session.on("user_input_transcribed", self.on_transcript)

    async def on_exit(self) -> None:
        self.session.off("user_input_transcribed", self.on_transcript)

    def on_transcript(self, event: UserInputTranscribedEvent) -> None:
        if event.is_final:
            self.reported_language = str(event.language or "")

    def select_language(self, text: str, reported: str = "") -> None:
        if self.language is not None or WAIT_REQUEST.fullmatch(normalize_turn(text)):
            return

        self.language = detect_opening_language(text, reported)
        if self.language is None or self.language == DEFAULT_LANGUAGE:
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
        if WAIT_REQUEST.fullmatch(normalized):
            return

        # Text input can bypass the spoken-turn hook.
        self.select_language(latest)
        language = self.language or DEFAULT_LANGUAGE
        catalog = load_fixture()
        if QUANTITY_ONLY.fullmatch(normalized):
            names = {normalize_turn(name) for item in catalog.items for name in (item.name, *item.aliases)}
            earlier_turns = [f" {normalize_turn(turn)} " for turn in user_turns[:-1]]
            if not any(f" {name} " in turn for turn in earlier_turns for name in names if name):
                yield CHOOSE_DISH_QUESTIONS[language]
                return

        profile = VOICE_CATALOG[language]
        context = chat_ctx.copy()
        context.add_message(
            role="system",
            content=(
                f"Reply in {profile.language}, using {profile.script}. "
                f"Menu facts (amounts in rupees): {catalog.model_dump_json(include={'currency', 'items'})}"
            ),
        )
        async for chunk in Agent.default.llm_node(self, context, tools, model_settings):
            yield chunk


def create_agent() -> Agent:
    return FoodAVoiceAgent()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    session = create_session()
    await session.start(agent=create_agent(), room=ctx.room)
    if (configured_language() or DEFAULT_LANGUAGE) == DEFAULT_LANGUAGE:
        session.say("Hi, I'm the FoodA test assistant. What can I get you?")


if __name__ == "__main__":
    if "console" in sys.argv and not environ.get("SARVAM_API_KEY", "").strip():
        raise SystemExit("Set SARVAM_API_KEY in the root .env before starting the voice console.")
    cli.run_app(server)
