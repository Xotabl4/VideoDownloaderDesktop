"""Экран настроек: папка, параллельность, оформление, инструменты, обновления."""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..core import i18n, paths, themes
from ..engine import app_update, tools, updater
from . import theme as theme_mod

_PARALLEL_OPTIONS = (2, 5, 10)

_INSTALL_TOOLS = {"ru": "Установить / обновить yt-dlp и ffmpeg", "en": "Install / update yt-dlp and ffmpeg"}
_INSTALLING = {"ru": "Установка инструментов…", "en": "Installing tools…"}
_READY = {"ru": "Инструменты готовы", "en": "Tools ready"}
_NO_TOOLS = {"ru": "Инструменты не установлены", "en": "Tools not installed"}


class _Signals(QObject):
    done = Signal(object)


class SettingsScreen(QWidget):
    def __init__(self, store, storage, manager, events):
        super().__init__()
        self.store = store
        self.storage = storage
        self.manager = manager
        self.events = events
        self.lang = store.language
        self._available_url = ""
        self._build()
        self._refresh_versions()

    def _t(self, key, *args):
        return i18n.tr(key, self.lang, *args)

    # -- построение --------------------------------------------------------
    def _build(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        scroll.setWidget(body)
        v = QVBoxLayout(body)
        v.setContentsMargins(20, 20, 20, 20)
        v.setSpacing(14)

        self.title = QLabel(self._t("settings_title"))
        self.title.setObjectName("title")
        v.addWidget(self.title)

        self.dest_header = QLabel(self._t("settings_downloads"))
        v.addWidget(self._card(self.dest_header, self._destination()))
        self.parallel_header = QLabel(self._t("settings_parallel"))
        v.addWidget(self._card(self.parallel_header, self._parallel()))
        self.appearance_header = QLabel(self._t("settings_appearance"))
        v.addWidget(self._card(self.appearance_header, self._appearance()))
        self.tools_header = QLabel(self._t("settings_tools"))
        v.addWidget(self._card(self.tools_header, self._tools()))
        self.about_header = QLabel(self._t("settings_about"))
        v.addWidget(self._card(self.about_header, self._about()))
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
        header.setObjectName("cardHeader")
        lay.addWidget(header)
        lay.addWidget(content_widget)
        return card

    # -- секции ------------------------------------------------------------
    def _destination(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.dest_label = QLabel(self._t("dest_label", self._dest_display()))
        lay.addWidget(self.dest_label)
        row = QHBoxLayout()
        self.pick_btn = QPushButton(self._t("dest_pick"))
        self.pick_btn.clicked.connect(self._pick_destination)
        self.reset_btn = QPushButton(self._t("dest_reset"))
        self.reset_btn.clicked.connect(self._reset_destination)
        row.addWidget(self.pick_btn)
        row.addWidget(self.reset_btn)
        row.addStretch(1)
        lay.addLayout(row)
        return w

    def _parallel(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.parallel_label = QLabel(self._t("settings_parallel_value", self.store.parallel_downloads))
        lay.addWidget(self.parallel_label)
        self.parallel_combo = QComboBox()
        for opt in _PARALLEL_OPTIONS:
            self.parallel_combo.addItem(str(opt), opt)
        self.parallel_combo.setCurrentIndex(_PARALLEL_OPTIONS.index(self.store.parallel_downloads))
        self.parallel_combo.currentIndexChanged.connect(self._on_parallel)
        lay.addWidget(self.parallel_combo)
        self.parallel_hint = QLabel(self._t("settings_parallel_hint"))
        self.parallel_hint.setObjectName("muted")
        self.parallel_hint.setWordWrap(True)
        lay.addWidget(self.parallel_hint)
        return w

    def _appearance(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.theme_hint = QLabel(self._t("settings_theme_hint"))
        lay.addWidget(self.theme_hint)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.theme_tiles: dict[str, QPushButton] = {}
        for i, (key, th) in enumerate(themes.PALETTES.items()):
            tile = self._palette_tile(key, th)
            self.theme_tiles[key] = tile
            grid.addWidget(tile, i // 2, i % 2)
        lay.addLayout(grid)

        self.lang_label = QLabel(self._t("settings_language"))
        lay.addWidget(self.lang_label)
        self.lang_combo = QComboBox()
        self.lang_combo.addItem(self._t("language_ru"), "ru")
        self.lang_combo.addItem(self._t("language_en"), "en")
        self.lang_combo.setCurrentIndex(0 if self.store.language == "ru" else 1)
        self.lang_combo.currentIndexChanged.connect(self._on_language)
        lay.addWidget(self.lang_combo)
        return w

    def _palette_tile(self, key, th):
        c = th.colors
        btn = QPushButton()
        btn.setCheckable(True)
        btn.setChecked(key == self.store.theme)
        btn.setIcon(self._swatch_icon(c.primary, c.background))
        btn.setIconSize(QSize(22, 22))
        btn.setText(self._t("theme_" + key) + "\n" + self._t("theme_" + key + "_desc"))
        btn.setStyleSheet(
            f"QPushButton {{ text-align: left; padding: 8px; border-radius: 10px;"
            f" background-color: {c.surface}; border: 2px solid {c.outline}; color: {c.text_primary}; }}"
            f"QPushButton:checked {{ border-color: {c.primary}; }}"
        )
        btn.clicked.connect(lambda _c, k=key: self._on_theme_key(k))
        return btn

    def _swatch_icon(self, primary: str, background: str) -> QIcon:
        pm = QPixmap(28, 28)
        pm.fill(QColor(background))
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor(primary))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(4, 4, 20, 20)
        painter.end()
        return QIcon(pm)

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
        self.version_label = QLabel(self._t("about_app_version", __version__))
        lay.addWidget(self.version_label)
        self.license_label = QLabel(self._t("about_license"))
        lay.addWidget(self.license_label)
        self.license_hint = QLabel(self._t("about_license_hint"))
        self.license_hint.setObjectName("muted")
        self.license_hint.setWordWrap(True)
        lay.addWidget(self.license_hint)
        row = QHBoxLayout()
        self.update_check_btn = QPushButton(self._t("about_update_check"))
        self.update_check_btn.clicked.connect(self._check_update)
        self.update_open_btn = QPushButton(self._t("about_update_open"))
        self.update_open_btn.clicked.connect(self._open_update)
        self.update_open_btn.hide()
        row.addWidget(self.update_check_btn)
        row.addWidget(self.update_open_btn)
        row.addStretch(1)
        lay.addLayout(row)
        self.update_status = QLabel(self._t("about_update_idle"))
        self.update_status.setObjectName("muted")
        self.update_status.setWordWrap(True)
        lay.addWidget(self.update_status)
        return w

    # -- действия ----------------------------------------------------------
    def _dest_display(self):
        return self.storage.destination or str(paths.portable_downloads_dir())

    def _update_dest_label(self):
        self.dest_label.setText(self._t("dest_label", self._dest_display()))

    def _pick_destination(self):
        d = QFileDialog.getExistingDirectory(self, self._t("dest_pick"), self._dest_display())
        if d:
            self.store.set_destination(d)
            self.storage.destination = d
            self._update_dest_label()

    def _reset_destination(self):
        self.store.set_destination("")
        self.storage.destination = ""
        self._update_dest_label()

    def _on_parallel(self, index):
        opt = self.parallel_combo.itemData(index)
        if opt:
            self.store.set_parallel_downloads(opt)
            self.parallel_label.setText(self._t("settings_parallel_value", opt))

    def _on_theme_key(self, key):
        if key:
            self.store.set_theme(key)
            theme_mod.apply(QApplication.instance(), themes.theme_from(key))
            for k, tile in self.theme_tiles.items():
                tile.setChecked(k == key)

    def _on_language(self, index):
        lang = self.lang_combo.itemData(index)
        if lang and lang != self.store.language:
            self.store.set_language(lang)
            self.events.language_changed.emit(lang)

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
        self.tools_status.setText(_READY.get(self.lang, _READY["ru"]) if ok else _NO_TOOLS.get(self.lang, _NO_TOOLS["ru"]))

    def _check_update(self):
        self.update_check_btn.setEnabled(False)
        self.update_status.setText(self._t("about_update_checking"))
        sig = _Signals()
        sig.done.connect(self._on_update_result)
        self._upd_sig = sig

        def run():
            sig.done.emit(app_update.check())

        threading.Thread(target=run, daemon=True).start()

    def _on_update_result(self, result):
        self.update_check_btn.setEnabled(True)
        if isinstance(result, app_update.Available):
            self._available_url = result.page_url
            self.update_status.setText(self._t("about_update_available", result.version))
            self.update_open_btn.show()
        elif isinstance(result, app_update.UpToDate):
            self.update_status.setText(self._t("about_update_latest"))
        elif isinstance(result, app_update.NoReleases):
            self.update_status.setText(self._t("about_update_none"))
        else:
            self.update_status.setText(self._t("about_update_failed", result.message))

    def _open_update(self):
        if self._available_url:
            QDesktopServices.openUrl(QUrl(self._available_url))

    # -- перевод -----------------------------------------------------------
    def retranslate(self, lang):
        self.lang = lang
        self.title.setText(self._t("settings_title"))
        self.dest_header.setText(self._t("settings_downloads"))
        self.pick_btn.setText(self._t("dest_pick"))
        self.reset_btn.setText(self._t("dest_reset"))
        self._update_dest_label()
        self.parallel_header.setText(self._t("settings_parallel"))
        self.parallel_label.setText(self._t("settings_parallel_value", self.store.parallel_downloads))
        self.parallel_hint.setText(self._t("settings_parallel_hint"))
        self.appearance_header.setText(self._t("settings_appearance"))
        self.theme_hint.setText(self._t("settings_theme_hint"))
        self._reload_theme_tiles()
        self.lang_label.setText(self._t("settings_language"))
        self._reload_lang_combo()
        self.tools_header.setText(self._t("settings_tools"))
        self.install_btn.setText(_INSTALL_TOOLS.get(self.lang, _INSTALL_TOOLS["ru"]))
        self.about_header.setText(self._t("settings_about"))
        self.version_label.setText(self._t("about_app_version", __version__))
        self.license_label.setText(self._t("about_license"))
        self.license_hint.setText(self._t("about_license_hint"))
        self.update_check_btn.setText(self._t("about_update_check"))
        self.update_open_btn.setText(self._t("about_update_open"))
        self._refresh_versions()

    def _reload_theme_tiles(self):
        for key, th in themes.PALETTES.items():
            tile = self.theme_tiles.get(key)
            if tile:
                tile.setText(self._t("theme_" + key) + "\n" + self._t("theme_" + key + "_desc"))

    def _reload_lang_combo(self):
        cur = self.lang_combo.currentData()
        self.lang_combo.blockSignals(True)
        self.lang_combo.clear()
        self.lang_combo.addItem(self._t("language_ru"), "ru")
        self.lang_combo.addItem(self._t("language_en"), "en")
        idx = self.lang_combo.findData(cur)
        self.lang_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.lang_combo.blockSignals(False)
