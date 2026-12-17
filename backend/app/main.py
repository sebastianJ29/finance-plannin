"""FastAPI application factory.

Serves the JSON API under /api and, when a production build exists, the
React interface. Binds to 127.0.0.1 only (see start.sh) and never to the internet.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .api.routes import build_router
from .config import Settings, load_settings
from .db import Database

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    database = Database(settings)
    database.create_all()

    app = FastAPI(title="FLOWSTATE", version="0.1.0")
    app.state.settings = settings
    app.state.database = database

    trusted_origins = {
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        f"http://127.0.0.1:{settings.port}",
        f"http://localhost:{settings.port}",
    }

    @app.middleware("http")
    async def reject_cross_site_writes(request: Request, call_next):
        """Reject browser writes initiated by an unrelated origin.

        FLOWSTATE has no login session, so a same-browser cross-site form could
        otherwise submit mutating requests to the local API. Requests without
        Origin/Referer are retained for local CLI and native-client use.
        """
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")
            request_origin = origin
            if request_origin is None and referer:
                parsed = urlsplit(referer)
                if parsed.scheme and parsed.netloc:
                    request_origin = f"{parsed.scheme}://{parsed.netloc}"
            if request_origin is not None and request_origin.rstrip("/") not in trusted_origins:
                return JSONResponse(status_code=403, content={"detail": "cross-site request rejected"})
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def get_db(request: Request) -> Iterator[Session]:
        yield from request.app.state.database.session()

    app.include_router(build_router(get_db))

    if FRONTEND_DIST.exists():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="not found")
            frontend_root = FRONTEND_DIST.resolve()
            candidate = (frontend_root / full_path).resolve()
            if full_path and frontend_root not in candidate.parents:
                raise HTTPException(status_code=404, detail="not found")
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(frontend_root / "index.html")

    return app

