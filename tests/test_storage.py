"""Тесты Storage: sanitize, mime, публикация, уникальные имена."""

from pathlib import Path

from video_downloader.engine.storage import Storage


def test_sanitize_basic():
    assert Storage.sanitize("video title.mp4") == "video title.mp4"
    assert Storage.sanitize('bad/name:file.mp4') == "bad_name_file.mp4"
    assert Storage.sanitize("title.") == "title"
    assert Storage.sanitize("...") == "video"


def test_sanitize_reserved_windows_name():
    assert Storage.sanitize("con.mp4") == "_con.mp4"
    assert Storage.sanitize("NUL") == "_NUL"


def test_sanitize_dir():
    assert Storage.sanitize_dir("a/b:c") == "a_b_c"
    long_name = "x" * 100
    assert len(Storage.sanitize_dir(long_name)) <= 80


def test_mime_type():
    assert Storage.mime_type_for("x.mp4") == "video/mp4"
    assert Storage.mime_type_for("x.MP3") == "audio/mpeg"
    assert Storage.mime_type_for("x.unknown") == "application/octet-stream"


def test_publish(tmp_path):
    dest = tmp_path / "dest"
    src = tmp_path / "src" / "video file.mp4"
    src.parent.mkdir()
    src.write_bytes(b"123")
    st = Storage(destination=str(dest))
    saved = st.publish(src)
    assert Path(saved.path).exists()
    assert Path(saved.path).name == "video file.mp4"
    assert saved.mime_type == "video/mp4"
    assert not src.exists()


def test_unique_file(tmp_path):
    (tmp_path / "a.mp4").write_bytes(b"1")
    p = Storage._unique_file(tmp_path, "a.mp4")
    assert p.name == "a (1).mp4"
