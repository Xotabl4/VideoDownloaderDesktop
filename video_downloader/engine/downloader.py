"""Движок загрузки: слоты, очередь, отмена, публикация, история. Порт `DownloadManager.kt`."""

from __future__ import annotations

import re
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from ..core import download_errors, i18n, ph_cookies
from . import tools
from .history import History
from .storage import SavedFile, Storage
from .tasks import DownloadTask, Tasks

_WINDOWS = sys.platform == "win32"
NO_CONVERSION = "Оригинал"
AUDIO_TARGETS = {"mp3", "m4a", "wav", "flac"}

PERCENT_RE = re.compile(r"(\d{1,3}(?:[.,]\d+)?)%")
ETA_RE = re.compile(r"ETA\s+(?:(\d{1,2}):)?(\d{1,2}):(\d{2})")


@dataclass
class RunningState:
    percent: float
    eta_seconds: int | None
    line: str
    title: str = ""
    is_playlist: bool = False


@dataclass
class CompletedState:
    title: str
    file_path: str
    mime_type: str
    is_playlist: bool = False


@dataclass
class FailedState:
    message: str


@dataclass
class CanceledState:
    pass


@dataclass
class Session:
    id: str
    url: str
    format_id: str
    merge_format: str | None
    title: str
    thumbnail: str
    duration_seconds: int
    is_playlist: bool
    playlist_title: str
    playlist_count: int
    process: subprocess.Popen | None = None
    cancel_requested: bool = False


class _Gate:
    """Слоты с динамическим лимитом из настроек."""

    def __init__(self, get_limit):
        self.get_limit = get_limit
        self._cond = threading.Condition()
        self._active = 0

    def acquire(self) -> None:
        with self._cond:
            while self._active >= self.get_limit():
                self._cond.wait()
            self._active += 1

    def release(self) -> None:
        with self._cond:
            self._active -= 1
            self._cond.notify_all()


def parse_percent(line: str) -> float | None:
    m = PERCENT_RE.search(line)
    return float(m.group(1).replace(",", ".")) / 100.0 if m else None


def parse_eta_seconds(line: str) -> int | None:
    m = ETA_RE.search(line)
    if not m:
        return None
    h = int(m.group(1)) if m.group(1) else 0
    return h * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def build_args(
    url: str,
    format_id: str,
    output_template: str,
    merge_format: str | None,
    ffmpeg_dir: Path | None = None,
    ph_cookies_path: Path | None = None,
) -> list[str]:
    args = [str(tools.ytdlp_path()), "-f", format_id, "-o", output_template]
    if ffmpeg_dir:
        args += ["--ffmpeg-location", str(ffmpeg_dir)]
    if merge_format and merge_format != NO_CONVERSION:
        if merge_format in AUDIO_TARGETS:
            args += ["-x", "--audio-format", merge_format]
        else:
            args += ["--merge-output-format", merge_format]
    if tools.wanted_impersonate(url):
        args += ["--impersonate", "chrome"]
    if ph_cookies_path:
        args += [
            "--cookies", str(ph_cookies_path),
            "--user-agent", ph_cookies.USER_AGENT,
            "--referer", "https://www.pornhub.com/",
            "--add-header", "Origin: https://www.pornhub.com",
        ]
    args += ["--no-mtime", "--newline", "--no-quiet", "--progress", "--print", "after_move:filepath"]
    args.append(url)
    return args


