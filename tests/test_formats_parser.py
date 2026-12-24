"""Тесты FormatsParser: категории, сортировки, язык, склейка. Порт FormatsParserTest."""

from video_downloader.core.formats_parser import (
    build,
    format_duration,
    fps_label,
    resolution_label,
    size_label,
)
from video_downloader.core.models import RawFormat


def _f(**kw) -> RawFormat:
    defaults = dict(
        format_id="1",
        ext="mp4",
        vcodec="avc1.4d401f",
        acodec="none",
        filesize=100 * 1024 * 1024,
        width=1920,
        height=1080,
        tbr=2500.0,
        fps=30.0,
        dynamic_range=None,
        language=None,
    )
    defaults.update(kw)
    return RawFormat(**defaults)


def test_resolution_label():
    assert resolution_label(0, 0) == "Unknown"
    assert resolution_label(3840, 2160) == "2160p 4K"
    assert resolution_label(2560, 1440) == "1440p HD"
    assert resolution_label(1920, 1080) == "1080p HD"
    assert resolution_label(1280, 720) == "720p"
    assert resolution_label(854, 480) == "480p"
    # Кинокадр 1920x960 — подпись по большей стороне.
    assert resolution_label(1920, 960) == "1080p HD"


def test_size_label():
    assert size_label(0) == "? MB"
    assert size_label(105 * 1024 * 1024) == "105 MB"
    assert size_label(47 * 1024 * 1024 + 512 * 1024) == "47.5 MB"


def test_fps_label():
    assert fps_label(0.0) is None
    assert fps_label(60.0) == "60fps"
    assert fps_label(59.94) == "59.94fps"


def test_format_duration():
    assert format_duration(0) == ""
    assert format_duration(754) == "12:34"
    assert format_duration(3725) == "1:02:05"


def test_categorize():
    fmt = build(
        "T",
        [
            _f(format_id="va", acodec="mp4a.40.2"),
            _f(format_id="v", acodec="none"),
            _f(format_id="a", vcodec="none", acodec="opus", ext="webm"),
        ],
    )
    # Вкладка «Видео + аудио» = нативные «видео+аудио» + склеенные из отдельных потоков.
    assert [i.format_id for i in fmt.video_only] == ["v"]
    assert [i.format_id for i in fmt.audio_only] == ["a"]
    assert "va" in [i.format_id for i in fmt.video_audio]
    assert any(i.download_id == "v+a" for i in fmt.video_audio)


def test_sort_prefers_mp4_over_webm():
    fmt = build(
        "T",
        [
            _f(format_id="webm", ext="webm", vcodec="vp9", height=2160),
            _f(format_id="mp4", ext="mp4", height=1080),
        ],
    )
    # mp4 важнее webm независимо от высоты.
    assert fmt.video_only[0].format_id == "mp4"


def test_combine_video_with_best_audio():
    fmt = build(
        "T",
        [
            _f(format_id="v", acodec="none"),
            _f(format_id="aud", vcodec="none", acodec="mp4a", ext="m4a", tbr=160.0),
        ],
    )
    combined = fmt.video_audio[0]
    assert combined.download_id == "v+aud"
    assert combined.has_audio is True
    assert "mp4a" in combined.acodec_short


def test_prefer_russian_audio():
    fmt = build(
        "T",
        [
            _f(format_id="en", vcodec="none", acodec="opus", ext="webm", tbr=112.0, language="en-US"),
            _f(format_id="ru", vcodec="none", acodec="opus", ext="webm", tbr=111.0, language="ru"),
        ],
    )
    assert len(fmt.audio_only) == 1
    assert fmt.audio_only[0].format_id == "ru"


def test_none_height_sorted_last():
    fmt = build(
        "T",
        [
            _f(format_id="noheight", width=0, height=0, tbr=10.0),
            _f(format_id="h", width=1920, height=1080, tbr=10.0),
        ],
    )
    ids = [i.format_id for i in fmt.video_only]
    assert ids[-1] == "noheight"
