"""Разбор JSON от `yt-dlp -J` в список RawFormat. Порт `FormatsJson.kt`."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .models import RawFormat

_PLAYLIST_TYPES = ("playlist", "multi_video")


@dataclass
class Parsed:
    title: str
    formats: list[RawFormat]
    thumbnail: str = ""
    duration_seconds: int = 0
    playlist_title: str = ""
    playlist_count: int = 0
    is_playlist: bool = False
    entry_urls: list[str] = field(default_factory=list)


def parse(raw: str) -> Parsed:
    # Перед JSON бывают предупреждения — начинаем с первой фигурной скобки.
    start = raw.find("{")
    body = raw if start < 0 else raw[start:]
    root = json.loads(body)
    if root.get("_type") in _PLAYLIST_TYPES:
        return _parse_playlist(root)
    title = root.get("title") or "Unknown Title"
    thumbnail = root.get("thumbnail") or ""
    duration = root.get("duration") or 0
    array = root.get("formats")
    if not array:
        return Parsed(title, [], thumbnail, duration)
    return Parsed(title, _formats_from(array), thumbnail, duration)


def _parse_playlist(root: dict) -> Parsed:
    entries = root.get("entries") or []
    count = root.get("playlist_count") or len(entries)
    title = root.get("title") or ""

    formats: list[RawFormat] = []
    thumbnail = ""
    duration = 0
    entry_urls: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        url = entry.get("webpage_url") or entry.get("url") or ""
        if isinstance(url, str) and url.startswith("http") and url not in entry_urls:
            entry_urls.append(url)
        entry_formats = entry.get("formats")
        if not formats and entry_formats:
            formats = _formats_from(entry_formats)
            thumbnail = entry.get("thumbnail") or ""
            duration = entry.get("duration") or 0

    return Parsed(
        title=title or "Playlist",
        formats=formats,
        thumbnail=thumbnail,
        duration_seconds=duration,
        playlist_title=title,
        playlist_count=int(count),
        is_playlist=True,
        entry_urls=entry_urls,
    )


def _formats_from(array: list) -> list[RawFormat]:
    out: list[RawFormat] = []
    for o in array:
        if not isinstance(o, dict):
            continue
        out.append(
            RawFormat(
                format_id=_str(o, "format_id"),
                ext=_str(o, "ext"),
                vcodec=_str(o, "vcodec"),
                acodec=_str(o, "acodec"),
                filesize=_int(o, "filesize"),
                filesize_approx=_int(o, "filesize_approx"),
                width=_int(o, "width"),
                height=_int(o, "height"),
                tbr=_float(o, "tbr"),
                fps=_float(o, "fps"),
                dynamic_range=_str(o, "dynamic_range"),
                format_note=_str(o, "format_note"),
                language=_str(o, "language"),
            )
        )
    return out


def _str(o: dict, key: str) -> str | None:
    v = o.get(key)
    return v if isinstance(v, str) and v else None


def _int(o: dict, key: str) -> int | None:
    v = o.get(key)
    if v is None:
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _float(o: dict, key: str) -> float | None:
    v = o.get(key)
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
