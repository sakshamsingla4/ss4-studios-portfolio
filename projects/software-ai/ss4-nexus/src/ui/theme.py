"""
SS4 NEXUS - Design System / Theme Engine
Central stylesheet provider for the entire application.
"""

from src.core.constants import *


def get_main_stylesheet(accent: str = COLOR_ACCENT_CYAN) -> str:
    return f"""
/* ═══════════════════════════════════════════════
   SS4 NEXUS — Global Stylesheet
   Theme: Dark Cyan Command Center
   ═══════════════════════════════════════════════ */

QWidget {{
    background-color: {COLOR_BG_DEEP};
    color: {COLOR_TEXT_PRIMARY};
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
    border: none;
    outline: none;
}}

QMainWindow {{
    background-color: {COLOR_BG_DEEP};
}}

/* ── Scrollbars ── */
QScrollBar:vertical {{
    background: {COLOR_BG_PANEL};
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {accent}66;
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {accent};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: {COLOR_BG_PANEL};
    height: 6px;
}}
QScrollBar::handle:horizontal {{
    background: {accent}66;
    border-radius: 3px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {accent};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── LineEdit ── */
QLineEdit {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 6px 10px;
    selection-background-color: {accent}44;
}}
QLineEdit:focus {{
    border: 1px solid {accent};
    background-color: {COLOR_BG_PANEL};
}}
QLineEdit::placeholder {{
    color: {COLOR_TEXT_DIM};
}}

/* ── TextEdit / PlainTextEdit ── */
QTextEdit, QPlainTextEdit {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 8px;
    selection-background-color: {accent}44;
}}
QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {accent};
}}

/* ── Buttons ── */
QPushButton {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {accent}22;
    border-color: {accent};
    color: {accent};
}}
QPushButton:pressed {{
    background-color: {accent}44;
}}
QPushButton:disabled {{
    color: {COLOR_TEXT_DIM};
    border-color: {COLOR_BORDER};
}}

QPushButton[class="primary"] {{
    background-color: {accent}22;
    border-color: {accent};
    color: {accent};
    font-weight: 600;
}}
QPushButton[class="primary"]:hover {{
    background-color: {accent}44;
}}
QPushButton[class="danger"] {{
    border-color: {COLOR_DANGER};
    color: {COLOR_DANGER};
}}
QPushButton[class="danger"]:hover {{
    background-color: {COLOR_DANGER}22;
}}

/* ── ComboBox ── */
QComboBox {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 6px 10px;
    min-width: 100px;
}}
QComboBox:hover {{
    border-color: {accent};
}}
QComboBox::drop-down {{
    border: none;
    width: 20px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {COLOR_TEXT_SECONDARY};
    margin-right: 6px;
}}
QComboBox QAbstractItemView {{
    background-color: {COLOR_BG_PANEL};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {accent}44;
    selection-background-color: {accent}33;
    outline: none;
}}

/* ── Tables ── */
QTableWidget, QTreeWidget, QListWidget {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    gridline-color: {COLOR_BORDER};
    alternate-background-color: {COLOR_BG_PANEL};
    selection-background-color: {accent}33;
    selection-color: {COLOR_TEXT_PRIMARY};
    outline: none;
}}
QHeaderView::section {{
    background-color: {COLOR_BG_PANEL};
    color: {accent};
    border: none;
    border-bottom: 1px solid {COLOR_BORDER};
    padding: 6px 8px;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected {{
    background-color: {accent}33;
    color: {COLOR_TEXT_PRIMARY};
}}
QTreeWidget::item:hover, QListWidget::item:hover {{
    background-color: {accent}18;
}}

/* ── Tabs ── */
QTabWidget::pane {{
    background-color: {COLOR_BG_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    top: -1px;
}}
QTabBar::tab {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_SECONDARY};
    border: 1px solid {COLOR_BORDER};
    padding: 7px 18px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}}
QTabBar::tab:selected {{
    background-color: {COLOR_BG_PANEL};
    color: {accent};
    border-bottom-color: {COLOR_BG_PANEL};
}}
QTabBar::tab:hover:!selected {{
    background-color: {accent}18;
    color: {COLOR_TEXT_PRIMARY};
}}

/* ── GroupBox ── */
QGroupBox {{
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    margin-top: 20px;
    padding: 12px;
    color: {COLOR_TEXT_SECONDARY};
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {accent};
    background-color: {COLOR_BG_DEEP};
}}

/* ── CheckBox ── */
QCheckBox {{
    color: {COLOR_TEXT_PRIMARY};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {COLOR_BORDER};
    border-radius: 3px;
    background-color: {COLOR_BG_CARD};
}}
QCheckBox::indicator:checked {{
    background-color: {accent};
    border-color: {accent};
}}
QCheckBox::indicator:hover {{
    border-color: {accent};
}}

/* ── Spinbox ── */
QSpinBox, QDoubleSpinBox {{
    background-color: {COLOR_BG_CARD};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 5px 8px;
}}
QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {accent};
}}

/* ── Slider ── */
QSlider::groove:horizontal {{
    height: 4px;
    background: {COLOR_BORDER};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {accent};
    width: 14px;
    height: 14px;
    border-radius: 7px;
    margin: -5px 0;
}}
QSlider::sub-page:horizontal {{
    background: {accent};
    border-radius: 2px;
}}

/* ── ProgressBar ── */
QProgressBar {{
    background-color: {COLOR_BG_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 4px;
    text-align: center;
    color: {COLOR_TEXT_PRIMARY};
    font-size: 11px;
    height: 12px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {accent}88, stop:1 {accent});
    border-radius: 3px;
}}

/* ── Label ── */
QLabel {{
    color: {COLOR_TEXT_PRIMARY};
    background: transparent;
}}

/* ── Splitter ── */
QSplitter::handle {{
    background-color: {COLOR_BORDER};
}}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical  {{ height: 1px; }}

/* ── Tooltip ── */
QToolTip {{
    background-color: {COLOR_BG_PANEL};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {accent}66;
    border-radius: 4px;
    padding: 5px 8px;
    font-size: 12px;
}}

/* ── Menu ── */
QMenu {{
    background-color: {COLOR_BG_PANEL};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {accent}44;
    border-radius: 6px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background-color: {accent}33;
    color: {accent};
}}
QMenu::separator {{
    height: 1px;
    background: {COLOR_BORDER};
    margin: 4px 8px;
}}

/* ── Frame ── */
QFrame[class="card"] {{
    background-color: {COLOR_BG_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
}}
QFrame[class="card-glow"] {{
    background-color: {COLOR_BG_CARD};
    border: 1px solid {accent}44;
    border-radius: 10px;
}}

/* ── Status bar ── */
QStatusBar {{
    background-color: {COLOR_BG_PANEL};
    color: {COLOR_TEXT_SECONDARY};
    border-top: 1px solid {COLOR_BORDER};
    font-size: 11px;
}}
"""


def get_sidebar_stylesheet(accent: str = COLOR_ACCENT_CYAN) -> str:
    return f"""
QWidget#Sidebar {{
    background-color: {COLOR_BG_PANEL};
    border-right: 1px solid {COLOR_BORDER};
}}
QPushButton#NavBtn {{
    background-color: transparent;
    color: {COLOR_TEXT_SECONDARY};
    border: none;
    border-radius: 8px;
    padding: 10px 12px;
    text-align: left;
    font-size: 13px;
}}
QPushButton#NavBtn:hover {{
    background-color: {accent}18;
    color: {COLOR_TEXT_PRIMARY};
}}
QPushButton#NavBtn[active="true"] {{
    background-color: {accent}28;
    color: {accent};
    border-left: 3px solid {accent};
}}
"""
