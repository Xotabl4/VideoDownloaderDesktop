"""РҐСЂР°РЅРµРЅРёРµ Рё РїСѓР±Р»РёРєР°С†РёСЏ С„Р°Р№Р»РѕРІ Р·Р°РіСЂСѓР·РєРё. РџРѕСЂС‚ `DownloadStorage.kt` (Р±РµР· SAF/MediaStore)."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from ..core import paths

_WINDOWS_RESERVED = {
    "con", "prn", "aux", "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}


@dataclass
class SavedFile:
    title: str
    path: str
    mime_type: str


class Storage:
    def __init__(self, destination: str = ""):
        self.destination = destination  # "" = РїР°РїРєР° В«Р—Р°РіСЂСѓР·РєРёВ» РїРѕ СѓРјРѕР»С‡Р°РЅРёСЋ

    def temp_dir(self, task_id: str) -> Path:
        d = paths.cache_dir() / "downloads" / task_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def clear_temp(self, task_id: str) -> None:
        shutil.rmtree(paths.cache_dir() / "downloads" / task_id, ignore_errors=True)

    def dest_dir(self) -> Path:
        return Path(self.destination) if self.destination else paths.portable_downloads_dir()

    def publish(self, source: Path, subdir: str | None = None) -> SavedFile:
        name = self.sanitize(source.name)
        mime = self.mime_type_for(name)
        folder = self.sanitize_dir(subdir) if subdir and subdir.strip() else None
        target_dir = self.dest_dir() if folder is None else self.dest_dir() / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        target = self._unique_file(target_dir, name)
        shutil.move(str(source), str(target))
        return SavedFile(title=target.stem, path=str(target), mime_type=mime)

    @staticmethod
    def mime_type_for(name: str) -> str:
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        return {
            "mp4": "video/mp4",
            "mkv": "video/x-matroska",
            "webm": "video/webm",
            "avi": "video/x-msvideo",
            "mov": "video/quicktime",
            "mp3": "audio/mpeg",
            "m4a": "audio/mp4",
            "opus": "audio/opus",
            "flac": "audio/flac",
            "wav": "audio/wav",
            "ogg": "audio/ogg",
        }.get(ext, "application/octet-stream")

    @staticmethod
    def sanitize_dir(raw_name: str) -> str:
        cleaned = re.sub(r'[\\/:*?"<>|]', "_", raw_name).strip().rstrip(". ")
        return cleaned if len(cleaned) <= 80 else cleaned[:80].rstrip(". ")

    @staticmethod
    def sanitize(raw_name: str) -> str:
        cleaned = re.sub(r'[\\/:*?"<>|]', "_", raw_name).strip()
        base, dot, ext = cleaned.rpartition(".")
        if not dot:
            base, ext = cleaned, ""
        base = base.rstrip(". ")
        if not base and not ext:
            normalized = "video"
        elif not base:
            normalized = f"video.{ext}"
        elif not ext:
            normalized = base
        else:
            normalized = f"{base}.{ext}"
        if normalized.split(".", 1)[0].lower() in _WINDOWS_RESERVED:
            normalized = "_" + normalized
        if len(normalized) <= 120:
            return normalized
        return normalized[:112] + "." + normalized.rpartition(".")[2]

    @staticmethod
    def _unique_file(directory: Path, name: str) -> Path:
        candidate = directory / name
        if not candidate.exists():
            return candidate
        base, dot, ext = name.rpartition(".")
        base = base if dot else name
        i = 1
        while candidate.exists():
            suffix = f" ({i})"
            candidate = directory / (f"{base}{suffix}.{ext}" if ext else f"{base}{suffix}")
            i += 1
        return candidate
