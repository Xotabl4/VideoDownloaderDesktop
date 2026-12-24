"""Smoke-тест UI: сборка главного окна без дисплея."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path  # noqa: E402


def test_main_window_constructs(tmp_path):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])

    from video_downloader.core.settings import SettingsStore
    from video_downloader.ui.main_window import MainWindow

    store = SettingsStore(str(tmp_path / "config.json"))
    window = MainWindow(store)
    assert window is not None
    assert window.stack.count() == 3
    window.close()
