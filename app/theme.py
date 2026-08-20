"""Broadsheet's tokens, translated from the artboard's CSS custom properties
into a Qt palette, a stylesheet and a few font helpers.

Qt stylesheets have no letter-spacing, so the kickers and counters that the
design sets in tracked-out monospace get their fonts built in code instead.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QColor, QFont

SERIF = "Frank Ruhl Libre"
MONO_STACK = ["Menlo", "DejaVu Sans Mono", "Consolas", "Courier New", "monospace"]


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    surface: str
    text: str
    divider: str
    accent: str
    accent_hover: str
    danger: str
    dot_open: str
    # tag background / foreground per status
    tags: dict[str, tuple[str, str]]


LIGHT = Theme(
    name="light",
    bg="#f3f2f2",
    surface="#eae9e9",
    text="#201e1d",
    divider="rgba(32, 30, 29, 41)",
    accent="#0088b0",
    accent_hover="#1186ac",
    danger="#aa0b56",
    dot_open="#d6006c",
    tags={
        "urgent": ("#ffdee6", "#aa0b56"),
        "important": ("#fff1f4", "#790e3d"),
        "open": ("#eae7e7", "#444141"),
        "in_progress": ("#cbeeff", "#004961"),
        "stuck": ("#f8f4f4", "#7d7979"),
        "done": ("#e9f8ff", "#006786"),
        "cancelled": ("#f8f4f4", "#605d5d"),
    },
)

DARK = Theme(
    name="dark",
    bg="#141618",
    surface="#1e2124",
    text="#ece9e5",
    divider="rgba(236, 233, 229, 46)",
    accent="#62c5ee",
    accent_hover="#99e0ff",
    danger="#ff90b1",
    dot_open="#ff458e",
    tags={
        "urgent": ("rgba(255, 69, 142, 41)", "#ff90b1"),
        "important": ("rgba(255, 144, 177, 31)", "#ffc0d0"),
        "open": ("rgba(236, 233, 229, 23)", "rgba(236, 233, 229, 191)"),
        "in_progress": ("rgba(98, 197, 238, 41)", "#99e0ff"),
        "stuck": ("rgba(236, 233, 229, 13)", "rgba(236, 233, 229, 140)"),
        "done": ("rgba(98, 197, 238, 26)", "#62c5ee"),
        "cancelled": ("rgba(236, 233, 229, 13)", "rgba(236, 233, 229, 158)"),
    },
)

THEMES = {"light": LIGHT, "dark": DARK}


# Sizes are given in pixels throughout, matching the artboard's CSS one to one;
# Qt scales logical pixels for high-DPI screens on its own.
def mono(size: float, *, weight: QFont.Weight = QFont.Weight.Normal, spacing: float = 0.0) -> QFont:
    font = QFont()
    font.setFamilies(MONO_STACK)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPixelSize(round(size))
    font.setWeight(weight)
    if spacing:
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + spacing * 100)
    return font


def serif(size: float, *, weight: QFont.Weight = QFont.Weight.Normal, spacing: float = 0.0) -> QFont:
    font = QFont(SERIF)
    font.setPixelSize(round(size))
    font.setWeight(weight)
    if spacing:
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + spacing * 100)
    return font


def blend(color: str, over: str, alpha: float) -> str:
    """Flatten a translucent ink onto a known ground — for the places Qt will not
    composite for us, such as alternating table rows."""
    top, ground = QColor(color), QColor(over)
    mix = lambda a, b: round(b + (a - b) * alpha)
    return QColor(
        mix(top.red(), ground.red()), mix(top.green(), ground.green()), mix(top.blue(), ground.blue())
    ).name()


def stylesheet(theme: Theme) -> str:
    t = theme
    return f"""
QWidget {{
    color: {t.text};
}}
QWidget#Screen, QWidget#Board, QWidget#History, QWidget#Settings, QScrollArea, QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

/* — buttons — */
QPushButton {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 2px;
    padding: 9px 18px;
    font-size: 14px;
    font-weight: 700;
    color: {t.text};
}}
QPushButton:disabled {{ color: {blend(t.text, t.bg, 0.45)}; }}
QPushButton[variant="primary"] {{ background: {t.accent}; color: {t.bg}; }}
QPushButton[variant="primary"]:hover {{ background: {t.accent_hover}; }}
QPushButton[variant="secondary"] {{ border-color: {t.divider}; }}
QPushButton[variant="secondary"]:hover {{ background: {blend(t.text, t.bg, 0.07)}; }}
QPushButton[variant="ghost"] {{ color: {t.accent}; padding: 4px 6px; }}
QPushButton[variant="ghost"]:hover {{ background: {blend(t.accent, t.bg, 0.10)}; }}
QPushButton[variant="danger"] {{ color: {t.danger}; padding: 4px 6px; }}
QPushButton[variant="lock"] {{ color: {t.accent}; padding: 4px 6px; font-size: 11px; font-weight: 400; }}
QPushButton[variant="lock"]:hover {{ background: {blend(t.accent, t.bg, 0.10)}; }}
QPushButton[compact="true"] {{ font-size: 12px; }}
QPushButton[variant="danger"]:hover {{ background: {blend(t.danger, t.bg, 0.10)}; }}

