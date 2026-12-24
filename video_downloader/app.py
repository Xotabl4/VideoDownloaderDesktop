"""Точка входа приложения."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .core import paths, settings, themes
from .engine.downloader import DownloadManager
from .engine.history import History
from .engine.storage import Storage
from .engine.tasks import Tasks
from .ui import theme as theme_mod
from .ui.events import DownloadEvents
from .ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Video Downloader")

    store = settings.SettingsStore(paths.config_file())
    theme_mod.apply(app, themes.theme_from(store.theme))

    storage = Storage(store.destination)
    tasks = Tasks()
    history = History()
    manager = DownloadManager(store, storage, tasks, history, lang=store.language)
    events = DownloadEvents()
    manager.on_change = events.changed.emit

    window = MainWindow(store, storage, tasks, history, manager, events)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
