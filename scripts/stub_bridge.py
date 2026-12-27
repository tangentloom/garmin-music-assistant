"""Local fake bridge for Connect IQ simulator UI tests.

Usage: python scripts/stub_bridge.py
Then build a simulator .prg pointing at http://127.0.0.1:8787 with token sim-token,
for example:
    python scripts/generate_garmin_config.py --url http://127.0.0.1:8787 --token sim-token
    python scripts/build_garmin.py --release --device fenix7x
This is plain HTTP for simulator/local use only; physical watches require HTTPS.
"""

from __future__ import annotations

import time

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Query

TOKEN = "sim-token"
TRACKS = [
    ("Midnight City", "M83", "Hurry Up, We're Dreaming", 243),
    ("Dreams", "Fleetwood Mac", "Rumours", 257),
    ("Electric Feel", "MGMT", "Oracular Spectacular", 229),
]

state = {
    "player_id": "galaxy-s21",
    "playing": True,
    "elapsed": 42,
    "index": 0,
    "started": time.time(),
}

app = FastAPI()


def _check(authorization: str | None) -> None:
    if authorization != f"Bearer {TOKEN}":
        raise HTTPException(status_code=401, detail="unauthorized")


def _snapshot() -> dict:
    title, artist, album, duration = TRACKS[state["index"] % len(TRACKS)]
    if state["playing"]:
        elapsed = state["elapsed"] + int(time.time() - state["started"])
    else:
        elapsed = state["elapsed"]
    elapsed = min(elapsed, duration)
    players = [
        {"id": "galaxy-s21", "name": "Galaxy S21", "state": "playing" if state["playing"] else "paused", "volume": 65, "muted": False},
        {"id": "kitchen", "name": "Kitchen Speaker", "state": "idle", "volume": 30, "muted": False},
        {"id": "office", "name": "Office", "state": "idle", "volume": 25, "muted": False},
    ]
    current = next((p for p in players if p["id"] == state["player_id"]), players[0])
    ordered = [current] + [p for p in players if p["id"] != current["id"]]
    return {
        "ok": True,
        "updated": int(time.time()),
        "server": {"version": "stub", "schema": 44},
        "player": current,
        "players": ordered,
        "track": {
            "title": title,
            "artist": artist,
            "album": album,
            "duration": duration,
            "elapsed": elapsed,
            "uri": f"plex://track/{state['index']}",
            "provider": "Plex",
        },
        "next": {"title": TRACKS[(state["index"] + 1) % len(TRACKS)][0], "artist": TRACKS[(state["index"] + 1) % len(TRACKS)][1]},
        "queue": {"shuffle": False, "repeat": "off", "items": 12, "index": state["index"]},
    }


def _sync_elapsed() -> None:
    if state["playing"]:
        state["elapsed"] = _snapshot()["track"]["elapsed"]
    state["started"] = time.time()


@app.get("/api/v1/state")
def get_state(authorization: str | None = Header(default=None)) -> dict:
    _check(authorization)
    return _snapshot()


@app.post("/api/v1/command")
def command(action: str = Query(), authorization: str | None = Header(default=None)) -> dict:
    _check(authorization)
    _sync_elapsed()
    if action == "play_pause":
        state["playing"] = not state["playing"]
    elif action == "play":
        state["playing"] = True
    elif action == "pause":
        state["playing"] = False
    elif action == "next":
        state["index"] += 1
        state["elapsed"] = 0
        state["playing"] = True
    elif action == "previous":
        state["index"] -= 1
        state["elapsed"] = 0
        state["playing"] = True
    state["started"] = time.time()
    return _snapshot()


@app.post("/api/v1/select_player")
def select_player(player_id: str = Query(), authorization: str | None = Header(default=None)) -> dict:
    _check(authorization)
    if player_id not in {"galaxy-s21", "kitchen", "office"}:
        raise HTTPException(status_code=404, detail="unknown player")
    _sync_elapsed()
    state["player_id"] = player_id
    return _snapshot()


@app.get("/api/v1/playlists")
def playlists(authorization: str | None = Header(default=None)) -> dict:
    _check(authorization)
    return {
        "ok": True,
        "items": [
            {"uri": "plex://playlist/1", "name": "Plex Favourites", "provider": "Plex"},
            {"uri": "plex://playlist/2", "name": "Late Night Drive", "provider": "Plex"},
            {"uri": "ytm://playlist/3", "name": "YouTube Music Likes", "provider": "YouTube Music"},
        ],
    }


@app.post("/api/v1/play")
def play(uri: str = Query(), option: str = Query("replace"), authorization: str | None = Header(default=None)) -> dict:
    _check(authorization)
    _sync_elapsed()
    state["index"] = (state["index"] + 1) % len(TRACKS)
    state["elapsed"] = 0
    state["playing"] = True
    state["started"] = time.time()
    return _snapshot()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8787, log_level="info")
