"""Запуск нативных yt-dlp/ffmpeg и проверка версий. Порт `YtDlp.kt` + `FfmpegRuntime` (десктопный аналог)."""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from ..core import paths

_WINDOWS = sys.platform == "win32"


def _exe(name: str) -> str:
    return name + ".exe" if _WINDOWS else name


YTDLP_NAME = _exe("yt-dlp")
FFMPEG_NAME = _exe("ffmpeg")
FFPROBE_NAME = _exe("ffprobe")


def bin_dir() -> Path:
    return paths.bin_dir()


def ytdlp_path() -> Path:
    return bin_dir() / YTDLP_NAME


def ffmpeg_path() -> Path:
    return bin_dir() / FFMPEG_NAME


def ffprobe_path() -> Path:
    return bin_dir() / FFPROBE_NAME


def ensure_bin_dir() -> Path:
    d = bin_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d


def _first_line(exe: Path, *args: str) -> str | None:
    """Запускает exe и возвращает первую строку stdout (без ошибок — None)."""
    try:
        out = subprocess.run(
            [str(exe), *args],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if _WINDOWS else 0,  # CREATE_NO_WINDOW
        )
        if out.returncode == 0:
            lines = out.stdout.strip().splitlines()
            if lines:
                return lines[0].strip()
    except Exception:
        pass
    return None


def get_ytdlp_local_version() -> str | None:
    p = ytdlp_path()
    if not p.exists():
        return None
    return _first_line(p, "--version")


def get_ffmpeg_local_version() -> str | None:
    p = ffmpeg_path()
    if not p.exists():
        return None
    first = _first_line(p, "-version")
    if not first:
        return None
    m = re.search(r"version\s+(\S+)", first)
    return m.group(1) if m else first


def check_ffmpeg() -> bool:
    return ffmpeg_path().exists()


def wanted_impersonate(url: str) -> bool:
    """Нужна ли браузерная имперсонация для этой ссылки. Порт `CurlImpersonate.wantedFor`."""
    host = (urlparse(url.strip()).hostname or "").lower()
    return (
        host.endswith("youtube.com")
        or host.endswith("youtu.be")
        or host.endswith("pornhub.com")
        or host.endswith("phncdn.com")
    )


def compare_versions(left: str, right: str) -> int:
    """Сравнение версий «9.0.2» / «2026.10.26»: >0 если left новее."""
    a = [int(x) for x in re.split(r"[.\-+]", left) if x.isdigit()]
    b = [int(x) for x in re.split(r"[.\-+]", right) if x.isdigit()]
    for i in range(max(len(a), len(b))):
        diff = (a[i] if i < len(a) else 0) - (b[i] if i < len(b) else 0)
        if diff != 0:
            return diff
    return 0


class ToolMissing(Exception):
    """yt-dlp (или ffmpeg) не установлен."""


@dataclass
class ProcResult:
    returncode: int
    out: str
    err: str


def run_ytdlp(args: list[str], timeout: int = 180) -> ProcResult:
    """Запускает yt-dlp и возвращает код/вывод. Бросает ToolMissing, если бинаря нет."""
    exe = ytdlp_path()
    if not exe.exists():
        raise ToolMissing("yt-dlp")
    proc = subprocess.run(
        [str(exe), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
        creationflags=0x08000000 if _WINDOWS else 0,  # CREATE_NO_WINDOW
    )
    return ProcResult(proc.returncode, proc.stdout, proc.stderr)
