import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

class MusicAssistantApp extends Application.AppBase {
    private var _controller;

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state as Lang.Dictionary?) as Void {
    }

    function onStop(state as Lang.Dictionary?) as Void {
        if (_controller != null) {
            _controller.stop();
        }
    }

    function onSettingsChanged() as Void {
        if (_controller != null) {
            _controller.onSettingsChanged();
        }
    }

    function getInitialView() as [Views] or [Views, InputDelegates] {
        _controller = new MusicController();
        var view = new NowPlayingView(_controller);
        _controller.setView(view);
        return [view, new NowPlayingDelegate(_controller)];
    }
}
