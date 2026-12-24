# 2026-12-24 — session-02: Фаза 2 (экран ссылки + выбор формата)

## Цель
Портировать FormatsRepository и сделать UI экрана ссылки на PySide6 (Фаза 2 плана PLAN.md).

## Создано / изменено
- core/ph_cookies.py — cookies PornHub (порт PhCookies).
- core/vk_channel.py — распознавание каналов VK (порт VkChannel).
- core/vk_playlist.py — al_video.php, коды 0/3/4 (порт VkPlaylist).
- core/rutube_quality.py — веб-API + мастер-плейлист до 4K (порт RuTubeQuality).
- engine/tools.py — добавлены run_ytdlp / ToolMissing / ProcResult.
- engine/formats_repo.py — fetch(): DRM-список, ветки RuTube/VK/PornHub, -J, плейлисты
  (порт FormatsRepository, без WebView-харвестера).
- ui/theme.py — QSS по 6 палитрам.
- ui/main_window.py — боковая навигация + 3 экрана.
- ui/link_screen.py — URL → категории → контейнеры → качество → конверсия.
- ui/library_screen.py, ui/settings_screen.py — заглушка / минимальный (тема, язык, инструменты).
- app.py — точка входа.
- tests: test_vk_playlist.py, test_sites.py, test_rutube_quality.py, test_ui_smoke.py.

## Проверка
- pytest: 45/45 зелёные (30 старых + 15 новых).
- Smoke-тест: MainWindow собирается в offscreen-режиме.
- Импорт app.py / formats_repo / vk_playlist / rutube_quality — без ошибок.

## Ограничения Фазы 2
- Кнопка «Скачать» — заглушка (движок загрузки — Фаза 3).
- Смена языка применяется при перезапуске (живой перевод — Фаза 6).
- PornHub — только через --impersonate (WebView на десктопе не нужен).
- На живых ссылках не проверено (нужны установленные yt-dlp/ffmpeg в Settings).
