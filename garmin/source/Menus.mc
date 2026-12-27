import Toybox.Lang;
import Toybox.WatchUi;

module Menus {
    function showRootMenu(controller as MusicController) as Void {
        var menu = new WatchUi.Menu2({:title => "Music Assistant"});
        var state = controller.getState();
        if (state != null) {
            var players = state["players"];
            var currentId = "";
            if (state["player"] != null) {
                currentId = state["player"]["id"].toString();
            }
            if (players != null) {
                for (var i = 0; i < players.size(); i++) {
                    var player = players[i];
                    var id = player["id"].toString();
                    var sub = player["state"].toString();
                    if (id.equals(currentId)) {
                        sub = "current - " + sub;
                    }
                    menu.addItem(new WatchUi.MenuItem(player["name"].toString(), sub, id, null));
                }
            }
        }
        menu.addItem(new WatchUi.MenuItem("Playlists", "Music Assistant playlists", "__playlists__", null));
        menu.addItem(new WatchUi.MenuItem("Albums", "Quick pick from library", "__albums__", null));
        menu.addItem(new WatchUi.MenuItem("Tracks", "Quick pick from library", "__tracks__", null));
        menu.addItem(new WatchUi.MenuItem("Refresh", "Reload now playing", "__refresh__", null));
        WatchUi.pushView(menu, new RootMenuDelegate(controller), WatchUi.SLIDE_UP);
    }

    function showPlaylistMenu(controller as MusicController, items as Lang.Array) as Void {
        showItemMenu(controller, "Play playlist", items);
    }

    function showLibraryMenu(controller as MusicController, title as Lang.String, items as Lang.Array) as Void {
        showItemMenu(controller, title, items);
    }

    function showItemMenu(controller as MusicController, title as Lang.String, items as Lang.Array) as Void {
        var menu = new WatchUi.Menu2({:title => title});
        var count = items.size();
        if (count > 20) {
            count = 20;
        }
        for (var i = 0; i < count; i++) {
            var item = items[i];
            var subtitle = item["provider"].toString();
            var custom = item["subtitle"];
            if (custom != null && custom.toString().length() > 0) {
                subtitle = custom.toString();
            }
            menu.addItem(
                new WatchUi.MenuItem(
                    item["name"].toString(),
                    subtitle,
                    item["uri"].toString(),
                    null
                )
            );
        }
        WatchUi.pushView(menu, new PlaylistMenuDelegate(controller), WatchUi.SLIDE_LEFT);
    }

    function showMessage(title as Lang.String, message as Lang.String) as Void {
        var menu = new WatchUi.Menu2({:title => title});
        menu.addItem(new WatchUi.MenuItem(message, null, "__ok__", null));
        WatchUi.pushView(menu, new MessageMenuDelegate(), WatchUi.SLIDE_LEFT);
    }
}

class RootMenuDelegate extends WatchUi.Menu2InputDelegate {
    private var _controller;

    function initialize(controller) {
        Menu2InputDelegate.initialize();
        _controller = controller;
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId().toString();
        if (id.equals("__playlists__")) {
            WatchUi.popView(WatchUi.SLIDE_RIGHT);
            _controller.requestPlaylists();
            return;
        }
        if (id.equals("__albums__")) {
            WatchUi.popView(WatchUi.SLIDE_RIGHT);
            _controller.requestLibrary("albums");
            return;
        }
        if (id.equals("__tracks__")) {
            WatchUi.popView(WatchUi.SLIDE_RIGHT);
            _controller.requestLibrary("tracks");
            return;
        }
        if (id.equals("__refresh__")) {
            WatchUi.popView(WatchUi.SLIDE_RIGHT);
            _controller.loadState();
            return;
        }
        _controller.selectPlayer(id);
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
    }
}

class PlaylistMenuDelegate extends WatchUi.Menu2InputDelegate {
    private var _controller;

    function initialize(controller) {
        Menu2InputDelegate.initialize();
        _controller = controller;
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        _controller.playUri(item.getId().toString());
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
    }
}

class MessageMenuDelegate extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
    }
}
