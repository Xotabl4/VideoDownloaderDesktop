"""Сборка portable exe (onefile) через PyInstaller."""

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
        "--onefile", "--windowed", "--name", "VideoDownloader",
        "--icon", str(ROOT / "icon.ico"),
        "--add-data", f"{ROOT / 'icon.png'}{os.pathsep}.",
        "--paths", str(ROOT),
        str(ROOT / "run.py"),
    ]
    print(" ".join(args))
    return subprocess.run(args, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    sys.exit(main())
