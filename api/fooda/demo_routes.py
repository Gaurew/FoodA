"""HTTP adapters for the catalog and hosted dining walkthrough."""

import json
import logging
from pathlib import Path
import sqlite3
from time import perf_counter
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ValidationError
from starlette.concurrency import run_in_threadpool

from . import diner_voice, review_voice, sarvam_voice
from .catalog import CatalogName, DemoCatalog
from .database import read_catalog
from .voice_captions import voice_captions


from .voice_credentials import COOKIE, SESSION_SECONDS, VoiceCredentials, browser_key


voice_logger = logging.getLogger("uvicorn.error")


def voice_request_id(request: Request) -> UUID:
    try:
        return UUID(request.headers.get("x-fooda-voice-id", ""))
    except ValueError:
        return uuid4()


def log_voice(stage: str, request_id: UUID, started: float, outcome: str, detail: str = "-") -> None:
    voice_logger.info("voice.%s id=%s outcome=%s detail=%s elapsed_ms=%d",
                      stage, request_id, outcome, detail, round((perf_counter() - started) * 1000))


class VoiceCatalog(BaseModel):
    catalog: CatalogName


class Health(BaseModel):
    status: Literal["ok"] = "ok"


def demo_routes(path: Path, credentials: VoiceCredentials) -> APIRouter:
    router = APIRouter()
    router.add_api_websocket_route("/api/demo/voice/captions", voice_captions)

    def current_catalog() -> DemoCatalog:
        try:
            return read_catalog(path)
        except (OSError, sqlite3.DatabaseError, ValidationError) as error:
            raise HTTPException(status_code=503, detail="The requested catalog is unavailable") from error

    @router.get("/api/demo/catalog", tags=["Demo"], response_model_exclude_unset=True)
    def demo_catalog(catalog: CatalogName = "izipizi") -> DemoCatalog:
        return current_catalog()

    @router.get("/api/health", tags=["System"])
    def health() -> Health:
        current_catalog()
        return Health()

    @router.get("/api/demo/voice", tags=["Demo voice"])
    def voice_status():
        return {"enabled": sarvam_voice.provider_enabled()}

    @router.get("/api/demo/voice/key", tags=["Demo voice"])
    def voice_key(response: Response):
        response.headers["Cache-Control"] = "no-store"
        return {"connected": bool(browser_key.get())}

    def require_same_origin(request: Request) -> None:
        origin = urlsplit(request.headers.get("origin", ""))
        if origin.scheme not in {"http", "https"} or origin.netloc != request.headers.get("host"):
            raise HTTPException(status_code=403, detail="Open the preview to manage your key.")

    @router.post("/api/demo/voice/key", tags=["Demo voice"], status_code=204)
    async def save_voice_key(request: Request, response: Response):
        require_same_origin(request)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 2048:
                raise HTTPException(status_code=413, detail="Key request is too large.")
            body.extend(chunk)
        try:
            key = json.loads(body).get("key", "").strip()
        except (ValueError, AttributeError):
            raise HTTPException(status_code=400, detail="Enter a Sarvam API key.") from None
        if not 8 <= len(key) <= 512 or any(not 33 <= ord(character) <= 126 for character in key):
            raise HTTPException(status_code=400, detail="Enter a valid Sarvam API key format.")
        token = credentials.set(request.cookies.get(COOKIE, ""), key)
        response.headers["Cache-Control"] = "no-store"
        response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict",
                            secure=urlsplit(request.headers["origin"]).scheme == "https",
                            path="/api/demo/voice")

    @router.delete("/api/demo/voice/key", tags=["Demo voice"], status_code=204)
    def remove_voice_key(request: Request, response: Response):
        require_same_origin(request)
        credentials.remove(request.cookies.get(COOKIE, ""))
        response.delete_cookie(COOKIE, path="/api/demo/voice")
        response.headers["Cache-Control"] = "no-store"

    def require_voice() -> None:
        if not sarvam_voice.provider_enabled():
            raise HTTPException(status_code=503, detail="Hosted voice is unavailable.")

    @router.post("/api/demo/voice/greeting", tags=["Demo voice"])
    def voice_greeting(selection: VoiceCatalog, request: Request) -> diner_voice.SpokenReply:
        require_voice()
        started = perf_counter()
        restaurant = current_catalog().restaurant.name
        reply = diner_voice.with_audio(diner_voice.SpokenReply(text=diner_voice.greeting(restaurant)))
        log_voice("greeting", voice_request_id(request), started, "audio_ready" if reply.audio else "audio_unavailable")
        return reply

    @router.post("/api/demo/voice/review", tags=["Demo voice"])
    def voice_review(turn: review_voice.ReviewTurn):
        require_voice()
        item = next((item for item in current_catalog().items if item.id == turn.item_id), None)
        if item is None:
            raise HTTPException(status_code=404, detail="Dish not found.")
        return review_voice.respond(turn, item.name)

    @router.post("/api/demo/voice/transcript", tags=["Demo voice"])
    async def voice_transcript(request: Request):
        require_voice()
        started = perf_counter()
        request_id = voice_request_id(request)
        media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if media_type not in sarvam_voice.AUDIO_TYPES:
            raise HTTPException(status_code=415, detail="Unsupported recording format.")
        audio = bytearray()
        async for chunk in request.stream():
            if len(audio) + len(chunk) > 2_000_000:
                raise HTTPException(status_code=413, detail="The recording is too long.")
            audio.extend(chunk)
        if not audio:
            raise HTTPException(status_code=400, detail="The recording was empty.")
        try:
            transcript, language = await run_in_threadpool(sarvam_voice.transcribe, bytes(audio), media_type)
        except sarvam_voice.ProviderError:
            log_voice("transcript", request_id, started, "provider_error")
            raise HTTPException(status_code=502, detail="Transcription is temporarily unavailable.") from None
        log_voice("transcript", request_id, started, "speech_recognized" if transcript else "empty")
        return {"text": transcript, "language": language}

    @router.post("/api/demo/voice/turn", tags=["Demo voice"])
    def voice_turn(turn: diner_voice.DinerTurn, request: Request, catalog: CatalogName = "izipizi") -> diner_voice.SpokenReply:
        require_voice()
        started = perf_counter()
        request_id = voice_request_id(request)
        try:
            reply = diner_voice.answer(current_catalog(), turn)
        except sarvam_voice.ProviderError:
            log_voice("turn", request_id, started, "provider_error")
            raise HTTPException(status_code=502, detail="The assistant is temporarily unavailable.") from None
        if not reply.text:
            log_voice("turn", request_id, started, "no_reply", reply.silence_reason or "-")
            return reply
        reply = diner_voice.with_audio(reply)
        log_voice("turn", request_id, started, "audio_ready" if reply.audio else "audio_unavailable")
        return reply

    return router
