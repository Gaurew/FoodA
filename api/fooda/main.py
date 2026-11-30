from contextlib import asynccontextmanager
from os import environ
from pathlib import Path

from fastapi import FastAPI

from .catalog import PROJECT_ROOT
from .database import initialize_database
from .demo_routes import demo_routes
from .voice_credentials import VoiceCredentials, VoiceCredentialsMiddleware


def create_app(database_path: Path | None = None) -> FastAPI:
    default_path = PROJECT_ROOT / ".data" / "fooda.sqlite3"
    path = database_path or Path(environ.get("FOODA_DB_PATH", default_path))
    path = path.expanduser().resolve()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        initialize_database(path)
        yield

    app = FastAPI(
        title="FoodA API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    credentials = VoiceCredentials()
    app.add_middleware(VoiceCredentialsMiddleware, credentials=credentials)
    app.include_router(demo_routes(path, credentials))
    return app


app = create_app()
