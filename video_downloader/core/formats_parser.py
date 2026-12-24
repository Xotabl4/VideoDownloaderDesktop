"""Разбор форматов: категории по кодекам, склейка видео с лучшей аудиодорожкой,
сортировка и подписи размеров. Порт `FormatsParser.kt`."""

from __future__ import annotations

from dataclasses import replace

from .models import FormatItem, Formats, RawFormat

NO_CODEC = "none"
PREFERRED_LANGUAGES = ("ru",)


def resolution_label(width: int, height: int) -> str:
    if width == 0 and height == 0:
        return "Unknown"
    max_dim = max(width, height)
    if max_dim >= 3800:
        return "2160p 4K"
    if max_dim >= 2500:
        return "1440p HD"
    if max_dim >= 1900:
        return "1080p HD"
    if max_dim >= 1200:
        return "720p"
    if max_dim >= 800:
        return "480p"
    if max_dim >= 600:
        return "360p"
    if max_dim >= 400:
        return "240p"
    if max_dim >= 250:
        return "144p"
    return f"{height}p"


def size_label(bytes_: int) -> str:
    """Аналог `f"{mb:.1f} MB".replace(".0", "")`; для нуля — `? MB`."""
    if bytes_ <= 0:
        return "? MB"
    megabytes = bytes_ / 1024.0 / 1024.0
    return f"{megabytes:.1f}".replace(".0", "") + " MB"


def fps_label(fps: float) -> str | None:
    if fps <= 0.0:
        return None
    if fps % 1.0 == 0.0:
        return f"{int(fps)}fps"
    return f"{fps:.2f}".rstrip("0").rstrip(".") + "fps"


def format_duration(seconds: int) -> str:
    if seconds <= 0:
        return ""
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def build(
    title: str,
    raw: list[RawFormat],
    thumbnail: str = "",
    duration_seconds: int = 0,
    playlist_title: str = "",
    playlist_count: int = 0,
    is_playlist: bool = False,
) -> Formats:
    video_audio: list[FormatItem] = []
    video_only: list[FormatItem] = []
    audio_only: list[FormatItem] = []

    for f in _dedupe(_filter_preferred_language(raw)):
        ext = (f.ext or "").strip() or "unknown"
        vcodec = (f.vcodec or "").strip() or NO_CODEC
        acodec = (f.acodec or "").strip() or NO_CODEC
        filesize = f.filesize or f.filesize_approx or 0
        height = f.height or 0
        width = f.width or 0
        tbr = f.tbr or 0.0
        fps = f.fps or 0.0
        dynamic_range = (f.dynamic_range or "").strip()
        if dynamic_range == "SDR":
            dynamic_range = ""
        language = (f.language or "").strip().upper()
        language_suffix = f" · {language}" if language else ""

        has_video = vcodec != NO_CODEC
        has_audio = acodec != NO_CODEC

        size_str = size_label(filesize)
        vcodec_short = vcodec.split(".")[0] if has_video else "None"
        acodec_short = acodec.split(".")[0] if has_audio else "None"
        codec_str = f"V: {vcodec_short} / A: {acodec_short}"
        extras = " ".join(x for x in (fps_label(fps), dynamic_range) if x)

        if has_video:
            extra_str = f" {extras}" if extras else ""
            short_desc = f"[{ext}] {resolution_label(width, height)}{extra_str}{language_suffix} - {int(tbr)}k - {size_str}"
        else:
            short_desc = f"[{ext}] Аудио{language_suffix} - {int(tbr)}k - {size_str}"

        tooltip = f"Кодеки: {codec_str}\nБитрейт: {int(tbr)}k\nРазмер: {size_str}"
        if language:
            tooltip += f"\nЯзык: {language}"

        item = FormatItem(
            format_id=f.format_id,
            short_desc=short_desc,
            tooltip=tooltip,
            ext=ext,
            width=width,
            height=height,
            tbr=tbr,
            has_video=has_video,
            has_audio=has_audio,
            download_id=f.format_id or "",
            raw_filesize=filesize,
            vcodec_short=vcodec_short,
            acodec_short=acodec_short,
            fps=fps,
            dynamic_range=dynamic_range,
            language=language,
        )

        if has_video and has_audio:
            video_audio.append(item)
        elif has_video:
            video_only.append(item)
        elif has_audio:
            audio_only.append(item)

    video_only.sort(key=_video_sort_key, reverse=True)
    audio_only.sort(key=_audio_sort_key, reverse=True)
    video_audio.sort(key=_video_sort_key, reverse=True)

    # Каждый видеоформат дополняется подходящей аудиодорожкой.
    combined_video: list[FormatItem] = []
    for item in video_only:
        best_audio = None
        if item.ext == "mp4":
            best_audio = next((a for a in audio_only if a.ext == "m4a"), None)
        elif item.ext == "webm":
            best_audio = next((a for a in audio_only if a.ext in ("webm", "opus")), None)
        if best_audio is None and audio_only:
            best_audio = audio_only[0]

        if best_audio is not None:
            combined_tbr = item.tbr + best_audio.tbr
            combined_size = item.raw_filesize + best_audio.raw_filesize
            size_str = size_label(combined_size)
            codec_str = f"V: {item.vcodec_short} / A: {best_audio.acodec_short}"
            tooltip = f"Кодеки: {codec_str}\nБитрейт: {int(combined_tbr)}k\nРазмер: {size_str}"
            if best_audio.language:
                tooltip += f"\nЯзык: {best_audio.language}"
            combined_video.append(
                replace(
                    item,
                    short_desc=f"[{item.ext}] {resolution_label(item.width, item.height)} - {int(combined_tbr)}k - {size_str}",
                    tooltip=tooltip,
                    download_id=f"{item.format_id}+{best_audio.format_id}",
                    language=best_audio.language,
                    acodec_short=best_audio.acodec_short,
                    has_audio=True,
                )
            )
        else:
            combined_video.append(
                replace(
                    item,
                    download_id=f"{item.format_id}+bestaudio/best",
                    tooltip=item.tooltip.replace("A: None", "A: Авто (Лучшее доступное)"),
                )
            )

    combined_video.extend(video_audio)
    combined_video.sort(key=_video_sort_key, reverse=True)

    return Formats(
        title=title,
        video_audio=combined_video,
        video_only=video_only,
        audio_only=audio_only,
        thumbnail=thumbnail,
        duration_seconds=duration_seconds,
        playlist_title=playlist_title,
        playlist_count=playlist_count,
        is_playlist=is_playlist,
    )


