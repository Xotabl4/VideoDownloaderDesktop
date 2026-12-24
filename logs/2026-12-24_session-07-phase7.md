# 2026-12-24 — session-07: Фаза 7 (упаковка)

## Цель
Упаковка: portable exe (Windows) + AppImage (Linux) + CI (Фаза 7 PLAN.md).

## Сделано
- run.py — точка входа для PyInstaller.
- build.py — сборка через PyInstaller (--windowed --onedir, имя VideoDownloader).
- requirements-dev.txt — добавлен pyinstaller.
- packaging/appimage.sh — сборка AppImage (AppDir + appimagetool).
- .github/workflows/build.yml — CI (Windows: артефакт папки; Linux: AppImage).

## Проверка
- Собрал Windows exe: dist/VideoDownloader/VideoDownloader.exe (всего 112 МБ).
- Smoke-тест: exe запускается и не падает (RUNNING ok, убит после 5 с).

## Ограничения
- Бинарники yt-dlp/ffmpeg в exe не вшиты — скачиваются на первом запуске («Настройки → Инструменты»).
- AppImage не собран локально (нужен Linux — соберётся в CI).
- Иконки у exe/AppImage пока нет (Фаза 8).
