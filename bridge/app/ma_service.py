"""Music Assistant gateway and Garmin-sized state formatting.

The watch API deliberately exposes one small JSON state document instead of the
full Music Assistant models.  All calls go through the official
``music-assistant-client`` package.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from typing import Any, Protocol

from music_assistant_client import MusicAssistantClient
from music_assistant_models.enums import QueueOption

logger = logging.getLogger("garmin_music_bridge.ma")

STATE_RANK = {"playing": 0, "paused": 1, "idle": 2, "unknown": 3}
VALID_ACTIONS = {
    "play_pause": "play_pause",
    "play": "play",
    "pause": "pause",
    "stop": "stop",
    "next": "next_track",
    "previous": "previous_track",
    "volume_up": "volume_up",
    "volume_down": "volume_down",
}
VALID_QUEUE_OPTIONS = {"play", "replace", "next", "replace_next", "add"}


class BridgeError(Exception):
    """Base error that the HTTP layer converts to a compact JSON error."""

    status_code = 400
    code = "bridge_error"


class MusicAssistantUnavailable(BridgeError):
    status_code = 503
    code = "ma_unavailable"


class NoPlayerError(BridgeError):
    status_code = 404
    code = "no_player"


class PlayerNotFoundError(BridgeError):
    status_code = 404
    code = "unknown_player"


class InvalidRequestError(BridgeError):
    status_code = 400
    code = "invalid_request"


class CommandFailedError(BridgeError):
    status_code = 502
    code = "command_failed"


class Gateway(Protocol):
    """Interface implemented by the real service and the test fake."""

    async def start(self) -> None: ...

    async def stop(self) -> None: ...

    async def state(self, player_id: str | None = None) -> dict[str, Any]: ...

    async def select_player(self, player_id: str) -> dict[str, Any]: ...

    async def command(self, action: str, player_id: str | None = None) -> dict[str, Any]: ...

    async def play(
        self, uri: str, player_id: str | None = None, option: str = "replace"
    ) -> dict[str, Any]: ...

    async def playlists(
        self, provider: str | None = None, limit: int = 20
    ) -> list[dict[str, Any]]: ...

    async def library(self, kind: str, limit: int = 20) -> list[dict[str, Any]]: ...

    async def search(self, query: str, limit: int = 8) -> list[dict[str, Any]]: ...


def _short(value: Any, limit: int) -> str:
    text = "" if value is None else str(value)
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def _enum_value(value: Any) -> str:
    if value is None:
        return "unknown"
    raw = getattr(value, "value", value)
    return str(raw).lower()


def _state_value(player: Any) -> str:
    return _enum_value(getattr(player, "playback_state", "unknown"))


def _provider_label(value: Any) -> str:
    raw = "" if value is None else str(value)
    low = raw.lower()
    if "plex" in low:
        return "Plex"
    if "youtube" in low or "ytmusic" in low:
        return "YouTube Music"
    if low == "library":
        return "Library"
    if "local" in low:
        return "Local"
    return _short(raw, 28)


def _artists_text(item: Any) -> str:
    artists = getattr(item, "artists", None) or []
    names = [_short(getattr(a, "name", ""), 40) for a in artists[:3] if getattr(a, "name", "")]
    return ", ".join(names)


def _track_from_queue(queue: Any) -> dict[str, Any] | None:
    if queue is None:
        return None
    item = getattr(queue, "current_item", None)
    if item is None:
        return None
    media = getattr(item, "media_item", None)
    title = getattr(media, "name", None) or getattr(item, "name", "") or "Unknown track"
    artist = _artists_text(media) if media is not None else ""
    album_obj = getattr(media, "album", None) if media is not None else None
    album = getattr(album_obj, "name", "") if album_obj is not None else ""
    if not artist and not album:
        media_type = _enum_value(getattr(media, "media_type", "") or getattr(item, "media_type", ""))
        if media_type and media_type != "unknown":
            artist = media_type.replace("_", " ").title()
    duration = int(getattr(item, "duration", None) or getattr(media, "duration", None) or 0)
    queue_state = _enum_value(getattr(queue, "state", "unknown"))
    if queue_state == "playing":
        elapsed = float(getattr(queue, "corrected_elapsed_time", 0) or 0)
    else:
        elapsed = float(getattr(queue, "elapsed_time", 0) or 0)
    elapsed_i = max(0, int(elapsed))
    if duration > 0:
        elapsed_i = min(elapsed_i, duration)
    return {
        "title": _short(title, 80),
        "artist": _short(artist, 60),
        "album": _short(album, 60),
        "duration": duration,
        "elapsed": elapsed_i,
        "uri": str(getattr(media, "uri", "") or ""),
        "provider": _provider_label(getattr(media, "provider", "")),
    }


def _item_brief(item: Any) -> dict[str, Any] | None:
    if item is None:
        return None
    media = getattr(item, "media_item", None)
    title = getattr(media, "name", None) or getattr(item, "name", "") or ""
    return {
        "title": _short(title, 80),
        "artist": _short(_artists_text(media) if media is not None else "", 60),
    }


class MusicAssistantService:
    """Maintains one reconnecting Music Assistant client for the bridge."""

    def __init__(
        self,
        ma_url: str,
        ma_token: str,
        reconnect_seconds: float = 3.0,
    ) -> None:
        self.ma_url = ma_url.rstrip("/")
        self.ma_token = ma_token.strip()
        self.reconnect_seconds = max(0.1, reconnect_seconds)
        self._client: MusicAssistantClient | None = None
        self._connected = False
        self._stop = asyncio.Event()
        self._task: asyncio.Task[None] | None = None
        self._selected_player_id: str | None = None
        self._last_error: str | None = None

    @property
    def configured(self) -> bool:
        return bool(self.ma_token)

    @property
    def connected(self) -> bool:
        return self._connected and self._client is not None

    @property
    def last_error(self) -> str | None:
        return self._last_error

    async def start(self) -> None:
        if self._task is None or self._task.done():
            self._stop.clear()
            self._task = asyncio.create_task(self._run(), name="music-assistant-connection")

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._task
            self._task = None
        await self._disconnect_client()

    async def _disconnect_client(self) -> None:
        client, self._client = self._client, None
        self._connected = False
        if client is not None:
            with contextlib.suppress(Exception):
                await client.disconnect()

    async def _sleep(self, seconds: float) -> None:
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(self._stop.wait(), timeout=seconds)

    async def _run(self) -> None:
        while not self._stop.is_set():
            if not self.ma_token:
                self._last_error = "MA_TOKEN is not configured"
                await self._sleep(5.0)
                continue

            client = MusicAssistantClient(self.ma_url, None, token=self.ma_token)
            listen_task: asyncio.Task[None] | None = None
            try:
                await client.connect()
                listen_task = asyncio.create_task(
                    client.start_listening(), name="music-assistant-listener"
                )
                # Give the client's initial state fetch a moment so the first
                # watch poll usually already sees the player list.
                for _ in range(10):
                    if listen_task.done() or client.players.players:
                        break
                    await asyncio.sleep(0.1)
                if listen_task.done():
                    await listen_task
                    raise ConnectionError("Music Assistant connection closed during startup")
                self._client = client
                self._connected = True
                self._last_error = None
                logger.info("Connected to Music Assistant at %s", self.ma_url)
                await listen_task
                self._last_error = "Music Assistant connection closed"
            except asyncio.CancelledError:
                if listen_task is not None and not listen_task.done():
                    listen_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError, Exception):
                        await listen_task
                raise
            except Exception as exc:  # noqa: BLE001 - reconnect on every failure
                self._last_error = _short(f"{type(exc).__name__}: {exc}", 180)
                logger.warning("Music Assistant connection failed: %s", self._last_error)
            finally:
                if self._client is client:
                    self._connected = False
                    self._client = None
                if listen_task is not None and not listen_task.done():
                    listen_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError, Exception):
                        await listen_task
                with contextlib.suppress(Exception):
                    await client.disconnect()

            if not self._stop.is_set():
                await self._sleep(self.reconnect_seconds)

    def _require_client(self) -> MusicAssistantClient:
        if not self.configured:
            raise MusicAssistantUnavailable("Music Assistant token is not configured yet")
        if not self.connected or self._client is None:
            raise MusicAssistantUnavailable("Music Assistant is not connected; retrying")
        return self._client

    def _visible_players(self, client: MusicAssistantClient) -> list[Any]:
        players = []
        for player in client.players.players:
            if not getattr(player, "enabled", True):
                continue
            if getattr(player, "hide_in_ui", False):
                continue
            if not getattr(player, "available", False):
                continue
            players.append(player)
        return players

    def _choose_player(
        self,
        client: MusicAssistantClient,
        requested: str | None = None,
        players: list[Any] | None = None,
    ) -> Any:
        candidates = players if players is not None else self._visible_players(client)
        if not candidates:
            raise NoPlayerError("No visible, available players in Music Assistant")
        if requested:
            for player in candidates:
                if player.player_id == requested:
                    self._selected_player_id = requested
                    return player
            raise PlayerNotFoundError("That player is unknown, hidden, or unavailable")
        if self._selected_player_id:
            for player in candidates:
                if player.player_id == self._selected_player_id:
                    return player
        chosen = sorted(
            candidates,
            key=lambda p: (STATE_RANK.get(_state_value(p), 9), (getattr(p, "name", "") or "").lower()),
        )[0]
        self._selected_player_id = chosen.player_id
        return chosen

    @staticmethod
    def _player_summary(player: Any) -> dict[str, Any]:
        volume = getattr(player, "volume_level", None)
        return {
            "id": str(player.player_id),
            "name": _short(getattr(player, "name", "Player"), 30),
            "state": _state_value(player),
            "volume": int(volume) if volume is not None else -1,
            "muted": bool(getattr(player, "volume_muted", False)),
        }

    async def _build_state(
        self, client: MusicAssistantClient, player_id: str | None = None
    ) -> dict[str, Any]:
        players = self._visible_players(client)
        try:
            player = self._choose_player(client, player_id, players)
        except NoPlayerError:
            return {
                "ok": True,
                "updated": int(time.time()),
                "server": self._server_brief(client),
                "player": None,
                "players": [],
                "track": None,
                "next": None,
                "queue": None,
            }

        queue = None
        with contextlib.suppress(Exception):
            queue = await client.player_queues.get_active_queue(player.player_id)
        if queue is None:
            with contextlib.suppress(Exception):
                queue = client.player_queues.get(player.player_id)

        player_state = _state_value(player)
        queue_state = _enum_value(getattr(queue, "state", "")) if queue is not None else ""
        if queue_state in STATE_RANK and queue_state != "unknown":
            player_state = queue_state

        player_summary = self._player_summary(player)
        player_summary["state"] = player_state

        ordered = sorted(
            players,
            key=lambda p: (
                0 if p.player_id == player.player_id else 1,
                STATE_RANK.get(_state_value(p), 9),
                (getattr(p, "name", "") or "").lower(),
            ),
        )
        queue_brief = None
        if queue is not None:
            queue_brief = {
                "shuffle": bool(getattr(queue, "shuffle_enabled", False)),
                "repeat": _enum_value(getattr(queue, "repeat_mode", "off")),
                "items": int(getattr(queue, "items", 0) or 0),
                "index": int(getattr(queue, "current_index", 0) or 0),
            }
        return {
            "ok": True,
            "updated": int(time.time()),
            "server": self._server_brief(client),
            "player": player_summary,
            "players": [self._player_summary(p) for p in ordered[:12]],
            "track": _track_from_queue(queue),
            "next": _item_brief(getattr(queue, "next_item", None) if queue is not None else None),
            "queue": queue_brief,
        }

    @staticmethod
    def _server_brief(client: MusicAssistantClient) -> dict[str, Any]:
        info = client.server_info
        if info is None:
            return {}
        return {
            "version": _short(getattr(info, "server_version", ""), 24),
            "schema": int(getattr(info, "schema_version", 0) or 0),
        }

    async def state(self, player_id: str | None = None) -> dict[str, Any]:
        client = self._require_client()
        try:
            return await self._build_state(client, player_id or None)
        except BridgeError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise MusicAssistantUnavailable(_short(f"State request failed: {exc}", 160)) from exc

    async def select_player(self, player_id: str) -> dict[str, Any]:
        client = self._require_client()
        player = self._choose_player(client, requested=player_id)
        self._selected_player_id = player.player_id
        await asyncio.sleep(0.05)
        return await self._build_state(client)

    async def command(self, action: str, player_id: str | None = None) -> dict[str, Any]:
        method_name = VALID_ACTIONS.get(action)
        if method_name is None:
            raise InvalidRequestError(f"Unsupported action: {action}")
        client = self._require_client()
        player = self._choose_player(client, requested=player_id or None, players=self._visible_players(client))
        method = getattr(client.players, method_name)
        try:
            await method(player.player_id)
        except Exception as exc:  # noqa: BLE001
            raise CommandFailedError(_short(f"Command failed: {exc}", 160)) from exc
        # Player/queue updates arrive as server events just after the command ack.
        await asyncio.sleep(0.25 if action in {"next", "previous", "play"} else 0.15)
        return await self._build_state(client)

    async def play(
        self, uri: str, player_id: str | None = None, option: str = "replace"
    ) -> dict[str, Any]:
        if not uri.strip():
            raise InvalidRequestError("uri is required")
        if option not in VALID_QUEUE_OPTIONS:
            raise InvalidRequestError(f"Unsupported queue option: {option}")
        client = self._require_client()
        player = self._choose_player(client, requested=player_id or None, players=self._visible_players(client))
        try:
            await client.player_queues.play_media(
                queue_id=player.player_id,
                media=uri,
                option=QueueOption(option),
            )
        except Exception as exc:  # noqa: BLE001
            raise CommandFailedError(_short(f"Play failed: {exc}", 160)) from exc
        await asyncio.sleep(0.4)
        return await self._build_state(client)

    async def playlists(
        self, provider: str | None = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        client = self._require_client()
        try:
            items = await client.music.get_library_playlists(
                limit=max(1, min(limit, 30)),
                provider=provider or None,
            )
        except Exception as exc:  # noqa: BLE001
            raise CommandFailedError(_short(f"Playlist request failed: {exc}", 160)) from exc

        result: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in items:
            uri = str(getattr(item, "uri", "") or "")
            if not uri or uri in seen:
                continue
            seen.add(uri)
            result.append(
                {
                    "uri": uri,
                    "name": _short(getattr(item, "name", "Playlist"), 46),
                    "provider": _provider_label(getattr(item, "provider", "")),
                }
            )
            if len(result) >= limit:
                break
        return result

    async def library(self, kind: str, limit: int = 20) -> list[dict[str, Any]]:
        """Quick-pick items from the Music Assistant library (tracks/albums/playlists)."""
        normalized = (kind or "").strip().lower()
        methods = {
            "tracks": "get_library_tracks",
            "albums": "get_library_albums",
            "playlists": "get_library_playlists",
        }
        method_name = methods.get(normalized)
        if method_name is None:
            raise InvalidRequestError(f"Unsupported library kind: {normalized or 'empty'}")
        client = self._require_client()
        try:
            items = await getattr(client.music, method_name)(limit=max(1, min(limit, 30)))
        except Exception as exc:  # noqa: BLE001
            raise CommandFailedError(_short(f"Library request failed: {exc}", 160)) from exc

        result: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in items:
            uri = str(getattr(item, "uri", "") or "")
            if not uri or uri in seen:
                continue
            seen.add(uri)
            subtitle = _artists_text(item)
            if not subtitle:
                album_obj = getattr(item, "album", None)
                subtitle = _short(getattr(album_obj, "name", "") if album_obj is not None else "", 36)
            provider = _provider_label(getattr(item, "provider", ""))
            if not subtitle:
                subtitle = provider
            result.append(
                {
                    "uri": uri,
                    "name": _short(getattr(item, "name", "Item"), 46),
                    "subtitle": _short(subtitle, 36),
                    "provider": provider,
                }
            )
            if len(result) >= limit:
                break
        return result

    async def search(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        text = query.strip()
        if not text:
            raise InvalidRequestError("q is required")
        client = self._require_client()
        try:
            results = await client.music.search(search_query=text, limit=max(1, min(limit, 15)))
        except Exception as exc:  # noqa: BLE001
            raise CommandFailedError(_short(f"Search failed: {exc}", 160)) from exc

        items: list[dict[str, Any]] = []
        for kind, collection in (
            ("track", getattr(results, "tracks", []) or []),
            ("album", getattr(results, "albums", []) or []),
            ("playlist", getattr(results, "playlists", []) or []),
        ):
            for item in collection[:limit]:
                uri = str(getattr(item, "uri", "") or "")
                if not uri:
                    continue
                subtitle = _artists_text(item)
                if not subtitle and kind != "track":
                    subtitle = _provider_label(getattr(item, "provider", ""))
                items.append(
                    {
                        "type": kind,
                        "uri": uri,
                        "name": _short(getattr(item, "name", "Item"), 46),
                        "subtitle": _short(subtitle, 36),
                        "provider": _provider_label(getattr(item, "provider", "")),
                    }
                )
        return items[: max(limit * 2, 8)]
