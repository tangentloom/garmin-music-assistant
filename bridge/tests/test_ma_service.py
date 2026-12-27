"""Unit tests for MusicAssistantService formatting and player selection."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import SimpleNamespace
from typing import Any

import pytest

from app.ma_service import (
    CommandFailedError,
    InvalidRequestError,
    NoPlayerError,
    PlayerNotFoundError,
    MusicAssistantService,
)


class State(StrEnum):
    PLAYING = "playing"
    PAUSED = "paused"
    IDLE = "idle"


@dataclass
class FakeArtist:
    name: str


@dataclass
class FakeAlbum:
    name: str


@dataclass
class FakeMedia:
    name: str
    uri: str = "plex://track/1"
    provider: str = "plex_abc"
    artists: list[Any] = field(default_factory=list)
    album: Any = None
    media_type: str = "track"


@dataclass
class FakeItem:
    name: str
    media_item: Any
    duration: float = 180
    queue_item_id: str = "qi-1"


@dataclass
class FakeQueue:
    state: State
    current_item: Any = None
    next_item: Any = None
    elapsed_time: float = 30.0
    elapsed_time_last_updated: float = 0.0
    playback_speed: float = 1.0
    shuffle_enabled: bool = False
    repeat_mode: str = "off"
    items: int = 3
    current_index: int = 0
    queue_id: str = "phone-1"

    @property
    def corrected_elapsed_time(self) -> float:
        # Deterministic value for tests.
        return self.elapsed_time


@dataclass
class FakePlayer:
    player_id: str
    name: str
    playback_state: State = State.IDLE
    available: bool = True
    enabled: bool = True
    hide_in_ui: bool = False
    volume_level: int | None = 40
    volume_muted: bool = False


class PlayersManager:
    def __init__(self, players: list[FakePlayer]) -> None:
        self.players = players
        self.calls: list[tuple[str, str]] = []

    def _record(self, method: str, player_id: str) -> None:
        self.calls.append((method, player_id))

    async def play_pause(self, player_id: str) -> None:
        self._record("play_pause", player_id)

    async def play(self, player_id: str) -> None:
        self._record("play", player_id)

    async def pause(self, player_id: str) -> None:
        self._record("pause", player_id)

    async def stop(self, player_id: str) -> None:
        self._record("stop", player_id)

    async def next_track(self, player_id: str) -> None:
        self._record("next_track", player_id)

    async def previous_track(self, player_id: str) -> None:
        self._record("previous_track", player_id)

    async def volume_up(self, player_id: str) -> None:
        self._record("volume_up", player_id)

    async def volume_down(self, player_id: str) -> None:
        self._record("volume_down", player_id)


class QueuesManager:
    def __init__(self, queue: FakeQueue | None) -> None:
        self.queue = queue
        self.play_calls: list[dict[str, Any]] = []

    async def get_active_queue(self, player_id: str) -> FakeQueue | None:
        return self.queue

    def get(self, queue_id: str) -> FakeQueue | None:
        return self.queue

    async def play_media(self, **kwargs: Any) -> None:
        self.play_calls.append(kwargs)


class MusicManager:
    def __init__(
        self,
        playlists: list[Any] | None = None,
        albums: list[Any] | None = None,
        tracks: list[Any] | None = None,
    ) -> None:
        self._playlists = playlists or []
        self._albums = albums or []
        self._tracks = tracks or []

    async def get_library_playlists(self, **kwargs: Any) -> list[Any]:
        return self._playlists

    async def get_library_albums(self, **kwargs: Any) -> list[Any]:
        return self._albums

    async def get_library_tracks(self, **kwargs: Any) -> list[Any]:
        return self._tracks

    async def search(self, **kwargs: Any) -> Any:
        return SimpleNamespace(
            tracks=[FakeMedia("Song", artists=[FakeArtist("Artist A"), FakeArtist("Artist B")])],
            albums=[FakeMedia("Album", uri="plex://album/1", provider="plex_abc")],
            playlists=[FakeMedia("Playlist", uri="youtube://playlist/1", provider="youtube_inst")],
        )


class FakeClient:
    def __init__(
        self,
        players: list[FakePlayer],
        queue: FakeQueue | None = None,
        playlists: list[Any] | None = None,
        albums: list[Any] | None = None,
        tracks: list[Any] | None = None,
    ) -> None:
        self.server_info = SimpleNamespace(server_version="2.11.2", schema_version=44)
        self.players = PlayersManager(players)
        self.player_queues = QueuesManager(queue)
        self.music = MusicManager(playlists, albums, tracks)


def make_queue(state: State = State.PLAYING, elapsed: float = 30.0, duration: float = 180) -> FakeQueue:
    media = FakeMedia("Test Track", artists=[FakeArtist("Test Artist")], album=FakeAlbum("Test Album"))
    item = FakeItem("Test Artist - Test Track", media, duration=duration)
    nxt = FakeItem("Next Track", FakeMedia("Next Track", uri="plex://track/2"), duration=120)
    return FakeQueue(state=state, current_item=item, next_item=nxt, elapsed_time=elapsed)


def make_service(client: FakeClient) -> MusicAssistantService:
    service = MusicAssistantService("http://ma:8095", "token")
    service._client = client  # type: ignore[assignment]
    service._connected = True
    return service


@pytest.mark.asyncio
async def test_state_hides_private_ui_players_and_prefers_playing() -> None:
    players = [
        FakePlayer("hidden", "Hidden Phone", State.PLAYING, hide_in_ui=True),
        FakePlayer("idle", "Kitchen", State.IDLE),
        FakePlayer("phone-1", "My Phone", State.PLAYING),
    ]
    client = FakeClient(players, queue=make_queue())
    state = await make_service(client).state()
    assert state["player"]["id"] == "phone-1"
    assert [p["id"] for p in state["players"]] == ["phone-1", "idle"]
    assert state["track"]["title"] == "Test Track"
    assert state["track"]["artist"] == "Test Artist"
    assert state["track"]["album"] == "Test Album"
    assert state["track"]["provider"] == "Plex"
    assert state["track"]["elapsed"] == 30
    assert state["next"]["title"] == "Next Track"
    assert state["queue"] == {"shuffle": False, "repeat": "off", "items": 3, "index": 0}


@pytest.mark.asyncio
async def test_elapsed_is_clamped_to_duration() -> None:
    players = [FakePlayer("phone-1", "My Phone", State.PLAYING)]
    client = FakeClient(players, queue=make_queue(elapsed=999.0, duration=180))
    state = await make_service(client).state()
    assert state["track"]["elapsed"] == 180
    assert state["track"]["duration"] == 180


@pytest.mark.asyncio
async def test_paused_queue_overrides_player_state_and_uses_elapsed() -> None:
    players = [FakePlayer("phone-1", "My Phone", State.PLAYING)]
    client = FakeClient(players, queue=make_queue(state=State.PAUSED, elapsed=45))
    state = await make_service(client).state()
    assert state["player"]["state"] == "paused"
    assert state["track"]["elapsed"] == 45


@pytest.mark.asyncio
async def test_selected_player_is_remembered_and_validated() -> None:
    players = [
        FakePlayer("phone-1", "My Phone", State.PLAYING),
        FakePlayer("speaker-1", "Living Room", State.IDLE),
    ]
    client = FakeClient(players, queue=make_queue())
    service = make_service(client)
    state = await service.select_player("speaker-1")
    assert state["player"]["id"] == "speaker-1"
    state = await service.state()
    assert state["player"]["id"] == "speaker-1"
    with pytest.raises(PlayerNotFoundError):
        await service.select_player("missing")


@pytest.mark.asyncio
async def test_no_visible_players_returns_empty_state() -> None:
    players = [FakePlayer("hidden", "Hidden", State.PLAYING, hide_in_ui=True)]
    client = FakeClient(players, queue=None)
    state = await make_service(client).state()
    assert state["player"] is None
    assert state["players"] == []
    assert state["track"] is None


@pytest.mark.asyncio
async def test_select_raises_when_nothing_visible() -> None:
    service = make_service(FakeClient([], queue=None))
    with pytest.raises(NoPlayerError):
        await service.select_player("anything")


@pytest.mark.asyncio
async def test_commands_map_to_client_methods() -> None:
    players = [FakePlayer("phone-1", "My Phone", State.PLAYING)]
    client = FakeClient(players, queue=make_queue())
    service = make_service(client)
    await service.command("play_pause", "phone-1")
    await service.command("next", "phone-1")
    await service.command("previous", "phone-1")
    await service.command("volume_up", "phone-1")
    assert client.players.calls == [
        ("play_pause", "phone-1"),
        ("next_track", "phone-1"),
        ("previous_track", "phone-1"),
        ("volume_up", "phone-1"),
    ]


@pytest.mark.asyncio
async def test_command_failure_is_wrapped() -> None:
    players = [FakePlayer("phone-1", "My Phone", State.PLAYING)]
    client = FakeClient(players, queue=make_queue())

    async def boom(_player_id: str) -> None:
        raise RuntimeError("device offline")

    client.players.play_pause = boom  # type: ignore[method-assign]
    with pytest.raises(CommandFailedError, match="device offline"):
        await make_service(client).command("play_pause", "phone-1")


@pytest.mark.asyncio
async def test_play_uses_replace_option_and_selected_player() -> None:
    players = [FakePlayer("phone-1", "My Phone", State.PLAYING)]
    client = FakeClient(players, queue=make_queue())
    service = make_service(client)
    await service.play("plex://playlist/1", option="replace")
    call = client.player_queues.play_calls[0]
    assert call["queue_id"] == "phone-1"
    assert call["media"] == "plex://playlist/1"
    assert call["option"].value == "replace"


@pytest.mark.asyncio
async def test_playlists_dedupe_and_label_providers() -> None:
    playlist_a = SimpleNamespace(uri="plex://playlist/1", name="Plex Favorites", provider="plex_abc")
    playlist_b = SimpleNamespace(uri="plex://playlist/1", name="Duplicate", provider="plex_abc")
    playlist_c = SimpleNamespace(uri="ytm://playlist/2", name="YT Likes", provider="youtube_inst")
    client = FakeClient([FakePlayer("phone-1", "Phone", State.IDLE)], playlists=[playlist_a, playlist_b, playlist_c])
    result = await make_service(client).playlists()
    assert result == [
        {"uri": "plex://playlist/1", "name": "Plex Favorites", "provider": "Plex"},
        {"uri": "ytm://playlist/2", "name": "YT Likes", "provider": "YouTube Music"},
    ]


@pytest.mark.asyncio
async def test_library_formats_tracks_albums_playlists_and_rejects_unknown_kind() -> None:
    track = FakeMedia("Song", uri="plex://track/9", artists=[FakeArtist("Artist A"), FakeArtist("Artist B")])
    album = SimpleNamespace(uri="plex://album/9", name="Album", provider="plex_abc", artists=[FakeArtist("Band")])
    playlist = SimpleNamespace(uri="ytm://playlist/9", name="Mix", provider="youtube_inst")
    client = FakeClient(
        [FakePlayer("phone-1", "Phone", State.IDLE)],
        playlists=[playlist],
        albums=[album],
        tracks=[track],
    )
    service = make_service(client)
    assert await service.library("tracks") == [
        {"uri": "plex://track/9", "name": "Song", "subtitle": "Artist A, Artist B", "provider": "Plex"}
    ]
    assert await service.library("albums") == [
        {"uri": "plex://album/9", "name": "Album", "subtitle": "Band", "provider": "Plex"}
    ]
    assert await service.library("playlists") == [
        {"uri": "ytm://playlist/9", "name": "Mix", "subtitle": "YouTube Music", "provider": "YouTube Music"}
    ]
    with pytest.raises(InvalidRequestError):
        await service.library("bad")


@pytest.mark.asyncio
async def test_search_flattens_tracks_first_with_labels() -> None:
    client = FakeClient([FakePlayer("phone-1", "Phone", State.IDLE)])
    result = await make_service(client).search("test", limit=5)
    assert result[0] == {
        "type": "track",
        "uri": "plex://track/1",
        "name": "Song",
        "subtitle": "Artist A, Artist B",
        "provider": "Plex",
    }
    assert result[1]["type"] == "album"
    assert result[1]["provider"] == "Plex"
    assert result[2]["type"] == "playlist"
    assert result[2]["provider"] == "YouTube Music"
