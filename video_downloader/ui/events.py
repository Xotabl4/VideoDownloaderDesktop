"""Qt-сигналы для событий движка (thread-safe)."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class DownloadEvents(QObject):
    changed = Signal(str, object)
    language_changed = Signal(str)
