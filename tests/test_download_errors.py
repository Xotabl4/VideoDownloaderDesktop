"""Тесты DownloadErrors: маппинг ошибок и DRM-список."""

from video_downloader.core.download_errors import (
    clean_up,
    for_url,
    humanize,
    unsupported_site,
)


def test_unsupported_site_drm():
    assert unsupported_site("https://www.kinopoisk.ru/film/435/") is not None
    assert unsupported_site("https://www.netflix.com/watch/x") is not None
    assert unsupported_site("https://youtube.com/watch?v=x") is None


def test_humanize_private():
    assert humanize("ERROR: This video is private") != ""
    assert "приват" in humanize("ERROR: This video is private").lower()


def test_humanize_404():
    msg = humanize("ERROR: [generic] video: HTTP Error 404")
    assert "найдено" in msg.lower() or "404" in msg.lower()


def test_humanize_bot():
    assert "робот" in humanize("Sign in to confirm you're not a bot").lower()


def test_clean_up_prefers_error_line():
    assert clean_up("WARNING: whatever\nERROR: the real error") == "the real error"


def test_for_url_pornhub_403():
    msg = for_url("https://www.pornhub.com/view_video.php?viewkey=x", "HTTP Error 403")
    assert "18" in msg or "age" in msg.lower()


def test_for_url_vk_playlist_breakage():
    msg = for_url("https://vk.com/video/playlist/-1_2", "string indices must be integers")
    assert "VK" in msg
