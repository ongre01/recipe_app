"""Right-side monitor widgets: Shot, Refwave, Cooling monitors."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QGroupBox,
)
from PySide6.QtCore import Qt


class ShotMonitorWidget(QGroupBox):
    """Shot execution progress monitor."""

    def __init__(self, parent=None):
        super().__init__("샷 모니터", parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(4)

        self._lbl_status = QLabel("현재 상태: 대기 중")
        self._lbl_status.setStyleSheet("font-weight: bold; color: #212121;")
        layout.addWidget(self._lbl_status)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setTextVisible(True)
        self._progress.setFormat("%p%")
        layout.addWidget(self._progress)

        self._lbl_elapsed = QLabel("경과: 0 ms / 0 ms")
        layout.addWidget(self._lbl_elapsed)

    def set_status(self, text: str):
        self._lbl_status.setText(f"현재 상태: {text}")

    def set_progress(self, elapsed_ms: int, total_ms: int):
        pct = int(elapsed_ms * 100 / total_ms) if total_ms > 0 else 0
        pct = min(pct, 100)
        self._progress.setValue(pct)
        self._lbl_elapsed.setText(f"경과: {elapsed_ms:,} ms / {total_ms:,} ms")

    def reset(self):
        self._lbl_status.setText("현재 상태: 대기 중")
        self._progress.setValue(0)
        self._lbl_elapsed.setText("경과: 0 ms / 0 ms")


class RefwaveMonitorWidget(QGroupBox):
    """Reflected wave monitoring display."""

    def __init__(self, parent=None):
        super().__init__("반사파 모니터", parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(3)

        self._lbl_threshold = QLabel("Threshold: -")
        layout.addWidget(self._lbl_threshold)

        row1 = QHBoxLayout()
        self._lbl_fwd = QLabel("FWD: -")
        self._lbl_ref = QLabel("REF: -")
        row1.addWidget(self._lbl_fwd)
        row1.addWidget(self._lbl_ref)
        layout.addLayout(row1)

        self._lbl_ratio = QLabel("Ratio: -")
        self._lbl_ratio.setStyleSheet("font-weight: bold; color: #212121;")
        layout.addWidget(self._lbl_ratio)

        row2 = QHBoxLayout()
        self._lbl_predetect = QLabel("사전감지: ● 대기")
        self._lbl_predetect.setStyleSheet("color: #9E9E9E;")
        row2.addWidget(self._lbl_predetect)
        layout.addLayout(row2)

        row3 = QHBoxLayout()
        self._lbl_runtime = QLabel("실시간:   ● 대기")
        self._lbl_runtime.setStyleSheet("color: #9E9E9E;")
        row3.addWidget(self._lbl_runtime)
        layout.addLayout(row3)

    def set_threshold(self, val: float):
        self._lbl_threshold.setText(f"Threshold: {val:.1f}")

    def update_values(self, fwd: int, ref: int, ratio: float):
        self._lbl_fwd.setText(f"FWD: {fwd}")
        self._lbl_ref.setText(f"REF: {ref}")
        self._lbl_ratio.setText(f"Ratio: {ratio:.2f}")

    def set_predetect_status(self, result: int):
        if result == 0:
            self._lbl_predetect.setText("사전감지: ● 통과")
            self._lbl_predetect.setStyleSheet("color: #2E7D32; font-weight: bold;")
        elif result == 1:
            self._lbl_predetect.setText("사전감지: ● 실패")
            self._lbl_predetect.setStyleSheet("color: #E53935; font-weight: bold;")

    def set_runtime_status(self, status: str):
        """status: 'idle', 'normal', 'fail'"""
        if status == "idle":
            self._lbl_runtime.setText("실시간:   ● 대기")
            self._lbl_runtime.setStyleSheet("color: #9E9E9E;")
        elif status == "normal":
            self._lbl_runtime.setText("실시간:   ● 정상 (감시 중)")
            self._lbl_runtime.setStyleSheet("color: #2E7D32; font-weight: bold;")
        elif status == "fail":
            self._lbl_runtime.setText("실시간:   ● 긴급 정지")
            self._lbl_runtime.setStyleSheet("color: #E53935; font-weight: bold;")

    def reset(self):
        self._lbl_fwd.setText("FWD: -")
        self._lbl_ref.setText("REF: -")
        self._lbl_ratio.setText("Ratio: -")
        self._lbl_predetect.setText("사전감지: ● 대기")
        self._lbl_predetect.setStyleSheet("color: #9E9E9E;")
        self.set_runtime_status("idle")


class CoolingMonitorWidget(QGroupBox):
    """Cooling status monitor."""

    def __init__(self, parent=None):
        super().__init__("냉각 모니터", parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(3)

        self._lbl_current = QLabel("현재 온도: - ℃")
        layout.addWidget(self._lbl_current)

        self._lbl_target = QLabel("목표 온도: - ℃")
        layout.addWidget(self._lbl_target)

        row = QHBoxLayout()
        self._lbl_peltier = QLabel("펠티어: ● OFF")
        self._lbl_peltier.setStyleSheet("color: #9E9E9E;")
        self._lbl_pump = QLabel("펌프: ● OFF")
        self._lbl_pump.setStyleSheet("color: #9E9E9E;")
        row.addWidget(self._lbl_peltier)
        row.addWidget(self._lbl_pump)
        layout.addLayout(row)

    def set_target(self, temp: int):
        self._lbl_target.setText(f"목표 온도: {temp} ℃")

    def set_current_temp(self, temp: float):
        self._lbl_current.setText(f"현재 온도: {temp:.1f} ℃")

    def set_peltier(self, on: bool):
        if on:
            self._lbl_peltier.setText("펠티어: ● ON")
            self._lbl_peltier.setStyleSheet("color: #2E7D32; font-weight: bold;")
        else:
            self._lbl_peltier.setText("펠티어: ● OFF")
            self._lbl_peltier.setStyleSheet("color: #9E9E9E;")

    def set_pump(self, on: bool):
        if on:
            self._lbl_pump.setText("펌프: ● ON")
            self._lbl_pump.setStyleSheet("color: #2E7D32; font-weight: bold;")
        else:
            self._lbl_pump.setText("펌프: ● OFF")
            self._lbl_pump.setStyleSheet("color: #9E9E9E;")
