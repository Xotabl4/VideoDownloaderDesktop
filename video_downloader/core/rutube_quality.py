"""RuTube: качества выше 1080p через веб-API и мастер-плейлист. Порт `RuTubeQuality.kt`."""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from urllib.parse import urljoin

from .formats_parser import resolution_label
from .models import FormatItem, Formats

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
)

ID_PREFIX = "ru:"

_VIDEO_REGEX = re.compile(r"rutube\.ru/video/([0-9a-fA-F]{32})")


@dataclass
class Variant:
    width: int
    height: int
    bandwidth: int
    codecs: str
    fps: float
    url: str


@dataclass
class _Meta:
    title: str
    thumbnail: str
    duration: int


def matches(url: str) -> bool:
    return bool(_VIDEO_REGEX.search(url))


def video_id(url: str) -> str | None:
    m = _VIDEO_REGEX.search(url)
    return m.group(1) if m else None


def formats(url: str) -> Formats | None:
    vid = video_id(url)
    if vid is None:
        return None
    meta = video_meta(vid)
    if meta is None:
        return None
    variants = _variants(vid)
    if not variants:
        return None

    items: list[FormatItem] = []
    for v in sorted(variants, key=lambda x: x.width, reverse=True):
        tbr = v.bandwidth / 1000.0
        parts = v.codecs.split(",")
        vcodec = parts[0].strip().split(".")[0]
        acodec = parts[1].strip().split(".")[0] if len(parts) > 1 else ""
        items.append(
            FormatItem(
                format_id=ID_PREFIX + str(v.width),
                short_desc=f"[mp4] {resolution_label(v.width, v.height)} - {int(tbr)}k - ? MB",
                tooltip=(
                    f"Кодеки: V: {vcodec or 'avc1'} / A: {acodec or 'mp4a'}\n"
                    f"Битрейт: {int(tbr)}k\nРазмер: ? MB"
                ),
                ext="mp4",
                width=v.width,
                height=v.height,
                tbr=tbr,
                has_video=True,
                has_audio=True,
                download_id=ID_PREFIX + str(v.width),
                raw_filesize=0,
                vcodec_short=vcodec or "avc1",
                acodec_short=acodec or "mp4a",
                fps=v.fps,
            )
        )

    return Formats(
        title=meta.title,
        video_audio=items,
        thumbnail=meta.thumbnail,
        duration_seconds=meta.duration,
    )


def stream_url(page_url: str, width: int) -> str | None:
    """Свежая подписанная ссылка на вариант нужной ширины."""
    vid = video_id(page_url)
    if vid is None:
        return None
    variants = _variants(vid)
    if not variants:
        return None
    chosen = pick_variant(variants, width)
    return chosen.url if chosen else None


def pick_variant(variants: list[Variant], width: int) -> Variant | None:
    if not variants:
        return None
    for v in variants:
        if v.width == width:
            return v
    smaller = [v for v in variants if v.width < width]
    if smaller:
        return max(smaller, key=lambda v: v.width)
    return min(variants, key=lambda v: v.width)


def parse_master(text: str, base_url: str) -> list[Variant]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    result: dict[str, Variant] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.startswith("#EXT-X-STREAM-INF"):
            i += 1
            continue
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        i += 1
        if nxt is None or nxt.startswith("#"):
            continue

        res = re.search(r"RESOLUTION=(\d+)x(\d+)", line)
        if not res:
            continue
        width, height = int(res.group(1)), int(res.group(2))
        bw = re.search(r"BANDWIDTH=(\d+)", line)
        bandwidth = int(bw.group(1)) if bw else 0
        codec = re.search(r'CODECS="([^"]*)"', line)
        codecs = codec.group(1) if codec else ""
        fr = re.search(r"FRAME-RATE=([\d.]+)", line)
        fps = float(fr.group(1)) if fr else 0.0
        url = urljoin(base_url, nxt)
        key = f"{width}|{height}|{bandwidth}"
        result.setdefault(key, Variant(width, height, bandwidth, codecs, fps, url))
    return sorted(result.values(), key=lambda v: v.width, reverse=True)


def video_meta(vid: str) -> _Meta | None:
    body = _http_get(f"https://rutube.ru/api/video/{vid}/")
    if body is None:
        return None
    try:
        j = json.loads(body)
        return _Meta(
            title=j.get("title") or "RuTube",
            thumbnail=j.get("thumbnail_url") or "",
            duration=int(j.get("duration") or 0),
        )
    except Exception:
        return None


def _variants(vid: str) -> list[Variant] | None:
    options_url = (
        f"https://rutube.ru/api/play/options/{vid}/?no_404=true&client=wdp&pver=v2&mq=all&av1=1"
        f"&player_mode=standard&platform=desktop&referer=https%3A%2F%2Frutube.ru%2Fvideo%2F{vid}%2F"
    )
    options = _http_get(options_url)
    if options is None:
        return None
    try:
        master_url = json.loads(options).get("video_balancer", {}).get("default")
    except Exception:
        return None
    if not master_url or not master_url.startswith("http"):
        return None
    master = _http_get(master_url, referer="https://rutube.ru/")
    if master is None:
        return None
    return parse_master(master, master_url)


def _http_get(url: str, referer: str = "https://rutube.ru/") -> str | None:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Referer": referer, "Accept": "*/*"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8")
    except Exception:
        return None
