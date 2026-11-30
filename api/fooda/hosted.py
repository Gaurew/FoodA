"""Serve the production web build and API from the same origin."""

from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .main import create_app


WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"

app = create_app()


@app.get("/staff", include_in_schema=False)
def staff_page() -> FileResponse:
    return FileResponse(WEB_DIST / "index.html")


app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
