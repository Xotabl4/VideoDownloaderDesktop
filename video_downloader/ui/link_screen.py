"""Экран «Главная»: ссылка → категории → контейнеры → качество → конверсия. Фаза 2 (без скачивания)."""

from __future__ import annotations

import threading

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core import format_picker, formats_parser, i18n
from ..core.models import FormatItem
from ..engine import formats_repo

_CATEGORIES = ("video_audio", "video_only", "audio_only")
_CATEGORY_LIST = {
    "video_audio": "video_audio",
    "video_only": "video_only",
    "audio_only": "audio_only",
}
_VIDEO_CONVERSIONS = ["Оригинал", "mp4", "mkv", "webm", "avi"]
_AUDIO_CONVERSIONS = ["Оригинал", "mp3", "m4a", "wav", "flac"]
_DOWNLOAD_TODO = {
    "ru": "Скачивание появится в Фазе 3",
    "en": "Downloading arrives in Phase 3",
}


class _Signals(QObject):
    done = Signal(object)  # Formats
    error = Signal(str)


class LinkScreen(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        self.lang = store.language
        self.formats = None
        self.category = "video_audio"
        self.container = None
        self.conversion = "Оригинал"
        self.selected: FormatItem | None = None
        self._build()

    def _t(self, key, *args):
        return i18n.tr(key, self.lang, *args)

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 20, 20, 20)
        v.setSpacing(10)

        # Строка ввода ссылки
        row = QHBoxLayout()
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText(self._t("link_hint"))
        self.fetch_btn = QPushButton(self._t("link_fetch"))
        self.fetch_btn.setObjectName("primary")
        self.fetch_btn.clicked.connect(self._start_fetch)
        row.addWidget(self.url_edit, 1)
        row.addWidget(self.fetch_btn)
        v.addLayout(row)

        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        v.addWidget(self.status)

        self.title_label = QLabel("")
        self.title_label.setObjectName("title")
        self.title_label.setWordWrap(True)
        v.addWidget(self.title_label)

        # Категории
        cat_row = QHBoxLayout()
        self.cat_buttons: dict[str, QPushButton] = {}
        for key in _CATEGORIES:
            b = QPushButton(self._t("format_" + key))
            b.setCheckable(True)
            b.clicked.connect(lambda _checked, k=key: self._on_category(k))
            self.cat_buttons[key] = b
            cat_row.addWidget(b)
        self.cat_buttons["video_audio"].setChecked(True)
        v.addLayout(cat_row)

        # Контейнер
        self.container_combo = QComboBox()
        self.container_combo.currentIndexChanged.connect(self._on_container)
        v.addWidget(self.container_combo)

        # Список форматов
        self.format_list = QListWidget()
        self.format_list.itemClicked.connect(self._on_format_clicked)
        v.addWidget(self.format_list, 1)

        # Конверсия
        conv_row = QHBoxLayout()
        conv_row.addWidget(QLabel(self._t("convert_to", self.conversion)))
        self.conversion_combo = QComboBox()
        self.conversion_combo.currentIndexChanged.connect(self._on_conversion)
        conv_row.addWidget(self.conversion_combo, 1)
        v.addLayout(conv_row)

        self.size_label = QLabel("")
        self.size_label.setObjectName("muted")
        v.addWidget(self.size_label)

        self.download_btn = QPushButton(self._t("download_start"))
        self.download_btn.setObjectName("primary")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self._on_download)
        v.addWidget(self.download_btn)

    # --- загрузка форматов ------------------------------------------------
    def _start_fetch(self):
        url = self.url_edit.text().strip()
        if not url:
            return
        self.status.setText(self._t("link_loading"))
        self.status.setObjectName("muted")
        self.fetch_btn.setEnabled(False)
        sig = _Signals()
        sig.done.connect(self._on_done)
        sig.error.connect(self._on_error)
        self._sig = sig
        threading.Thread(target=self._worker, args=(url, sig), daemon=True).start()

    def _worker(self, url, sig):
        try:
            sig.done.emit(formats_repo.fetch(url, lang=self.lang))
        except formats_repo.FetchError as e:
            sig.error.emit(e.message)
        except Exception as e:  # noqa: BLE001
            sig.error.emit(str(e))

    def _on_done(self, fmt):
        self.fetch_btn.setEnabled(True)
        self.formats = fmt
        self.category = "video_audio"
        self.container = None
        self.conversion = "Оригинал"
        self.selected = None
        self.title_label.setText(fmt.title)
        if fmt.is_playlist:
            hint = (
                self._t("format_playlist_hint", fmt.playlist_count)
                if fmt.playlist_count > 0
                else self._t("format_playlist_hint_unknown")
            )
            self.status.setText(hint)
        else:
            self.status.setText("")
        self._refresh()

    def _on_error(self, msg):
        self.fetch_btn.setEnabled(True)
        self.status.setText(f"{self._t('link_error_prefix')}: {msg}")
        self.status.setObjectName("error")

    # --- выбор -------------------------------------------------------------
    def _on_category(self, key):
        self.category = key
        self.conversion = "Оригинал"
        self.selected = None
        self._refresh()

    def _on_container(self, _index):
        text = self.container_combo.currentData()
        self.container = None if text is None else text
        self.selected = None
        self._refresh()

    def _on_conversion(self, _index):
        self.conversion = self.conversion_combo.currentText()
        self._update_size()

    def _on_format_clicked(self, item: QListWidgetItem):
        self.selected = item.data(Qt.UserRole)
        self.download_btn.setEnabled(self.selected is not None)
        self._update_size()

    def _on_download(self):
        self.status.setText(_DOWNLOAD_TODO.get(self.lang, _DOWNLOAD_TODO["ru"]))

    # --- отображение -------------------------------------------------------
    def _full_items(self):
        if not self.formats:
            return []
        return getattr(self.formats, _CATEGORY_LIST[self.category])

    def _visible_items(self):
        return format_picker.sorted_by_quality(format_picker.with_container(self._full_items(), self.container))

    def _refresh(self):
        if not self.formats:
            return

        # Контейнеры для текущей категории (полный список, без фильтра).
        self.container_combo.blockSignals(True)
        self.container_combo.clear()
        self.container_combo.addItem(self._t("format_container_all"), None)
        for cont in format_picker.containers(self._full_items()):
            self.container_combo.addItem(cont, cont)
        self.container_combo.blockSignals(False)

        # Конверсия.
        opts = _AUDIO_CONVERSIONS if self.category == "audio_only" else _VIDEO_CONVERSIONS
        self.conversion_combo.blockSignals(True)
        self.conversion_combo.clear()
        self.conversion_combo.addItems(opts)
        self.conversion_combo.setCurrentText(self.conversion)
        self.conversion_combo.blockSignals(False)

        # Список форматов.
        self.format_list.clear()
        for it in self._visible_items():
            text = format_picker.quality_title(it)
            detail = format_picker.detail(it) if it.has_video else format_picker.audio_detail(it)
            widget_item = QListWidgetItem(f"{text}\n{detail}")
            widget_item.setData(Qt.UserRole, it)
            self.format_list.addItem(widget_item)

        self.download_btn.setEnabled(False)
        self._update_size()

    def _update_size(self):
        if self.selected is not None:
            self.size_label.setText(self._t("format_expected_size", formats_parser.size_label(self.selected.raw_filesize)))
        else:
            self.size_label.setText("")
