# PLAN.md — десктопный порт Video Downloader (Windows + SteamDeck/Linux)

Дата: 24.12.2026. Документ — карта состояния и план работ; продолжение `ytdlp_android` (v0.5.7).

## 1. Принятые решения (согласовано с пользователем)

| Вопрос | Решение |
|---|---|
| Стек | **Python 3.12 + PySide6 (Qt 6)** |
| Объём | **Полный паритет с Android 0.5.7** |
| Раздача | **Портативный exe (Windows)** + **AppImage/Flatpak (SteamDeck/Linux)** |
| Репозиторий | **Новый** `github.com/Xotabl4/VideoDownloaderDesktop` |

Имя проекта: `VideoDownloaderDesktop`. Python-пакет: `video_downloader`.

## 2. Исходное состояние

- `ytdlpp` (Python/CustomTkinter, Windows) — «старая простая» версия: ссылка → 3 категории форматов → скачать/конвертировать. Эталон семантики и источник updater'а yt-dlp/ffmpeg под Windows.
- `ytdlp_android` (Kotlin/Compose, v0.5.7) — **эталон функционала и UI**. Ядро `core/` почти платформонезависимо и переносится в Python.

## 3. Ключевые упрощения на десктопе (по сравнению с Android)

1. **`curl_cffi` / `--impersonate`** — не нужна сборка NDK/Go/BoringSSL: standalone-бинарь yt-dlp уже содержит curl_cffi. Просто добавляем `--impersonate chrome` для YouTube/PornHub.
2. **Нет youtubedl-android/AAR** и ELF-патчей — десктоп запускает **нативные** `yt-dlp` и `ffmpeg` как дочерние процессы (как уже делает `ytdlpp`).
3. **Нет WebView-харвестера PornHub** — PornHub идёт через `--impersonate` (на Android это был запасной путь, не доведённый; на десктопе — основной).
4. **Нет MediaStore/SAF/foreground-service** — обычная файловая система, temp-каталог → публикация в выбранную папку.
5. **Отмена** — `process.terminate()`/`kill()` вместо `destroyProcessById`.

## 4. Архитектура

```
video_downloader/
  core/            # чистая логика, без Qt (юнит-тестируется)
    models.py       # RawFormat, FormatItem, Formats
    formats_json.py # разбор yt-dlp -J (одиночное + плейлист)
    formats_parser.py  # категории, дедуп, язык ru, склейка видео+аудио, сортировки
    format_picker.py   # контейнеры, качество, бейджи, mergedId/bytes
    download_errors.py # DRM-список + humanize (~18 категорий)
    vk_playlist.py     # POST al_video.php, коды 0/3/4
    vk_channel.py      # regex канала
    rutube_quality.py  # веб-API + мастер-плейлист до 4K
    ph_cookies.py      # netscape-cookies + is_pornhub
    playlist_resolver.py  # --flat-playlist --print @@entry
    playlist_progress.py  # @@item/@@file/счётчик/процент, снапшот
    settings.py       # SettingsStore (JSON-файл)
    links.py          # OWNER/REPO/RELEASES_API
    themes.py         # 6 палитр
    i18n.py           # строки RU/EN (порт strings.xml)
    thumbnails.py     # кэш миниатюр (LRU)
    crashlog.py       # uncaught hook → файл отчёта
  engine/
    tools.py          # runner yt-dlp/ffmpeg (subprocess), --version, --impersonate
    updater.py        # скачать/обновить standalone yt-dlp + ffmpeg (Win/Linux)
    formats_repo.py   # FormatsRepository: -J, RuTube/VK/PH ветки
    downloader.py     # DownloadManager: слоты 2/5/10, очередь, плейлисты, публикация
    storage.py        # temp → публикация, sanitize, mime, unique-имя
    tasks.py          # DownloadTasks (незавершённые, JSON)
    history.py        # DownloadHistory (JSON, лимит 100, exists)
    app_update.py     # GitHub Releases + скачивание
  ui/                # PySide6
    main_window.py    # боковая навигация: Главная/Загрузки/Настройки
    link_screen.py    # URL-пилюля, категории, контейнеры, качество, конверсия
    library_screen.py # табы Все/Загрузка/Готово, карточки, шторка серий
    settings_screen.py
    widgets.py        # плашка прогресса, слайдер, карточки
    theme.py          # применение палитр (QSS)
  app.py             # точка входа
tests/               # pytest
```

**Движок загрузки:** `subprocess.Popen` на standalone `yt-dlp` с флагами
`--newline --no-quiet --progress --print ... --impersonate chrome --ffmpeg-location <bin>`;
вывод разбирается построчно (процент/ETA/`@@item`/`@@file`/`@@entry` — та же схема, что в Android).

**Хранение:** конфиг/задачи/история — JSON-файлы в каталоге данных приложения
(Windows `%APPDATA%/VideoDownloader`, Linux `~/.local/share/videodownloader`),
миниатюры — кэш-каталог.

## 5. Маппинг Kotlin → Python

