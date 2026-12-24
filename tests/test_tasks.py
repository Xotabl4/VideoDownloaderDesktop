"""Тесты Tasks: статусы, прогресс, персистентность."""

from video_downloader.engine.tasks import DownloadTask, Tasks, TaskStatus


def _task(**kw):
    d = dict(id="1", title="T", url="u", format_id="f", conversion="", thumbnail="", duration_seconds=0)
    d.update(kw)
    return DownloadTask(**d)


def test_add_and_entries(tmp_path):
    t = Tasks(str(tmp_path / "tasks.json"))
    t.add(_task())
    assert [e.id for e in t.entries()] == ["1"]


def test_progress_in_memory(tmp_path):
    t = Tasks(str(tmp_path / "tasks.json"))
    t.add(_task())
    t.progress("1", 55)
    assert t.get("1").percent == 55


def test_cancel(tmp_path):
    t = Tasks(str(tmp_path / "tasks.json"))
    t.add(_task())
    t.cancel("1")
    assert t.get("1").status == TaskStatus.CANCELED.value


def test_complete_removes(tmp_path):
    t = Tasks(str(tmp_path / "tasks.json"))
    t.add(_task())
    t.complete("1")
    assert t.get("1") is None


def test_persist_roundtrip(tmp_path):
    p = str(tmp_path / "tasks.json")
    Tasks(p).add(_task(status="failed", percent=42))
    assert Tasks(p).get("1").status == "failed"


def test_orphan_running_becomes_failed(tmp_path):
    p = str(tmp_path / "tasks.json")
    Tasks(p).add(_task(status="running"))
    assert Tasks(p).get("1").status == "failed"
