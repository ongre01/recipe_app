"""Serial port communication thread."""

import serial
import serial.tools.list_ports
from PySide6.QtCore import QThread, Signal

from . import protocol


class SerialThread(QThread):
    """Background thread for reading serial data."""

    packet_received = Signal(int, bytes, bytes)  # cmd, payload, raw
    connection_lost = Signal()

    def __init__(self, port: serial.Serial):
        super().__init__()
        self._port = port
        self._running = False

    def run(self):
        parser = protocol.PacketParser()
        self._running = True
        while self._running:
            try:
                data = self._port.read(256)
                if data:
                    for cmd, payload, raw in parser.feed(data):
                        self.packet_received.emit(cmd, payload, raw)
            except (serial.SerialException, OSError):
                self._running = False
                self.connection_lost.emit()
                break

    def stop(self):
        self._running = False
        self.wait(1000)


class SerialManager:
    """Manages serial port open/close and sending."""

    def __init__(self):
        self._port: serial.Serial | None = None
        self._thread: SerialThread | None = None

    @staticmethod
    def list_ports() -> list[str]:
        return [p.device for p in serial.tools.list_ports.comports()]

    @property
    def is_connected(self) -> bool:
        return self._port is not None and self._port.is_open

    def connect(self, port_name: str, baudrate: int = 115200) -> SerialThread:
        self.disconnect()
        self._port = serial.Serial(port_name, baudrate, timeout=0.05)
        self._thread = SerialThread(self._port)
        self._thread.start()
        return self._thread

    def disconnect(self):
        if self._thread:
            self._thread.stop()
            self._thread = None
        if self._port and self._port.is_open:
            self._port.close()
        self._port = None

    def send(self, data: bytes) -> bytes:
        """Send raw bytes. Returns the data sent for logging."""
        if self._port and self._port.is_open:
            self._port.write(data)
        return data
