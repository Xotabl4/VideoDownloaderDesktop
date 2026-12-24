"""Название и число видео у плейлистов VK. Порт `VkPlaylist.kt`."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass

_PLAYLIST_URL = re.compile(
    r"//(?:m\.|new\.)?vk(?:video)?\.(?:com|ru)/(?:video/)?playlist/(-?\d+)_(-?\d+)",
    re.IGNORECASE,
)

_OWNER_LINK = re.compile(
    r"""<a[^>]*class=['"][^'"]*VideoCard__owner[^'"]*['"][^>]*>(.*?)</a>""",
    re.IGNORECASE | re.DOTALL,
)

_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 13; M2101K6G) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36"
)


@dataclass
class Ref:
    owner_id: str
    section_id: str


class VkInfo:
    """Базовый тип результата (sealed-интерфейс из Kotlin)."""


@dataclass
class Ok(VkInfo):
    owner: str
    total: int
    section_id: str


class Blocked(VkInfo):
    pass


class LoginRequired(VkInfo):
    pass


class Unknown(VkInfo):
    pass


def matches(url: str) -> bool:
    return parse(url) is not None


def parse(url: str) -> Ref | None:
    m = _PLAYLIST_URL.search(url)
    if not m:
        return None
    owner_id, section_id = m.group(1), m.group(2)
    if not owner_id or not section_id:
        return None
    return Ref(owner_id, section_id)


def fetch(url: str) -> VkInfo:
    ref = parse(url)
    if ref is None:
        return Unknown()
    try:
        body = decode(request(ref))
    except Exception:
        return Unknown()
    try:
        return parse_payload(body, ref.section_id)
    except Exception:
        return Unknown()


def decode(data: bytes) -> str:
    """VK отдаёт ответ то в UTF-8, то в windows-1251."""
    text = data.decode("utf-8", errors="replace")
    if "\ufffd" in text:
        return data.decode("cp1251", errors="replace")
    return text


def request(ref: Ref) -> bytes:
    form = urllib.parse.urlencode(
        [
            ("act", "load_videos_silent"),
            ("offset", "0"),
            ("oid", ref.owner_id),
            ("section", f"playlist_{ref.section_id}"),
            ("al", "1"),
        ]
    )
    req = urllib.request.Request(
        "https://vk.com/al_video.php",
        data=form.encode("utf-8"),
        method="POST",
        headers={
            "User-Agent": _USER_AGENT,
            "Referer": "https://vk.com/al_video.php",
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        return resp.read()


def parse_payload(body: str, section_id: str) -> VkInfo:
    try:
        root = json.loads(body)
    except Exception:
        return Unknown()
    payload = root.get("payload")
    if not isinstance(payload, list) or not payload:
        return Unknown()
    code = str(payload[0])
    if code == "3":
        return LoginRequired()
    if code == "4":
        return Blocked()
    if code != "0":
        return Unknown()

    section = None
    arr = payload[1] if len(payload) > 1 else None
    if isinstance(arr, list) and arr and isinstance(arr[0], dict):
        section = arr[0].get(f"playlist_{section_id}")
    if not isinstance(section, dict):
        return Unknown()

    total = section.get("total", section.get("count", 0))
    return Ok(owner=owner_name(section.get("list")), total=int(total or 0), section_id=section_id)


def owner_name(lst) -> str:
    if not isinstance(lst, list):
        return ""
    for i in range(min(len(lst), 3)):
        item = lst[i]
        if not isinstance(item, list):
            continue
        for field in item:
            if not isinstance(field, str) or "VideoCard__owner" not in field:
                continue
            m = _OWNER_LINK.search(field)
            if m:
                return unescape_html(m.group(1).strip())
    return ""


def unescape_html(text: str) -> str:
    return (
        text.replace("&quot;", '"')
        .replace("&#039;", "'")
        .replace("&#39;", "'")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&amp;", "&")
        .strip()
    )
