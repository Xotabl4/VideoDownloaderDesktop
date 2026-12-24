"""Кэш миниатюр: скачивание один раз + LRU по размеру."""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

from ..core import paths


class ThumbnailCache:
    def __init__(self, max_bytes: int = 8 * 1024 * 1024):
        self.dir = paths.cache_dir() / "thumbs"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max_bytes

    def get(self, url: str) -> Path | None:
        if not url:
            return None
        key = hashlib.sha1(url.encode("utf-8")).hexdigest() + ".jpg"
        p = self.dir / key
        if p.exists():
            return p
        if self._download(url, p):
            self._evict()
            return p
        return None

    def _download(self, url: str, p: Path) -> bool:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
            if not data:
                return False
            p.write_bytes(data)
            return True
        except Exception:
            return False

    def _evict(self) -> None:
        files = sorted(self.dir.iterdir(), key=lambda f: f.stat().st_mtime)
        total = sum(f.stat().st_size for f in files)
        for f in files:
            if total <= self.max_bytes:
                break
            total -= f.stat().st_size
            try:
                f.unlink()
            except OSError:
                pass
