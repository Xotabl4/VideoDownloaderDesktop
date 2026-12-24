"""Smoke-тест UI: сборка главного окна без дисплея."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_main_window_constructs(tmp_path):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])

    from video_downloader.core.settings import SettingsStore
    from video_downloader.engine.downloader import DownloadManager
    from video_downloader.engine.history import History
    from video_downloader.engine.storage import Storage
    from video_downloader.engine.tasks import Tasks
    from video_downloader.ui.events import DownloadEvents
    from video_downloader.ui.main_window import MainWindow

    store = SettingsStore(str(tmp_path / "config.json"))
    storage = Storage(destination=str(tmp_path / "dest"))
    tasks = Tasks(str(tmp_path / "tasks.json"))
    history = History(str(tmp_path / "history.json"))
    manager = DownloadManager(store, storage, tasks, history)
    events = DownloadEvents()
    manager.on_change = events.changed.emit

    window = MainWindow(store, storage, tasks, history, manager, events)
    assert window is not None
    assert window.stack.count() == 3
    window.close()
