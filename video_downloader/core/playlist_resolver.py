"""Список серий плейлиста через yt-dlp --flat-playlist --print. Порт `PlaylistResolver.kt`."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

ENTRY_PREFIX = "@@entry\t"
ENTRY_TEMPLATE = "@@entry\t%(url)s\t%(webpage_url|)s\t%(title)s"


@dataclass
class PlaylistEntry:
    url: str
    title: str


def parse_lines(base_url: str, lines: list[str]) -> list[PlaylistEntry]:
    result: dict[str, PlaylistEntry] = {}
    for line in lines:
        if not line.startswith(ENTRY_PREFIX):
            continue
        parts = line[len(ENTRY_PREFIX):].split("\t", 2)
        if len(parts) < 3:
            continue
        url = entry_url(base_url, parts[0], parts[1])
        if url is None:
            continue
        result.setdefault(url, PlaylistEntry(url, parts[2].strip()))
    return list(result.values())


def entry_url(base_url: str, raw_url: str, webpage_url: str) -> str | None:
    w = webpage_url.strip()
    if w.startswith("http"):
        return w
    direct = raw_url.strip()
    if not direct or direct == "NA":
        return None
    if direct.startswith("http"):
        return direct
    host = (urlparse(base_url).hostname or "").rsplit("@", 1)[-1]
    if host.endswith("rutube.ru"):
        return f"https://rutube.ru/video/{direct}/"
    if host.endswith("youtube.com") or host.endswith("youtu.be"):
        return f"https://www.youtube.com/watch?v={direct}"
    if direct.startswith("/") and host:
        return f"https://{host}{direct}"
    return None
