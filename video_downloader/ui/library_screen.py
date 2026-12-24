"""Экран «Загрузки»: идущие, незавершённые и история + «шторка» серий плейлиста."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core import formats_parser, i18n
from ..engine.downloader import RunningState
from ..engine.history import History as HistoryStore
from ..engine.tasks import TaskStatus

_TABS = (("all", "library_tab_all"), ("downloading", "library_tab_downloading"), ("completed", "library_tab_completed"))


class LibraryScreen(QWidget):
    def __init__(self, store, storage, tasks, history, manager, events):
        super().__init__()
        self.store = store
        self.storage = storage
        self.tasks = tasks
        self.history = history
        self.manager = manager
        self.events = events
        self.lang = store.language
        self.tab = "all"
        self._build()
        events.changed.connect(lambda *_: self._refresh())
        self._refresh()

    def _t(self, key, *args):
        return i18n.tr(key, self.lang, *args)

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 16, 20, 16)
        v.setSpacing(10)

        head = QHBoxLayout()
        self.title = QLabel(self._t("library_title"))
        self.title.setObjectName("title")
        head.addWidget(self.title)
        head.addStretch(1)
        self.check_btn = QPushButton(self._t("library_check_files"))
        self.check_btn.clicked.connect(self._refresh)
        self.clear_btn = QPushButton(self._t("history_clear"))
        self.clear_btn.clicked.connect(self._confirm_clear)
        head.addWidget(self.check_btn)
        head.addWidget(self.clear_btn)
        v.addLayout(head)

        tabs = QHBoxLayout()
        self.tab_buttons: dict[str, QPushButton] = {}
        for key, label_key in _TABS:
            b = QPushButton(self._t(label_key))
            b.setCheckable(True)
            b.clicked.connect(lambda _c, k=key: self._set_tab(k))
            self.tab_buttons[key] = b
            tabs.addWidget(b)
        self.tab_buttons["all"].setChecked(True)
        v.addLayout(tabs)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.body = QWidget()
        self.scroll.setWidget(self.body)
        self.cards = QVBoxLayout(self.body)
        self.cards.setContentsMargins(0, 0, 0, 0)
        self.cards.setSpacing(8)
        self.cards.addStretch(1)
        v.addWidget(self.scroll, 1)

    def _set_tab(self, key):
        self.tab = key
        for k, b in self.tab_buttons.items():
            b.setChecked(k == key)
        self._refresh()

    def _refresh(self):
        while self.cards.count() > 1:
            item = self.cards.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        running = self.manager.running_ids()
        unfinished = [t for t in self.tasks.entries() if t.status != TaskStatus.RUNNING.value]
        entries = self.history.entries()

        def add(widget):
            self.cards.insertWidget(self.cards.count() - 1, widget)

        if self.tab != "completed":
            for tid in running:
                state = self.manager.state(tid)
                if isinstance(state, RunningState):
                    add(self._running_card(tid, state))
            for t in unfinished:
                add(self._task_card(t))
        if self.tab in ("all", "completed"):
            for e in entries:
                add(self._history_card(e))

        if self.cards.count() == 1:
            lbl = QLabel(self._t("library_empty"))
            lbl.setObjectName("muted")
            lbl.setAlignment(Qt.AlignCenter)
            self.cards.insertWidget(0, lbl)

    def _running_card(self, tid, state):
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)
        title = QLabel(state.title or self._t("library_downloading_title"))
        title.setObjectName("title")
        lay.addWidget(title)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(int(state.percent * 100))
        lay.addWidget(bar)
        line = QLabel(state.line[:80])
        line.setObjectName("muted")
        lay.addWidget(line)
        row = QHBoxLayout()
        if state.is_playlist and state.playlist_items:
            series_btn = QPushButton(self._t("playlist_show_series", state.item_count or len(state.playlist_items)))
            series_btn.clicked.connect(lambda: self._show_series(tid))
            row.addWidget(series_btn)
        cancel = QPushButton(self._t("download_cancel"))
        cancel.clicked.connect(lambda: self.manager.cancel(tid))
        row.addWidget(cancel)
        row.addStretch(1)
        lay.addLayout(row)
        return card

    def _task_card(self, t):
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)
        title = QLabel(t.title or self._t("library_downloading_title"))
        title.setObjectName("title")
        lay.addWidget(title)
        status = QLabel(self._task_status(t))
        status.setObjectName("muted")
        lay.addWidget(status)
        row = QHBoxLayout()
        retry = QPushButton(self._t("history_retry"))
        retry.clicked.connect(lambda: self._retry(t.url, t.format_id, t.conversion, t.title, t.thumbnail, t.duration_seconds, t.is_playlist, t.playlist_title, t.playlist_count))
        delete = QPushButton(self._t("history_delete"))
        delete.clicked.connect(lambda: self._confirm_task_delete(t))
        row.addWidget(retry)
        row.addWidget(delete)
        row.addStretch(1)
        lay.addLayout(row)
        return card

    def _history_card(self, e):
        missing = not HistoryStore.exists(e)
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(4)
        title = QLabel(e.title)
        title.setObjectName("title")
        lay.addWidget(title)
        meta = QLabel(self._t("library_size", formats_parser.size_label(e.size_bytes)))
        meta.setObjectName("muted")
        lay.addWidget(meta)
        status = QLabel(self._t("library_file_missing") if missing else self._t("library_progress_completed"))
        status.setObjectName("error" if missing else "muted")
        lay.addWidget(status)
        row = QHBoxLayout()
        open_btn = QPushButton(self._t("history_open"))
        open_btn.setEnabled(not missing)
        open_btn.clicked.connect(lambda: self._open(e.path))
        retry = QPushButton(self._t("history_retry"))
        retry.clicked.connect(lambda: self._retry(e.url, e.format_id, e.conversion, e.title, e.thumbnail, e.duration_seconds, e.is_playlist, e.playlist_title))
        row.addWidget(open_btn)
        row.addWidget(retry)
        if missing:
            remove = QPushButton(self._t("history_remove_from_list"))
            remove.clicked.connect(lambda: (self.history.remove(e.id, delete_file=False), self._refresh()))
        else:
            remove = QPushButton(self._t("history_delete"))
            remove.clicked.connect(lambda: self._confirm_history_delete(e))
        row.addWidget(remove)
        row.addStretch(1)
        lay.addLayout(row)
        return card

    def _task_status(self, t):
        base = self._t("task_canceled") if t.status == TaskStatus.CANCELED.value else self._t("task_failed")
        return f"{base}: {t.message}" if t.message else base

    def _retry(self, url, format_id, conversion, title, thumbnail, duration, is_playlist, playlist_title, playlist_count=0):
        if not url:
            return
        self.manager.start(
            url, format_id, conversion or None, title=title, thumbnail=thumbnail,
            duration_seconds=duration, is_playlist=is_playlist,
            playlist_title=playlist_title, playlist_count=playlist_count,
        )

    def _open(self, path):
        if path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _show_series(self, task_id):
        _SeriesDialog(self, self.manager, self.events, task_id, self.lang).exec()

    def _confirm_clear(self):
        if self._confirm(self._t("history_clear"), self._t("history_clear_question")):
            self.history.clear(delete_files=True)
            self._refresh()

    def _confirm_task_delete(self, task):
        if self._confirm(self._t("history_delete"), self._t("task_delete_question", task.title)):
            self.tasks.remove(task.id)
            self.storage.clear_temp(task.id)
            self._refresh()

    def _confirm_history_delete(self, entry):
        if self._confirm(self._t("history_delete"), self._t("history_delete_question", entry.title)):
            self.history.remove(entry.id, delete_file=True)
            self._refresh()

    def _confirm(self, title, text):
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(text)
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        box.setDefaultButton(QMessageBox.No)
        return box.exec() == QMessageBox.Yes


    def retranslate(self, lang):
        self.lang = lang
        self.title.setText(self._t("library_title"))
        self.check_btn.setText(self._t("library_check_files"))
        self.clear_btn.setText(self._t("history_clear"))
        for key, b in self.tab_buttons.items():
            b.setText(self._t(dict(_TABS)[key]))
        self._refresh()


class _SeriesDialog(QDialog):
    """Живой список серий плейлиста с прогрессом."""

    def __init__(self, parent, manager, events, task_id, lang):
        super().__init__(parent)
        self.manager = manager
        self.task_id = task_id
        self.lang = lang
        self.setWindowTitle(i18n.tr("playlist_sheet_title", lang))
        self.setMinimumWidth(440)

        lay = QVBoxLayout(self)
        self.title = QLabel("")
        self.title.setObjectName("title")
        lay.addWidget(self.title)
        self.summary = QLabel("")
        self.summary.setObjectName("muted")
        lay.addWidget(self.summary)
        self.rows = QVBoxLayout()
        lay.addLayout(self.rows)
        close = QPushButton(i18n.tr("dialog_cancel", lang))
        close.clicked.connect(self.accept)
        lay.addWidget(close)

        events.changed.connect(self._on_changed)
        self._refresh()

    def _on_changed(self, task_id, _state):
        if task_id == self.task_id:
            self._refresh()

    def _refresh(self):
        state = self.manager.state(self.task_id)
        if not isinstance(state, RunningState):
            self.accept()
            return
        self.title.setText(state.playlist_title or i18n.tr("playlist_sheet_title", self.lang))
        done = sum(1 for i in state.playlist_items if i.done)
        total = state.item_count or len(state.playlist_items)
        self.summary.setText(i18n.tr("playlist_sheet_summary", self.lang, done, total, int(state.percent * 100)))

        while self.rows.count():
            item = self.rows.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for it in state.playlist_items:
            self.rows.addWidget(self._row(it))

    def _row(self, it):
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 2, 0, 2)
        idx = QLabel(f"{it.index:02d}")
        idx.setFixedWidth(28)
        h.addWidget(idx)
        title = QLabel(it.title or i18n.tr("playlist_item_number", self.lang, it.index))
        title.setObjectName("muted")
        h.addWidget(title, 1)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(it.percent)
        bar.setFixedWidth(120)
        h.addWidget(bar)
        pct = QLabel(f"{it.percent}%")
        pct.setFixedWidth(44)
        h.addWidget(pct)
        return row
