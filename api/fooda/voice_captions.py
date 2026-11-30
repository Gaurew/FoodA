"""Relay interim speech recognition without exposing provider credentials."""

import asyncio
from urllib.parse import urlsplit

from fastapi import WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from . import sarvam_voice

MAX_AUDIO_BYTES = 18 * 32_000 + 6400


async def voice_captions(client: WebSocket) -> None:
    origin = urlsplit(client.headers.get("origin", ""))
    if not sarvam_voice.provider_enabled() or origin.scheme not in {"http", "https"} or origin.netloc != client.headers.get("host"):
        await client.close(code=1008)
        return
    await client.accept()
    try:
        async with asyncio.timeout(25), sarvam_voice.open_captions() as upstream:
            async def send_audio():
                received = 0
                while True:
                    message = await client.receive()
                    if message["type"] == "websocket.disconnect":
                        return
                    chunk = message.get("bytes")
                    if not chunk or len(chunk) > 16_000 or len(chunk) % 2:
                        await client.close(code=1003)
                        return
                    received += len(chunk)
                    if received > MAX_AUDIO_BYTES:
                        await client.close(code=1009)
                        return
                    await upstream.send_audio(chunk)

            async def send_captions():
                async for caption in upstream.captions():
                    await client.send_json({"text": caption})

            tasks = [asyncio.create_task(send_audio()), asyncio.create_task(send_captions())]
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    task.result()
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except (OSError, TimeoutError, sarvam_voice.ProviderError, WebSocketDisconnect):
        # The completed recording still uses the normal transcription endpoint.
        pass
    if client.client_state == WebSocketState.CONNECTED and client.application_state == WebSocketState.CONNECTED:
        await client.close()
