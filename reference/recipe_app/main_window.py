"""Main window - 2-column layout with all widgets integrated."""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QGroupBox, QSpinBox, QDoubleSpinBox, QSplitter,
    QMessageBox, QStatusBar, QSizePolicy,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QShortcut, QKeySequence

from . import protocol
from .config_manager import (
    PresetData, CoolingConfig, RefwaveConfig,
    load_preset, save_preset, load_cooling, save_cooling,
    load_refwave, save_refwave, PRESET_COUNT, RECIPE_MAX_PHASES,
)
from .serial_comm import SerialManager
from .widgets.phase_table import PhaseTableWidget
from .widgets.comm_log import CommLogWidget


class ConstrainedIntSpinBox(QSpinBox):
    """QSpinBox that notifies on out-of-range keyboard input (step=1, all integers valid)."""

    correction_made = Signal(str)

    def fixup(self, text: str):
        try:
            raw = text.strip()
            for sfx in [" ℃", "℃"]:
                raw = raw.replace(sfx, "")
            val = int(raw.strip())
        except ValueError:
            val = self.minimum()
        clamped = max(self.minimum(), min(self.maximum(), val))
        self.setValue(clamped)
        self.correction_made.emit(
            f"입력값 {val}은(는) 유효 범위({self.minimum()}~{self.maximum()} ℃)를 벗어나 "
            f"{clamped}으로 조정되었습니다.")


