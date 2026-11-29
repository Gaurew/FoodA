"""Local LiveKit console harness for the hosted voice candidate."""

from os import environ
import sys

from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli, function_tool
from livekit.plugins import sarvam, silero

from .catalog import load_fixture


server = AgentServer()


@function_tool
async def read_demo_menu() -> str:
    """Read the fictional menu, including prices, availability, and modifiers."""
    catalog = load_fixture()
    return catalog.model_dump_json(include={"currency", "items"})


def create_session() -> AgentSession:
    stt_model = environ.get("FOODA_SARVAM_STT_MODEL", "saaras:v4")
    tts_model = environ.get("FOODA_SARVAM_TTS_MODEL", "bulbul:v4-flash")
    speaker = environ.get("FOODA_SARVAM_TTS_SPEAKER") or None
    menu_terms = [item.name for item in load_fixture().items] if stt_model == "saaras:v4" else None

    return AgentSession(
        vad=silero.VAD.load(),
        turn_handling={"turn_detection": "vad"},
        stt=sarvam.STT(model=stt_model, language="unknown", mode="codemix", keyterms=menu_terms),
        llm=sarvam.LLM(
            model=environ.get("FOODA_SARVAM_LLM_MODEL", "sarvam-105b-conversations"),
        ),
        tts=sarvam.TTS(
            model=tts_model,
            target_language_code=environ.get("FOODA_SARVAM_TTS_LANGUAGE", "hi-IN"),
            speaker=speaker,
        ),
    )


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    agent = Agent(
        instructions=(
            "You are the FoodA AI assistant in a fictional restaurant voice test. "
            "Use read_demo_menu before describing a dish, its price, or a modification. "
            "Keep spoken replies short. Respond in English or Hinglish to match the diner. "
            "Write Hindi in Devanagari and English words in Latin script. "
            "For quantities and corrections, read back the proposed items and variants. "
            "Preserve modifiers when a correction only changes quantity. Ask when ambiguous. "
            "If asked to place an order, explain that this test can only discuss a draft. "
            "Refer strict dietary questions to staff if information is incomplete."
        ),
        tools=[read_demo_menu],
    )
    await create_session().start(agent=agent, room=ctx.room)


if __name__ == "__main__":
    if "console" in sys.argv and not environ.get("SARVAM_API_KEY", "").strip():
        raise SystemExit("Set SARVAM_API_KEY in the root .env before starting the voice console.")
    cli.run_app(server)
