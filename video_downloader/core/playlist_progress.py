"""Прогресс серий плейлиста: разбор строк @@item/@@file и снапшот. Порт `PlaylistProgress.kt`."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class PlaylistItemProgress:
    index: int
    title: str = ""
    percent: int = 0
    done: bool = False
    failed: bool = False


class PlaylistOutput:
    ITEM_PREFIX = "@@item\t"
    FILE_PREFIX = "@@file\t"
    ITEM_TEMPLATE = "before_dl:@@item\t%(playlist_index)s\t%(title)s"
    FILE_TEMPLATE = "after_move:@@file\t%(playlist_index|)s\t%(filepath)s"

    @dataclass
    class ItemLine:
        index: int
        title: str

    @dataclass
    class FileLine:
        index: int | None
        path: str

    @staticmethod
    def parse_item(line: str) -> "PlaylistOutput.ItemLine | None":
        if not line.startswith(PlaylistOutput.ITEM_PREFIX):
            return None
        idx_str, _, title = line[len(PlaylistOutput.ITEM_PREFIX):].partition("\t")
        try:
            index = int(idx_str.strip())
        except ValueError:
            return None
        return PlaylistOutput.ItemLine(index, title.strip())

    @staticmethod
    def parse_file(line: str) -> "PlaylistOutput.FileLine | None":
        if not line.startswith(PlaylistOutput.FILE_PREFIX):
            return None
        idx_str, _, path = line[len(PlaylistOutput.FILE_PREFIX):].partition("\t")
        try:
            index = int(idx_str.strip())
        except ValueError:
            index = None
        path = path.strip()
        if not path:
            return None
        return PlaylistOutput.FileLine(index, path)


class _Item:
    def __init__(self):
        self.title = ""
        self.percent = 0
        self.done = False


class PlaylistProgress:
    """Разбирает строки yt-dlp; общий процент — среднее по сериям. Один поток."""

    ITEM_COUNTER = re.compile(r"Downloading (?:item|video) (\d+)(?:\s+of\s+(\d+))?")
    PERCENT_LINE = re.compile(r"^\[download]\s+(\d{1,3}(?:[.,]\d+)?)%")

    def __init__(self, total_hint: int = 0):
        self._items: dict[int, _Item] = {}
        self._total = max(0, total_hint)
        self._current = 0

    def on_line(self, line: str) -> bool:
        return (
            self._on_item(line)
            or self._on_file(line)
            or self._on_counter(line)
            or self._on_percent(line)
        )

    def _on_item(self, line: str) -> bool:
        item = PlaylistOutput.parse_item(line)
        if item is None:
            return False
        entry = self._items.setdefault(item.index, _Item())
        if item.title:
            entry.title = item.title
        self._finish_before(item.index)
        self._current = item.index
        if self._total < item.index:
            self._total = item.index
        return True

    def _on_file(self, line: str) -> bool:
        f = PlaylistOutput.parse_file(line)
        if f is None:
            return False
        index = f.index if f.index is not None else (self._current if self._current > 0 else 0)
        if index == 0:
            return False
        entry = self._items.setdefault(index, _Item())
        entry.percent = 100
        entry.done = True
        self._finish_before(index)
        if self._current < index:
            self._current = index
        if self._total < index:
            self._total = index
        return True

    def _on_counter(self, line: str) -> bool:
        m = self.ITEM_COUNTER.search(line)
        if m is None:
            return False
        index = int(m.group(1))
        count = int(m.group(2)) if m.group(2) else 0
        if count > 0:
            self._total = count
        if index <= 0:
            return count > 0
        self._finish_before(index)
        self._current = index
        self._items.setdefault(index, _Item())
        if self._total < index:
            self._total = index
        return True

    def _on_percent(self, line: str) -> bool:
        if self._current <= 0:
            return False
        m = self.PERCENT_LINE.search(line)
        if m is None:
            return False
        value = int(float(m.group(1).replace(",", ".")))
        entry = self._items.setdefault(self._current, _Item())
        if value <= entry.percent:
            return False
        entry.percent = min(100, value)
        if entry.percent >= 100:
            entry.done = True
        return True

    def _finish_before(self, index: int) -> None:
        for key, item in self._items.items():
            if key < index and not item.done:
                item.done = True
                item.percent = 100

    def snapshot(self) -> list[PlaylistItemProgress]:
        last = self._last_index()
        if last <= 0:
            return []
        result = []
        for index in range(1, last + 1):
            item = self._items.get(index)
            implied_done = index < self._current
            result.append(
                PlaylistItemProgress(
                    index=index,
                    title=item.title if item else "",
                    percent=item.percent if item else (100 if implied_done else 0),
                    done=(item.done if item else False) or implied_done,
                )
            )
        return result

    def overall_percent(self) -> int:
        last = self._last_index()
        if last <= 0:
            return 0
        total = 0
        for index in range(1, last + 1):
            item = self._items.get(index)
            if item is not None:
                total += item.percent
            elif index < self._current:
                total += 100
        return int((total / last) + 0.5)

    def has_data(self) -> bool:
        return self._last_index() > 0

    def current_index(self) -> int | None:
        return self._current if self._current > 0 else None

    def total_count(self) -> int:
        return self._last_index()

    def current_title(self) -> str:
        item = self._items.get(self._current)
        return item.title if item else ""

    def _last_index(self) -> int:
        return max(self._total, max(self._items.keys()) if self._items else 0)
