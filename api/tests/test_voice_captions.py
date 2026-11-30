import asyncio
import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from fastapi import WebSocket

from fooda.voice_captions import voice_captions


class MockRecognizer:
    def __init__(self):
        self.messages = []
        self.events = asyncio.Queue()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def send(self, raw):
        message = json.loads(raw)
        self.messages.append(message)
        if message["event"] == "audio_input":
            await self.events.put(json.dumps({"event": "transcript.partial", "text": "garlic chicken"}))

    def __aiter__(self):
        return self

    async def __anext__(self):
        return await self.events.get()


class CaptionTests(IsolatedAsyncioTestCase):
    async def test_relays_partial_without_waiting_for_disconnect(self):
        incoming = asyncio.Queue()
        await incoming.put({"type": "websocket.connect"})
        await incoming.put({"type": "websocket.receive", "bytes": b"\x01\x00"})
        sent = []

        async def send(message):
            sent.append(message)
            if message["type"] == "websocket.send":
                await incoming.put({"type": "websocket.disconnect", "code": 1000})

        client = WebSocket(
            {"type": "websocket", "headers": [(b"origin", b"http://localhost"), (b"host", b"localhost")]},
            incoming.get, send,
        )
        recognizer = MockRecognizer()
        with (
            patch.dict("os.environ", {"SARVAM_API_KEY": "synthetic-key"}),
            patch("fooda.sarvam_voice.connect", return_value=recognizer),
        ):
            await asyncio.wait_for(voice_captions(client), timeout=1)

        self.assertEqual([msg["event"] for msg in recognizer.messages], ["speech_start", "audio_input"])
        self.assertEqual(json.loads(sent[1]["text"]), {"text": "garlic chicken"})

    async def test_refuses_cross_origin_capture(self):
        sent = []

        async def send(message):
            sent.append(message)

        client = WebSocket(
            {"type": "websocket", "headers": [(b"origin", b"http://other"), (b"host", b"localhost")]},
            asyncio.Queue().get, send,
        )
        with patch.dict("os.environ", {"SARVAM_API_KEY": "synthetic-key"}):
            await voice_captions(client)
        self.assertEqual(sent[0]["code"], 1008)
