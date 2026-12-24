"""Р—Р°РїСѓСЃРє РЅР°С‚РёРІРЅС‹С… yt-dlp/ffmpeg Рё РїСЂРѕРІРµСЂРєР° РІРµСЂСЃРёР№. РџРѕСЂС‚ `YtDlp.kt` + `FfmpegRuntime` (РґРµСЃРєС‚РѕРїРЅС‹Р№ Р°РЅР°Р»РѕРі)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from ..core import paths

_WINDOWS = sys.platform == "win32"


def _exe(name: str) -> str:
    return name + ".exe" if _WINDOWS else name


YTDLP_NAME = _exe("yt-dlp")
FFMPEG_NAME = _exe("ffmpeg")
FFPROBE_NAME = _exe("ffprobe")


def bin_dir() -> Path:
    return paths.bin_dir()


def ytdlp_path() -> Path:
    return bin_dir() / YTDLP_NAME


def ffmpeg_path() -> Path:
    return bin_dir() / FFMPEG_NAME


def ffprobe_path() -> Path:
    return bin_dir() / FFPROBE_NAME


def ensure_bin_dir() -> Path:
    d = bin_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d


def _first_line(exe: Path, *args: str) -> str | None:
    """Р—Р°РїСѓСЃРєР°РµС‚ exe Рё РІРѕР·РІСЂР°С‰Р°РµС‚ РїРµСЂРІСѓСЋ СЃС‚СЂРѕРєСѓ stdout (Р±РµР· РѕС€РёР±РѕРє вЂ” None)."""
    try:
        out = subprocess.run(
            [str(exe), *args],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if _WINDOWS else 0,  # CREATE_NO_WINDOW
        )
        if out.returncode == 0:
            lines = out.stdout.strip().splitlines()
            if lines:
                return lines[0].strip()
    except Exception:
        pass
    return None


def get_ytdlp_local_version() -> str | None:
    p = ytdlp_path()
    if not p.exists():
        return None
    return _first_line(p, "--version")


def get_ffmpeg_local_version() -> str | None:
    p = ffmpeg_path()
    if not p.exists():
        return None
    first = _first_line(p, "-version")
    if not first:
        return None
    m = re.search(r"version\s+(\S+)", first)
    return m.group(1) if m else first


def check_ffmpeg() -> bool:
    return ffmpeg_path().exists()


def wanted_impersonate(url: str) -> bool:
    """РќСѓР¶РЅР° Р»Рё Р±СЂР°СѓР·РµСЂРЅР°СЏ РёРјРїРµСЂСЃРѕРЅР°С†РёСЏ РґР»СЏ СЌС‚РѕР№ СЃСЃС‹Р»РєРё. РџРѕСЂС‚ `CurlImpersonate.wantedFor`."""
    host = (urlparse(url.strip()).hostname or "").lower()
    return (
        host.endswith("youtube.com")
        or host.endswith("youtu.be")
        or host.endswith("pornhub.com")
        or host.endswith("phncdn.com")
    )


def compare_versions(left: str, right: str) -> int:
    """РЎСЂР°РІРЅРµРЅРёРµ РІРµСЂСЃРёР№ В«9.0.2В» / В«2026.10.26В»: >0 РµСЃР»Рё left РЅРѕРІРµРµ."""
    a = [int(x) for x in re.split(r"[.\-+]", left) if x.isdigit()]
    b = [int(x) for x in re.split(r"[.\-+]", right) if x.isdigit()]
    for i in range(max(len(a), len(b))):
        diff = (a[i] if i < len(a) else 0) - (b[i] if i < len(b) else 0)
        if diff != 0:
            return diff
    return 0


class ToolMissing(Exception):
    """yt-dlp (РёР»Рё ffmpeg) РЅРµ СѓСЃС‚Р°РЅРѕРІР»РµРЅ."""


@dataclass
class ProcResult:
    returncode: int
    out: str
    err: str


def run_ytdlp(args: list[str], timeout: int = 180) -> ProcResult:
    """Р—Р°РїСѓСЃРєР°РµС‚ yt-dlp Рё РІРѕР·РІСЂР°С‰Р°РµС‚ РєРѕРґ/РІС‹РІРѕРґ. Р‘СЂРѕСЃР°РµС‚ ToolMissing, РµСЃР»Рё Р±РёРЅР°СЂСЏ РЅРµС‚."""
    exe = ytdlp_path()
    if not exe.exists():
        raise ToolMissing("yt-dlp")
    proc = subprocess.run(
        [str(exe), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
        env=ytdlp_env(),
        creationflags=0x08000000 if _WINDOWS else 0,
    )
    return ProcResult(proc.returncode, proc.stdout, proc.stderr)

def ytdlp_env() -> dict:
    """Окружение для yt-dlp: принудительно UTF-8 (иначе русские названия битые)."""
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env