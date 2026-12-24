"""Тесты DownloadManager: разбор прогресса и сборка аргументов."""

import pytest

from video_downloader.engine.downloader import build_args, parse_eta_seconds, parse_percent


def test_parse_percent():
    assert parse_percent("[download]  45.5% of 10.00MiB") == pytest.approx(0.455)
    assert parse_percent("[download] 100% of x") == 1.0
    assert parse_percent("no percent") is None


def test_parse_eta():
    assert parse_eta_seconds("ETA 00:12") == 12
    assert parse_eta_seconds("ETA 1:02:03") == 3723
    assert parse_eta_seconds("no eta") is None


def test_build_args_impersonate():
    args = build_args("https://www.youtube.com/watch?v=x", "313+251", "/out/%(title)s.%(ext)s", None)
    assert "--impersonate" in args and "chrome" in args
    assert args[-1] == "https://www.youtube.com/watch?v=x"
    assert "--print" in args and "after_move:filepath" in args
    assert "--no-mtime" in args


def test_build_args_audio_convert():
    args = build_args("https://example.com/x", "18", "/out/x", "mp3")
    assert "-x" in args and "--audio-format" in args and "mp3" in args


def test_build_args_video_merge():
    args = build_args("https://example.com/x", "18", "/out/x", "mkv")
    assert "--merge-output-format" in args and "mkv" in args


def test_build_args_no_conversion():
    args = build_args("https://example.com/x", "18", "/out/x", "Оригинал")
    assert "-x" not in args and "--merge-output-format" not in args
