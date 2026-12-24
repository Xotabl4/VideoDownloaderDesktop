"""Экран настроек: тема, язык, инструменты (yt-dlp/ffmpeg), «О программе». Минимальный для Фазы 2."""

from __future__ import annotations

import threading

from PySide6.QtCore import Signal, QObject
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..core import i18n, themes
from ..engine import tools, updater
from . import theme as theme_mod

_INSTALL_TOOLS = {
    "ru": "Установить / обновить yt-dlp и ffmpeg",
    "en": "Install / update yt-dlp and ffmpeg",
}
_INSTALLING = {"ru": "Установка инструментов…", "en": "Installing tools…"}
_READY = {"ru": "Инструменты готовы", "en": "Tools ready"}
_NO_TOOLS = {"ru": "Инструменты не установлены", "en": "Tools not installed"}


class _Signals(QObject):
    done = Signal(bool)


class SettingsScreen(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        self.lang = store.language
        self._build()
        self._refresh_versions()

    def _t(self, key, *args):
        return i18n.tr(key, self.lang, *args)

    def _build(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        scroll.setWidget(body)
        v = QVBoxLayout(body)
        v.setContentsMargins(20, 20, 20, 20)
        v.setSpacing(14)

        title = QLabel(self._t("settings_title"))
        title.setObjectName("title")
        v.addWidget(title)

        v.addWidget(self._card(self._t("settings_appearance"), self._appearance()))
        v.addWidget(self._card(self._t("settings_tools"), self._tools()))
        v.addWidget(self._card(self._t("settings_about"), self._about()))
        v.addStretch(1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _card(self, header, content_widget):
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        h = QLabel(header)
        h.setObjectName("cardHeader")
        lay.addWidget(h)
        lay.addWidget(content_widget)
        return card

    def _appearance(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        lay.addWidget(self._label(self._t("settings_theme_hint")))
        self.theme_combo = QComboBox()
        for key in themes.PALETTES:
            self.theme_combo.addItem(self._t("theme_" + key), key)
        self.theme_combo.setCurrentIndex(list(themes.PALETTES).index(self.store.theme))
        self.theme_combo.currentIndexChanged.connect(self._on_theme)
        lay.addWidget(self.theme_combo)

        lay.addWidget(self._label(self._t("settings_language")))
        self.lang_combo = QComboBox()
        self.lang_combo.addItem(self._t("language_ru"), "ru")
        self.lang_combo.addItem(self._t("language_en"), "en")
        self.lang_combo.setCurrentIndex(0 if self.store.language == "ru" else 1)
        self.lang_combo.currentIndexChanged.connect(self._on_language)
        lay.addWidget(self.lang_combo)
        return w

    def _tools(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        self.ytdlp_label = QLabel("")
        self.ytdlp_label.setObjectName("muted")
        lay.addWidget(self.ytdlp_label)
        self.ffmpeg_label = QLabel("")
        self.ffmpeg_label.setObjectName("muted")
        lay.addWidget(self.ffmpeg_label)
        self.tools_status = QLabel("")
        self.tools_status.setObjectName("muted")
        lay.addWidget(self.tools_status)

        self.install_btn = QPushButton(_INSTALL_TOOLS.get(self.lang, _INSTALL_TOOLS["ru"]))
        self.install_btn.clicked.connect(self._install_tools)
        lay.addWidget(self.install_btn)
        return w

    def _about(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        lay.addWidget(QLabel(self._t("about_app_version", __version__)))
        lay.addWidget(self._label(self._t("about_license")))
        lay.addWidget(self._label(self._t("about_license_hint")))
        return w

    def _label(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("muted")
        return lbl

    def _on_theme(self, index):
        key = self.theme_combo.itemData(index)
        if key:
            self.store.set_theme(key)
            theme_mod.apply(QApplication.instance(), themes.theme_from(key))

    def _on_language(self, index):
        lang = self.lang_combo.itemData(index)
        if lang and lang != self.store.language:
            self.store.set_language(lang)

    def _refresh_versions(self):
        yv = tools.get_ytdlp_local_version()
        fv = tools.get_ffmpeg_local_version()
        self.ytdlp_label.setText("yt-dlp: " + (yv or self._t("version_missing")))
        self.ffmpeg_label.setText("ffmpeg: " + (fv or self._t("version_missing")))

    def _install_tools(self):
        self.install_btn.setEnabled(False)
        self.tools_status.setText(_INSTALLING.get(self.lang, _INSTALLING["ru"]))
        sig = _Signals()
        sig.done.connect(self._on_installed)
        self._sig = sig

        def run():
            yt = updater.update_ytdlp()
            ff = updater.download_ffmpeg()
            sig.done.emit(yt and ff)

        threading.Thread(target=run, daemon=True).start()

    def _on_installed(self, ok):
        self.install_btn.setEnabled(True)
        self._refresh_versions()
        self.tools_status.setText(
            _READY.get(self.lang, _READY["ru"]) if ok else _NO_TOOLS.get(self.lang, _NO_TOOLS["ru"])
        )
