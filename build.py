"""Сборка через PyInstaller (Windows: onefile; Linux: onedir для AppImage)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--windowed", "--name", "VideoDownloader",
        "--add-data", f"{ROOT / 'icon.png'}{os.pathsep}.",
        "--paths", str(ROOT),
    ]
    if sys.platform == "win32":
        args += ["--onefile", "--icon", str(ROOT / "icon.ico")]
    args.append(str(ROOT / "run.py"))
    print(" ".join(args))
    return subprocess.run(args, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    sys.exit(main())