def _video_sort_key(item: FormatItem) -> tuple[int, int, float]:
    # Десктоп: mp4 важнее webm, затем высота, затем битрейт (по убыванию → reverse=True).
    return (_ext_score(item.ext, "mp4", "webm"), item.height, item.tbr)


def _audio_sort_key(item: FormatItem) -> tuple[int, float]:
    # Десктоп: m4a важнее webm, затем битрейт.
    return (_ext_score(item.ext, "m4a", "webm"), item.tbr)


def _ext_score(ext: str, preferred: str, secondary: str) -> int:
    if ext == preferred:
        return 2
    if ext == secondary:
        return 1
    return 0


def _filter_preferred_language(raw: list[RawFormat]) -> list[RawFormat]:
    preferred = _preferred_language(raw)
    if preferred is None:
        return raw
    return [
        f
        for f in raw
        if not (f.language or "").strip() or _matches_language((f.language or "").lower(), preferred)
    ]


def _preferred_language(raw: list[RawFormat]) -> str | None:
    codes = [(f.language or "").lower() for f in raw if (f.language or "").strip()]
    for preferred in PREFERRED_LANGUAGES:
        if any(_matches_language(c, preferred) for c in codes):
            return preferred
    return None


def _matches_language(code: str, preferred: str) -> bool:
    return code == preferred or code.startswith(preferred + "-") or code.startswith(preferred + "_")


def _dedupe(raw: list[RawFormat]) -> list[RawFormat]:
    seen: dict[str, RawFormat] = {}
    for f in raw:
        vcodec = (f.vcodec or "").strip() or NO_CODEC
        has_video = vcodec != NO_CODEC
        key_parts = [f.ext, f.vcodec, f.acodec, f.height, int(f.fps or 0.0), f.dynamic_range]
        if not has_video:
            key_parts.append(int(f.tbr or 0.0))
        key = "|".join(str(x) for x in key_parts)
        existing = seen.get(key)
        if existing is None or _preferable(f, existing):
            seen[key] = f
    return list(seen.values())


def _preferable(candidate: RawFormat, current: RawFormat) -> bool:
    candidate_tbr = candidate.tbr or 0.0
    current_tbr = current.tbr or 0.0
    if candidate_tbr != current_tbr:
        return candidate_tbr > current_tbr
    return _is_hls(current.format_id) and not _is_hls(candidate.format_id)


def _is_hls(format_id: str | None) -> bool:
    fid = format_id or ""
    return "hls" in fid or "m3u8" in fid
