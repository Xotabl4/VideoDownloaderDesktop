"""Тесты PlaylistResolver и PlaylistProgress."""

from video_downloader.core.playlist_progress import PlaylistOutput, PlaylistProgress
from video_downloader.core.playlist_resolver import entry_url, parse_lines


def test_parse_lines_dedupe_and_entry_url():
    lines = [
        "@@entry\t313\thttps://www.youtube.com/watch?v=a\tTitle A",
        "@@entry\thttps://www.youtube.com/watch?v=b\t\tTitle B",
        "@@entry\t315\thttps://www.youtube.com/watch?v=a\tTitle A dup",
    ]
    entries = parse_lines("https://www.youtube.com/playlist?list=x", lines)
    assert [e.url for e in entries] == [
        "https://www.youtube.com/watch?v=a",
        "https://www.youtube.com/watch?v=b",
    ]
    assert entries[0].title == "Title A"


def test_entry_url_direct_id_youtube():
    assert entry_url("https://www.youtube.com/playlist?list=x", "abc", "") == "https://www.youtube.com/watch?v=abc"


def test_entry_url_direct_id_rutube():
    assert entry_url("https://rutube.ru/plst/1/", "abc", "") == "https://rutube.ru/video/abc/"


def test_entry_url_na_returns_none():
    assert entry_url("https://x.com/", "NA", "") is None


def test_playlist_output_parse_item():
    line = "@@item\t3\tСерия три"
    item = PlaylistOutput.parse_item(line)
    assert item.index == 3 and item.title == "Серия три"


def test_playlist_output_parse_file():
    line = "@@file\t2\t/path/2.mp4"
    f = PlaylistOutput.parse_file(line)
    assert f.index == 2 and f.path == "/path/2.mp4"


def test_playlist_progress_overall():
    p = PlaylistProgress(2)
    p.on_line("@@item\t1\tA")
    p.on_line("[download]  50.0% of x")
    assert p.snapshot()[0].percent == 50
    p.on_line("@@file\t1\t/path/1.mp4")
    assert p.snapshot()[0].done is True
    p.on_line("@@item\t2\tB")
    assert p.overall_percent() == 50  # (100 + 0) / 2
