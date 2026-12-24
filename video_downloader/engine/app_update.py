"""Проверка обновлений приложения через GitHub Releases. Порт `AppUpdate.kt`."""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass

from .. import __version__
from ..core import links

_TIMEOUT = 10


@dataclass
class UpToDate:
    pass


@dataclass
class NoReleases:
    pass


@dataclass
class Available:
    version: str
    page_url: str


@dataclass
class Failed:
    message: str


def check() -> UpToDate | NoReleases | Available | Failed:
    try:
        data = _http_json(links.LATEST_RELEASE_API)
    except Exception as e:  # noqa: BLE001
        return Failed(str(e) or "network")
    tag = str(data.get("tag_name") or "").strip().removeprefix("v")
    if not tag:
        return NoReleases()
    page = data.get("html_url") or links.RELEASES
    return Available(tag, page) if is_newer(tag, __version__) else UpToDate()


def is_newer(remote: str, current: str) -> bool:
    a = _parts(remote)
    b = _parts(current)
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else 0
        y = b[i] if i < len(b) else 0
        if x != y:
            return x > y
    return False


def _parts(v: str) -> list[int]:
    return [int(x) for x in re.split(r"[.\-+]", v.removeprefix("v")) if x.isdigit()]


def _http_json(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"VideoDownloader/{__version__}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))
