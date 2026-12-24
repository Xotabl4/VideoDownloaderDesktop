"""Пути приложения (данные, кэш, конфиг, бинарники)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "VideoDownloader"


def _is_windows() -> bool:
    return sys.platform == "win32"


def data_dir() -> Path:
    """Каталог данных: конфиг, история, задачи, бинарники инструментов."""
    if _is_windows():
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    return Path.home() / ".local" / "share" / "videodownloader"


def cache_dir() -> Path:
    """Кэш: временные загрузки, миниатюры."""
    if _is_windows():
        base = os.environ.get("LOCALAPPDATA") or data_dir()
        return Path(base) / APP_NAME / "cache"
    return Path.home() / ".cache" / "videodownloader"


def config_file() -> Path:
    return data_dir() / "config.json"


def bin_dir() -> Path:
    """Каталог с yt-dlp и ffmpeg/ffprobe (нативные бинарники под текущую ОС)."""
    return data_dir() / "bin"


def downloads_dir() -> Path:
    """Системная папка «Загрузки»."""
    return Path.home() / "Downloads"


def portable_downloads_dir() -> Path:
    """Папка рядом с программой (portable): по умолчанию для сохранения."""
    if getattr(sys, "frozen", False):
        root = Path(sys.executable).parent
    else:
        root = Path(__file__).resolve().parent.parent.parent
    return root / "Downloads"
