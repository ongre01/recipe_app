"""Phase table widget with inline SpinBox editing and cooling checkboxes."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QSpinBox,
    QCheckBox, QAbstractItemView,
)
from PySide6.QtCore import Signal, Qt, QTimer
from PySide6.QtGui import QColor, QBrush

from ..config_manager import (
    PhaseData, RECIPE_MAX_PHASES,
    PHASE_TIME_STEP_MS, PHASE_TIME_MIN_MS, PHASE_TIME_MAX_MS,
)


class ConstrainedSpinBox(QSpinBox):
    """SpinBox that enforces step multiples on keyboard entry and reports corrections."""

    correction_made = Signal(str)

    def __init__(self, step: int, mn: int, mx: int, default: int, parent=None):
        super().__init__(parent)
        self._step = step
        self.setRange(mn, mx)
        self.setSingleStep(step)
        self.setValue(default)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.editingFinished.connect(self._on_editing_finished)

    def _snap(self, val: int) -> int:
        """Snap val to nearest multiple of step within [minimum, maximum]."""
        if self._step <= 1:
            return val
        remainder = val % self._step
        if remainder == 0:
            return val
        lower = val - remainder
        upper = lower + self._step
        snapped = lower if remainder < self._step / 2 else upper
        return max(self.minimum(), min(self.maximum(), snapped))

    def _on_editing_finished(self):
        val = self.value()  # already range-clamped by QSpinBox
        snapped = self._snap(val)
        if snapped != val:
            self.setValue(snapped)
            self.correction_made.emit(
                f"입력값 {val}이(가) 제어 단위 {self._step}에 맞게 "
                f"{snapped}으로 자동 조정되었습니다.")

    def fixup(self, text: str):
        """Called by Qt when the entered text is out of range."""
        try:
            val = int(text.strip())
        except ValueError:
            val = self.minimum()
        clamped = max(self.minimum(), min(self.maximum(), val))
        snapped = self._snap(clamped)
        self.setValue(snapped)
        unit_str = f", 단위 {self._step}" if self._step > 1 else ""
        self.correction_made.emit(
            f"입력값 {val}은(는) 유효 범위({self.minimum()}~{self.maximum()}{unit_str})"
            f"를 벗어나 {snapped}으로 조정되었습니다.")


class PhaseTableWidget(QWidget):
    """Fixed-size phase table with inline editing and cooling checkboxes."""

    data_changed = Signal()  # emitted on any edit

    COLUMNS = ["#", "Freq\nHz", "Duty\n%", "Atten", "ON\nms", "OFF\nms"]
    COL_IDX, COL_FREQ, COL_DUTY, COL_ATTEN, COL_ON, COL_OFF = range(6)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase_count = 1
        self._updating = False
        self._current_phase = -1  # running phase highlight
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Header info
        info_row = QHBoxLayout()
        self._lbl_count = QLabel(f"페이즈 테이블 (1/{RECIPE_MAX_PHASES})")
        self._lbl_count.setStyleSheet("font-weight: bold; color: #212121;")
        info_row.addWidget(self._lbl_count)
        info_row.addStretch()
        self._lbl_time = QLabel("1샷 시간: 0 ms")
        info_row.addWidget(self._lbl_time)
        layout.addLayout(info_row)

        self._lbl_time_detail = QLabel("(ON: 0 + OFF: 0)")
        self._lbl_time_detail.setStyleSheet("color: #757575;")
        layout.addWidget(self._lbl_time_detail)

        # Phase table
        self._table = QTableWidget(RECIPE_MAX_PHASES, 6)
        self._table.setHorizontalHeaderLabels(self.COLUMNS)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(0, 32)
        for c in range(1, 6):
            self._table.horizontalHeader().setSectionResizeMode(
                c, QHeaderView.ResizeMode.Stretch)
        self._table.setMinimumHeight(200)

        # Create spinboxes for each cell
        # step, min, max, default — must match MD 2.2 specs
        self._PHASE_CONFIGS = [
            (1,  1,   100000, 15000),  # Freq  (Hz, 1~100000, 1 Hz step)
            (1,  0,   100,  10),   # Duty  (%, 0~100, 1% step)
            (1,  0,   127,  80),   # Atten (step, 0~127, 1 step)
            # ON/OFF (ms, 7~1995, 7 ms step)
            (PHASE_TIME_STEP_MS, PHASE_TIME_MIN_MS, PHASE_TIME_MAX_MS, PhaseData.on_time_ms),
            (PHASE_TIME_STEP_MS, PHASE_TIME_MIN_MS, PHASE_TIME_MAX_MS, PhaseData.off_time_ms),
        ]

        self._spinboxes: list[list[ConstrainedSpinBox | None]] = []
        for row in range(RECIPE_MAX_PHASES):
            row_spins = [None]  # col 0 is index label
            # Index label
            item = QTableWidgetItem(str(row + 1))
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(row, 0, item)

            for col_offset, (step, mn, mx, default) in enumerate(self._PHASE_CONFIGS):
                col = col_offset + 1
                spin = ConstrainedSpinBox(step, mn, mx, default)
                spin.valueChanged.connect(self._on_value_changed)
                spin.correction_made.connect(self._on_correction)
                self._table.setCellWidget(row, col, spin)
                row_spins.append(spin)
            self._spinboxes.append(row_spins)

        layout.addWidget(self._table)

        # Validation warning label
        self._lbl_warning = QLabel("")
        self._lbl_warning.setStyleSheet(
            "color: #E65100; background: #FFF3E0; padding: 3px 6px; "
            "border: 1px solid #FFB74D; border-radius: 3px;")
        self._lbl_warning.setVisible(False)
        layout.addWidget(self._lbl_warning)
        self._warn_timer = QTimer(self)
        self._warn_timer.setSingleShot(True)
        self._warn_timer.timeout.connect(lambda: self._lbl_warning.setVisible(False))

        # Add/Remove buttons
        btn_row = QHBoxLayout()
        self._btn_add = QPushButton("+ 추가")
        self._btn_add.setFixedWidth(80)
        self._btn_add.clicked.connect(self._on_add)
        self._btn_del = QPushButton("- 삭제")
        self._btn_del.setFixedWidth(80)
        self._btn_del.clicked.connect(self._on_del)
        btn_row.addWidget(self._btn_add)
        btn_row.addWidget(self._btn_del)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # Cooling checkboxes table
        cool_label = QLabel("★ 냉각 (행별)")
        cool_label.setStyleSheet("font-weight: bold; margin-top: 4px; color: #212121;")
        layout.addWidget(cool_label)

        self._cool_table = QTableWidget(RECIPE_MAX_PHASES, 3)
        self._cool_table.setHorizontalHeaderLabels(["#", "펠티어", "펌프"])
        self._cool_table.verticalHeader().setVisible(False)
        self._cool_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._cool_table.setColumnWidth(0, 32)
        self._cool_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Fixed)
        for c in range(1, 3):
            self._cool_table.horizontalHeader().setSectionResizeMode(
                c, QHeaderView.ResizeMode.Stretch)
        self._cool_table.setMinimumHeight(120)

        self._peltier_cbs: list[QCheckBox] = []
        self._pump_cbs: list[QCheckBox] = []
        for row in range(RECIPE_MAX_PHASES):
            item = QTableWidgetItem(str(row + 1))
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._cool_table.setItem(row, 0, item)

            pel_cb = QCheckBox("OFF")
            pel_cb.stateChanged.connect(self._on_value_changed)
            pel_cb.stateChanged.connect(
                lambda state, cb=pel_cb: cb.setText("ON" if cb.isChecked() else "OFF"))
            pw = QWidget()
            pl = QHBoxLayout(pw)
            pl.addWidget(pel_cb)
            pl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pl.setContentsMargins(0, 0, 0, 0)
            self._cool_table.setCellWidget(row, 1, pw)
            self._peltier_cbs.append(pel_cb)

            pump_cb = QCheckBox("OFF")
            pump_cb.stateChanged.connect(self._on_value_changed)
            pump_cb.stateChanged.connect(
                lambda state, cb=pump_cb: cb.setText("ON" if cb.isChecked() else "OFF"))
            pw2 = QWidget()
            pl2 = QHBoxLayout(pw2)
            pl2.addWidget(pump_cb)
            pl2.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pl2.setContentsMargins(0, 0, 0, 0)
            self._cool_table.setCellWidget(row, 2, pw2)
            self._pump_cbs.append(pump_cb)

        layout.addWidget(self._cool_table)

        self._update_row_visuals()

    def _on_correction(self, msg: str):
        self._lbl_warning.setText(f"⚠️  {msg}")
        self._lbl_warning.setVisible(True)
        self._warn_timer.start(4000)  # auto-hide after 4 s

    def _on_value_changed(self):
        if not self._updating:
            self._update_time_label()
            self.data_changed.emit()

    def _on_add(self):
        if self._phase_count < RECIPE_MAX_PHASES:
            self._phase_count += 1
            self._update_row_visuals()
            self._update_time_label()
            self.data_changed.emit()

    def _on_del(self):
        if self._phase_count > 1:
            self._phase_count -= 1
            self._update_row_visuals()
            self._update_time_label()
            self.data_changed.emit()

    def _update_row_visuals(self):
        inactive_bg = QBrush(QColor(224, 224, 224))   # #E0E0E0 - clearly grayed out
        active_bg = QBrush(QColor(255, 255, 255))      # #FFFFFF
        highlight = QBrush(QColor(187, 222, 251))       # #BBDEFB
        inactive_fg = QColor(189, 189, 189)             # #BDBDBD
        active_fg = QColor(33, 33, 33)                  # #212121

        for row in range(RECIPE_MAX_PHASES):
            active = row < self._phase_count
            is_current = (row == self._current_phase)

            # Index cell
            idx_item = self._table.item(row, 0)
            if idx_item:
                prefix = "▶" if is_current else ""
                idx_item.setText(f"{prefix}{row + 1}")
                bg = highlight if is_current else (active_bg if active else inactive_bg)
                idx_item.setBackground(bg)
                idx_item.setForeground(QBrush(active_fg if active else inactive_fg))

            # Enable/disable spinboxes
            for col in range(1, 6):
                spin = self._spinboxes[row][col]
                if spin:
                    spin.setEnabled(active)
                    if active:
                        spin.setStyleSheet(
                            "QSpinBox { background-color: #FFFFFF; color: #212121; }")
                    else:
                        spin.setStyleSheet(
                            "QSpinBox { background-color: #E0E0E0; color: #BDBDBD; }")

            # Cool table index
            cool_item = self._cool_table.item(row, 0)
            if cool_item:
                cool_item.setBackground(active_bg if active else inactive_bg)
                cool_item.setForeground(QBrush(active_fg if active else inactive_fg))
            self._peltier_cbs[row].setEnabled(active)
            self._pump_cbs[row].setEnabled(active)

        self._lbl_count.setText(f"페이즈 테이블 ({self._phase_count}/{RECIPE_MAX_PHASES})")
        self._btn_add.setEnabled(self._phase_count < RECIPE_MAX_PHASES)
        self._btn_del.setEnabled(self._phase_count > 1)

    def _update_time_label(self):
        total_on = 0
        total_off = 0
        for row in range(self._phase_count):
            total_on += self._spinboxes[row][self.COL_ON].value()
            total_off += self._spinboxes[row][self.COL_OFF].value()
        total = total_on + total_off
        self._lbl_time.setText(f"1샷 시간: {total:,} ms")
        self._lbl_time_detail.setText(f"(ON: {total_on:,} + OFF: {total_off:,})")

    def get_total_time_ms(self) -> int:
        total = 0
        for row in range(self._phase_count):
            total += self._spinboxes[row][self.COL_ON].value()
            total += self._spinboxes[row][self.COL_OFF].value()
        return total

    def set_current_phase(self, idx: int):
        self._current_phase = idx
        self._update_row_visuals()

    def get_phase_count(self) -> int:
        return self._phase_count

    def get_phases(self) -> list[PhaseData]:
        phases = []
        for row in range(self._phase_count):
            phases.append(PhaseData(
                pwm_freq_hz=self._spinboxes[row][self.COL_FREQ].value(),
                pwm_duty=self._spinboxes[row][self.COL_DUTY].value(),
                step_atten=self._spinboxes[row][self.COL_ATTEN].value(),
                on_time_ms=self._spinboxes[row][self.COL_ON].value(),
                off_time_ms=self._spinboxes[row][self.COL_OFF].value(),
                peltier_on=self._peltier_cbs[row].isChecked(),
                pump_on=self._pump_cbs[row].isChecked(),
            ))
        return phases

    def _set_time_value(self, row: int, col: int, val: int) -> bool:
        """Set ON/OFF value snapped to the 7 ms grid. Returns True if adjusted."""
        spin = self._spinboxes[row][col]
        clamped = max(spin.minimum(), min(spin.maximum(), int(val)))
        snapped = spin._snap(clamped)
        spin.setValue(snapped)
        return snapped != val

    def set_phases(self, phases: list[PhaseData], phase_count: int):
        self._updating = True
        self._phase_count = max(1, min(phase_count, RECIPE_MAX_PHASES))
        adjusted = False

        for row in range(RECIPE_MAX_PHASES):
            if row < len(phases):
                p = phases[row]
                self._spinboxes[row][self.COL_FREQ].setValue(p.pwm_freq_hz)
                self._spinboxes[row][self.COL_DUTY].setValue(p.pwm_duty)
                self._spinboxes[row][self.COL_ATTEN].setValue(p.step_atten)
                # 이전 프리셋(5 ms 단위 등)도 7 ms 배수로 보정
                if self._set_time_value(row, self.COL_ON, p.on_time_ms) and row < self._phase_count:
                    adjusted = True
                if self._set_time_value(row, self.COL_OFF, p.off_time_ms) and row < self._phase_count:
                    adjusted = True
                self._peltier_cbs[row].setChecked(p.peltier_on)
                self._pump_cbs[row].setChecked(p.pump_on)
            else:
                _d = PhaseData()
                self._spinboxes[row][self.COL_FREQ].setValue(_d.pwm_freq_hz)
                self._spinboxes[row][self.COL_DUTY].setValue(_d.pwm_duty)
                self._spinboxes[row][self.COL_ATTEN].setValue(_d.step_atten)
                self._spinboxes[row][self.COL_ON].setValue(_d.on_time_ms)
                self._spinboxes[row][self.COL_OFF].setValue(_d.off_time_ms)
                self._peltier_cbs[row].setChecked(False)
                self._pump_cbs[row].setChecked(False)

        self._update_row_visuals()
        self._update_time_label()
        self._updating = False

        if adjusted:
            self._on_correction(
                f"프리셋의 ON/OFF 시간이 제어 단위 {PHASE_TIME_STEP_MS} ms 배수로 자동 조정되었습니다. "
                "값을 확인하세요.")