class ConstrainedDoubleSpinBox(QDoubleSpinBox):
    """QDoubleSpinBox that enforces step multiples on keyboard entry."""

    correction_made = Signal(str)

    def __init__(self, step: float, mn: float, mx: float, decimals: int, parent=None):
        super().__init__(parent)
        self._step = step
        self._decimals = decimals
        self.setRange(mn, mx)
        self.setSingleStep(step)
        self.setDecimals(decimals)
        self.editingFinished.connect(self._on_editing_finished)

    def _snap(self, val: float) -> float:
        if self._step <= 0:
            return val
        snapped = round(round(val / self._step) * self._step, self._decimals)
        return max(self.minimum(), min(self.maximum(), snapped))

    def _on_editing_finished(self):
        val = self.value()
        snapped = self._snap(val)
        if abs(snapped - val) > 1e-9:
            self.setValue(snapped)
            self.correction_made.emit(
                f"입력값 {val:.{self._decimals}f}이(가) 제어 단위 "
                f"{self._step:.{self._decimals}f}에 맞게 "
                f"{snapped:.{self._decimals}f}으로 자동 조정되었습니다.")

    def fixup(self, text: str):
        try:
            raw = text.strip()
            for sfx in [" ℃", "℃", "+"]:
                raw = raw.replace(sfx, "")
            val = float(raw.strip())
        except ValueError:
            val = self.minimum()
        clamped = max(self.minimum(), min(self.maximum(), val))
        snapped = self._snap(clamped)
        self.setValue(snapped)
        self.correction_made.emit(
            f"입력값 {val:.{self._decimals}f}은(는) 유효 범위 "
            f"({self.minimum():.{self._decimals}f}~{self.maximum():.{self._decimals}f} ℃, "
            f"단위 {self._step:.{self._decimals}f})를 벗어나 "
            f"{snapped:.{self._decimals}f}으로 조정되었습니다.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Recipe App - Stamping Shot Recipe Test")
        self.setMinimumSize(1200, 800)

        self._serial = SerialManager()
        self._serial_thread = None
        self._current_preset = 0
        self._initializing = False
        self._recipe_send_active = False
        self._pending_phases: list = []

        self._setup_ui()
        self._setup_shortcuts()
        self._load_initial_data()

    # ── UI Setup ──────────────────────────────────────────────

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(4)
        main_layout.setContentsMargins(6, 6, 6, 6)

        # ① Top connection bar
        main_layout.addWidget(self._create_connection_bar())

        # ② 2-column splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._create_left_panel())
        splitter.addWidget(self._create_right_panel())
        splitter.setStretchFactor(0, 55)
        splitter.setStretchFactor(1, 45)
        main_layout.addWidget(splitter, 1)

        # ⑧ Status bar
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._update_statusbar()

    def _create_connection_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("connectionBar")
        bar.setFixedHeight(44)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(8, 2, 8, 2)

        # Connection indicator
        self._lbl_conn_dot = QLabel("●")
        self._lbl_conn_dot.setStyleSheet("color: #9E9E9E; font-size: 16px;")
        layout.addWidget(self._lbl_conn_dot)

        layout.addWidget(QLabel("COM:"))
        self._cmb_port = QComboBox()
        self._cmb_port.setMinimumWidth(100)
        layout.addWidget(self._cmb_port)

        self._btn_refresh = QPushButton("🔄")
        self._btn_refresh.setFixedWidth(32)
        self._btn_refresh.setToolTip("포트 새로고침")
        self._btn_refresh.clicked.connect(self._refresh_ports)
        layout.addWidget(self._btn_refresh)

        self._btn_connect = QPushButton("연결")
        self._btn_connect.setFixedWidth(60)
        self._btn_connect.clicked.connect(self._on_connect)
        layout.addWidget(self._btn_connect)

        self._btn_disconnect = QPushButton("해제")
        self._btn_disconnect.setFixedWidth(60)
        self._btn_disconnect.setEnabled(False)
        self._btn_disconnect.clicked.connect(self._on_disconnect)
        layout.addWidget(self._btn_disconnect)

        layout.addSpacing(20)
        self._lbl_status = QLabel("상태: ● 미연결")
        self._lbl_status.setStyleSheet("color: #9E9E9E;")
        layout.addWidget(self._lbl_status)

        self._lbl_mode = QLabel("모드: -")
        layout.addWidget(self._lbl_mode)
        layout.addStretch()

        self._refresh_ports()
        return bar

    def _create_left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(6)

        # ② Preset buttons
        layout.addWidget(self._create_preset_group())

        # ③ Phase table
        self._phase_table = PhaseTableWidget()
        self._phase_table.data_changed.connect(self._on_phase_data_changed)
        layout.addWidget(self._phase_table, 1)

        # ④ Cooling + Refwave settings
        settings_row = QHBoxLayout()
        settings_row.addWidget(self._create_cooling_group())
        settings_row.addWidget(self._create_refwave_group())
        layout.addLayout(settings_row)

        return panel

    def _create_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 0, 0, 0)
        layout.setSpacing(6)

        # ⑤ Control buttons
        layout.addWidget(self._create_control_group())

        # ⑥ Comm log
        self._comm_log = CommLogWidget()
        self._comm_log.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self._comm_log, 1)

        return panel

    def _create_preset_group(self) -> QGroupBox:
        grp = QGroupBox("프리셋")
        grp.setFixedHeight(68)
        layout = QHBoxLayout(grp)
        layout.setSpacing(8)
        layout.setContentsMargins(10, 2, 10, 8)

        self._preset_btns: list[QPushButton] = []
        for i in range(PRESET_COUNT):
            btn = QPushButton(f"Preset {i + 1}")
            btn.setCheckable(True)
            btn.setMinimumHeight(26)
            btn.clicked.connect(lambda checked, idx=i: self._on_preset_select(idx))
            self._preset_btns.append(btn)
            layout.addWidget(btn)
        return grp

    def _create_cooling_group(self) -> QGroupBox:
        grp = QGroupBox("냉각 설정")
        layout = QVBoxLayout(grp)
        layout.setSpacing(4)

        # Target temp
        r1 = QHBoxLayout()
        r1.addWidget(QLabel("타겟 온도:"))
        self._spin_target_temp = ConstrainedIntSpinBox()
        self._spin_target_temp.setRange(0, 30)
        self._spin_target_temp.setSuffix(" ℃")
        self._spin_target_temp.setValue(18)
        self._spin_target_temp.valueChanged.connect(self._on_cooling_changed)
        self._spin_target_temp.correction_made.connect(self._on_cooling_warn)
        r1.addWidget(self._spin_target_temp)
        layout.addLayout(r1)

        # Offset H
        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Offset H:"))
        self._spin_offset_h = ConstrainedDoubleSpinBox(0.1, -10.0, 10.0, 1)
        self._spin_offset_h.setValue(1.0)
        self._spin_offset_h.setSuffix(" ℃")
        self._spin_offset_h.valueChanged.connect(self._on_cooling_changed)
        self._spin_offset_h.valueChanged.connect(
            lambda v: self._spin_offset_h.setPrefix("+" if v >= 0 else ""))
        self._spin_offset_h.correction_made.connect(self._on_cooling_warn)
        r2.addWidget(self._spin_offset_h)
        layout.addLayout(r2)

        # Offset L
        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Offset L:"))
        self._spin_offset_l = ConstrainedDoubleSpinBox(0.1, -10.0, 10.0, 1)
        self._spin_offset_l.setValue(-1.0)
        self._spin_offset_l.setSuffix(" ℃")
        self._spin_offset_l.valueChanged.connect(self._on_cooling_changed)
        self._spin_offset_l.valueChanged.connect(
            lambda v: self._spin_offset_l.setPrefix("+" if v >= 0 else ""))
        self._spin_offset_l.correction_made.connect(self._on_cooling_warn)
        r3.addWidget(self._spin_offset_l)
        layout.addLayout(r3)

        # Warning label
        self._lbl_cooling_warn = QLabel("")
        self._lbl_cooling_warn.setWordWrap(True)
        self._lbl_cooling_warn.setStyleSheet(
            "color: #E65100; background: #FFF3E0; padding: 3px 6px; "
            "border-radius: 3px; font-size: 11px;")
        self._lbl_cooling_warn.setVisible(False)
        layout.addWidget(self._lbl_cooling_warn)

        self._warn_timer_cooling = QTimer(grp)
        self._warn_timer_cooling.setSingleShot(True)
        self._warn_timer_cooling.timeout.connect(
            lambda: self._lbl_cooling_warn.setVisible(False))

        return grp

    def _on_cooling_warn(self, msg: str):
        self._lbl_cooling_warn.setText(f"⚠  {msg}")
        self._lbl_cooling_warn.setVisible(True)
        self._warn_timer_cooling.start(4000)

    def _create_refwave_group(self) -> QGroupBox:
        grp = QGroupBox("반사파 설정")
        layout = QVBoxLayout(grp)

        r = QHBoxLayout()
        r.addWidget(QLabel("Threshold\n(FWD/REF):"))
        self._spin_threshold = QDoubleSpinBox()
        self._spin_threshold.setDecimals(2)
        self._spin_threshold.setRange(protocol.REFWAVE_THRESHOLD_MIN, protocol.REFWAVE_THRESHOLD_MAX)
        self._spin_threshold.setSingleStep(0.01)
        self._spin_threshold.setValue(1.20)
        self._spin_threshold.valueChanged.connect(self._on_refwave_changed)
        r.addWidget(self._spin_threshold)
        layout.addLayout(r)

        return grp

    def _create_control_group(self) -> QGroupBox:
        grp = QGroupBox("제어")
        grp.setFixedHeight(130)
        layout = QVBoxLayout(grp)
        layout.setSpacing(6)
        layout.setContentsMargins(6, 18, 6, 6)

        # Row 1: Cooling + Refwave
        r1 = QHBoxLayout()
        self._btn_send_cooling = QPushButton("냉각 전송")
        self._btn_send_cooling.setObjectName("btnSendCooling")
        self._btn_send_cooling.setMinimumHeight(36)
        self._btn_send_cooling.clicked.connect(self._on_send_cooling)
        r1.addWidget(self._btn_send_cooling, 1)
        
        self._btn_send_refwave = QPushButton("반사파 전송")
        self._btn_send_refwave.setObjectName("btnSendRefwave")
        self._btn_send_refwave.setMinimumHeight(36)
        self._btn_send_refwave.clicked.connect(self._on_send_refwave)
        r1.addWidget(self._btn_send_refwave, 1)
        layout.addLayout(r1)

        # Row 2: Recipe (width = row1 cooling + row1 refwave combined)
        r2 = QHBoxLayout()
        r2.addStretch()
        self._btn_send_recipe = QPushButton("레시피 전송")
        self._btn_send_recipe.setObjectName("btnSendRecipe")
        self._btn_send_recipe.setMinimumHeight(36)
        self._btn_send_recipe.clicked.connect(self._on_send_recipe)
        r2.addWidget(self._btn_send_recipe, 2)
        r2.addStretch()
        layout.addLayout(r2)

        return grp

    def _setup_shortcuts(self):
        for i in range(PRESET_COUNT):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self).activated.connect(
                lambda idx=i: self._on_preset_select(idx))
        QShortcut(QKeySequence("Ctrl+T"), self).activated.connect(self._on_send_recipe)
        QShortcut(QKeySequence("Ctrl+S"), self).activated.connect(
            lambda: self._comm_log._save_log())

    # ── Data Loading ──────────────────────────────────────────

    def _load_initial_data(self):
        self._initializing = True
        try:
            # Load cooling (suppress save callbacks during load)
            cooling = load_cooling()
            self._spin_target_temp.setValue(cooling.target_temp)
            self._spin_offset_h.setValue(cooling.offset_h)
            self._spin_offset_l.setValue(cooling.offset_l)

            # Load refwave
            refwave = load_refwave()
            self._spin_threshold.setValue(refwave.refwave_threshold)

            # Load preset 0 directly — do NOT call _on_preset_select here
            # because it would call _save_current_preset() first, overwriting
            # the saved file with the default (empty) table state.
            self._current_preset = 0
            self._preset_btns[0].setChecked(True)
            preset = load_preset(0)
            self._phase_table.set_phases(preset.phases, preset.phase_count)
        finally:
            self._initializing = False
        self._update_statusbar()

    def _refresh_ports(self):
        self._cmb_port.clear()
        ports = SerialManager.list_ports()
        self._cmb_port.addItems(ports if ports else ["(포트 없음)"])

    # ── Preset Handling ───────────────────────────────────────

    def _on_preset_select(self, index: int):
        self._save_current_preset()  # save previous
        self._current_preset = index

        # Update button states
        for i, btn in enumerate(self._preset_btns):
            btn.setChecked(i == index)
            # Checked state is styled via global stylesheet QPushButton:checked

        # Load preset data
        preset = load_preset(index)
        self._phase_table.set_phases(preset.phases, preset.phase_count)

    def _save_current_preset(self):
        phases = self._phase_table.get_phases()
        preset = PresetData(
            preset_name=f"Preset {self._current_preset + 1}",
            phase_count=self._phase_table.get_phase_count(),
            phases=phases,
        )
        save_preset(self._current_preset, preset)

    def _on_phase_data_changed(self):
        if self._initializing:
            return
        self._save_current_preset()
        self._update_statusbar()

    # ── Cooling / Refwave Auto-save ───────────────────────────

    def _on_cooling_changed(self):
        if self._initializing:
            return
        cfg = CoolingConfig(
            target_temp=self._spin_target_temp.value(),
            offset_h=self._spin_offset_h.value(),
            offset_l=self._spin_offset_l.value(),
        )
        save_cooling(cfg)

    def _on_refwave_changed(self):
        if self._initializing:
            return
        cfg = RefwaveConfig(refwave_threshold=self._spin_threshold.value())
        save_refwave(cfg)

    # ── Serial Connection ─────────────────────────────────────

    def _on_connect(self):
        port = self._cmb_port.currentText()
        if not port or port == "(포트 없음)":
            QMessageBox.warning(self, "연결 오류", "COM 포트를 선택하세요.")
            return
        try:
            self._serial_thread = self._serial.connect(port)
            self._serial_thread.packet_received.connect(self._on_packet_received)
            self._serial_thread.connection_lost.connect(self._on_connection_lost)
            self._set_connected(True)
            self._comm_log.log_info(f"{port} 연결됨")
        except Exception as e:
            QMessageBox.critical(self, "연결 실패", str(e))

    def _on_disconnect(self):
        self._serial.disconnect()
        self._set_connected(False)
        self._comm_log.log_info("연결 해제됨")

    def _on_connection_lost(self):
        self._serial.disconnect()
        self._set_connected(False)
        self._comm_log.log_info("연결 끊김!")
        self._lbl_status.setText("상태: ● 오류")
        self._lbl_status.setStyleSheet("color: #E53935; font-weight: bold;")
        self._lbl_conn_dot.setStyleSheet("color: #E53935; font-size: 16px;")
    def _set_connected(self, connected: bool):
        self._btn_connect.setEnabled(not connected)
        self._cmb_port.setEnabled(not connected)
        self._btn_disconnect.setEnabled(connected)
        if connected:
            self._lbl_status.setText("상태: ● 연결됨")
            self._lbl_status.setStyleSheet("color: #2E7D32; font-weight: bold;")
            self._lbl_conn_dot.setStyleSheet("color: #2E7D32; font-size: 16px;")
        else:
            self._lbl_status.setText("상태: ● 미연결")
            self._lbl_status.setStyleSheet("color: #9E9E9E;")
            self._lbl_conn_dot.setStyleSheet("color: #9E9E9E; font-size: 16px;")
            self._lbl_mode.setText("모드: -")

    # ── Send Commands ─────────────────────────────────────────

    def _send_and_log(self, data: bytes):
        sent = self._serial.send(data)
        self._comm_log.log_tx(sent)

    def _on_send_recipe(self):
        if not self._serial.is_connected:
            QMessageBox.warning(self, "미연결", "시리얼 포트를 먼저 연결하세요.")
            return
        phases = self._phase_table.get_phases()
        count = self._phase_table.get_phase_count()

        self._pending_phases = list(enumerate(phases))
        self._recipe_send_active = True

        # Send header first; each subsequent packet is sent when ACK arrives
        self._send_and_log(protocol.build_recipe_header(count))

    def _send_next_phase(self):
        if not self._pending_phases:
            # All phases sent — send apply and mark done
            self._recipe_send_active = False
            self._send_and_log(protocol.build_recipe_apply())
            return
        idx, p = self._pending_phases.pop(0)
        pkt = protocol.build_recipe_phase(
            idx, p.pwm_freq_hz, p.pwm_duty, p.step_atten,
            p.on_time_ms, p.off_time_ms, p.peltier_on, p.pump_on)
        self._send_and_log(pkt)
        # Next phase will be triggered by ACK in _on_packet_received

    def _on_send_cooling(self):
        if not self._serial.is_connected:
            QMessageBox.warning(self, "미연결", "시리얼 포트를 먼저 연결하세요.")
            return
        target = self._spin_target_temp.value()
        oh = round(self._spin_offset_h.value() * 10)
        ol = round(self._spin_offset_l.value() * 10)
        self._send_and_log(protocol.build_cooling_set(target, oh, ol))

    def _on_send_refwave(self):
        if not self._serial.is_connected:
            QMessageBox.warning(self, "미연결", "시리얼 포트를 먼저 연결하세요.")
            return
        val = round(self._spin_threshold.value() * protocol.REFWAVE_THRESHOLD_SCALE)
        self._send_and_log(protocol.build_refwave_threshold(val))

    # ── Receive Handling ──────────────────────────────────────

    def _on_packet_received(self, cmd: int, payload: bytes, raw: bytes):
        self._comm_log.log_rx(raw)

        if cmd == protocol.CMD_ACK:
            result = protocol.parse_ack(payload)
            if result != protocol.ACK_OK:
                name = protocol.ACK_NAMES.get(result, f"0x{result:02X}")
                self._comm_log.log_info(f"ACK 오류: {name}")
                if self._recipe_send_active:
                    self._recipe_send_active = False
                    self._pending_phases.clear()
                    self._comm_log.log_info("레시피 전송을 중단했습니다.")
            # Drive recipe send: each ACK triggers the next phase
            if result == protocol.ACK_OK and self._recipe_send_active:
                self._send_next_phase()

        elif cmd == protocol.CMD_STATUS_RESPONSE:
            info = protocol.parse_status_response(payload)
            if info:
                mode_names = {0: "일반", 1: "레시피 테스트"}
                state_names = {0: "IDLE", 1: "수신 중", 2: "READY", 3: "실행 중", 4: "완료"}
                self._lbl_mode.setText(
                    f"모드: {mode_names.get(info['mode'], '?')}  "
                    f"상태: {state_names.get(info['state'], '?')}  "
                    f"Phase: {info['phase_idx']}")

        elif cmd == protocol.CMD_REFWAVE_REPORT:
            info = protocol.parse_refwave_report(payload)
            if info:
                result = info["result"]
                result_names = {0: "사전 감지 통과", 1: "사전 감지 실패", 2: "실시간 감시 실패"}
                result_name = result_names.get(result, f"0x{result:02X}")
                self._comm_log.log_info(
                    f"반사파 보고: FWD={info['fwd_adc']}, REF={info['ref_adc']}, "
                    f"Ratio={info['ratio']:.2f}, {result_name}")

    # ── Status Bar ────────────────────────────────────────────

    def _update_statusbar(self):
        total_time = self._phase_table.get_total_time_ms()
        phase_count = self._phase_table.get_phase_count()

        msg = f"1샷 시간: {total_time:,} ms  │  Phase: {phase_count}/{RECIPE_MAX_PHASES}"
        self._statusbar.showMessage(msg)

    # ── Close ─────────────────────────────────────────────────

    def closeEvent(self, event):
        self._save_current_preset()
        self._serial.disconnect()
        event.accept()
