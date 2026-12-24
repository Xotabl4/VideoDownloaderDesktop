"""Р¤РѕСЂРјР°С‚С‹ РїРѕ СЃСЃС‹Р»РєРµ: `yt-dlp -J`, СЂР°Р·Р±РѕСЂ JSON, РєР°С‚РµРіРѕСЂРёР·Р°С†РёСЏ, РІРµС‚РєРё RuTube/VK/PornHub.
РџРѕСЂС‚ `FormatsRepository.kt` (Р±РµР· Android-РєРѕРЅС‚РµРєСЃС‚Р° Рё WebView-С…Р°СЂРІРµСЃС‚РµСЂР°)."""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from ..core import download_errors, formats_json, formats_parser, i18n, ph_cookies, rutube_quality, vk_channel, vk_playlist
from ..core.models import Formats
from ..core.playlist_resolver import PlaylistEntry
from . import tools

RUTUBE_PLAYLIST_REGEX = re.compile(r"rutube\.ru/plst/(\d+)")

_YTDLP_MISSING = {
    "ru": "yt-dlp РЅРµ СѓСЃС‚Р°РЅРѕРІР»РµРЅ вЂ” СѓСЃС‚Р°РЅРѕРІРёС‚Рµ РµРіРѕ РІ РЅР°СЃС‚СЂРѕР№РєР°С…",
    "en": "yt-dlp is not installed вЂ” install it in Settings",
}


