"""Тесты FormatPicker. Порт FormatPickerTest."""

from video_downloader.core.format_picker import (
    Kind,
    badge,
    best,
    bytes_for,
    containers,
    id_for,
    merged_id,
    sorted_by_quality,
    with_container,
)
from video_downloader.core.models import FormatItem


def _item(**kw) -> FormatItem:
    defaults = dict(
        format_id="1",
        short_desc="x",
        tooltip="x",
        ext="mp4",
        width=1920,
        height=1080,
        tbr=2500.0,
        has_video=True,
        has_audio=True,
        download_id="1",
        raw_filesize=100,
        vcodec_short="avc1",
        acodec_short="mp4a",
    )
    defaults.update(kw)
    return FormatItem(**defaults)


def test_containers_order():
    items = [_item(format_id="1", ext="webm"), _item(format_id="2", ext="mp4")]
    assert containers(items) == ["mp4", "webm"]


def test_best_by_height_then_tbr():
    items = [
        _item(format_id="a", height=720, tbr=1000.0),
        _item(format_id="b", height=1080, tbr=900.0),
    ]
    assert best(items).format_id == "b"


def test_with_container_filters():
    items = [_item(format_id="1", ext="mp4"), _item(format_id="2", ext="webm")]
    assert [i.format_id for i in with_container(items, "webm")] == ["2"]
    assert len(with_container(items, None)) == 2


def test_badge():
    assert badge(_item(height=2160, width=3840)) == "4K"
    assert badge(_item(height=1080, width=1920)) == "FHD"
    assert badge(_item(height=720, width=1280)) == "HD"
    assert badge(_item(height=480, width=854)) == "SD"


def test_merged_id():
    v = _item(download_id="v")
    a = _item(download_id="a")
    assert merged_id(v, a) == "v+a"
    assert merged_id(v, None) == "v+bestaudio/best"


def test_id_for_video_audio_prefers_combined():
    combined = _item(download_id="c")
    assert id_for(Kind.VIDEO_AUDIO, combined, None, None) == "c"


def test_id_for_video_only_merges():
    v = _item(download_id="v")
    a = _item(download_id="a")
    assert id_for(Kind.VIDEO_ONLY, None, v, a) == "v+a"


def test_bytes_for_video_only_sums():
    v = _item(raw_filesize=100)
    a = _item(raw_filesize=50)
    assert bytes_for(Kind.VIDEO_ONLY, None, v, a) == 150


def test_sorted_by_quality_descending():
    items = [
        _item(format_id="low", height=480, tbr=500.0),
        _item(format_id="high", height=2160, tbr=100.0),
    ]
    assert sorted_by_quality(items)[0].format_id == "high"
