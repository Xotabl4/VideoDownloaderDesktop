"""Скачивание/обновление standalone yt-dlp и ffmpeg под текущую ОС. Порт `ytdlpp/updater.py` + Linux."""

from __future__ import annotations

import json
import platform
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

from . import tools

YTDLP_LATEST_API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"

_WINDOWS = sys.platform == "win32"


def _ffmpeg_archive_url() -> str:
    base = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
    if _WINDOWS:
        return base + "ffmpeg-master-latest-win64-gpl.zip"
    return base + "ffmpeg-master-latest-linux64-gpl.tar.xz"


def _ytdlp_asset_name() -> str:
    if _WINDOWS:
        return "yt-dlp.exe"
    if sys.platform == "darwin":
        return "yt-dlp_macos"
    machine = platform.machine().lower()
    if machine in ("aarch64", "arm64"):
        return "yt-dlp_linux_aarch64"
    return "yt-dlp_linux"


def _http_json(url: str, timeout: int = 15) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def get_ytdlp_latest_version_info() -> dict | None:
    """Версия и URL скачивания standalone yt-dlp для текущей ОС."""
    try:
        data = _http_json(YTDLP_LATEST_API)
    except Exception:
        return None
    asset_name = _ytdlp_asset_name()
    download_url = None
    for asset in data.get("assets", []):
        if asset.get("name") == asset_name:
            download_url = asset.get("browser_download_url")
            break
    return {"version": data.get("tag_name"), "download_url": download_url}


def download_file(url: str, dest: Path, progress_callback=None) -> bool:
    """Скачивает файл с опциональным прогрессом (percent: int)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            total = int(resp.info().get("Content-Length", 0))
            downloaded = 0
            chunk_size = 8192
            last_percent = -1
            with open(dest, "wb") as f:
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback and total > 0:
                        percent = int(downloaded * 100 / total)
                        if percent != last_percent:
                            last_percent = percent
                            progress_callback(percent)
        return True
    except Exception as e:
        print(f"download error {url}: {e}")
        return False


def update_ytdlp(progress_callback=None) -> bool:
    """Скачивает свежий standalone yt-dlp и заменяет локальный."""
    info = get_ytdlp_latest_version_info()
    if not info or not info["download_url"]:
        return False
    tools.ensure_bin_dir()
    target = tools.ytdlp_path()
    tmp = target.with_suffix(target.suffix + ".tmp")
    if download_file(info["download_url"], tmp, progress_callback):
        try:
            if target.exists():
                target.unlink()
            tmp.replace(target)
            target.chmod(0o755)
            return True
        except OSError as e:
            print(f"replace yt-dlp failed: {e}")
    return False


def download_ffmpeg(progress_callback=None) -> bool:
    """Скачивает и распаковывает ffmpeg/ffprobe (BtbN)."""
    tools.ensure_bin_dir()
    bin_dir = tools.bin_dir()
    url = _ffmpeg_archive_url()
    archive = bin_dir / ("ffmpeg.zip" if _WINDOWS else "ffmpeg.tar.xz")

    if not download_file(url, archive, progress_callback):
        return False

    try:
        if _WINDOWS:
            ok = _extract_zip(archive, bin_dir)
        else:
            ok = _extract_tar(archive, bin_dir)
    finally:
        try:
            archive.unlink()
        except OSError:
            pass
    return ok


def _extract_zip(archive: Path, bin_dir: Path) -> bool:
    with zipfile.ZipFile(archive) as zf:
        for name in ("ffmpeg.exe", "ffprobe.exe"):
            member = next((m for m in zf.infolist() if m.filename.endswith("/" + name)), None)
            if member is None:
                return False
            zf.extract(member, bin_dir)
            extracted = bin_dir / member.filename
            target = bin_dir / name
            if target.exists():
                target.unlink()
            shutil.move(str(extracted), str(target))
    return True


def _extract_tar(archive: Path, bin_dir: Path) -> bool:
    with tarfile.open(archive, "r:xz") as tf:
        for name in ("ffmpeg", "ffprobe"):
            member = next(
                (m for m in tf.getmembers() if m.isfile() and m.name.endswith("/" + name)),
                None,
            )
            if member is None:
                return False
            tf.extract(member, bin_dir)
            extracted = bin_dir / member.name
            target = bin_dir / name
            if target.exists():
                target.unlink()
            shutil.move(str(extracted), str(target))
            target.chmod(0o755)
    return True
