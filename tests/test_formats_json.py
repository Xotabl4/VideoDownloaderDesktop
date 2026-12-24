"""Тесты FormatsJson: одиночное видео, плейлист, префикс предупреждений."""

import json

from video_downloader.core.formats_json import parse


def test_parse_single():
    payload = {
        "title": "Hello",
        "thumbnail": "https://x/t.jpg",
        "duration": 123,
        "formats": [
            {"format_id": "18", "ext": "mp4", "vcodec": "avc1", "acodec": "mp4a"},
            {"format_id": "251", "ext": "webm", "vcodec": "none", "acodec": "opus", "language": "ru"},
        ],
    }
    parsed = parse(json.dumps(payload))
    assert parsed.title == "Hello"
    assert parsed.is_playlist is False
    assert len(parsed.formats) == 2
    assert parsed.formats[1].language == "ru"
    assert parsed.duration_seconds == 123


def test_parse_playlist():
    payload = {
        "_type": "playlist",
        "title": "P",
        "playlist_count": 7,
        "entries": [
            {
                "webpage_url": "https://example.com/a",
                "formats": [{"format_id": "18", "ext": "mp4", "vcodec": "avc1", "acodec": "mp4a"}],
                "thumbnail": "https://x/a.jpg",
                "duration": 60,
            },
            {"webpage_url": "https://example.com/b"},
        ],
    }
    parsed = parse(json.dumps(payload))
    assert parsed.is_playlist is True
    assert parsed.playlist_count == 7
    assert parsed.entry_urls == ["https://example.com/a", "https://example.com/b"]
    assert len(parsed.formats) == 1


def test_parse_ignores_warning_prefix():
    raw = "WARNING: [youtube] some warning\n" + json.dumps(
        {"title": "T", "formats": [{"format_id": "18", "ext": "mp4", "vcodec": "avc1", "acodec": "mp4a"}]}
    )
    parsed = parse(raw)
    assert parsed.title == "T"
    assert len(parsed.formats) == 1
