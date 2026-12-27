import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

// Button-first now-playing screen. Positions and sizes are fractions of the
// display dimensions so the same layout works from 208x208 up to 466x466 and
// on rectangular displays.
class NowPlayingView extends WatchUi.View {
    private var _controller;

    function initialize(controller) {
        View.initialize();
        _controller = controller;
    }

    function onShow() as Void {
        _controller.start();
    }

    function onHide() as Void {
        _controller.stop();
    }

    function onStateChanged() as Void {
        WatchUi.requestUpdate();
    }

    function onStatusChanged() as Void {
        WatchUi.requestUpdate();
    }

    // Scale a coordinate designed for a 280px-tall screen.
    private function _y(height as Lang.Number, base as Lang.Number) as Lang.Number {
        return (height * base) / 280;
    }

    // Built-in font sizes vary per device, so keep the same small constants
    // across products and only step down on the smallest screens.
    private function _titleFont(height as Lang.Number) {
        if (height >= 250) {
            return Graphics.FONT_MEDIUM;
        }
        return Graphics.FONT_SMALL;
    }

    private function _artistFont(height as Lang.Number) {
        if (height >= 250) {
            return Graphics.FONT_TINY;
        }
        return Graphics.FONT_XTINY;
    }

    private function _metaFont(height as Lang.Number) {
        return Graphics.FONT_XTINY;
    }

    function onUpdate(dc as Dc) as Void {
        var width = dc.getWidth();
        var height = dc.getHeight();
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();

        // Small accent mark near the top.
        var accentW = (height * 28) / 280;
        if (accentW < 14) {
            accentW = 14;
        }
        var accentH = (height * 2) / 280;
        if (accentH < 2) {
            accentH = 2;
        }
        dc.setColor(0x4FC3F7, 0x4FC3F7);
        dc.fillRectangle(width / 2 - accentW / 2, _y(height, 30), accentW, accentH);

        var state = _controller.getState();
        var error = _controller.getError();
        if (state == null) {
            _drawNoState(dc, width, height, error);
            return;
        }

        var player = state["player"];
        if (player == null) {
            _drawNoPlayer(dc, width, height, error);
            return;
        }

        var metaFont = _metaFont(height);
        dc.setColor(0x4FC3F7, Graphics.COLOR_TRANSPARENT);
        dc.drawText(
            width / 2,
            _y(height, 38),
            metaFont,
            _ellipsize(dc, player["name"].toString(), metaFont, (width * 66) / 100),
            Graphics.TEXT_JUSTIFY_CENTER
        );

        var track = state["track"];
        if (track == null) {
            _drawIdle(dc, width, height, player, error);
            return;
        }

        _drawTrack(dc, width, height, player, track, error);
    }

    private function _drawTrack(dc as Dc, width as Lang.Number, height as Lang.Number, player, track, error) as Void {
        var title = track["title"].toString();
        var artist = track["artist"].toString();
        var duration = track["duration"] as Lang.Number;
        var elapsed = track["elapsed"] as Lang.Number;
        var state = player["state"].toString();
        var playing = state.equals("playing");

        var titleFont = _titleFont(height);
        var artistFont = _artistFont(height);
        var metaFont = _metaFont(height);

        // Title (up to two lines), then artist.
        var lines = _titleTwoLines(dc, title, titleFont, (width * 70) / 100);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        if (lines.size() == 1) {
            dc.drawText(width / 2, _y(height, 66), titleFont, lines[0], Graphics.TEXT_JUSTIFY_CENTER);
        } else {
            dc.drawText(width / 2, _y(height, 54), titleFont, lines[0], Graphics.TEXT_JUSTIFY_CENTER);
            dc.drawText(width / 2, _y(height, 78), titleFont, lines[1], Graphics.TEXT_JUSTIFY_CENTER);
        }

        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(
            width / 2,
            _y(height, 106),
            artistFont,
            _ellipsize(dc, artist, artistFont, (width * 69) / 100),
            Graphics.TEXT_JUSTIFY_CENTER
        );

        // Elapsed / duration.
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        var timeText = _formatTime(elapsed) + " / " + _formatTime(duration);
        dc.drawText(width / 2, _y(height, 132), metaFont, timeText, Graphics.TEXT_JUSTIFY_CENTER);

        // Progress bar.
        var barX = (width * 44) / 280;
        var barY = _y(height, 152);
        var barW = width - barX * 2;
        var barH = (height * 6) / 280;
        if (barH < 3) {
            barH = 3;
        }
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_DK_GRAY);
        dc.fillRectangle(barX, barY, barW, barH);
        if (duration > 0 && elapsed > 0) {
            var fillW = (barW * elapsed) / duration;
            if (fillW > barW) {
                fillW = barW;
            }
            if (fillW < 1) {
                fillW = 1;
            }
            dc.setColor(0x4FC3F7, 0x4FC3F7);
            dc.fillRectangle(barX, barY, fillW, barH);
        }

