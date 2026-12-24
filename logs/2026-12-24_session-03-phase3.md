# 2026-12-24 — session-03: Фаза 3 (движок загрузки, публикация, история)

## Цель
Движок загрузки, сохранение файлов, история, отмена/повтор (Фаза 3 PLAN.md).

## Создано
- engine/storage.py — temp → публикация, sanitize (Windows reserved), mime, уникальные имена.
- engine/tasks.py — незавершённые загрузки (JSON, лимит 30, orphan → failed).
- engine/history.py — история (JSON, лимит 100, exists, удаление файлов).
- engine/thumbnails.py — кэш миниатюр (LRU).
- engine/downloader.py — DownloadManager: слоты 2/5/10, очередь, отмена, прогресс, публикация.
- ui/events.py — Qt-сигналы движка (thread-safe).
- UI: кнопка «Скачать» + прогресс (link_screen), библиотека с карточками (library_screen),
  сборка контекста в main_window + app.py.
- tests: test_storage, test_tasks, test_history, test_downloader.

## Проверка
- pytest: 68/68 зелёные (45 + 23 новых).

## Ограничения Фазы 3
- Плейлисты (послед./параллел.) — Фаза 4 (одиночное скачивание работает).
- PornHub/RuTube `ph:`/`ru:` в загрузке — Фаза 5.
- Миниатюры в карточках не подключены (движок готов).
- Папка сохранения — по умолчанию «Загрузки» (выбор папки — Фаза 6).
