"""UART protocol constants and packet builder/parser."""

import struct

# --- Frame bytes ---
STX = 0x02
ETX = 0x03

# --- PC -> Device (Request) ---
CMD_RECIPE_SET_HEADER = 0x10
CMD_RECIPE_SET_PHASE = 0x11
CMD_RECIPE_APPLY = 0x12
CMD_COOLING_SET = 0x13
CMD_REFWAVE_THRESHOLD_SET = 0x14
CMD_STATUS_REQUEST = 0x20
CMD_SHOT_START = 0x30
CMD_SHOT_STOP = 0x31

# --- Device -> PC (Response) ---
CMD_ACK = 0x80
CMD_STATUS_RESPONSE = 0x90
CMD_SHOT_PROGRESS = 0xA0
CMD_SHOT_COMPLETE = 0xA1
CMD_REFWAVE_REPORT = 0xA2

# --- ACK result codes ---
ACK_OK = 0x00
ACK_ERR_CHECKSUM = 0x01
ACK_ERR_INVALID_CMD = 0x02
ACK_ERR_INVALID_PARAM = 0x03
ACK_ERR_INVALID_STATE = 0x04
ACK_ERR_NOT_READY = 0x05

ACK_NAMES = {
    ACK_OK: "OK",
    ACK_ERR_CHECKSUM: "ERR_CHECKSUM",
    ACK_ERR_INVALID_CMD: "ERR_INVALID_CMD",
    ACK_ERR_INVALID_PARAM: "ERR_INVALID_PARAM",
    ACK_ERR_INVALID_STATE: "ERR_INVALID_STATE",
    ACK_ERR_NOT_READY: "ERR_NOT_READY",
}

# --- SHOT_COMPLETE abort_reason ---
ABORT_NONE = 0x00
ABORT_REFWAVE_RUNTIME = 0x01
ABORT_USER_STOP = 0x02

ABORT_NAMES = {
    ABORT_NONE: "정상 완료",
    ABORT_REFWAVE_RUNTIME: "반사파 긴급 정지",
    ABORT_USER_STOP: "사용자 정지",
}

# --- REFWAVE_REPORT result ---
REFWAVE_PASS = 0x00
REFWAVE_FAIL_PREDETECT = 0x01
REFWAVE_FAIL_RUNTIME = 0x02

REFWAVE_NAMES = {
    REFWAVE_PASS: "사전감지 통과",
    REFWAVE_FAIL_PREDETECT: "사전감지 실패",
    REFWAVE_FAIL_RUNTIME: "실시간 감시 실패",
}

# --- Command name lookup ---
CMD_NAMES = {
    CMD_RECIPE_SET_HEADER: "RECIPE_HEADER",
    CMD_RECIPE_SET_PHASE: "RECIPE_PHASE",
    CMD_RECIPE_APPLY: "RECIPE_APPLY",
    CMD_COOLING_SET: "COOLING_SET",
    CMD_REFWAVE_THRESHOLD_SET: "REFWAVE_THRESHOLD",
    CMD_STATUS_REQUEST: "STATUS_REQ",
    CMD_SHOT_START: "SHOT_START",
    CMD_SHOT_STOP: "SHOT_STOP",
    CMD_ACK: "ACK",
    CMD_STATUS_RESPONSE: "STATUS_RESP",
    CMD_SHOT_PROGRESS: "PROGRESS",
    CMD_SHOT_COMPLETE: "COMPLETE",
    CMD_REFWAVE_REPORT: "REFWAVE",
}


def calc_checksum(cmd: int, payload: bytes) -> int:
    chk = cmd ^ len(payload)
    for b in payload:
        chk ^= b
    return chk & 0xFF


def build_packet(cmd: int, payload: bytes = b"") -> bytes:
    chk = calc_checksum(cmd, payload)
    return bytes([STX, cmd, len(payload)]) + payload + bytes([chk, ETX])


def build_recipe_header(phase_count: int) -> bytes:
    return build_packet(CMD_RECIPE_SET_HEADER, bytes([phase_count]))


def build_recipe_phase(index: int, freq_hz: int, duty: int, atten: int,
                       on_ms: int, off_ms: int, peltier: bool, pump: bool) -> bytes:
    payload = struct.pack(">BIBBHHBBx",
                          index, freq_hz, duty, atten,
                          on_ms, off_ms,
                          1 if peltier else 0,
                          1 if pump else 0)
    return build_packet(CMD_RECIPE_SET_PHASE, payload)


