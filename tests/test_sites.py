"""Тесты VkChannel и PhCookies (чистые функции)."""

from pathlib import Path

from video_downloader.core import ph_cookies, vk_channel


def test_vk_channel_matches():
    assert vk_channel.matches("https://vk.com/video/@name")
    assert vk_channel.matches("https://vkvideo.ru/@channel")
    assert not vk_channel.matches("https://vk.com/video-1_456")


def test_is_pornhub():
    assert ph_cookies.is_pornhub("https://www.pornhub.com/view_video.php?viewkey=x")
    assert ph_cookies.is_pornhub("https://de.pornhub.com/x")
    assert not ph_cookies.is_pornhub("https://rutube.ru/video/x")


def test_cookies_file(tmp_path):
    f = ph_cookies.cookies_file(tmp_path)
    assert f.exists()
    assert "age_verified" in f.read_text(encoding="utf-8")
