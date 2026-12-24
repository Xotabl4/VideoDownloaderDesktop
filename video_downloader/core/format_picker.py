"""Выбор формата: сначала контейнер, потом качество. Порт `FormatPicker.kt`."""

from __future__ import annotations

from enum import Enum

from .formats_parser import fps_label, resolution_label, size_label
from .models import FormatItem


class Kind(Enum):
    VIDEO_AUDIO = "video_audio"
    VIDEO_ONLY = "video_only"
    AUDIO_ONLY = "audio_only"


BEST_VIDEO_AUDIO = "bestvideo*+bestaudio/best"

CONTAINER_ORDER = ["mp4", "webm", "mkv", "m4a", "opus", "mp3", "wav", "flac"]


def containers(items: list[FormatItem]) -> list[str]:
    seen: list[str] = []
    for it in items:
        if it.ext not in seen:
            seen.append(it.ext)
    return sorted(seen, key=lambda e: (_order(e), e))


def with_container(items: list[FormatItem], container: str | None) -> list[FormatItem]:
    if not container:
        return items
    return [it for it in items if it.ext == container]


def sorted_by_quality(items: list[FormatItem]) -> list[FormatItem]:
    return sorted(items, key=lambda it: (it.height, it.tbr), reverse=True)


def best(items: list[FormatItem]) -> FormatItem | None:
    return sorted_by_quality(items)[0] if items else None


def quality_label(item: FormatItem, video_label: str = "Видео", audio_label: str = "Аудио") -> str:
    if item.has_video and (item.width > 0 or item.height > 0):
        return resolution_label(item.width, item.height)
    if item.has_video:
        return video_label
    if item.tbr > 0:
        return f"{int(item.tbr)}k"
    return audio_label


def quality_title(item: FormatItem, video_label: str = "Видео", audio_label: str = "Аудио") -> str:
    extras = [x for x in (fps_label(item.fps), item.dynamic_range or None) if x]
    base = quality_label(item, video_label, audio_label)
    return base if not extras else f"{base} {' '.join(extras)}"


def badge(item: FormatItem) -> str | None:
    if not item.has_video:
        return None
    return {
        "2160p 4K": "4K",
        "1440p HD": "2K",
        "1080p HD": "FHD",
        "720p": "HD",
        "480p": "SD",
    }.get(resolution_label(item.width, item.height))


def detail(item: FormatItem) -> str:
    fps = fps_label(item.fps)
    parts = [
        x
        for x in (
            item.ext,
            f"V: {item.vcodec_short} / A: {item.acodec_short}",
            fps,
            item.dynamic_range or None,
            item.language or None,
            f"{int(item.tbr)}k",
            size_label(item.raw_filesize),
        )
        if x
    ]
    return " · ".join(parts)


def audio_detail(item: FormatItem) -> str:
    language = f" · {item.language}" if item.language else ""
    return f"A: {item.acodec_short}{language} · {size_label(item.raw_filesize)}"


def merged_id(video: FormatItem, audio: FormatItem | None) -> str:
    if audio is not None:
        return f"{video.download_id}+{audio.download_id}"
    return f"{video.download_id}+bestaudio/best"


def id_for(
    kind: Kind,
    combined: FormatItem | None,
    video: FormatItem | None,
    audio: FormatItem | None,
) -> str | None:
    if kind == Kind.VIDEO_AUDIO:
        if combined is not None:
            return combined.download_id
        return merged_id(video, audio) if video is not None else None
    if kind == Kind.VIDEO_ONLY:
        return merged_id(video, audio) if video is not None else None
    if kind == Kind.AUDIO_ONLY:
        return audio.download_id if audio is not None else None
    return None


def expected_bytes(parts: list[FormatItem | None]) -> int:
    total = 0
    any_ = False
    for p in parts:
        if p is None:
            continue
        if p.raw_filesize <= 0:
            return 0
        total += p.raw_filesize
        any_ = True
    return total if any_ else 0


def bytes_for(
    kind: Kind,
    combined: FormatItem | None,
    video: FormatItem | None,
    audio: FormatItem | None,
) -> int:
    if kind == Kind.VIDEO_AUDIO:
        return combined.raw_filesize if combined is not None else 0
    if kind == Kind.VIDEO_ONLY:
        return expected_bytes([video, audio])
    if kind == Kind.AUDIO_ONLY:
        return audio.raw_filesize if audio is not None else 0
    return 0


def _order(ext: str) -> int:
    try:
        return CONTAINER_ORDER.index(ext)
    except ValueError:
        return len(CONTAINER_ORDER)
