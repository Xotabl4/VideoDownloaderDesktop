"""Экран «Загрузки» — заглушка (полный функционал в Фазе 3)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..core import i18n


class LibraryScreen(QWidget):
    def __init__(self, store):
        super().__init__()
        self.lang = store.language
        layout = QVBoxLayout(self)
        title = QLabel(i18n.tr("library_title", self.lang))
        title.setObjectName("title")
        layout.addWidget(title)
        hint = QLabel(i18n.tr("library_empty", self.lang))
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignCenter)
        layout.addStretch(1)
        layout.addWidget(hint)
        layout.addStretch(1)
