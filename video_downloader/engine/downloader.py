"""Движок загрузки: слоты, очередь, отмена, плейлисты, публикация, история. Порт `DownloadManager.kt`."""

from __future__ import annotations

import re
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from ..core import download_errors, i18n, ph_cookies, rutube_quality, vk_channel
from ..core.playlist_progress import PlaylistItemProgress, PlaylistOutput, PlaylistProgress
from ..core.playlist_resolver import ENTRY_TEMPLATE, parse_lines
from . import tools
from .formats_repo import rutube_playlist_entries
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
    playlist_items: list[PlaylistItemProgress] = field(default_factory=list)
    item_index: int | None = None
    item_count: int = 0
    playlist_title: str = ""
    parallel: bool = False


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
    playlist_folder: str | None = None
    hidden: bool = False
    parent_id: str | None = None
    process: subprocess.Popen | None = None
    cancel_requested: bool = False
    children: list[str] = field(default_factory=list)

    @property
    def folder(self) -> str:
        return self.playlist_folder or self.playlist_title or self.title or "Playlist"

    @property
    def subdir(self) -> str | None:
        if self.playlist_folder:
            return self.playlist_folder
        if self.is_playlist:
            return self.folder
        return None


class _Gate:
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
    format_selector: str,
    output_template: str,
    merge_format: str | None,
    ffmpeg_dir: Path | None = None,
    ph_cookies_path: Path | None = None,
    is_playlist: bool = False,
) -> list[str]:
    args = [str(tools.ytdlp_path()), "-f", format_selector, "-o", output_template]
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
    if is_playlist:
        args += [
            "--print", PlaylistOutput.FILE_TEMPLATE,
            "--print", PlaylistOutput.ITEM_TEMPLATE,
            "--ignore-errors", "--lazy-playlist", "--skip-playlist-after-errors", "5",
        ]
    else:
        args += ["--print", "after_move:filepath"]
    args += ["--no-mtime", "--newline", "--no-quiet", "--progress"]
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
        self.on_change = None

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
        self._register(session)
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
        for child_id in session.children:
            child = self._sessions.get(child_id)
            if child:
                self._kill(child)
        self._kill(session)

    # -- внутренности ------------------------------------------------------
    def _register(self, session: Session) -> None:
        with self._lock:
            self._sessions[session.id] = session

    def _kill(self, session: Session) -> None:
        session.cancel_requested = True
        proc = session.process
        if proc is None or proc.poll() is not None:
            return
        try:
            if _WINDOWS:
                # taskkill /T — убить дерево процессов (yt-dlp + ffmpeg).
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    creationflags=0x08000000,
                )
            else:
                proc.kill()
        except OSError:
            try:
                proc.kill()
            except OSError:
                pass

    def _notify(self, task_id: str, state) -> None:
        with self._lock:
            self._states[task_id] = state
            session = self._sessions.get(task_id)
            hidden = session.hidden if session else False
        if not hidden and self.on_change:
            self.on_change(task_id, state)

    def _run_wrapper(self, session: Session) -> None:
        self._gate.acquire()
        try:
            self._run(session)
        finally:
            self._gate.release()

    def _run(self, session: Session) -> None:
        if session.is_playlist and self.settings.parallel_downloads > 1:
            entries = self._resolve(session)
            if len(entries) > 1:
                self._run_parallel_playlist(session, entries)
                return
        self._run_sequential(session)

    def _resolve(self, session: Session) -> list:
        if ph_cookies.is_pornhub(session.url) or vk_channel.matches(session.url):
            return []
        # RuTube: серии из API (yt-dlp --flat-playlist ломает русские названия).
        entries = rutube_playlist_entries(session.url)
        if entries:
            return entries
        args = ["--flat-playlist", "--ignore-errors", "--no-warnings", "--print", ENTRY_TEMPLATE]
        if tools.wanted_impersonate(session.url):
            args += ["--impersonate", "chrome"]
        args.append(session.url)
        try:
            res = tools.run_ytdlp(args)
        except tools.ToolMissing:
            return []
        return parse_lines(session.url, res.out.splitlines())

    def _run_sequential(self, session: Session) -> None:
        task_id = session.id
        temp_dir = self.storage.temp_dir(task_id)
        if session.is_playlist:
            self.storage.clear_temp(task_id)
        ffmpeg_dir = tools.bin_dir() if tools.check_ffmpeg() else None
        ph_path = ph_cookies.cookies_file() if ph_cookies.is_pornhub(session.url) else None

        effective_url = session.url
        format_selector = f"{session.format_id}/bv*+ba/b" if session.is_playlist else session.format_id
        output_template = str(temp_dir / "%(title)s.%(ext)s")

        # RuTube 4K: ru:<ширина> — берём свежую подписанную ссылку на вариант.
        if session.format_id.startswith("ru:"):
            width = session.format_id[3:]
            stream = None
            if width.isdigit() and rutube_quality.matches(session.url):
                stream = rutube_quality.stream_url(session.url, int(width))
            if stream:
                effective_url = stream
                format_selector = "best"
                output_template = str(temp_dir / f"{self.storage.sanitize(session.title or 'RuTube')}.%(ext)s")
            else:
                format_selector = "bv*+ba/b"

        args = build_args(
            effective_url, format_selector, output_template,
            session.merge_format, ffmpeg_dir, ph_path, is_playlist=session.is_playlist,
        )

        try:
            process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, encoding="utf-8", errors="replace",
                env=tools.ytdlp_env(),
                creationflags=0x08000000 if _WINDOWS else 0,
            )
        except Exception as e:
            self._finish_failed(session, str(e))
            return
        session.process = process

        playlist = PlaylistProgress(session.playlist_count) if session.is_playlist else None
        saved_files: list[SavedFile] = []
        published: set[str] = set()

        try:
            for raw in process.stdout:
                line = raw.rstrip()
                if playlist is not None:
                    playlist.on_line(line)
                    f = PlaylistOutput.parse_file(line)
                    if f is not None and Path(f.path).is_file():
                        try:
                            if f.path not in published:
                                published.add(f.path)
                                saved_files.append(self._publish_one(session, f.path))
                        except OSError:
                            pass
                if "[download]" in line and "%" in line:
                    single_pct = parse_percent(line)
                    eta = parse_eta_seconds(line)
                    pct = (
                        (playlist.overall_percent() / 100.0)
                        if (playlist is not None and playlist.has_data())
                        else (single_pct or 0.0)
                    )
                    self.tasks.progress(task_id, int(pct * 100))
                    self._notify(task_id, self._running_state(session, playlist, pct, eta, line))
                if session.cancel_requested:
                    process.kill()
        finally:
            process.wait()

        if session.cancel_requested:
            self.tasks.cancel(task_id)
            self._notify(task_id, CanceledState())
            self._cleanup(session)
            return

        if not saved_files:
            for f in sorted(temp_dir.iterdir()):
                if f.is_file() and not f.name.endswith((".part", ".ytdl")):
                    try:
                        saved_files.append(self._publish_one(session, str(f)))
                    except OSError:
                        pass

        if not saved_files:
            self._finish_failed(session, "yt-dlp не сохранил файл")
            return

        self.tasks.complete(task_id)
        if session.is_playlist:
            self._notify(task_id, CompletedState(session.folder, str(self.storage.dest_dir() / self.storage.sanitize_dir(session.folder)), "", True))
        else:
            first = saved_files[0]
            self._notify(task_id, CompletedState(first.title, first.path, first.mime_type, False))
        self._cleanup(session)

    def _run_parallel_playlist(self, session: Session, entries: list) -> None:
        task_id = session.id
        self.storage.clear_temp(task_id)
        self._publish_playlist(session, entries, "")

        child_states: dict[int, object] = {}
        lock = threading.Lock()

        # Регистрируем детей заранее, чтобы cancel() видел их всех.
        child_sessions: list[Session] = []
        for index, entry in enumerate(entries):
            child = Session(
                id=f"{task_id}#{index}", url=entry.url, format_id=session.format_id,
                merge_format=session.merge_format, title=entry.title,
                thumbnail=session.thumbnail, duration_seconds=session.duration_seconds,
                is_playlist=False, playlist_title=session.playlist_title,
                playlist_count=0, playlist_folder=session.folder, hidden=True, parent_id=task_id,
            )
            self._register(child)
            session.children.append(child.id)
            child_sessions.append(child)

        def run_child(index: int, child: Session) -> None:
            self._run_sequential(child)
            with lock:
                child_states[index] = self._states.get(child.id)

        threads = [threading.Thread(target=run_child, args=(i, c), daemon=True) for i, c in enumerate(child_sessions)]
        for t in threads:
            t.start()
        while any(t.is_alive() for t in threads):
            self._publish_playlist(session, entries, "")
            time.sleep(0.4)
        for t in threads:
            t.join()

        saved = 0
        first_path = ""
        last_error = ""
        for index in range(len(entries)):
            st = child_states.get(index)
            if isinstance(st, CompletedState):
                saved += 1
                if not first_path:
                    first_path = st.file_path
            elif isinstance(st, FailedState) and not last_error:
                last_error = st.message

        if session.cancel_requested:
            self.tasks.cancel(task_id)
            self._notify(task_id, CanceledState())
        elif saved == 0:
            self._finish_failed(session, last_error or "yt-dlp не сохранил файл")
        else:
            self.tasks.complete(task_id)
            self._notify(task_id, CompletedState(session.folder, str(self.storage.dest_dir() / self.storage.sanitize_dir(session.folder)), "", True))
        for child_id in session.children:
            with self._lock:
                self._sessions.pop(child_id, None)
        self._cleanup(session)

    def _publish_playlist(self, session: Session, entries: list, line: str) -> None:
        items: list[PlaylistItemProgress] = []
        for index, entry in enumerate(entries):
            st = self.state(f"{session.id}#{index}")
            percent = 0
            done = False
            failed = False
            if isinstance(st, RunningState):
                percent = int(st.percent * 100)
            elif isinstance(st, CompletedState):
                percent = 100
                done = True
            elif isinstance(st, (FailedState, CanceledState)):
                failed = True
            items.append(PlaylistItemProgress(index=index + 1, title=entry.title, percent=percent, done=done, failed=failed))
        overall = int(sum(i.percent for i in items) / len(items) + 0.5) if items else 0
        self.tasks.progress(session.id, overall)
        self._notify(
            session.id,
            RunningState(
                percent=overall / 100.0, eta_seconds=None,
                line=line or i18n.tr("playlist_parallel_running", self.lang, sum(1 for i in items if i.percent > 0 and not i.done), len(items)),
                title=session.title, is_playlist=True, playlist_items=items,
                item_count=len(items), playlist_title=session.folder, parallel=True,
            ),
        )

    def _running_state(self, session: Session, playlist, percent, eta, line):
        return RunningState(
            percent=percent, eta_seconds=eta, line=line, title=session.title,
            is_playlist=session.is_playlist,
            playlist_items=playlist.snapshot() if playlist else [],
            item_index=playlist.current_index() if playlist else None,
            item_count=playlist.total_count() if playlist else 0,
            playlist_title=session.folder if session.is_playlist else "",
        )

    def _publish_one(self, session: Session, path: str) -> SavedFile:
        sf = self.storage.publish(Path(path), session.subdir)
        size = Path(sf.path).stat().st_size
        is_pl = session.is_playlist or session.playlist_folder is not None
        self.history.add(
            self.history.entry_for(
                title=sf.title, saved=sf, size_bytes=size, url=session.url,
                format_id=session.format_id, conversion=session.merge_format or "",
                thumbnail=session.thumbnail, duration_seconds=session.duration_seconds,
                is_playlist=is_pl, playlist_title=session.folder if is_pl else "",
            )
        )
        return sf

    def _finish_failed(self, session: Session, message: str) -> None:
        self.tasks.fail(session.id, message)
        self._notify(session.id, FailedState(message))
        self._cleanup(session)

    def _cleanup(self, session: Session) -> None:
        self.storage.clear_temp(session.id)
        with self._lock:
            self._sessions.pop(session.id, None)


def _now_ms() -> int:
    return int(time.time() * 1000)
