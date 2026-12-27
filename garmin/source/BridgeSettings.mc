import Toybox.Application;
import Toybox.Lang;

// Resolves the bridge URL and token from Garmin App Settings (entered in the
// Garmin Connect or Connect IQ Store app), with an optional compile-time
// fallback in Config.mc for sideloaded developer builds.
module BridgeSettings {
    function bridgeUrl() as Lang.String {
        var value = _property("bridge_url");
        if (value.length() > 0) {
            return _trimTrailingSlashes(value);
        }
        return _trimTrailingSlashes(Config.BRIDGE_URL);
    }

    function bridgeToken() as Lang.String {
        var value = _property("bridge_token");
        if (value.length() > 0) {
            return value;
        }
        return Config.BRIDGE_TOKEN;
    }

    function isConfigured() as Lang.Boolean {
        var url = bridgeUrl();
        var token = bridgeToken();
        if (url.length() < 8 || token.length() == 0) {
            return false;
        }
        if (!url.substring(0, 8).equals("https://")) {
            return false;
        }
        if (token.equals("replace-with-bridge-token")) {
            return false;
        }
        return true;
    }

    function _property(key as Lang.String) as Lang.String {
        var value = Application.Properties.getValue(key);
        if (value instanceof Lang.String) {
            return _trim(value as Lang.String);
        }
        return "";
    }

    function _trim(text as Lang.String) as Lang.String {
        var start = 0;
        var end = text.length();
        while (start < end && text.substring(start, start + 1).equals(" ")) {
            start++;
        }
        while (end > start && text.substring(end - 1, end).equals(" ")) {
            end--;
        }
        return text.substring(start, end);
    }

    function _trimTrailingSlashes(url as Lang.String) as Lang.String {
        var end = url.length();
        while (end > 0 && url.substring(end - 1, end).equals("/")) {
            end--;
        }
        return url.substring(0, end);
    }
}
