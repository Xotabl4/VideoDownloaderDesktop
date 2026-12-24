"""Тесты app_update: сравнение версий."""

from video_downloader.engine.app_update import is_newer


def test_is_newer():
    assert is_newer("0.2.0", "0.1.0")
    assert is_newer("1.0.0", "0.9.9")
    assert not is_newer("0.1.0", "0.2.0")
    assert not is_newer("0.1.0", "0.1.0")


def test_is_newer_with_prefix_and_suffix():
    assert is_newer("v1.2.3", "1.2.2")
    assert is_newer("1.2.3-beta", "1.2.2")
    assert not is_newer("v1.0.0", "1.0.0")