class FetchError(Exception):
    """РћС€РёР±РєР° РїРѕР»СѓС‡РµРЅРёСЏ С„РѕСЂРјР°С‚РѕРІ СЃ СѓР¶Рµ Р»РѕРєР°Р»РёР·РѕРІР°РЅРЅС‹Рј С‚РµРєСЃС‚РѕРј."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def fetch(url: str, lang: str = "ru", cache_dir: Path | None = None) -> Formats:
    # DRM вЂ” СЃСЂР°Р·Сѓ РѕР±СЉСЏСЃРЅСЏРµРј.
    unsupported = download_errors.unsupported_site(url, lang)
    if unsupported:
        raise FetchError(unsupported)

    # PornHub: --impersonate (WebView РЅРµ РЅСѓР¶РµРЅ).
    if ph_cookies.is_pornhub(url):
        try:
            parsed = _fetch_single(url, lang, cache_dir)
        except FetchError:
            raise FetchError(i18n.tr("error_pornhub_stream", lang))
        if not parsed.formats:
            raise FetchError(i18n.tr("error_pornhub_stream", lang))
        return formats_parser.build(
            title=parsed.title or "PornHub",
            raw=parsed.formats,
            thumbnail=parsed.thumbnail,
            duration_seconds=parsed.duration_seconds,
        )

    # РљР°РЅР°Р» VK С†РµР»РёРєРѕРј РЅРµ РєР°С‡Р°РµРј.
    if vk_channel.matches(url):
        raise FetchError(i18n.tr("error_vk_channel", lang))

    # RuTube: РІРµР±-API РѕС‚РґР°С‘С‚ 1440p/2160p, yt-dlp вЂ” С‚РѕР»СЊРєРѕ 1080p.
    if rutube_quality.matches(url):
        hq = _try_rutube(url)
        if hq is not None:
            return hq

    # РћСЃРЅРѕРІРЅРѕР№ РїСѓС‚СЊ: -J --flat-playlist.
    args = ["-J", "--flat-playlist", "--playlist-end", "5", "--ignore-errors"]
    args += _network_args(url, cache_dir)
    args.append(url)

    try:
        res = tools.run_ytdlp(args)
    except tools.ToolMissing:
        raise FetchError(_YTDLP_MISSING.get(lang, _YTDLP_MISSING["ru"]))

    # JSON РїСЂРёС…РѕРґРёС‚ Рё РїСЂРё РЅРµРЅСѓР»РµРІРѕРј РєРѕРґРµ вЂ” СЃРјРѕС‚СЂРёРј РЅР° СЃРѕРґРµСЂР¶РёРјРѕРµ.
    try:
        parsed = formats_json.parse(res.out)
    except Exception:
        raw = res.err or res.out or ""
        raise FetchError(_vk_blocked(url, lang) or download_errors.for_url(url, raw, lang))

    rutube_meta = rutube_playlist_meta(url) if parsed.is_playlist else None
    playlist_title = (rutube_meta.title if rutube_meta and rutube_meta.title else parsed.playlist_title)
    playlist_count = (rutube_meta.count if rutube_meta and rutube_meta.count > 0 else parsed.playlist_count)

    # VK: РЅР°Р·РІР°РЅРёРµ/СЃС‡С‘С‚С‡РёРє РёР· al_video.php.
    if parsed.is_playlist and not playlist_title and vk_playlist.matches(url):
        info = vk_playlist.fetch(url)
        if isinstance(info, vk_playlist.Ok):
            playlist_title = _vk_folder(lang, info)
            if info.total > 0:
                playlist_count = info.total
        elif isinstance(info, vk_playlist.Blocked):
            raise FetchError(i18n.tr("error_vk_blocked", lang))
        elif isinstance(info, vk_playlist.LoginRequired):
            raise FetchError(i18n.tr("error_vk_login", lang))

    # Р¤РѕСЂРјР°С‚С‹ РїР»РµР№Р»РёСЃС‚Р° вЂ” Сѓ РїРµСЂРІРѕРіРѕ РґРѕСЃС‚СѓРїРЅРѕРіРѕ СЂРѕР»РёРєР°.
    raw_formats = parsed.formats
    thumbnail = parsed.thumbnail
    duration = parsed.duration_seconds
    if parsed.is_playlist and not raw_formats:
        for entry_url in parsed.entry_urls:
            try:
                single = _fetch_single(entry_url, lang, cache_dir)
            except FetchError:
                continue
            if single.formats:
                raw_formats = single.formats
                thumbnail = single.thumbnail
                duration = single.duration_seconds
                break
        if not raw_formats:
            raise FetchError(i18n.tr("error_playlist_empty", lang))

    result = formats_parser.build(
        title=playlist_title if (parsed.is_playlist and playlist_title) else parsed.title,
        raw=raw_formats,
        thumbnail=thumbnail,
        duration_seconds=duration,
        playlist_title=playlist_title,
        playlist_count=playlist_count,
        is_playlist=parsed.is_playlist,
    )

    # RuTube-РїР»РµР№Р»РёСЃС‚: РєР°С‡РµСЃС‚РІР° РїРµСЂРІС‹С… СЃРµСЂРёР№ С‡РµСЂРµР· РІРµР±-API.
    if rutube_meta and rutube_meta.video_urls:
        sampled = [s for s in (_try_rutube(u) for u in rutube_meta.video_urls) if s is not None]
        hq_items: list = []
        seen_widths: set[int] = set()
        for s in sampled:
            for it in s.video_audio:
                if it.width not in seen_widths:
                    seen_widths.add(it.width)
                    hq_items.append(it)
        hq_items.sort(key=lambda it: it.width, reverse=True)
        if hq_items:
            return Formats(
                title=result.title,
                video_audio=hq_items,
                thumbnail=result.thumbnail,
                duration_seconds=result.duration_seconds,
                playlist_title=result.playlist_title,
                playlist_count=result.playlist_count,
                is_playlist=result.is_playlist,
            )
    return result


def _network_args(url: str, cache_dir: Path | None) -> list[str]:
    args: list[str] = []
    if tools.wanted_impersonate(url):
        args += ["--impersonate", "chrome"]
    if ph_cookies.is_pornhub(url):
        args += [
            "--cookies",
            str(ph_cookies.cookies_file(cache_dir)),
            "--user-agent",
            ph_cookies.USER_AGENT,
            "--referer",
            "https://www.pornhub.com/",
            "--add-header",
            "Origin: https://www.pornhub.com",
        ]
    return args


def _fetch_single(url: str, lang: str, cache_dir: Path | None) -> formats_json.Parsed:
    args = ["-J"]
    args += _network_args(url, cache_dir)
    args.append(url)
    try:
        res = tools.run_ytdlp(args)
    except tools.ToolMissing:
        raise FetchError(_YTDLP_MISSING.get(lang, _YTDLP_MISSING["ru"]))
    try:
        return formats_json.parse(res.out)
    except Exception:
        raw = res.err or res.out or ""
        raise FetchError(download_errors.for_url(url, raw, lang))


def _try_rutube(url: str) -> Formats | None:
    try:
        return rutube_quality.formats(url)
    except Exception:
        return None


def _vk_folder(lang: str, info: vk_playlist.Ok) -> str:
    if not info.owner:
        return i18n.tr("vk_playlist_folder", lang, info.section_id)
    return i18n.tr("vk_playlist_folder_owner", lang, info.owner, info.section_id)


def _vk_blocked(url: str, lang: str) -> str | None:
    if not vk_playlist.matches(url):
        return None
    info = vk_playlist.fetch(url)
    if isinstance(info, vk_playlist.Blocked):
        return i18n.tr("error_vk_blocked", lang)
    if isinstance(info, vk_playlist.LoginRequired):
        return i18n.tr("error_vk_login", lang)
    return None


@dataclass
class _RuPlaylistMeta:
    title: str
    count: int
    video_urls: list[str]


def rutube_playlist_meta(url: str) -> _RuPlaylistMeta | None:
    m = RUTUBE_PLAYLIST_REGEX.search(url)
    if not m:
        return None
    pid = m.group(1)
    meta_body = _http_text(f"https://rutube.ru/api/playlist/custom/{pid}/")
    if meta_body is None:
        return None
    try:
        meta = json.loads(meta_body)
        title = (meta.get("title") or "").strip()
        count = int(meta.get("videos_count") or 0)
    except Exception:
        return None

    video_urls: list[str] = []
    try:
        body = _http_text(f"https://rutube.ru/api/playlist/custom/{pid}/videos/?limit=3&offset=0")
        if body:
            j = json.loads(body)
            items = j.get("results") if isinstance(j, dict) else j
            if isinstance(items, list):
                for it in items:
                    u = it.get("video_url") if isinstance(it, dict) else None
                    if isinstance(u, str) and u.startswith("http"):
                        video_urls.append(u)
    except Exception:
        pass
    return _RuPlaylistMeta(title, count, video_urls)


def _http_text(url: str) -> str | None:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read().decode("utf-8")
    except Exception:
        return None

def rutube_playlist_entries(url: str) -> list[PlaylistEntry]:
    """Серии RuTube-плейлиста из API (корректные UTF-8 названия)."""
    m = RUTUBE_PLAYLIST_REGEX.search(url)
    if not m:
        return []
    pid = m.group(1)
    entries: list[PlaylistEntry] = []
    offset = 0
    limit = 50
    while True:
        body = _http_text(f"https://rutube.ru/api/playlist/custom/{pid}/videos/?limit={limit}&offset={offset}")
        if body is None:
            break
        try:
            j = json.loads(body)
        except Exception:
            break
        items = j.get("results") if isinstance(j, dict) else j
        if not isinstance(items, list) or not items:
            break
        for it in items:
            if not isinstance(it, dict):
                continue
            u = it.get("video_url")
            t = it.get("title")
            if isinstance(u, str) and u.startswith("http") and isinstance(t, str) and t.strip():
                entries.append(PlaylistEntry(u, t.strip()))
        if not j.get("has_next", False):
            break
        offset += len(items)
    return entries