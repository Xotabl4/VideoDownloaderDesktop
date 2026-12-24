"""Шесть цветовых палитр. Порт `AppTheme` + `Palette.kt` (значения цветов совпадают)."""

from __future__ import annotations

from dataclasses import dataclass

# Фиксированные цвета, общие для всех палитр (как в Android).
SUCCESS_GREEN = "#35C56B"
EMERALD = "#0E7A52"


@dataclass(frozen=True)
class PaletteColors:
    background: str
    surface: str
    surface_high: str
    text_primary: str
    text_secondary: str
    outline: str
    primary: str
    primary_container: str
    pill_background: str
    pill_text: str
    error: str


@dataclass(frozen=True)
class AppTheme:
    key: str
    is_dark: bool
    colors: PaletteColors


PALETTES: dict[str, AppTheme] = {
    "indigo": AppTheme(
        "indigo",
        True,
        PaletteColors("#0E1116", "#161B22", "#1D2330", "#F2F3F7", "#9AA4B2", "#2A3242",
                      "#7C6CF6", "#5A4FD6", "#F1EFFA", "#1B1B22", "#FF6B6B"),
    ),
    "oled": AppTheme(
        "oled",
        True,
        PaletteColors("#000000", "#121417", "#1A1E22", "#F2F5F3", "#8F9AA2", "#23282E",
                      "#00E5A0", "#00B37E", "#E9FBF3", "#0D2B22", "#FF6B6B"),
    ),
    "midnight": AppTheme(
        "midnight",
        True,
        PaletteColors("#0A0F1E", "#141B2E", "#1C2438", "#EDF0F8", "#93A0B8", "#2A3550",
                      "#4C8DFF", "#3667C4", "#EAF1FF", "#14233F", "#FF6B6B"),
    ),
    "graphite": AppTheme(
        "graphite",
        True,
        PaletteColors("#101113", "#1B1D20", "#26282C", "#F2F1EE", "#9B9C99", "#303338",
                      "#FFB74D", "#CC8F33", "#FFF3E0", "#2A1E05", "#FF6B6B"),
    ),
    "cosmos": AppTheme(
        "cosmos",
        True,
        PaletteColors("#120A18", "#1E1526", "#2A1E35", "#F4ECFA", "#A998B8", "#3A2B4A",
                      "#C084FC", "#9660D4", "#F3E8FF", "#241238", "#FF6B6B"),
    ),
    "paper": AppTheme(
        "paper",
        False,
        PaletteColors("#F7F7F9", "#FFFFFF", "#ECEDF2", "#14161C", "#5B6070", "#C9CBD8",
                      "#5B5BD6", "#E4E0FF", "#FFFFFF", "#14161C", "#B3261E"),
    ),
}

# Миграция старого значения «light» → «Бумага»; «dark» → «Индиго».
_LEGACY = {"light": "paper", "dark": "indigo"}


def theme_from(value: str | None) -> AppTheme:
    key = _LEGACY.get(value or "", value or "indigo")
    return PALETTES.get(key, PALETTES["indigo"])
