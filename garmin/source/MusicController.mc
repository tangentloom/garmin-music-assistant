import Toybox.Lang;
import Toybox.Timer;
import Toybox.WatchUi;

// Owns the bridge client, the latest tiny state document, the refresh timer,
// and a local demo mode used until a bridge URL and token are configured.
class MusicController {
    private var _bridge;
    private var _view;
    private var _state as Lang.Dictionary?;
    private var _error as Lang.String?;
    private var _busy as Lang.Boolean = false;
    private var _loading as Lang.Boolean = false;
    private var _playlistsPending as Lang.Boolean = false;
    private var _libraryPending as Lang.Boolean = false;
    private var _running as Lang.Boolean = false;
    private var _demo as Lang.Boolean = true;
    private var _demoIndex as Lang.Number = 0;
    private var _demoElapsed as Lang.Number = 0;
    private var _demoPlaying as Lang.Boolean = true;
    private var _timer as Timer.Timer;

    function initialize() {
        _bridge = new BridgeClient(self);
        _timer = new Timer.Timer();
        _demo = !BridgeSettings.isConfigured();
        var tracks = _demoTracks();
        _demoElapsed = tracks[0]["elapsed"] as Lang.Number;
    }

    function setView(view) as Void {
        _view = view;
    }

    function start() as Void {
        if (_running) {
            return;
        }
        _running = true;
        _demo = !BridgeSettings.isConfigured();
        if (_demo) {
            _demoLoad();
        } else {
            loadState();
        }
        _timer.start(method(:onTimer), 15000, true);
    }

    function stop() as Void {
        _running = false;
        _timer.stop();
    }

    function onTimer() as Void {
        if (_demo) {
            if (_demoPlaying) {
                _demoElapsed += 15;
                var tracks = _demoTracks();
                var duration = tracks[_demoIndex]["duration"] as Lang.Number;
                if (_demoElapsed >= duration) {
                    _demoIndex = (_demoIndex + 1) % tracks.size();
                    _demoElapsed = 0;
                }
                _state = _demoState();
                _view.onStateChanged();
            }
            return;
        }
        if (!_busy && !_loading) {
            loadState();
        }
    }

    function loadState() as Void {
        if (_demo) {
            _demoLoad();
            return;
        }
        if (_loading || _busy) {
            return;
        }
        _loading = true;
        _view.onStatusChanged();
        _bridge.getState();
    }

    function command(action as Lang.String) as Void {
        if (_demo) {
            _demoCommand(action);
            return;
        }
        if (_busy) {
            return;
        }
        _busy = true;
        _error = null;
        _view.onStatusChanged();
        _bridge.command(action);
    }

    function selectPlayer(playerId as Lang.String) as Void {
        if (_demo) {
            _demoLoad();
            return;
        }
        if (_busy) {
            return;
        }
        _busy = true;
        _error = null;
        _view.onStatusChanged();
        _bridge.selectPlayer(playerId);
    }

    function playUri(uri as Lang.String) as Void {
        if (_demo) {
            var lists = _demoPlaylists();
            for (var i = 0; i < lists.size(); i++) {
                if (lists[i]["uri"].toString().equals(uri)) {
                    _demoIndex = i;
                    _demoElapsed = 0;
                    _demoPlaying = true;
                }
            }
            _demoLoad();
            return;
        }
        if (_busy) {
            return;
        }
        _busy = true;
        _error = null;
        _view.onStatusChanged();
        _bridge.playUri(uri);
    }

    function requestPlaylists() as Void {
        if (_demo) {
            Menus.showPlaylistMenu(self, _demoPlaylists());
            return;
        }
        if (_playlistsPending || _libraryPending) {
            return;
        }
        _playlistsPending = true;
        _bridge.getPlaylists();
    }

    function requestLibrary(kind as Lang.String) as Void {
        var title = kind.equals("albums") ? "Play album" : "Play track";
        if (_demo) {
            Menus.showLibraryMenu(self, title, _demoLibrary(kind));
            return;
        }
        if (_playlistsPending || _libraryPending) {
            return;
        }
        _libraryPending = true;
        _bridge.getLibrary(kind);
    }

    function onSettingsChanged() as Void {
        _demo = !BridgeSettings.isConfigured();
        _busy = false;
        _loading = false;
        _playlistsPending = false;
        _libraryPending = false;
        _error = null;
        _state = null;
        if (_demo) {
            _demoLoad();
        } else if (_running) {
            loadState();
        } else {
            _view.onStatusChanged();
        }
    }

