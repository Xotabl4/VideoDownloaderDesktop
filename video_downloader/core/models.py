"""Модели данных форматов. Порт `FormatsModels.kt`."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class RawFormat:
    """Формат из `yt-dlp -J` до обработки. Поля совпадают с ключами JSON."""

    format_id: str | None = None
    ext: str | None = None
    vcodec: str | None = None
    acodec: str | None = None
    filesize: int | None = None
    filesize_approx: int | None = None
    width: int | None = None
    height: int | None = None
    tbr: float | None = None
    fps: float | None = None
    dynamic_range: str | None = None
    format_note: str | None = None
    language: str | None = None


@dataclass
class FormatItem:
    """Формат, готовый к показу в списке."""

    format_id: str | None
    short_desc: str
    tooltip: str
    ext: str
    width: int
    height: int
    tbr: float
    has_video: bool
    has_audio: bool
    download_id: str
    raw_filesize: int
    vcodec_short: str
    acodec_short: str
    fps: float = 0.0
    dynamic_range: str = ""
    language: str = ""


@dataclass
class Formats:
    """Результат разбора: категории форматов и данные для карточки в библиотеке."""

    title: str
    video_audio: list[FormatItem] = field(default_factory=list)
    video_only: list[FormatItem] = field(default_factory=list)
    audio_only: list[FormatItem] = field(default_factory=list)
    thumbnail: str = ""
    duration_seconds: int = 0
    playlist_title: str = ""
    playlist_count: int = 0
    is_playlist: bool = False
