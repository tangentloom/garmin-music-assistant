"""FastAPI app factory: a tiny, token-protected Garmin remote for Music Assistant."""

from __future__ import annotations

import logging
import secrets
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import Depends, FastAPI, Header, Query
from fastapi.responses import JSONResponse

from .config import Settings
from .ma_service import (
    BridgeError,
    Gateway,
    MusicAssistantService,
)

logger = logging.getLogger("garmin_music_bridge")


class UnauthorizedError(BridgeError):
    status_code = 401
    code = "unauthorized"


def create_app(settings: Settings | None = None, gateway: Gateway | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    settings.validate()

    service: Gateway = gateway or MusicAssistantService(settings.ma_url, settings.ma_token)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.ma = service
        await service.start()
        try:
            yield
        finally:
            await service.stop()

    app = FastAPI(
        title="Garmin Music Assistant Bridge",
        version=settings.service_version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.ma = service

    def require_token(authorization: str | None = Header(default=None)) -> None:
        expected = f"Bearer {settings.bridge_token}"
        if not authorization or not secrets.compare_digest(authorization, expected):
            raise UnauthorizedError("Invalid or missing bearer token")

    @app.exception_handler(BridgeError)
    async def bridge_error_handler(_request: Any, exc: BridgeError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"ok": False, "error": str(exc), "code": exc.code},
        )

    @app.get("/healthz")
    async def healthz() -> dict[str, Any]:
        connected = bool(getattr(service, "connected", False))
        configured = bool(getattr(service, "configured", False))
        return {
            "ok": True,
            "service": "garmin-music-bridge",
            "version": settings.service_version,
            "ma_configured": configured,
            "ma_connected": connected,
        }

    auth = [Depends(require_token)]

    @app.get("/api/v1/state", dependencies=auth)
    async def state(
        player_id: str | None = Query(default=None, max_length=128),
    ) -> dict[str, Any]:
        return await service.state(player_id)

    @app.post("/api/v1/select_player", dependencies=auth)
    async def select_player(player_id: str = Query(min_length=1, max_length=128)) -> dict[str, Any]:
        return await service.select_player(player_id)

    @app.post("/api/v1/command", dependencies=auth)
    async def command(
        action: str = Query(min_length=1, max_length=32),
        player_id: str | None = Query(default=None, max_length=128),
    ) -> dict[str, Any]:
        return await service.command(action, player_id)

    @app.get("/api/v1/playlists", dependencies=auth)
    async def playlists(
        provider: str | None = Query(default=None, max_length=48),
        limit: int = Query(default=20, ge=1, le=30),
    ) -> dict[str, Any]:
        return {"ok": True, "items": await service.playlists(provider, limit)}

    @app.get("/api/v1/library", dependencies=auth)
    async def library(
        kind: str = Query(default="playlists", max_length=16),
        limit: int = Query(default=20, ge=1, le=30),
    ) -> dict[str, Any]:
        return {"ok": True, "kind": kind, "items": await service.library(kind, limit)}

    @app.get("/api/v1/search", dependencies=auth)
    async def search(
        q: str = Query(min_length=1, max_length=120),
        limit: int = Query(default=8, ge=1, le=15),
    ) -> dict[str, Any]:
        return {"ok": True, "items": await service.search(q, limit)}

    @app.post("/api/v1/play", dependencies=auth)
    async def play(
        uri: str = Query(min_length=1, max_length=512),
        player_id: str | None = Query(default=None, max_length=128),
        option: str = Query(default="replace", max_length=16),
    ) -> dict[str, Any]:
        return await service.play(uri, player_id, option)

    @app.middleware("http")
    async def no_store(request: Any, call_next: Any) -> Any:
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
