"""Dark theme (palette + stylesheet) for the whole application."""

ACCENT = "#4f9cf9"
BG = "#15181d"
BG_PANEL = "#1c2027"
BG_RAISED = "#232830"
BORDER = "#2e343d"
TEXT = "#e8eaed"
TEXT_DIM = "#9aa3af"
AMBER = "#f5a623"
RED = "#e5534b"
GREEN = "#3fb950"

STYLESHEET = f"""
* {{
    font-family: 'Segoe UI', 'Noto Sans', sans-serif;
    font-size: 13px;
    color: {TEXT};
}}
QMainWindow, QDialog {{ background-color: {BG}; }}
QWidget#page {{ background-color: {BG}; }}

/* ---------- sidebar ---------- */
QFrame#sidebar {{
    background-color: {BG_PANEL};
    border-right: 1px solid {BORDER};
}}
QLabel#appTitle {{
    font-size: 20px; font-weight: bold; color: {TEXT};
    padding: 18px 16px 2px 16px;
}}
QLabel#appSubtitle {{
    font-size: 11px; color: {TEXT_DIM}; padding: 0 16px 14px 16px;
}}
QPushButton[nav="true"] {{
    background: transparent; border: none; border-radius: 8px;
    text-align: left; padding: 10px 14px; margin: 2px 10px;
    font-size: 14px; color: {TEXT_DIM};
}}
QPushButton[nav="true"]:hover {{ background-color: {BG_RAISED}; color: {TEXT}; }}
QPushButton[nav="true"]:checked {{
    background-color: {ACCENT}; color: #ffffff; font-weight: 600;
}}

/* ---------- generic ---------- */
QLabel#pageTitle {{ font-size: 22px; font-weight: bold; }}
QLabel#dim {{ color: {TEXT_DIM}; }}
QLabel#emptyTitle {{ font-size: 17px; font-weight: 600; color: {TEXT_DIM}; }}
QLabel#emptyHint {{ font-size: 13px; color: {TEXT_DIM}; }}

QPushButton {{
    background-color: {BG_RAISED}; border: 1px solid {BORDER};
    border-radius: 7px; padding: 7px 16px;
}}
QPushButton:hover {{ background-color: #2b313b; }}
QPushButton:pressed {{ background-color: #20252d; }}
QPushButton:disabled {{ color: {TEXT_DIM}; background-color: {BG_PANEL}; }}
QPushButton[accent="true"] {{
    background-color: {ACCENT}; border: none; color: white; font-weight: 600;
}}
QPushButton[accent="true"]:hover {{ background-color: #3d8df0; }}
QPushButton[danger="true"]:hover {{ background-color: {RED}; color: white; }}

QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QDoubleSpinBox, QTextEdit {{
    background-color: {BG_RAISED}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 6px 8px;
    selection-background-color: {ACCENT};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
    border: 1px solid {ACCENT};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{
    image: none; border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 5px solid {TEXT_DIM}; margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {BG_RAISED}; border: 1px solid {BORDER};
    selection-background-color: {ACCENT};
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QDateEdit::up-button, QDateEdit::down-button,
QTimeEdit::up-button, QTimeEdit::down-button {{
    background-color: {BG_RAISED}; border: none; width: 16px;
}}

QCalendarWidget QWidget {{ background-color: {BG_RAISED}; }}
QCalendarWidget QAbstractItemView {{ selection-background-color: {ACCENT}; }}

/* ---------- tables ---------- */
QTableWidget {{
    background-color: {BG_PANEL}; border: 1px solid {BORDER};
    border-radius: 8px; gridline-color: {BORDER};
    alternate-background-color: #20242c;
}}
QTableWidget::item {{ padding: 4px 8px; border: none; background-color: {BG_PANEL}; }}
QTableWidget::item:alternate {{ background-color: #20242c; }}
QTableWidget::item:selected {{ background-color: {ACCENT}; color: white; }}
QHeaderView::section {{
    background-color: {BG_RAISED}; border: none;
    border-bottom: 1px solid {BORDER}; border-right: 1px solid {BORDER};
    padding: 7px 8px; font-weight: 600; color: {TEXT_DIM};
}}
QTableCornerButton::section {{ background-color: {BG_RAISED}; border: none; }}

/* ---------- cards ---------- */
QFrame[card="true"] {{
    background-color: {BG_PANEL}; border: 1px solid {BORDER}; border-radius: 10px;
}}
QLabel[statValue="true"] {{ font-size: 28px; font-weight: bold; color: {ACCENT}; }}
QLabel[statLabel="true"] {{ font-size: 12px; color: {TEXT_DIM}; }}
QLabel[warnAmber="true"] {{ color: {AMBER}; }}
QLabel[warnRed="true"] {{ color: {RED}; }}
QLabel[ok="true"] {{ color: {GREEN}; }}

/* ---------- misc ---------- */
QScrollBar:vertical {{ background: {BG}; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #3d4450; }}
QScrollBar:horizontal {{ background: {BG}; height: 10px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {BORDER}; border-radius: 5px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}

QMessageBox {{ background-color: {BG_PANEL}; }}
QToolTip {{
    background-color: {BG_RAISED}; color: {TEXT};
    border: 1px solid {BORDER}; padding: 4px;
}}
QGroupBox {{
    border: 1px solid {BORDER}; border-radius: 8px;
    margin-top: 10px; padding-top: 8px; font-weight: 600;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 4px; }}
"""


def apply_theme(app) -> None:
    """Apply the dark palette and stylesheet to a QApplication.

    The palette covers everything the stylesheet doesn't reach (alternating
    table rows, header filler areas, native dialogs).
    """
    from PySide6.QtGui import QColor, QPalette

    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: BG,
        QPalette.ColorRole.WindowText: TEXT,
        QPalette.ColorRole.Base: BG_PANEL,
        QPalette.ColorRole.AlternateBase: "#20242c",
        QPalette.ColorRole.Text: TEXT,
        QPalette.ColorRole.Button: BG_RAISED,
        QPalette.ColorRole.ButtonText: TEXT,
        QPalette.ColorRole.ToolTipBase: BG_RAISED,
        QPalette.ColorRole.ToolTipText: TEXT,
        QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: "#ffffff",
        QPalette.ColorRole.PlaceholderText: TEXT_DIM,
        QPalette.ColorRole.Link: ACCENT,
    }
    for role, color in roles.items():
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
