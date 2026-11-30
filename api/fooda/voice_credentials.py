"""Browser-scoped credentials for the single-instance voice preview."""

from contextvars import ContextVar
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from starlette.requests import HTTPConnection

COOKIE = "fooda_voice_session"
SESSION_SECONDS = 8 * 60 * 60
MAX_SESSIONS = 512
browser_key: ContextVar[str] = ContextVar("browser_sarvam_key", default="")


class VoiceCredentials:
    def __init__(self):
        self.sessions: dict[str, tuple[str, float]] = {}
        self.lock = Lock()

    def set(self, previous: str, key: str) -> str:
        token = token_urlsafe(32)
        now = monotonic()
        with self.lock:
            self.sessions = {token: entry for token, entry in self.sessions.items() if entry[1] > now}
            self.sessions.pop(previous, None)
            if len(self.sessions) >= MAX_SESSIONS:
                self.sessions.pop(next(iter(self.sessions)))
            self.sessions[token] = (key, now + SESSION_SECONDS)
        return token

    def remove(self, token: str) -> None:
        with self.lock:
            self.sessions.pop(token, None)

    def get(self, token: str) -> str:
        with self.lock:
            key, expires = self.sessions.get(token, ("", 0))
            if expires <= monotonic():
                self.sessions.pop(token, None)
                return ""
            return key


class VoiceCredentialsMiddleware:
    def __init__(self, app, credentials: VoiceCredentials):
        self.app = app
        self.credentials = credentials

    async def __call__(self, scope, receive, send):
        if scope["type"] not in {"http", "websocket"} or not scope["path"].startswith("/api/demo/voice"):
            await self.app(scope, receive, send)
            return
        token = HTTPConnection(scope).cookies.get(COOKIE, "")
        context = browser_key.set(self.credentials.get(token))
        try:
            await self.app(scope, receive, send)
        finally:
            browser_key.reset(context)
