"""Cookies для снятия возрастной проверки PornHub. Порт `PhCookies.kt`."""

from __future__ import annotations

from pathlib import Path

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

_COOKIES_CONTENT = (
    "# Netscape HTTP Cookie File\n"
    "# Created by Video Downloader for PornHub age-gate\n"
    ".pornhub.com\tTRUE\t/\tTRUE\t0\tage_verified\t1\n"
    ".pornhub.com\tTRUE\t/\tTRUE\t0\taccessAgeDisclaimerPH\t1\n"
    ".pornhub.com\tTRUE\t/\tTRUE\t0\tplatform\tpc\n"
)


def cookies_file(cache_dir: Path | None = None) -> Path:
    from ..core import paths

    base = cache_dir or paths.cache_dir()
    file = Path(base) / "cookies-pornhub.txt"
    if not file.exists() or file.stat().st_size == 0:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(_COOKIES_CONTENT, encoding="utf-8")
    return file


def is_pornhub(url: str) -> bool:
    return "pornhub.com" in url.lower()
