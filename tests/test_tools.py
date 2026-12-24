"""Тесты engine/tools: сравнение версий и имперсонация."""

from video_downloader.engine.tools import compare_versions, wanted_impersonate


def test_compare_versions():
    assert compare_versions("9.0.2", "7.1.1") > 0
    assert compare_versions("2026.10.26", "2026.10.25") > 0
    assert compare_versions("9.0.2", "9.0.2") == 0
    assert compare_versions("7.1.1", "9.0.2") < 0


def test_wanted_impersonate():
    assert wanted_impersonate("https://www.youtube.com/watch?v=x")
    assert wanted_impersonate("https://youtu.be/x")
    assert wanted_impersonate("https://www.pornhub.com/view_video.php")
    assert not wanted_impersonate("https://rutube.ru/video/abc")
    assert not wanted_impersonate("https://vk.com/video-1_2")
