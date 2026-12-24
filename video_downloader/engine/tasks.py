"""Незавершённые загрузки (идущие/отменённые/упавшие). Порт `DownloadTasks.kt`."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path

from ..core import paths


class TaskStatus(str, Enum):
    RUNNING = "running"
    CANCELED = "canceled"
    FAILED = "failed"


@dataclass
class DownloadTask:
    id: str
    title: str
    url: str
    format_id: str
    conversion: str
    thumbnail: str
    duration_seconds: int
    status: str = TaskStatus.RUNNING.value
    percent: int = 0
    message: str = ""
    updated_at: int = 0
    is_playlist: bool = False
    playlist_title: str = ""
    playlist_count: int = 0


class Tasks:
    LIMIT = 30

    def __init__(self, path: str | None = None):
        self.path = path or str(paths.data_dir() / "tasks.json")
        self._entries: list[DownloadTask] = []
        self._lock = threading.Lock()
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as f:
                raw = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            raw = []
        fields = set(DownloadTask.__dataclass_fields__)
        with self._lock:
            self._entries = [
                DownloadTask(**{k: v for k, v in e.items() if k in fields})
                for e in raw
                if isinstance(e, dict)
            ][: self.LIMIT]
            # Осиротевшие Running после перезапуска → Failed.
            for t in self._entries:
                if t.status == TaskStatus.RUNNING.value:
                    t.status = TaskStatus.FAILED.value
                    t.message = "interrupted"

    def _persist(self) -> None:
        try:
            p = Path(self.path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump([asdict(e) for e in self._entries], f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def entries(self) -> list[DownloadTask]:
        with self._lock:
            return list(self._entries)

    def get(self, task_id: str) -> DownloadTask | None:
        with self._lock:
            return next((e for e in self._entries if e.id == task_id), None)

    def add(self, task: DownloadTask) -> None:
        with self._lock:
            self._entries = ([task] + [e for e in self._entries if e.id != task.id])[: self.LIMIT]
            self._persist()

    def progress(self, task_id: str, percent: int) -> None:
        # Обновляем только в памяти (колбэки yt-dlp идут несколько раз в секунду).
        with self._lock:
            for e in self._entries:
                if e.id == task_id:
                    e.percent = max(0, min(100, int(percent)))
                    e.status = TaskStatus.RUNNING.value

    def cancel(self, task_id: str) -> None:
        with self._lock:
            for e in self._entries:
                if e.id == task_id:
                    e.status = TaskStatus.CANCELED.value
                    e.updated_at = _now_ms()
            self._persist()

    def fail(self, task_id: str, message: str) -> None:
        with self._lock:
            for e in self._entries:
                if e.id == task_id:
                    e.status = TaskStatus.FAILED.value
                    e.message = message[:300]
                    e.updated_at = _now_ms()
            self._persist()

    def complete(self, task_id: str) -> None:
        self.remove(task_id)

    def remove(self, task_id: str) -> None:
        with self._lock:
            self._entries = [e for e in self._entries if e.id != task_id]
            self._persist()

    def clear_finished(self) -> list[str]:
        with self._lock:
            removed = [e.id for e in self._entries if e.status != TaskStatus.RUNNING.value]
            self._entries = [e for e in self._entries if e.status == TaskStatus.RUNNING.value]
            self._persist()
            return removed


def _now_ms() -> int:
    return int(time.time() * 1000)