/* tabs are buttons that latch */
QPushButton[variant="tab"] {{
    border: 1px solid {t.divider};
    background: transparent;
    color: {t.text};
    padding: 8px 14px;
    font-size: 11.5px;
    font-weight: 400;
}}
QPushButton[variant="tab"]:hover {{ background: {blend(t.text, t.bg, 0.06)}; }}
QPushButton[variant="tab"][active="true"] {{
    background: {t.accent};
    color: {t.bg};
    border-color: transparent;
}}

/* segmented control — the light/dark switch */
QPushButton[variant="seg"] {{
    border: 1px solid {t.divider};
    border-radius: 0;
    background: transparent;
    color: {t.text};
    padding: 7px 14px;
    font-size: 13px;
    font-weight: 400;
}}
QPushButton[variant="seg"]:hover {{ background: {blend(t.text, t.bg, 0.07)}; }}
QPushButton[variant="seg"]:checked {{ background: {t.accent}; color: {t.bg}; border-color: {t.accent}; }}

/* radios — the design's 16px ring that fills with accent when chosen */
QRadioButton {{ spacing: 8px; background: transparent; color: {t.text}; }}
QRadioButton::indicator {{ width: 16px; height: 16px; border-radius: 8px; border: 2px solid {t.divider}; background: transparent; }}
QRadioButton:hover::indicator {{ border-color: {t.accent}; }}
QRadioButton::indicator:checked {{ border: 4px solid {t.accent}; background: {t.bg}; }}

/* — inputs — */
QLineEdit, QTextEdit, QComboBox {{
    background: {t.surface};
    border: 1px solid {t.divider};
    border-radius: 2px;
    padding: 6px 10px;
    font-size: 14px;
    color: {t.text};
    selection-background-color: {t.accent};
    selection-color: {t.bg};
}}
QLineEdit#CodeInput {{ font-size: 20px; }}
QLineEdit:hover, QTextEdit:hover, QComboBox:hover {{ border-color: {blend(t.text, t.bg, 0.45)}; }}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{ border-color: {t.accent}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ width: 9px; height: 9px; }}
QComboBox QAbstractItemView {{
    background: {t.surface};
    border: 1px solid {t.divider};
    selection-background-color: {t.accent};
    selection-color: {t.bg};
    outline: none;
}}

/* — cards — */
QFrame#Card {{
    background: {t.surface};
    border: 1px solid {t.divider};
    border-radius: 2px;
}}
QFrame#Card[stuck="true"] {{ border-style: dashed; }}
QFrame#Card:hover {{ border-color: {blend(t.text, t.bg, 0.35)}; }}

QFrame#DropZone {{
    border: 1px dashed {t.divider};
    border-radius: 2px;
}}
QFrame#DropZone[kind="done"] {{ background: {blend(t.accent, t.bg, 0.07)}; }}
QFrame#DropZone[kind="cancel"] {{ background: {blend(t.text, t.bg, 0.04)}; }}
QFrame#DropZone[hot="true"] {{ border-color: {t.accent}; }}

/* — history table — */
QTableView {{
    background: transparent;
    border: none;
    gridline-color: transparent;
    font-size: 14px;
    selection-background-color: {blend(t.accent, t.bg, 0.14)};
    selection-color: {t.text};
    outline: none;
}}
QTableView::item {{ padding: 7px 10px; border-bottom: 1px solid {blend(t.text, t.bg, 0.08)}; }}
QHeaderView::section {{
    background: transparent;
    border: none;
    border-bottom: 1px solid {t.divider};
    padding: 8px 10px;
    color: {blend(t.text, t.bg, 0.60)};
    font-size: 11px;
    font-weight: 700;
}}
QHeaderView::section:hover {{ color: {t.accent}; }}

/* — dialog — */
QDialog {{ background: {t.surface}; }}

/* — scrollbars — */
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {blend(t.text, t.bg, 0.35)}; min-height: 30px; border-radius: 4px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {blend(t.text, t.bg, 0.35)}; min-width: 30px; border-radius: 4px; }}

QToolTip {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.divider}; }}
"""
