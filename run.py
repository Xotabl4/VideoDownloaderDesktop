"""Точка входа для PyInstaller (python run.py или собранный exe)."""

import sys

from video_downloader.app import main

if __name__ == "__main__":
    sys.exit(main())
