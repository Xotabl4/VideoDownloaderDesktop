"""Тесты History: добавление, удаление, персистентность, exists."""

from pathlib import Path

from video_downloader.engine.history import History, HistoryEntry
from video_downloader.engine.storage import SavedFile


def _entry(**kw):
    d = dict(id="1", title="T", path="/tmp/x.mp4", mime_type="video/mp4", saved_at=1, size_bytes=10)
    d.update(kw)
    return HistoryEntry(**d)


def test_add_and_entries(tmp_path):
    h = History(str(tmp_path / "history.json"))
    h.add(_entry())
    assert [e.id for e in h.entries()] == ["1"]


def test_persist_roundtrip(tmp_path):
    p = str(tmp_path / "history.json")
    History(p).add(_entry(title="Hello", size_bytes=99))
    e = History(p).entries()[0]
    assert e.title == "Hello" and e.size_bytes == 99


def test_exists(tmp_path):
    f = tmp_path / "real.mp4"
    f.write_bytes(b"1")
    assert History.exists(_entry(path=str(f)))
    assert not History.exists(_entry(path=str(tmp_path / "gone.mp4")))


def test_remove_deletes_file(tmp_path):
    f = tmp_path / "real.mp4"
    f.write_bytes(b"1")
    h = History(str(tmp_path / "history.json"))
    h.add(_entry(path=str(f)))
    assert h.remove("1", delete_file=True)
    assert not f.exists()
    assert h.entries() == []


def test_entry_for():
    h = History(str(Path("unused") / "history.json"))
    e = h.entry_for(title="T", saved=SavedFile("T", "/x/T.mp4", "video/mp4"), size_bytes=5,
                    url="u", format_id="f", conversion="")
    assert e.title == "T" and e.size_bytes == 5
