"""Сборка portable exe (onefile) через PyInstaller."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--onefile", "--windowed", "--name", "VideoDownloader",
        "--paths", str(ROOT),
        str(ROOT / "run.py"),
    ]
    print(" ".join(args))
    return subprocess.run(args, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    sys.exit(main())