class DownloadManager:
    def __init__(self, settings_store, storage: Storage, tasks: Tasks, history: History, lang: str = "ru"):
        self.settings = settings_store
        self.storage = storage
        self.tasks = tasks
        self.history = history
        self.lang = lang
        self._gate = _Gate(lambda: self.settings.parallel_downloads)
        self._lock = threading.RLock()
        self._sessions: dict[str, Session] = {}
        self._states: dict[str, object] = {}
        self.on_change = None  # callable(task_id, state)

    # -- API ---------------------------------------------------------------
    def state(self, task_id: str):
        with self._lock:
            return self._states.get(task_id)

    def running_ids(self) -> list[str]:
        with self._lock:
            return [tid for tid, s in self._states.items() if isinstance(s, RunningState)]

    def start(
        self,
        url: str,
        format_id: str,
        merge_format: str | None = None,
        title: str = "",
        thumbnail: str = "",
        duration_seconds: int = 0,
        is_playlist: bool = False,
        playlist_title: str = "",
        playlist_count: int = 0,
    ) -> str:
        task_id = uuid.uuid4().hex
        session = Session(
            task_id, url.strip(), format_id, merge_format, title, thumbnail,
            duration_seconds, is_playlist, playlist_title, playlist_count,
        )
        with self._lock:
            self._sessions[task_id] = session
        self.tasks.add(
            DownloadTask(
                id=task_id, title=title, url=url, format_id=format_id,
                conversion=merge_format or "", thumbnail=thumbnail,
                duration_seconds=duration_seconds, status="running",
                percent=0, message="", updated_at=_now_ms(),
                is_playlist=is_playlist, playlist_title=playlist_title,
                playlist_count=playlist_count,
            )
        )
        self._notify(task_id, RunningState(0.0, None, i18n.tr("download_preparing", self.lang), title))
        threading.Thread(target=self._run_wrapper, args=(session,), daemon=True).start()
        return task_id

    def cancel(self, task_id: str) -> None:
        session = self._sessions.get(task_id)
        if not session:
            return
        session.cancel_requested = True
        if session.process and session.process.poll() is None:
            session.process.kill()

    # -- внутренности ------------------------------------------------------
    def _notify(self, task_id: str, state) -> None:
        with self._lock:
            self._states[task_id] = state
        if self.on_change:
            self.on_change(task_id, state)

    def _run_wrapper(self, session: Session) -> None:
        self._gate.acquire()
        try:
            self._run(session)
        finally:
            self._gate.release()

    def _run(self, session: Session) -> None:
        task_id = session.id
        temp_dir = self.storage.temp_dir(task_id)
        ffmpeg_dir = tools.bin_dir() if tools.check_ffmpeg() else None
        ph_path = ph_cookies.cookies_file() if ph_cookies.is_pornhub(session.url) else None
        args = build_args(
            session.url, session.format_id, str(temp_dir / "%(title)s.%(ext)s"),
            session.merge_format, ffmpeg_dir, ph_path,
        )

        try:
            process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, encoding="utf-8", errors="replace",
                creationflags=0x08000000 if _WINDOWS else 0,
            )
        except Exception as e:
            self.tasks.fail(task_id, str(e))
            self._notify(task_id, FailedState(str(e)))
            self._cleanup(session)
            return
        session.process = process

        printed: list[str] = []
        try:
            for raw in process.stdout:
                line = raw.rstrip()
                if "[download]" in line and "%" in line:
                    pct = parse_percent(line)
                    eta = parse_eta_seconds(line)
                    self.tasks.progress(task_id, int((pct or 0.0) * 100))
                    self._notify(task_id, RunningState(pct or 0.0, eta, line, session.title))
                elif line.strip() and not line.startswith("["):
                    printed.append(line.strip())
                if session.cancel_requested:
                    process.kill()
        finally:
            process.wait()

        if session.cancel_requested:
            self.tasks.cancel(task_id)
            self._notify(task_id, CanceledState())
            self._cleanup(session)
            return

        file_paths = [p for p in printed if Path(p).is_file()]
        if not file_paths:
            file_paths = sorted(
                str(f) for f in temp_dir.iterdir()
                if f.is_file() and not f.name.endswith((".part", ".ytdl"))
            )

        saved: list[SavedFile] = []
        for p in file_paths:
            try:
                sf = self.storage.publish(
                    Path(p), session.playlist_title if session.is_playlist else None
                )
                size = Path(sf.path).stat().st_size
                self.history.add(
                    self.history.entry_for(
                        title=sf.title, saved=sf, size_bytes=size,
                        url=session.url, format_id=session.format_id,
                        conversion=session.merge_format or "",
                        thumbnail=session.thumbnail,
                        duration_seconds=session.duration_seconds,
                        is_playlist=session.is_playlist,
                        playlist_title=session.playlist_title,
                    )
                )
                saved.append(sf)
            except OSError:
                continue

        if not saved:
            hint = next((l for l in reversed(printed) if "ERROR" in l.upper()), "") or "yt-dlp не сохранил файл"
            message = download_errors.for_url(session.url, hint, self.lang)
            self.tasks.fail(task_id, message)
            self._notify(task_id, FailedState(message))
        else:
            self.tasks.complete(task_id)
            first = saved[0]
            self._notify(task_id, CompletedState(first.title, first.path, first.mime_type, session.is_playlist))
        self._cleanup(session)

    def _cleanup(self, session: Session) -> None:
        self.storage.clear_temp(session.id)
        with self._lock:
            self._sessions.pop(session.id, None)


def _now_ms() -> int:
    return int(time.time() * 1000)
