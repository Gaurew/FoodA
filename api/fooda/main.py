from contextlib import asynccontextmanager
from os import environ
from pathlib import Path
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ValidationError

from .catalog import CatalogName, DemoCatalog, PROJECT_ROOT, load_fixture
from .database import initialize_database, read_catalog


class Health(BaseModel):
    status: Literal["ok"] = "ok"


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

    @app.get("/api/demo/catalog", tags=["Demo"], response_model_exclude_unset=True)
    def demo_catalog(catalog: CatalogName = "demo") -> DemoCatalog:
        try:
            if catalog == "izipizi":
                return load_fixture(catalog)
            return read_catalog(path)
        except (OSError, sqlite3.DatabaseError, ValidationError) as error:
            raise HTTPException(status_code=503, detail="The requested catalog is unavailable") from error

    @app.get("/api/health", tags=["System"])
    def health() -> Health:
        demo_catalog()
        return Health()

    return app


app = create_app()