def build_recipe_apply() -> bytes:
    return build_packet(CMD_RECIPE_APPLY)


def build_cooling_set(target_temp: int, offset_h_x10: int, offset_l_x10: int) -> bytes:
    payload = struct.pack(">Bhh", target_temp, offset_h_x10, offset_l_x10)
    return build_packet(CMD_COOLING_SET, payload)


REFWAVE_THRESHOLD_SCALE = 100   # x100 (0.01 단위), FW CFG_RECIPE_REF_THR_SCALE
REFWAVE_THRESHOLD_MIN = 0.50    # FW CFG_RECIPE_REF_THR_MIN (50)
REFWAVE_THRESHOLD_MAX = 9.99    # FW CFG_RECIPE_REF_THR_MAX (999)


def build_refwave_threshold(threshold_x100: int) -> bytes:
    payload = struct.pack(">H", threshold_x100)
    return build_packet(CMD_REFWAVE_THRESHOLD_SET, payload)


def build_status_request() -> bytes:
    return build_packet(CMD_STATUS_REQUEST)


def build_shot_start() -> bytes:
    return build_packet(CMD_SHOT_START)


def build_shot_stop() -> bytes:
    return build_packet(CMD_SHOT_STOP)


class PacketParser:
    """State-machine packet parser for incoming bytes."""

    S_WAIT_STX = 0
    S_WAIT_CMD = 1
    S_WAIT_LEN = 2
    S_WAIT_PAYLOAD = 3
    S_WAIT_CHK = 4
    S_WAIT_ETX = 5

    def __init__(self):
        self.reset()

    def reset(self):
        self._state = self.S_WAIT_STX
        self._cmd = 0
        self._length = 0
        self._payload = bytearray()
        self._checksum = 0

    def feed(self, data: bytes):
        """Feed bytes and yield (cmd, payload, raw_bytes) for each complete packet."""
        for b in data:
            if self._state == self.S_WAIT_STX:
                if b == STX:
                    self._raw = bytearray([b])
                    self._state = self.S_WAIT_CMD

            elif self._state == self.S_WAIT_CMD:
                self._raw.append(b)
                self._cmd = b
                self._state = self.S_WAIT_LEN

            elif self._state == self.S_WAIT_LEN:
                self._raw.append(b)
                self._length = b
                self._payload = bytearray()
                self._state = self.S_WAIT_PAYLOAD if b > 0 else self.S_WAIT_CHK

            elif self._state == self.S_WAIT_PAYLOAD:
                self._raw.append(b)
                self._payload.append(b)
                if len(self._payload) >= self._length:
                    self._state = self.S_WAIT_CHK

            elif self._state == self.S_WAIT_CHK:
                self._raw.append(b)
                self._checksum = b
                self._state = self.S_WAIT_ETX

            elif self._state == self.S_WAIT_ETX:
                self._raw.append(b)
                if b == ETX:
                    expected = calc_checksum(self._cmd, bytes(self._payload))
                    if self._checksum == expected:
                        yield (self._cmd, bytes(self._payload), bytes(self._raw))
                self.reset()


def parse_ack(payload: bytes) -> int:
    if len(payload) >= 1:
        return payload[0]
    return -1


def parse_status_response(payload: bytes):
    if len(payload) >= 3:
        return {"mode": payload[0], "state": payload[1], "phase_idx": payload[2]}
    return None


def parse_shot_progress(payload: bytes):
    if len(payload) >= 3:
        elapsed = (payload[1] << 8) | payload[2]
        return {"phase_idx": payload[0], "elapsed_ms": elapsed}
    return None


def parse_shot_complete(payload: bytes):
    if len(payload) >= 3:
        total = (payload[0] << 8) | payload[1]
        return {"total_elapsed_ms": total, "abort_reason": payload[2]}
    return None


def parse_refwave_report(payload: bytes):
    if len(payload) >= 8:
        phase_idx = payload[0]
        fwd = (payload[1] << 8) | payload[2]
        ref = (payload[3] << 8) | payload[4]
        ratio_x10 = (payload[5] << 8) | payload[6]
        result = payload[7]
        return {
            "phase_idx": phase_idx,
            "fwd_adc": fwd,
            "ref_adc": ref,
            "ratio": ratio_x10 / 10.0,
            "result": result,
        }
    return None