| Android (core) | Python |
|---|---|
| `FormatsModels.kt` | `models.py` |
| `FormatsJson.kt` | `formats_json.py` |
| `FormatsParser.kt` | `formats_parser.py` |
| `FormatPicker.kt` | `format_picker.py` |
| `DownloadErrors.kt` | `download_errors.py` |
| `VkPlaylist.kt` / `VkChannel.kt` | `vk_playlist.py` / `vk_channel.py` |
| `RuTubeQuality.kt` | `rutube_quality.py` |
| `PhCookies.kt` (PhHarvest не нужен) | `ph_cookies.py` |
| `PlaylistResolver.kt` / `PlaylistProgress.kt` | `playlist_resolver.py` / `playlist_progress.py` |
| `SettingsStore.kt` | `settings.py` |
| `Links.kt` | `links.py` |
| `AppUpdate.kt` / `UpdateInstaller.kt` | `app_update.py` (позже) |
| `ThumbnailCache.kt` | `thumbnails.py` |
| `DownloadManager.kt` | `downloader.py` |
| `DownloadTasks.kt` / `DownloadHistory.kt` / `DownloadStorage.kt` | `tasks.py` / `history.py` / `storage.py` |
| `YtDlp.kt` (инициализация/статусы) | `tools.py` + `updater.py` |
| `AppTheme`/`Palette.kt` | `themes.py` |
| `strings.xml` + `values-en` | `i18n.py` |

## 6. Фазы

### Фаза 0 — каркас и чистое ядро (текущая)
- Структура пакета, `pyproject.toml`, `requirements.txt` (PySide6; dev: pytest).
- `models`, `formats_json`, `formats_parser`, `format_picker`, `download_errors`, `links`, `themes`, `i18n` (RU/EN), `settings`.
- pytest: порт тестов `FormatsParserTest`/`FormatPickerTest`/`DownloadErrors`/`FormatsJson`.
- DoD: `pytest` зелёный, ядро импортируется без Qt.

### Фаза 1 — инструменты (yt-dlp/ffmpeg) и updater
- `engine/tools.py` (runner), `engine/updater.py` (standalone-бинарь под ОС, порт `ytdlpp/updater.py` + Linux).
- Статусы «Проверить/Обновить/Переустановить», индикатор версии.
- DoD: `yt-dlp --version`, `ffmpeg -version`, обновление до свежей версии на Windows.

### Фаза 2 — экран ссылки и выбор формата
- `engine/formats_repo.py` (порт `FormatsRepository.fetch` с RuTube/VK/PH ветками).
- UI `link_screen` + `widgets` + тема QSS.
- DoD: ввод URL → категории/контейнеры/качество/конверсия, ошибки понятны.

### Фаза 3 — DownloadManager, публикация, история
- `downloader.py` (слоты/очередь/отмена/повтор), `storage.py`, `tasks.py`, `history.py`, `thumbnails.py`.
- UI: прогресс, библиотека, открытие файла.
- DoD: одиночное скачивание, сохранение, история, отмена, повтор.

### Фаза 4 — плейлисты и параллельные серии
- `playlist_resolver.py`, `playlist_progress.py`; последовательный и параллельный режимы; «шторка» серий; `vk_playlist.py`.
- DoD: плейлист RuTube/YouTube/VK, файлы в подпапке, отмена гасит все процессы.

### Фаза 5 — специфика площадок
- `rutube_quality.py` (4K), ошибка VK-канала, PornHub через `--impersonate`, YouTube ru-дорожка + `error_youtube_bot`.
- DoD: RuTube 4K, PH, VK-канал понятно объяснён, YouTube бот-ошибка.

### Фаза 6 — настройки, темы, язык, автообновление
- Полный `settings_screen`, 6 палитр, RU/EN, `app_update.py` (GitHub Releases).
- Папка сохранения: по умолчанию **рядом с программой** (portable) или **по выбору пользователя**.
- DoD: все настройки работают, смена темы/языка без перезапуска.

### Фаза 7 — упаковка и релиз
- PyInstaller: Windows `--onefile`/onedir + yt-dlp.exe/ffmpeg.exe/ffprobe.exe.
- Linux: onedir + AppImage (appimagetool), манифест Flatpak.
- GitHub Actions (сборка обеих ОС), README/CHANGELOG/THIRD_PARTY_NOTICES.
- DoD: переносимый exe запускается на чистой Windows; AppImage на SteamDeck.

### Фаза 8 — полировка и документация
- crashlog, полный i18n-проход, edge-кейсы, финальный аудит.

## 7. Риски и открытые вопросы

1. **PornHub через `--impersonate`** на десктопе не проверен живьём (на Android проверялся только WebView-путь). Требует проверки на реальной ссылке в Фазе 5.
2. **SteamDeck (SteamOS, immutable root)** — AppImage работает без root; Flatpak — предпочтительный, но сложнее манифест. Начать с AppImage.
3. **Windows-пути и reserved-имена** (`CON`, `AUX`, хвостовые точки/пробелы) — `sanitize()` должен это учитывать; добавить тесты.
4. **Запрет импорта cookies** — переносится: без `--cookies`, только имперсонация.
5. **Имперсонация не лечит «грязный» IP/VPN** — поведение сохранится, документировать.
6. **Самообновление десктоп-приложения** (замена запущенного exe/AppImage) — нетривиально; на MVP — «Проверить + открыть страницу релиза», автозамена — отдельно.
7. **Иконка** — в Android-иконке логотип YouTube; для публикации нужна безопасная иконка (сгенерированные `particle-tree-no-logo-*.png` — кандидаты).

## 8. Правила работы (перенос из проекта)

- Комментарии/планы/задачи — на русском.
- Git-операции не выполняю сам (репозиторий и push — действия пользователя).
- Изменения — только по прямому запросу.
- Лог сессии — каждый раз новый файл (см. `logs/`).
