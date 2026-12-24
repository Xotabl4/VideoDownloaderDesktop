# 2026-12-24 — session-05: Фаза 5 (специфика площадок)

## Цель
Дотянуть загрузку по площадкам: RuTube 4K, PornHub, VK-канал, YouTube ru-дорожка (Фаза 5 PLAN.md).

## Сделано
- engine/downloader.py: обработка `ru:<ширина>` — берём свежую подписанную ссылку на вариант
  (rutube_quality.stream_url) и качаем `-f best` с именем из названия; без свежей ссылки —
  фолбэк `bv*+ba/b` (до 1080p). build_args переведён на готовый format_selector.

## Уже было готово (Фазы 2–4)
- PornHub через --impersonate chrome + cookies (build_args + formats_repo).
- Ошибка VK-канала (formats_repo → error_vk_channel).
- YouTube ru-дорожка (FormatsParser PREFERRED_LANGUAGES="ru").
- «бот»-ошибка (DownloadErrors error_youtube_bot).

## Проверка
- pytest: 75/75 зелёные.

## Ограничения
- ru:<ширина> на живом RuTube не проверен (нужны установленные yt-dlp/ffmpeg).
- RuTube-плейлист последовательно (parallel=1) качается фолбэком до 1080p.
