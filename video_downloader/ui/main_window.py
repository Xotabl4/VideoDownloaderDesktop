"""Главное окно: боковая навигация и три экрана."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..core import i18n
from .library_screen import LibraryScreen
from .link_screen import LinkScreen
from .settings_screen import SettingsScreen


class MainWindow(QMainWindow):
    def __init__(self, store, storage, tasks, history, manager, events):
        super().__init__()
        self.store = store
        self.lang = store.language
        self.setWindowTitle("Video Downloader")
        self.resize(1040, 700)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._sidebar())

        self.stack = QStackedWidget()
        self.link_screen = LinkScreen(store, manager, events)
        self.library_screen = LibraryScreen(store, storage, tasks, history, manager, events)
        self.settings_screen = SettingsScreen(store, storage, manager, events)
        self.stack.addWidget(self.link_screen)
        self.stack.addWidget(self.library_screen)
        self.stack.addWidget(self.settings_screen)
        layout.addWidget(self.stack, 1)

        self.btn_home.clicked.connect(lambda: self._select(0))
        self.btn_library.clicked.connect(lambda: self._select(1))
        self.btn_settings.clicked.connect(lambda: self._select(2))
        self._select(0)

        events.language_changed.connect(self._retranslate)

    def _t(self, key, *args):
        return i18n.tr(key, self.lang, *args)

    def _sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        box = QVBoxLayout(sidebar)
        box.setContentsMargins(14, 18, 14, 18)
        box.setSpacing(6)

        self.title = QLabel("Video Downloader")
        self.title.setObjectName("title")
        box.addWidget(self.title)
        box.addSpacing(14)

        self.btn_home = QPushButton(self._t("nav_home"))
        self.btn_library = QPushButton(self._t("nav_library"))
        self.btn_settings = QPushButton(self._t("nav_settings"))
        for b in (self.btn_home, self.btn_library, self.btn_settings):
            b.setObjectName("nav")
            b.setCheckable(True)
            box.addWidget(b)
        box.addStretch(1)
        return sidebar

    def _select(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, b in enumerate((self.btn_home, self.btn_library, self.btn_settings)):
            b.setChecked(i == index)

    def _retranslate(self, lang: str):
        self.lang = lang
        self.btn_home.setText(self._t("nav_home"))
        self.btn_library.setText(self._t("nav_library"))
        self.btn_settings.setText(self._t("nav_settings"))
        self.link_screen.retranslate(lang)
        self.library_screen.retranslate(lang)
        self.settings_screen.retranslate(lang)
