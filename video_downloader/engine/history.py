"""История загрузок. Порт `DownloadHistory.kt` (десктоп: путь вместо URI)."""

from __future__ import annotations

import json
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from ..core import paths
from .storage import SavedFile


@dataclass
class HistoryEntry:
    id: str
    title: str
    path: str
    mime_type: str
    saved_at: int
    size_bytes: int
    url: str = ""
    format_id: str = ""
    conversion: str = ""
    thumbnail: str = ""
    duration_seconds: int = 0
    is_playlist: bool = False
    playlist_title: str = ""


class History:
    LIMIT = 100

    def __init__(self, path: str | None = None):
        self.path = path or str(paths.data_dir() / "history.json")
        self._entries: list[HistoryEntry] = []
        self._lock = threading.Lock()
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as f:
                raw = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            raw = []
        fields = set(HistoryEntry.__dataclass_fields__)
        with self._lock:
            self._entries = [
                HistoryEntry(**{k: v for k, v in e.items() if k in fields})
                for e in raw
                if isinstance(e, dict)
            ][: self.LIMIT]

    def _persist(self) -> None:
        try:
            p = Path(self.path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump([asdict(e) for e in self._entries], f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def entries(self) -> list[HistoryEntry]:
        with self._lock:
            return list(self._entries)

    def add(self, entry: HistoryEntry) -> None:
        with self._lock:
            self._entries = ([entry] + [e for e in self._entries if e.id != entry.id])[: self.LIMIT]
            self._persist()

    def entry_for(
        self,
        title: str,
        saved: SavedFile,
        size_bytes: int,
        url: str,
        format_id: str,
        conversion: str,
        thumbnail: str = "",
        duration_seconds: int = 0,
        is_playlist: bool = False,
        playlist_title: str = "",
    ) -> HistoryEntry:
        return HistoryEntry(
            id=uuid.uuid4().hex,
            title=title or saved.title,
            path=saved.path,
            mime_type=saved.mime_type,
            saved_at=_now_ms(),
            size_bytes=size_bytes,
            url=url,
            format_id=format_id,
            conversion=conversion,
            thumbnail=thumbnail,
            duration_seconds=duration_seconds,
            is_playlist=is_playlist,
            playlist_title=playlist_title,
        )

    def remove(self, entry_id: str, delete_file: bool = True) -> bool:
        entry = None
        with self._lock:
            found = next((e for e in self._entries if e.id == entry_id), None)
            if found is None:
                return False
            self._entries = [e for e in self._entries if e.id != entry_id]
            self._persist()
            entry = found
        if delete_file and entry.path:
            try:
                Path(entry.path).unlink(missing_ok=True)
                return True
            except OSError:
                return False
        return True

    def clear(self, delete_files: bool = True) -> None:
        with self._lock:
            snapshot = list(self._entries)
            self._entries = []
            self._persist()
        if delete_files:
            for e in snapshot:
                try:
                    Path(e.path).unlink(missing_ok=True)
                except OSError:
                    pass

    @staticmethod
    def exists(entry: HistoryEntry) -> bool:
        return bool(entry.path) and Path(entry.path).exists()


def _now_ms() -> int:
    return int(time.time() * 1000)