        // Player state icon (shows the current state, not the next action).
        var iconColor = playing ? 0x4FC3F7 : Graphics.COLOR_WHITE;
        _drawStateIcon(dc, width / 2, _y(height, 178), playing, iconColor, height);
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, _y(height, 194), metaFont, _stateLabel(state), Graphics.TEXT_JUSTIFY_CENTER);

        _drawFooter(dc, width, height, error);
    }

    private function _drawIdle(dc as Dc, width as Lang.Number, height as Lang.Number, player, error) as Void {
        var titleFont = _titleFont(height);
        var metaFont = _metaFont(height);
        _drawStateIcon(dc, width / 2, _y(height, 100), false, Graphics.COLOR_WHITE, height);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, _y(height, 124), titleFont, "Nothing playing", Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, _y(height, 154), metaFont, "Start music in Music Assistant,", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(width / 2, _y(height, 168), metaFont, "then use START to play or pause.", Graphics.TEXT_JUSTIFY_CENTER);
        _drawFooter(dc, width, height, error);
    }

    private function _drawNoPlayer(dc as Dc, width as Lang.Number, height as Lang.Number, error as Lang.String?) as Void {
        var titleFont = _titleFont(height);
        var metaFont = _metaFont(height);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, _y(height, 92), titleFont, "No players", Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, _y(height, 122), metaFont, "Open Music Assistant, unhide a player,", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(width / 2, _y(height, 138), metaFont, "and make sure it is available.", Graphics.TEXT_JUSTIFY_CENTER);
        _drawFooter(dc, width, height, error);
    }

    private function _drawNoState(dc as Dc, width as Lang.Number, height as Lang.Number, error as Lang.String?) as Void {
        var titleFont = _titleFont(height);
        var metaFont = _metaFont(height);
        if (error == null) {
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, _y(height, 104), titleFont, "Connecting...", Graphics.TEXT_JUSTIFY_CENTER);
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, _y(height, 134), metaFont, "Keep the phone nearby with", Graphics.TEXT_JUSTIFY_CENTER);
            dc.drawText(width / 2, _y(height, 150), metaFont, "Garmin Connect and Tailscale on.", Graphics.TEXT_JUSTIFY_CENTER);
            return;
        }
        dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(width / 2, _y(height, 72), titleFont, "Can't reach bridge", Graphics.TEXT_JUSTIFY_CENTER);
        var lines = _titleTwoLines(dc, error, metaFont, (width * 77) / 100);
        var lineStep = _y(height, 16);
        if (lineStep < 12) {
            lineStep = 12;
        }
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < lines.size(); i++) {
            dc.drawText(width / 2, _y(height, 104) + i * lineStep, metaFont, lines[i], Graphics.TEXT_JUSTIFY_CENTER);
        }
        dc.drawText(width / 2, _y(height, 150), metaFont, "Check phone Bluetooth, Garmin Connect", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(width / 2, _y(height, 166), metaFont, "and Tailscale, then press START.", Graphics.TEXT_JUSTIFY_CENTER);
    }

    private function _drawFooter(dc as Dc, width as Lang.Number, height as Lang.Number, error as Lang.String?) as Void {
        var metaFont = _metaFont(height);
        if (_controller.isDemoMode()) {
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, _y(height, 211), metaFont, "Demo mode - not connected", Graphics.TEXT_JUSTIFY_CENTER);
            dc.drawText(width / 2, _y(height, 228), metaFont, "Set bridge URL and token", Graphics.TEXT_JUSTIFY_CENTER);
            dc.drawText(width / 2, _y(height, 245), metaFont, "in Garmin Connect app", Graphics.TEXT_JUSTIFY_CENTER);
            return;
        }
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        if (_controller.isBusy()) {
            dc.drawText(width / 2, _y(height, 228), metaFont, "Updating...", Graphics.TEXT_JUSTIFY_CENTER);
            return;
        }
        if (error != null) {
            dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(width / 2, _y(height, 228), metaFont, "Offline - retrying", Graphics.TEXT_JUSTIFY_CENTER);
            return;
        }
        dc.drawText(width / 2, _y(height, 211), metaFont, "UP prev    DOWN next", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(width / 2, _y(height, 228), metaFont, "START  play/pause", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(width / 2, _y(height, 245), metaFont, "Hold UP  menu", Graphics.TEXT_JUSTIFY_CENTER);
    }

    private function _drawStateIcon(dc as Dc, cx as Lang.Number, cy as Lang.Number, playing as Lang.Boolean, color, height as Lang.Number) as Void {
        var halfH = (height * 12) / 280;
        if (halfH < 7) {
            halfH = 7;
        }
        var halfW = (height * 8) / 280;
        if (halfW < 5) {
            halfW = 5;
        }
        var tip = (height * 12) / 280;
        if (tip < 7) {
            tip = 7;
        }
        var barW = (height * 7) / 280;
        if (barW < 4) {
            barW = 4;
        }
        var barOff = (height * 10) / 280;
        if (barOff < 7) {
            barOff = 7;
        }
        dc.setColor(color, color);
        if (playing) {
            dc.fillRectangle(cx - barOff, cy - halfH, barW, halfH * 2);
            dc.fillRectangle(cx + barOff - barW, cy - halfH, barW, halfH * 2);
        } else {
            dc.fillPolygon([[cx - halfW, cy - halfH], [cx + tip, cy], [cx - halfW, cy + halfH]]);
        }
    }

    private function _stateLabel(state as Lang.String) as Lang.String {
        if (state.equals("playing")) {
            return "Playing";
        }
        if (state.equals("paused")) {
            return "Paused";
        }
        return "Stopped";
    }

    private function _ellipsize(dc as Dc, text as Lang.String, font, maxWidth as Lang.Number) as Lang.String {
        if (dc.getTextWidthInPixels(text, font) <= maxWidth) {
            return text;
        }
        var trimmed = text;
        while (trimmed.length() > 1 && dc.getTextWidthInPixels(trimmed + "...", font) > maxWidth) {
            trimmed = trimmed.substring(0, trimmed.length() - 1);
        }
        return trimmed + "...";
    }

    private function _splitWords(text as Lang.String) as Lang.Array {
        var words = [];
        var current = "";
        for (var i = 0; i < text.length(); i++) {
            var ch = text.substring(i, i + 1);
            if (ch != null && ch.equals(" ")) {
                if (current.length() > 0) {
                    words.add(current);
                    current = "";
                }
            } else {
                current += ch;
            }
        }
        if (current.length() > 0) {
            words.add(current);
        }
        return words;
    }

    private function _titleTwoLines(dc as Dc, text as Lang.String, font, maxWidth as Lang.Number) as Lang.Array {
        var words = _splitWords(text);
        var first = "";
        var index = 0;
        while (index < words.size()) {
            var word = words[index];
            var candidate = first.length() == 0 ? word : first + " " + word;
            if (dc.getTextWidthInPixels(candidate, font) <= maxWidth) {
                first = candidate;
                index++;
            } else {
                break;
            }
        }
        if (first.length() == 0 && words.size() > 0) {
            first = _ellipsize(dc, words[0], font, maxWidth);
            index = 1;
        }
        var lines = [first];
        if (index < words.size()) {
            var second = "";
            while (index < words.size()) {
                var next = words[index];
                var candidate2 = second.length() == 0 ? next : second + " " + next;
                if (dc.getTextWidthInPixels(candidate2, font) <= maxWidth) {
                    second = candidate2;
                    index++;
                } else {
                    break;
                }
            }
            if (index < words.size()) {
                second = second + "...";
            }
            lines.add(_ellipsize(dc, second, font, maxWidth));
        }
        return lines;
    }

    private function _formatTime(seconds as Lang.Number) as Lang.String {
        if (seconds < 0) {
            seconds = 0;
        }
        var minutes = seconds / 60;
        var remainder = seconds % 60;
        var secs = remainder.toString();
        if (remainder < 10) {
            secs = "0" + secs;
        }
        return minutes.toString() + ":" + secs;
    }
}
