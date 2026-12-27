"""Contract tests for the Garmin bridge using an in-memory fake gateway."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.api import create_app
from app.ma_service import InvalidRequestError, NoPlayerError

TOKEN = "test-bridge-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


class FakeGateway:
    def __init__(self) -> None:
        self.connected = True
        self.configured = True
        self.selected = "phone-1"
        self.calls: list[tuple[Any, ...]] = []
        self.no_players = False

    async def start(self) -> None:
        self.calls.append(("start",))

    async def stop(self) -> None:
        self.calls.append(("stop",))

    def _state(self) -> dict[str, Any]:
        if self.no_players:
            raise NoPlayerError("No visible, available players in Music Assistant")
        return {
            "ok": True,
            "updated": 1700000000,
            "server": {"version": "2.11.2", "schema": 44},
            "player": {"id": self.selected, "name": "My Phone", "state": "playing", "volume": 42, "muted": False},
            "players": [
                {"id": self.selected, "name": "My Phone", "state": "playing", "volume": 42, "muted": False},
                {"id": "speaker-1", "name": "Living Room", "state": "idle", "volume": 30, "muted": False},
            ],
            "track": {
                "title": "Test Track",
                "artist": "Test Artist",
                "album": "Test Album",
                "duration": 180,
                "elapsed": 30,
                "uri": "plex://track/1",
                "provider": "Plex",
            },
            "next": {"title": "Next Track", "artist": "Next Artist"},
            "queue": {"shuffle": False, "repeat": "off", "items": 3, "index": 0},
        }

    async def state(self, player_id: str | None = None) -> dict[str, Any]:
        self.calls.append(("state", player_id))
        if player_id:
            self.selected = player_id
        return self._state()

    async def select_player(self, player_id: str) -> dict[str, Any]:
        self.calls.append(("select_player", player_id))
        if player_id not in {"phone-1", "speaker-1"}:
            raise NoPlayerError("unknown player")
        self.selected = player_id
        return self._state()

    async def command(self, action: str, player_id: str | None = None) -> dict[str, Any]:
        self.calls.append(("command", action, player_id))
        if action not in {"play_pause", "next", "previous", "volume_up"}:
            raise InvalidRequestError("Unsupported action")
        if player_id:
            self.selected = player_id
        return self._state()

    async def play(self, uri: str, player_id: str | None = None, option: str = "replace") -> dict[str, Any]:
        self.calls.append(("play", uri, player_id, option))
        return self._state()

    async def playlists(self, provider: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        self.calls.append(("playlists", provider, limit))
        return [
            {"uri": "plex://playlist/1", "name": "Plex Favorites", "provider": "Plex"},
            {"uri": "ytm://playlist/2", "name": "YT Likes", "provider": "YouTube Music"},
        ][:limit]

    async def library(self, kind: str, limit: int = 20) -> list[dict[str, Any]]:
        self.calls.append(("library", kind, limit))
        if kind not in {"tracks", "albums", "playlists"}:
            raise InvalidRequestError("Unsupported library kind")
        return [
            {"uri": f"plex://{kind}/1", "name": f"Sample {kind}", "subtitle": "Artist", "provider": "Plex"}
        ][:limit]

    async def search(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        self.calls.append(("search", query, limit))
        return [
            {"type": "track", "uri": "plex://track/1", "name": f"{query} song", "subtitle": "Artist", "provider": "Plex"}
        ]


@pytest.fixture()
def fake() -> FakeGateway:
    return FakeGateway()


@pytest.fixture()
def client(fake: FakeGateway) -> TestClient:
    app = create_app(Settings("http://ma:8095", "ma-token", TOKEN), fake)
    with TestClient(app) as test_client:
        yield test_client


def test_healthz_is_public(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {
        "ok": True,
        "service": "garmin-music-bridge",
        "version": "0.1.0",
        "ma_configured": True,
        "ma_connected": True,
    }
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": TOKEN}])
def test_api_requires_bearer_token(client: TestClient, headers: dict[str, str]) -> None:
    response = client.get("/api/v1/state", headers=headers)
    assert response.status_code == 401
    assert response.json()["ok"] is False


def test_state_is_small_and_complete(client: TestClient, fake: FakeGateway) -> None:
    response = client.get("/api/v1/state", headers=AUTH)
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["player"]["name"] == "My Phone"
    assert payload["track"]["title"] == "Test Track"
    assert payload["track"]["elapsed"] == 30
    assert payload["next"]["title"] == "Next Track"
    assert len(payload["players"]) == 2
    assert fake.calls[0] == ("start",)


def test_explicit_player_id_is_forwarded(client: TestClient, fake: FakeGateway) -> None:
    response = client.get("/api/v1/state?player_id=speaker-1", headers=AUTH)
    assert response.status_code == 200
    assert ("state", "speaker-1") in fake.calls
    assert response.json()["player"]["id"] == "speaker-1"


def test_command_forwards_action_and_player(client: TestClient, fake: FakeGateway) -> None:
    response = client.post("/api/v1/command?action=next&player_id=speaker-1", headers=AUTH)
    assert response.status_code == 200
    assert ("command", "next", "speaker-1") in fake.calls
    assert response.json()["ok"] is True


def test_invalid_command_is_400(client: TestClient) -> None:
    response = client.post("/api/v1/command?action=explode", headers=AUTH)
    assert response.status_code == 400
    assert response.json() == {"ok": False, "error": "Unsupported action", "code": "invalid_request"}


def test_no_players_is_compact_404(client: TestClient, fake: FakeGateway) -> None:
    fake.no_players = True
    response = client.get("/api/v1/state", headers=AUTH)
    assert response.status_code == 404
    assert response.json()["code"] == "no_player"


def test_select_player(client: TestClient, fake: FakeGateway) -> None:
    response = client.post("/api/v1/select_player?player_id=speaker-1", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["player"]["id"] == "speaker-1"
    assert ("select_player", "speaker-1") in fake.calls


def test_playlists_and_search(client: TestClient, fake: FakeGateway) -> None:
    playlists = client.get("/api/v1/playlists?provider=plex&limit=1", headers=AUTH)
    assert playlists.status_code == 200
    assert len(playlists.json()["items"]) == 1
    assert ("playlists", "plex", 1) in fake.calls

    search = client.get("/api/v1/search?q=daft&limit=5", headers=AUTH)
    assert search.status_code == 200
    assert search.json()["items"][0]["type"] == "track"
    assert ("search", "daft", 5) in fake.calls


def test_library_endpoint(client: TestClient, fake: FakeGateway) -> None:
    response = client.get("/api/v1/library?kind=albums&limit=2", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["kind"] == "albums"
    assert response.json()["items"][0]["uri"] == "plex://albums/1"
    assert ("library", "albums", 2) in fake.calls

    bad = client.get("/api/v1/library?kind=bad", headers=AUTH)
    assert bad.status_code == 400
    assert bad.json()["code"] == "invalid_request"


def test_play_endpoint(client: TestClient, fake: FakeGateway) -> None:
    response = client.post(
        "/api/v1/play?uri=plex%3A%2F%2Fplaylist%2F1&player_id=phone-1&option=replace",
        headers=AUTH,
    )
    assert response.status_code == 200
    assert ("play", "plex://playlist/1", "phone-1", "replace") in fake.calls


def test_lifespan_stops_gateway(fake: FakeGateway) -> None:
    app = create_app(Settings("http://ma:8095", "ma-token", TOKEN), fake)
    with TestClient(app) as test_client:
        test_client.get("/healthz")
    assert fake.calls[0] == ("start",)
    assert fake.calls[-1] == ("stop",)


def test_missing_bridge_token_refuses_start() -> None:
    with pytest.raises(RuntimeError):
        create_app(Settings("http://ma:8095", "", ""), FakeGateway())
