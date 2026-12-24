"""Перевод ошибок yt-dlp в понятные фразы. Порт `DownloadErrors.kt`."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from . import i18n

# Сайты, где скачивание запрещено (DRM).
_SITE_RULES = [
    ("kinopoisk.ru", "error_site_kinopoisk"),
    ("hd.kinopoisk.ru", "error_site_kinopoisk"),
    ("okko.tv", "error_site_drm"),
    ("wink.ru", "error_site_drm"),
    ("start.ru", "error_site_drm"),
    ("kion.ru", "error_site_drm"),
    ("premier.one", "error_site_drm"),
    ("more.tv", "error_site_drm"),
    ("netflix.com", "error_site_drm"),
    ("spotify.com", "error_site_drm"),
]

# Как падает yt-dlp, когда VK не отдал список видео.
_VK_PLAYLIST_BREAKAGES = ("string indices must be integers", "'total'", "extract cursor data")


def unsupported_site(url: str, lang: str = "ru") -> str | None:
    host = _host_of(url)
    if not host:
        return None
    for rule_host, key in _SITE_RULES:
        if host == rule_host or host.endswith("." + rule_host):
            return i18n.tr(key, lang)
    return None


def for_url(url: str, raw: str, lang: str = "ru") -> str:
    host = _host_of(url) or ""
    is_pornhub = host == "pornhub.com" or host.endswith(".pornhub.com")
    if is_pornhub and ("403" in raw or "forbidden" in raw.lower()):
        return i18n.tr("error_pornhub_age", lang)
    if _is_vk(host) and any(b in raw.lower() for b in _VK_PLAYLIST_BREAKAGES):
        return i18n.tr("error_vk_playlist", lang)
    return humanize(raw, lang)


def humanize(raw: str, lang: str = "ru") -> str:
    text = clean_up(raw)
    if not text:
        return i18n.tr("error_unknown", lang, "—")
    lower = text.lower()

    if "unsupported url" in lower or "no suitable extractor" in lower or "is not a valid url" in lower:
        return i18n.tr("error_site_unsupported", lang)
    if "drm" in lower or "widevine" in lower:
        return i18n.tr("error_site_drm", lang)
    if "private video" in lower or "this video is private" in lower:
        return i18n.tr("error_private", lang)
    if "not a bot" in lower:
        return i18n.tr("error_youtube_bot", lang)
    if ("age" in lower and ("restrict" in lower or "confirm" in lower)) or "inappropriate for some users" in lower:
        return i18n.tr("error_age", lang)
    if any(k in lower for k in ("sign in", "log in", "login", "cookies", "members-only", "registered users", "account")):
        return i18n.tr("error_login", lang)
    if "not available in your country" in lower or "geo restriction" in lower or "blocked it in your country" in lower or "geo-restricted" in lower:
        return i18n.tr("error_geo", lang)
    if "http error 404" in lower or "does not exist" in lower or "video unavailable" in lower or "is not available" in lower or "has been removed" in lower or "not found" in lower:
        return i18n.tr("error_not_found", lang)
    if "http error 403" in lower:
        return i18n.tr("error_forbidden", lang)
    if "http error 429" in lower or "too many requests" in lower:
        return i18n.tr("error_rate_limit", lang)
    if re.search(r"http error 5\d\d", lower):
        return i18n.tr("error_server", lang)
    if "no space left" in lower or "enospc" in lower:
        return i18n.tr("error_no_space", lang)
    if "requested format is not available" in lower:
        return i18n.tr("error_format", lang)
    if "ffmpeg" in lower or "ffprobe" in lower:
        return i18n.tr("error_ffmpeg", lang)
    if "playlist" in lower and ("empty" in lower or "no videos" in lower):
        return i18n.tr("error_playlist_empty", lang)
    if "live event" in lower or "is live" in lower or "premieres in" in lower:
        return i18n.tr("error_live", lang)
    if any(
        k in lower
        for k in (
            "unable to download webpage",
            "timed out",
            "timeout",
            "connection",
            "name or service not known",
            "ssl",
            "errno",
            "network",
        )
    ):
        return i18n.tr("error_network", lang)
    return i18n.tr("error_unknown", lang, _shorten(text))


def clean_up(raw: str) -> str:
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        return ""
    for l in lines:
        if l.lower().startswith("error:"):
            return l.split(":", 1)[1].strip()
    for l in reversed(lines):
        if not l.lower().startswith("warning"):
            return l.strip()
    return lines[-1].strip()


def _shorten(text: str) -> str:
    cleaned = re.sub(r"^\[[^\]]+\]\s*[^:]{0,64}:\s*", "", text)
    if len(cleaned) <= 180:
        return cleaned
    return cleaned[:177] + "…"


def _host_of(url: str) -> str | None:
    host = urlparse(url.strip()).hostname
    if host:
        return host.lower()
    without = url.strip().split("://", 1)[-1]
    return without.split("/", 1)[0].split(":", 1)[0].lower() or None


def _is_vk(host: str) -> bool:
    return (
        host == "vk.com"
        or host.endswith(".vk.com")
        or host == "vk.ru"
        or host.endswith(".vk.ru")
        or host == "vkvideo.ru"
        or host.endswith(".vkvideo.ru")
    )
