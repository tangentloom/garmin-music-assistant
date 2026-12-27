import Toybox.Communications;
import Toybox.Lang;
import Toybox.PersistedContent;

// Thin HTTPS client for the Music Assistant bridge. All commands are query
// parameters so the app only needs CIQ 3.3 APIs (no JSON request bodies).
class BridgeClient {
    private var _listener;

    function initialize(listener) {
        _listener = listener;
    }

    function getState() as Void {
        _request("/api/v1/state", Communications.HTTP_REQUEST_METHOD_GET, "state");
    }

    function command(action as Lang.String) as Void {
        _request(
            "/api/v1/command?action=" + Communications.encodeURL(action),
            Communications.HTTP_REQUEST_METHOD_POST,
            "state"
        );
    }

    function selectPlayer(playerId as Lang.String) as Void {
        _request(
            "/api/v1/select_player?player_id=" + Communications.encodeURL(playerId),
            Communications.HTTP_REQUEST_METHOD_POST,
            "state"
        );
    }

    function playUri(uri as Lang.String) as Void {
        _request(
            "/api/v1/play?option=replace&uri=" + Communications.encodeURL(uri),
            Communications.HTTP_REQUEST_METHOD_POST,
            "state"
        );
    }

    function getPlaylists() as Void {
        _request("/api/v1/playlists?limit=20", Communications.HTTP_REQUEST_METHOD_GET, "playlists");
    }

    function getLibrary(kind as Lang.String) as Void {
        _request(
            "/api/v1/library?kind=" + Communications.encodeURL(kind) + "&limit=20",
            Communications.HTTP_REQUEST_METHOD_GET,
            kind
        );
    }

    private function _request(path as Lang.String, method as Communications.HttpRequestMethod, kind as Lang.String) as Void {
        var options = {
            :method => method,
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON,
            :headers => {
                "Authorization" => "Bearer " + BridgeSettings.bridgeToken(),
                "Accept" => "application/json"
            },
            :context => kind
        };
        Communications.makeWebRequest(BridgeSettings.bridgeUrl() + path, null, options, method(:onResponse));
    }

    function onResponse(
        responseCode as Lang.Number,
        data as Lang.Dictionary or Lang.String or Lang.ByteArray or PersistedContent.Iterator or Null,
        context as Lang.Object
    ) as Void {
        var kind = context as Lang.String;
        if (responseCode == 200 && data instanceof Lang.Dictionary) {
            _listener.onBridgeData(kind, data);
            return;
        }
        var message = "Request failed (" + responseCode.toString() + ")";
        if (data instanceof Lang.Dictionary) {
            var serverError = data["error"];
            if (serverError != null) {
                message = serverError.toString();
            }
        }
        _listener.onBridgeError(kind, message);
    }
}
