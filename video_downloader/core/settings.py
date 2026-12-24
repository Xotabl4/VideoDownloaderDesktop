"""РќР°СЃС‚СЂРѕР№РєРё РїСЂРёР»РѕР¶РµРЅРёСЏ: С‚РµРјР°, СЏР·С‹Рє, Р°РІС‚РѕРѕР±РЅРѕРІР»РµРЅРёРµ, С‡РёСЃР»Рѕ Р·Р°РіСЂСѓР·РѕРє, РїР°РїРєР°. РџРѕСЂС‚ `SettingsStore.kt`."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields

from . import paths

PARALLEL_MIN = 1
PARALLEL_MAX = 20

THEMES = ("indigo", "oled", "midnight", "graphite", "cosmos", "paper")
LANGUAGES = ("ru", "en")


@dataclass
class Settings:
    auto_update_ytdlp: bool = True
    theme: str = "indigo"
    language: str = "ru"
    parallel_downloads: int = 2
    destination: str = ""  # РїСѓСЃС‚Р°СЏ СЃС‚СЂРѕРєР° = РїР°РїРєР° Р·Р°РіСЂСѓР·РѕРє РїРѕ СѓРјРѕР»С‡Р°РЅРёСЋ


class SettingsStore:
    """РќР°СЃС‚СЂРѕР№РєРё, С…СЂР°РЅСЏС‰РёРµСЃСЏ РІ JSON-С„Р°Р№Р»Рµ (Р°РЅР°Р»РѕРі SharedPreferences)."""

    def __init__(self, path: str | None = None):
        self.path = path or str(paths.config_file())
        self._settings = Settings()
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        known = {f.name for f in fields(Settings)}
        for key, value in data.items():
            if key in known and value is not None:
                setattr(self._settings, key, value)
        self._normalize()

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(asdict(self._settings), f, ensure_ascii=False, indent=2)

    def _normalize(self) -> None:
        if self._settings.theme not in THEMES:
            self._settings.theme = "indigo"
        if self._settings.language not in LANGUAGES:
            self._settings.language = "ru"
        if not (PARALLEL_MIN <= self._settings.parallel_downloads <= PARALLEL_MAX):
            self._settings.parallel_downloads = 2

    # -- РґРѕСЃС‚СѓРї Рє Р·РЅР°С‡РµРЅРёСЏРј ------------------------------------------------
    @property
    def auto_update_ytdlp(self) -> bool:
        return self._settings.auto_update_ytdlp

    @property
    def theme(self) -> str:
        return self._settings.theme

    @property
    def language(self) -> str:
        return self._settings.language

    @property
    def parallel_downloads(self) -> int:
        return self._settings.parallel_downloads

    @property
    def destination(self) -> str:
        return self._settings.destination

    # -- РёР·РјРµРЅРµРЅРёРµ (СЃРѕС…СЂР°РЅСЏРµС‚ СЃСЂР°Р·Сѓ) --------------------------------------
    def set_auto_update_ytdlp(self, value: bool) -> None:
        self._settings.auto_update_ytdlp = value
        self.save()

    def set_theme(self, value: str) -> None:
        self._settings.theme = value
        self._normalize()
        self.save()

    def set_language(self, value: str) -> None:
        self._settings.language = value
        self._normalize()
        self.save()

    def set_parallel_downloads(self, value: int) -> None:
        self._settings.parallel_downloads = value
        self._normalize()
        self.save()

    def set_destination(self, value: str) -> None:
        self._settings.destination = value
        self.save()
