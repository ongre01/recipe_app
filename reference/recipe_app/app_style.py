"""Global application stylesheet — forced light theme for consistent appearance."""

APP_STYLESHEET = """
/* ─── Global Base ─── */
QMainWindow, QWidget, QDialog {
    background-color: #F5F5F5;
    color: #212121;
    font-family: "Segoe UI", "맑은 고딕", sans-serif;
    font-size: 12px;
}

/* ─── QGroupBox ─── */
QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #BDBDBD;
    border-radius: 4px;
    margin-top: 14px;
    padding: 10px 6px 6px 6px;
    font-weight: bold;
    color: #212121;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 2px 8px;
    background-color: #FFFFFF;
    border: 1px solid #BDBDBD;
    border-radius: 3px;
    color: #1565C0;
}

/* ─── QLabel ─── */
QLabel {
    color: #212121;
    background: transparent;
}

/* ─── QPushButton ─── */
QPushButton {
    background-color: #E0E0E0;
    color: #212121;
    border: 1px solid #BDBDBD;
    border-radius: 3px;
    padding: 4px 12px;
    min-height: 22px;
}
QPushButton:hover {
    background-color: #D0D0D0;
    border-color: #9E9E9E;
}
QPushButton:pressed {
    background-color: #BDBDBD;
}
QPushButton:disabled {
    background-color: #EEEEEE;
    color: #9E9E9E;
    border-color: #E0E0E0;
}
QPushButton:checked {
    background-color: #1976D2;
    color: #FFFFFF;
    border: 2px solid #0D47A1;
    font-weight: bold;
}

/* ─── QComboBox ─── */
QComboBox {
    background-color: #FFFFFF;
    color: #212121;
    border: 1px solid #BDBDBD;
    border-radius: 3px;
    padding: 3px 8px;
    min-height: 22px;
}
QComboBox:hover {
    border-color: #1976D2;
}
QComboBox::drop-down {
    border-left: 1px solid #BDBDBD;
    width: 20px;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #212121;
    border: 1px solid #BDBDBD;
    selection-background-color: #BBDEFB;
    selection-color: #212121;
}

/* ─── QSpinBox / QDoubleSpinBox ─── */
QSpinBox, QDoubleSpinBox {
    background-color: #FFFFFF;
    color: #212121;
    border: 1px solid #BDBDBD;
    border-radius: 2px;
    padding: 2px 4px;
}
QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #1976D2;
}
QSpinBox:disabled, QDoubleSpinBox:disabled {
    background-color: #EEEEEE;
    color: #9E9E9E;
}

/* ─── QTableWidget ─── */
QTableWidget {
    background-color: #FFFFFF;
    color: #212121;
    gridline-color: #E0E0E0;
    border: 1px solid #BDBDBD;
    selection-background-color: #BBDEFB;
    selection-color: #212121;
}
QTableWidget QTableCornerButton::section {
    background-color: #F5F5F5;
    border: 1px solid #E0E0E0;
}
QHeaderView::section {
    background-color: #EEEEEE;
    color: #424242;
    border: 1px solid #E0E0E0;
    padding: 4px;
    font-weight: bold;
}

/* ─── QTextEdit (comm log) ─── */
QTextEdit {
    background-color: #FAFAFA;
    color: #212121;
    border: 1px solid #BDBDBD;
    border-radius: 2px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 11px;
}

/* ─── QProgressBar ─── */
QProgressBar {
    background-color: #E0E0E0;
    color: #212121;
    border: 1px solid #BDBDBD;
    border-radius: 3px;
    text-align: center;
    min-height: 18px;
}
QProgressBar::chunk {
    background-color: #42A5F5;
    border-radius: 2px;
}

/* ─── QCheckBox ─── */
QCheckBox {
    color: #212121;
    spacing: 5px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #9E9E9E;
    border-radius: 2px;
    background-color: #FFFFFF;
}
QCheckBox::indicator:checked {
    background-color: #1976D2;
    border-color: #1565C0;
}
QCheckBox::indicator:disabled {
    background-color: #EEEEEE;
    border-color: #E0E0E0;
}

/* ─── QSplitter ─── */
QSplitter::handle {
    background-color: #E0E0E0;
    width: 3px;
}
QSplitter::handle:hover {
    background-color: #90CAF9;
}

/* ─── QStatusBar ─── */
QStatusBar {
    background-color: #EEEEEE;
    color: #424242;
    border-top: 1px solid #BDBDBD;
}

/* ─── Scrollbars ─── */
QScrollBar:vertical {
    background: #F5F5F5;
    width: 12px;
    border: none;
}
QScrollBar::handle:vertical {
    background: #BDBDBD;
    border-radius: 4px;
    min-height: 30px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background: #9E9E9E;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #F5F5F5;
    height: 12px;
    border: none;
}
QScrollBar::handle:horizontal {
    background: #BDBDBD;
    border-radius: 4px;
    min-width: 30px;
    margin: 2px;
}
QScrollBar::handle:horizontal:hover {
    background: #9E9E9E;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ─── QToolTip ─── */
QToolTip {
    background-color: #424242;
    color: #FFFFFF;
    border: 1px solid #616161;
    padding: 4px;
    border-radius: 2px;
}

/* ─── Named object styles ─── */

/* Connection bar */
#connectionBar {
    background-color: #E3F2FD;
    border-bottom: 2px solid #90CAF9;
}

/* Send command buttons */
#btnSendRecipe, #btnSendCooling, #btnSendRefwave {
    background-color: #E3F2FD;
    color: #1565C0;
    border: 1px solid #90CAF9;
    font-weight: bold;
}
#btnSendRecipe:hover, #btnSendCooling:hover, #btnSendRefwave:hover {
    background-color: #BBDEFB;
    border-color: #64B5F6;
}
"""
