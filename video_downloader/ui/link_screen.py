"""Экран «Главная»: ссылка → категории → контейнеры → качество → конверсия → скачивание."""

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
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core import format_picker, formats_parser, i18n
from ..core.models import FormatItem
from ..engine import formats_repo
from ..engine.downloader import CanceledState, CompletedState, FailedState, RunningState

_CATEGORIES = ("video_audio", "video_only", "audio_only")
_CATEGORY_LIST = {"video_audio": "video_audio", "video_only": "video_only", "audio_only": "audio_only"}
_VIDEO_CONVERSIONS = ["Оригинал", "mp4", "mkv", "webm", "avi"]
_AUDIO_CONVERSIONS = ["Оригинал", "mp3", "m4a", "wav", "flac"]


class _Signals(QObject):
    done = Signal(object)  # Formats
    error = Signal(str)


class LinkScreen(QWidget):
    def __init__(self, store, manager, events):
        super().__init__()
        self.store = store
        self.manager = manager
        self.events = events
        self.lang = store.language
        self.formats = None
        self.category = "video_audio"
        self.container = None
        self.conversion = "Оригинал"
        self.selected: FormatItem | None = None
        self.active_task: str | None = None
        self._build()
        events.changed.connect(self._on_download_changed)

    def _t(self, key, *args):
        return i18n.tr(key, self.lang, *args)

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 20, 20, 20)
        v.setSpacing(10)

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

        self.container_combo = QComboBox()
        self.container_combo.currentIndexChanged.connect(self._on_container)
        v.addWidget(self.container_combo)

        self.format_list = QListWidget()
        self.format_list.itemClicked.connect(self._on_format_clicked)
        v.addWidget(self.format_list, 1)

        conv_row = QHBoxLayout()
        self.conv_label = QLabel(self._t("convert_to", self.conversion))
        conv_row.addWidget(self.conv_label)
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

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.hide()
        v.addWidget(self.progress_bar)

        self.progress_line = QLabel("")
        self.progress_line.setObjectName("muted")
        self.progress_line.setWordWrap(True)
        self.progress_line.hide()
        v.addWidget(self.progress_line)

        self.cancel_btn = QPushButton(self._t("download_cancel"))
        self.cancel_btn.clicked.connect(self._on_cancel)
        self.cancel_btn.hide()
        v.addWidget(self.cancel_btn)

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
            self.status.setText(
                self._t("format_playlist_hint", fmt.playlist_count)
                if fmt.playlist_count > 0
                else self._t("format_playlist_hint_unknown")
            )
        else:
            self.status.setText("")
        self._refresh()

    def _on_error(self, msg):
        self.fetch_btn.setEnabled(True)
        self.status.setText(f"{self._t('link_error_prefix')}: {msg}")
        self.status.setObjectName("error")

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
        if not self.selected:
            return
        url = self.url_edit.text().strip()
        if not url:
            return
        f = self.formats
        conv = self.conversion if self.conversion != "Оригинал" else None
        self.active_task = self.manager.start(
            url,
            self.selected.download_id,
            conv,
            title=f.title if f else "",
            thumbnail=f.thumbnail if f else "",
            duration_seconds=f.duration_seconds if f else 0,
            is_playlist=f.is_playlist if f else False,
            playlist_title=f.playlist_title if f else "",
            playlist_count=f.playlist_count if f else 0,
        )
        self.progress_bar.setValue(0)
        self.progress_bar.show()
        self.progress_line.show()
        self.cancel_btn.show()
        self.download_btn.setEnabled(False)

    def _on_cancel(self):
        if self.active_task:
            self.manager.cancel(self.active_task)

    def _on_download_changed(self, task_id, state):
        if task_id != self.active_task:
            return
        if isinstance(state, RunningState):
            self.progress_bar.setValue(int(state.percent * 100))
            self.progress_line.setText(state.line[:80])
        elif isinstance(state, CompletedState):
            self.progress_bar.setValue(100)
            self.progress_line.setText(self._t("download_saved_to", state.file_path))
            self._finish_download()
        elif isinstance(state, FailedState):
            self.progress_line.setText(self._t("download_failed", state.message))
            self._finish_download()
        elif isinstance(state, CanceledState):
            self.progress_line.setText(self._t("download_canceled"))
            self._finish_download()

    def _finish_download(self):
        self.progress_bar.hide()
        self.cancel_btn.hide()
        self.download_btn.setEnabled(self.selected is not None)

    def _full_items(self):
        if not self.formats:
            return []
        return getattr(self.formats, _CATEGORY_LIST[self.category])

    def _visible_items(self):
        return format_picker.sorted_by_quality(format_picker.with_container(self._full_items(), self.container))

    def _refresh(self):
        if not self.formats:
            return

        self.container_combo.blockSignals(True)
        self.container_combo.clear()
        self.container_combo.addItem(self._t("format_container_all"), None)
        for cont in format_picker.containers(self._full_items()):
            self.container_combo.addItem(cont, cont)
        self.container_combo.blockSignals(False)

        opts = _AUDIO_CONVERSIONS if self.category == "audio_only" else _VIDEO_CONVERSIONS
        self.conversion_combo.blockSignals(True)
        self.conversion_combo.clear()
        self.conversion_combo.addItems(opts)
        self.conversion_combo.setCurrentText(self.conversion)
        self.conversion_combo.blockSignals(False)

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

    def retranslate(self, lang):
        self.lang = lang
        self.url_edit.setPlaceholderText(self._t("link_hint"))
        self.fetch_btn.setText(self._t("link_fetch"))
        for key, b in self.cat_buttons.items():
            b.setText(self._t("format_" + key))
        self.conv_label.setText(self._t("convert_to", self.conversion))
        self.download_btn.setText(self._t("download_start"))
        self.cancel_btn.setText(self._t("download_cancel"))
