"""Server-side Sarvam transport for the browser voice rehearsal."""

from base64 import b64encode
from contextlib import asynccontextmanager
import json
from os import environ
from urllib.parse import urlencode
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import WebSocketException

from .voice_languages import MENU_KEYTERMS, VOICE_CATALOG, speaker_for


from .voice_credentials import browser_key


class ProviderError(Exception):
    pass


AUDIO_TYPES = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg", "audio/wav": "wav"}


def _subscription_key() -> str:
    return browser_key.get() or environ.get("SARVAM_API_KEY", "").strip()


def provider_enabled() -> bool:
    return bool(_subscription_key())


def _post(path: str, *, payload: dict | None = None, body: bytes | None = None, content_type="application/json") -> dict:
    key = _subscription_key()
    if not key:
        raise ProviderError
    request = Request(
        "https://api.sarvam.ai" + path,
        data=json.dumps(payload, ensure_ascii=False).encode() if payload is not None else body,
        headers={"Content-Type": content_type, "api-subscription-key": key},
    )
    try:
        with urlopen(request, timeout=18) as response:
            data = json.load(response)
        if not isinstance(data, dict):
            raise ProviderError
        return data
    except (URLError, TimeoutError, ValueError, OSError) as error:
        raise ProviderError from error


def complete(messages: list[dict[str, str]], reply_schema: dict) -> str:
    model = environ.get("FOODA_BROWSER_LLM_MODEL") or environ.get("FOODA_SARVAM_LLM_MODEL") or "deepseekv4.1-flash-1017"
    default_effort = "high" if model == "deepseekv4.1-flash-1017" else "medium"
    effort = environ.get("FOODA_SARVAM_REASONING_EFFORT", "").strip().lower() or default_effort
    data = _post("/v2/chat/completions", payload={
        "model": model,
        "messages": messages, "max_tokens": 2048, "temperature": 0.1, "reasoning_effort": effort,
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "diner_reply", "strict": True, "schema": reply_schema,
        }},
    })
    try:
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise TypeError("Invalid completion content")
        return content
    except (KeyError, IndexError, TypeError) as error:
        raise ProviderError from error


def propose_cart_edit(messages: list[dict[str, str]], parameters: dict) -> str | None:
    model = environ.get("FOODA_BROWSER_LLM_MODEL") or environ.get("FOODA_SARVAM_LLM_MODEL") or "deepseekv4.1-flash-1017"
    data = _post("/v2/chat/completions", payload={
        "model": model, "messages": messages, "max_tokens": 1024, "temperature": 0,
        "tools": [{"type": "function", "function": {
            "name": "edit_review_cart", "description": "Identify the menu items for the diner's explicit cart edit.",
            "parameters": parameters,
        }}],
    })
    try:
        calls = data["choices"][0]["message"].get("tool_calls") or []
        if len(calls) == 1 and calls[0]["function"]["name"] == "edit_review_cart":
            arguments = calls[0]["function"]["arguments"]
            if isinstance(arguments, str):
                return arguments
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise ProviderError from error
    return None


def transcribe(audio: bytes, media_type: str) -> tuple[str, str]:
    boundary = uuid4().hex
    fields = {
        "model": environ.get("FOODA_SARVAM_STT_MODEL", "saaras:v4"),
        "language_code": "unknown",
        "mode": "codemix",
    }
    if fields["model"] == "saaras:v4":
        fields["keyterms"] = json.dumps(MENU_KEYTERMS)
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
             for key, value in fields.items()]
    extension = AUDIO_TYPES[media_type]
    parts.extend([
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="turn.{extension}"\r\n'
        f'Content-Type: {media_type}\r\n\r\n'.encode(),
        audio, f"\r\n--{boundary}--\r\n".encode(),
    ])
    data = _post("/speech-to-text", body=b"".join(parts), content_type=f"multipart/form-data; boundary={boundary}")
    return str(data.get("transcript") or "").strip()[:600], str(data.get("language_code") or "")[:16]


def synthesize(text: str, language: str) -> str | None:
    if not text:
        return None
    model = environ.get("FOODA_SARVAM_TTS_MODEL", "bulbul:v4-flash")
    # REST supports the standard Bulbul language set.
    if language in {"ml-IN", "od-IN"} and model == "bulbul:v4-flash":
        model = "bulbul:v3"
    profile = VOICE_CATALOG[language]
    try:
        data = _post("/text-to-speech", payload={
            "model": model, "speaker": speaker_for(language, model),
            "target_language_code": profile.tts_language, "text": text,
            "pace": float(environ.get("FOODA_VOICE_PACE", "0.98")),
        })
        audio = data["audios"][0]
        if isinstance(audio, str) and audio:
            return audio
    except (ProviderError, ValueError, KeyError, IndexError, TypeError):
        pass
    return None


class CaptionSession:
    def __init__(self, connection: ClientConnection):
        self._connection = connection

    async def send_audio(self, chunk: bytes) -> None:
        await self._connection.send(json.dumps({"event": "audio_input", "audio": b64encode(chunk).decode("ascii")}))

    async def captions(self):
        async for raw in self._connection:
            event = json.loads(raw)
            if event.get("event") in {"transcript.partial", "transcript.final"}:
                caption = event.get("text")
                if isinstance(caption, str) and caption.strip():
                    yield caption[:600]
            elif event.get("event") == "error" and event.get("is_fatal"):
                return


@asynccontextmanager
async def open_captions():
    key = _subscription_key()
    if not key:
        raise ProviderError
    params = urlencode({
        "model": "saaras:v4", "language_code": "auto", "encoding": "linear16",
        "sample_rate": 16000, "endpointing": "manual", "stream_type": "fast",
        "keyterms": json.dumps(MENU_KEYTERMS),
    })
    try:
        async with connect(
            "wss://api.sarvam.ai/speech-to-text-realtime/ws?" + params,
            additional_headers={"api-subscription-key": key}, open_timeout=5, close_timeout=1,
        ) as upstream:
            await upstream.send('{"event":"speech_start"}')
            yield CaptionSession(upstream)
    except (OSError, TimeoutError, WebSocketException, ValueError) as error:
        raise ProviderError from error
