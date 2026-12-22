"""Communication log widget with TX/RX coloring and command labels."""

from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTextEdit, QFileDialog, QGroupBox,
)
from PySide6.QtGui import QTextCursor, QColor
from PySide6.QtCore import Qt

from .. import protocol


class CommLogWidget(QGroupBox):
    """Communication log display with TX/RX color coding."""

    def __init__(self, parent=None):
        super().__init__("통신 로그", parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 16, 4, 4)

        self._text = QTextEdit()
        self._text.setReadOnly(True)
        self._text.setFont(self._text.font())
        self._text.setStyleSheet(
            "QTextEdit { font-family: Consolas, 'Courier New', monospace; "
            "font-size: 11px; background-color: #FAFAFA; color: #212121; }"
        )
        layout.addWidget(self._text)

        btn_row = QHBoxLayout()
        btn_clear = QPushButton("로그 지우기")
        btn_clear.clicked.connect(self._text.clear)
        btn_save = QPushButton("로그 저장")
        btn_save.clicked.connect(self._save_log)
        btn_row.addWidget(btn_clear)
        btn_row.addWidget(btn_save)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def log_tx(self, raw: bytes):
        hex_str = " ".join(f"{b:02X}" for b in raw)
        cmd_name = self._get_cmd_label(raw)
        self._append(f"[TX] {hex_str}  {cmd_name}", QColor(21, 101, 192))  # #1565C0

    def log_rx(self, raw: bytes):
        hex_str = " ".join(f"{b:02X}" for b in raw)
        cmd_name = self._get_cmd_label(raw)
        self._append(f"[RX] {hex_str}  {cmd_name}", QColor(46, 125, 50))  # #2E7D32

    def log_info(self, msg: str):
        self._append(f"[INFO] {msg}", QColor(117, 117, 117))  # #757575

    def _get_cmd_label(self, raw: bytes) -> str:
        if len(raw) >= 2:
            cmd = raw[1]
            name = protocol.CMD_NAMES.get(cmd, "")
            if cmd == protocol.CMD_ACK and len(raw) >= 4:
                ack_code = raw[3]
                ack_name = protocol.ACK_NAMES.get(ack_code, f"0x{ack_code:02X}")
                return f"ACK {ack_name}"
            return name
        return ""

    def _append(self, text: str, color: QColor):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        cursor = self._text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self._text.setTextCursor(cursor)
        self._text.setTextColor(color)
        self._text.append(f"[{ts}] {text}")
        self._text.verticalScrollBar().setValue(
            self._text.verticalScrollBar().maximum())

    def _save_log(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "로그 저장", f"comm_log_{datetime.now():%Y%m%d_%H%M%S}.txt",
            "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._text.toPlainText())
