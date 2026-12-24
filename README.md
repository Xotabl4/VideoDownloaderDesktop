# Video Downloader (Desktop)

Десктопная версия приложения **Video Downloader** (аналог Android-приложения v0.5.7)
на **Python + PySide6 (Qt 6)**. Целевые платформы: **Windows** и **SteamDeck / Linux**.

Загрузка видео с YouTube, RuTube, VK Видео, PornHub и ещё ~1700 сервисов через yt-dlp.

## Статус
В разработке. План — в [`PLAN.md`](PLAN.md).

## Структура
- `video_downloader/core` — чистая логика (без Qt), покрыта тестами.
- `video_downloader/engine` — запуск yt-dlp/ffmpeg, загрузка, история.
- `video_downloader/ui` — интерфейс PySide6.

## Запуск (для разработки)
```bash
pip install -r requirements-dev.txt
pytest
python -m video_downloader.app
```

## Лицензия
GPL-3.0 (yt-dlp — Unlicense, FFmpeg — GPL-3.0).
