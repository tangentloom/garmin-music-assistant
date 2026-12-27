import Toybox.Lang;
import Toybox.WatchUi;

// START play/pause, DOWN next, UP previous, hold UP menu, BACK exits.
class NowPlayingDelegate extends WatchUi.BehaviorDelegate {
    private var _controller;

    function initialize(controller) {
        BehaviorDelegate.initialize();
        _controller = controller;
    }

    function onSelect() as Lang.Boolean {
        _controller.command("play_pause");
        return true;
    }

    function onNextPage() as Lang.Boolean {
        _controller.command("next");
        return true;
    }

    function onPreviousPage() as Lang.Boolean {
        _controller.command("previous");
        return true;
    }

    function onMenu() as Lang.Boolean {
        Menus.showRootMenu(_controller);
        return true;
    }
}
