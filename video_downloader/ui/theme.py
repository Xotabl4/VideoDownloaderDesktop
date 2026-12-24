"""Применение палитр через QSS. Порт `Theme.kt` + `Palette.kt` (на Qt)."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from ..core import themes


def apply(app: QApplication, theme: themes.AppTheme) -> None:
    app.setStyleSheet(_qss(theme))


def _qss(theme: themes.AppTheme) -> str:
    c = theme.colors
    on_primary = "#FFFFFF"
    return f"""
QWidget {{
    color: {c.text_primary};
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
}}
QMainWindow, QDialog {{ background-color: {c.background}; }}
QLabel {{ background: transparent; }}
QFrame#sidebar {{
    background-color: {c.surface};
    border-right: 1px solid {c.outline};
}}
QFrame#card {{
    background-color: {c.surface};
    border: 1px solid {c.outline};
    border-radius: 10px;
}}
QLabel#title {{ font-size: 17px; font-weight: 600; }}
QLabel#cardHeader {{ color: {c.primary}; font-weight: 600; }}
QLabel#muted {{ color: {c.text_secondary}; font-size: 12px; }}
QLabel#error {{ color: {c.error}; }}
QPushButton {{
    background-color: {c.surface_high};
    color: {c.text_primary};
    border: 1px solid {c.outline};
    border-radius: 8px;
    padding: 8px 14px;
}}
QPushButton:hover {{ border-color: {c.primary}; }}
QPushButton:checked {{ background-color: {c.primary_container}; color: {on_primary}; border-color: {c.primary}; }}
QPushButton:disabled {{ color: {c.text_secondary}; }}
QPushButton#primary {{
    background-color: {c.primary};
    color: {on_primary};
    border: none;
    font-weight: 600;
}}
QPushButton#primary:hover {{ background-color: {c.primary_container}; }}
QPushButton#nav {{
    background: transparent;
    border: none;
    text-align: left;
    padding: 10px 14px;
    border-radius: 8px;
}}
QPushButton#nav:hover {{ background-color: {c.surface_high}; }}
QPushButton#nav:checked {{ background-color: {c.primary_container}; color: {on_primary}; }}
QLineEdit, QComboBox {{
    background-color: {c.surface};
    color: {c.text_primary};
    border: 1px solid {c.outline};
    border-radius: 8px;
    padding: 7px 10px;
    selection-background-color: {c.primary};
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {c.primary}; }}
QComboBox QAbstractItemView {{
    background-color: {c.surface};
    color: {c.text_primary};
    border: 1px solid {c.outline};
    selection-background-color: {c.primary_container};
}}
QListWidget {{
    background-color: {c.surface};
    color: {c.text_primary};
    border: 1px solid {c.outline};
    border-radius: 8px;
}}
QListWidget::item {{ padding: 9px; border-bottom: 1px solid {c.outline}; }}
QListWidget::item:selected {{ background-color: {c.primary_container}; color: {c.text_primary}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QProgressBar {{
    background-color: {c.surface_high};
    border: none;
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: {c.text_secondary};
}}
QProgressBar::chunk {{ background-color: {c.primary}; border-radius: 4px; }}
"""
