"""Точка входа приложения."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .core import paths, settings, themes
from .ui import theme as theme_mod
from .ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Video Downloader")

    store = settings.SettingsStore(paths.config_file())
    theme_mod.apply(app, themes.theme_from(store.theme))

    window = MainWindow(store)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