    function onBridgeData(kind as Lang.String, data as Lang.Dictionary) as Void {
        if (_demo) {
            return;
        }
        if (kind.equals("state")) {
            _state = data;
            _error = null;
            _busy = false;
            _loading = false;
            _view.onStateChanged();
            return;
        }
        if (kind.equals("playlists")) {
            _playlistsPending = false;
            var items = data["items"];
            if (items == null || items.size() == 0) {
                Menus.showMessage(
                    "Playlists",
                    "No playlists found. Add Plex or YouTube Music playlists to your Music Assistant library."
                );
            } else {
                Menus.showPlaylistMenu(self, items);
            }
            return;
        }
        if (kind.equals("albums") || kind.equals("tracks")) {
            _libraryPending = false;
            var title = kind.equals("albums") ? "Play album" : "Play track";
            var items = data["items"];
            if (items == null || items.size() == 0) {
                Menus.showMessage(title, "No " + kind + " found in your Music Assistant library.");
            } else {
                Menus.showLibraryMenu(self, title, items);
            }
        }
    }

    function onBridgeError(kind as Lang.String, message as Lang.String) as Void {
        if (_demo) {
            return;
        }
        if (kind.equals("playlists") || kind.equals("albums") || kind.equals("tracks")) {
            _playlistsPending = false;
            _libraryPending = false;
            var title = "Playlists";
            if (kind.equals("albums")) {
                title = "Play album";
            } else if (kind.equals("tracks")) {
                title = "Play track";
            }
            Menus.showMessage(title, message);
            return;
        }
        _busy = false;
        _loading = false;
        _error = message;
        _view.onStateChanged();
    }

    function getState() as Lang.Dictionary? {
        return _state;
    }

    function getError() as Lang.String? {
        return _error;
    }

    function isBusy() as Lang.Boolean {
        return _busy;
    }

    function isLoading() as Lang.Boolean {
        return _loading;
    }

    function isPlaylistsPending() as Lang.Boolean {
        return _playlistsPending || _libraryPending;
    }

    function isDemoMode() as Lang.Boolean {
        return _demo;
    }

    private function _demoTracks() as Lang.Array {
        return [
            {"title" => "Neon Skyline", "artist" => "Aurora Fields", "duration" => 214, "elapsed" => 87},
            {"title" => "Night Drive", "artist" => "The Paper Satellites", "duration" => 198, "elapsed" => 42},
            {"title" => "Slow Motion", "artist" => "Mono Lake", "duration" => 231, "elapsed" => 120}
        ];
    }

    private function _demoPlaylists() as Lang.Array {
        return [
            {"name" => "Demo Mix", "provider" => "Demo", "uri" => "demo://0"},
            {"name" => "Evening Drive", "provider" => "Demo", "uri" => "demo://1"},
            {"name" => "Focus", "provider" => "Demo", "uri" => "demo://2"}
        ];
    }

    private function _demoLibrary(kind as Lang.String) as Lang.Array {
        if (kind.equals("tracks")) {
            return [
                {"name" => "Neon Skyline", "subtitle" => "Aurora Fields", "provider" => "Demo", "uri" => "demo://0"},
                {"name" => "Night Drive", "subtitle" => "The Paper Satellites", "provider" => "Demo", "uri" => "demo://1"},
                {"name" => "Slow Motion", "subtitle" => "Mono Lake", "provider" => "Demo", "uri" => "demo://2"}
            ];
        }
        if (kind.equals("albums")) {
            return [
                {"name" => "Demo Album One", "subtitle" => "Aurora Fields", "provider" => "Demo", "uri" => "demo://0"},
                {"name" => "Demo Album Two", "subtitle" => "Mono Lake", "provider" => "Demo", "uri" => "demo://1"},
                {"name" => "Demo Album Three", "subtitle" => "The Paper Satellites", "provider" => "Demo", "uri" => "demo://2"}
            ];
        }
        return _demoPlaylists();
    }

    private function _demoState() as Lang.Dictionary {
        var tracks = _demoTracks();
        if (_demoIndex < 0 || _demoIndex >= tracks.size()) {
            _demoIndex = 0;
        }
        var track = tracks[_demoIndex];
        var stateText = _demoPlaying ? "playing" : "paused";
        var player = {
            "id" => "demo",
            "name" => "Demo player",
            "state" => stateText,
            "available" => true,
            "volume_level" => 50
        };
        var players = [player];
        return {
            "player" => player,
            "players" => players,
            "track" => {
                "title" => track["title"],
                "artist" => track["artist"],
                "duration" => track["duration"],
                "elapsed" => _demoElapsed
            },
            "queue" => {
                "shuffle" => false,
                "repeat" => "off",
                "items" => tracks.size(),
                "index" => _demoIndex
            }
        };
    }

    private function _demoLoad() as Void {
        _state = _demoState();
        _error = null;
        _busy = false;
        _loading = false;
        _view.onStateChanged();
    }

    private function _demoCommand(action as Lang.String) as Void {
        if (action.equals("play_pause")) {
            _demoPlaying = !_demoPlaying;
        } else if (action.equals("next")) {
            _demoStep(1);
        } else if (action.equals("previous")) {
            _demoStep(-1);
        }
        _demoLoad();
    }

    private function _demoStep(delta as Lang.Number) as Void {
        var tracks = _demoTracks();
        var count = tracks.size();
        _demoIndex = (_demoIndex + delta + count) % count;
        _demoElapsed = tracks[_demoIndex]["elapsed"] as Lang.Number;
        _demoPlaying = true;
    }
}
