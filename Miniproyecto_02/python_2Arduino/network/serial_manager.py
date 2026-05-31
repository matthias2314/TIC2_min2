# network/serial_manager.py

import os
import sys
import threading
import time
import serial
import serial.tools.list_ports
from PyQt5 import QtCore


class SerialManager(QtCore.QObject):

    opponent_attacked = QtCore.pyqtSignal(int)
    opponent_changed = QtCore.pyqtSignal(int)

    opponent_ready = QtCore.pyqtSignal()
    both_ready = QtCore.pyqtSignal()

    opponent_team_received = QtCore.pyqtSignal(str)

    ack_received = QtCore.pyqtSignal()
    connection_lost = QtCore.pyqtSignal()

    def __init__(self, port: str, baudrate: int = 9600, parent=None):

        super().__init__(parent)

        self._port = port
        self._baudrate = baudrate

        self._serial = None

        self._running = False
        self._thread = None

        self._lock = threading.Lock()

    # ─────────────────────────────────────────
    # CONNECT
    # ─────────────────────────────────────────

    def connect(self) -> bool:

        try:

            self._serial = serial.Serial()

            self._serial.port = self._port
            self._serial.baudrate = self._baudrate
            self._serial.timeout = 1.0
            self._serial.dsrdtr = False

            self._serial.open()

            # wait arduino boot
            time.sleep(2.0)

            self._serial.reset_input_buffer()
            self._serial.reset_output_buffer()

            self._running = True

            self._thread = threading.Thread(
                target=self._read_loop,
                daemon=True
            )

            self._thread.start()

            print(f"[Serial] Connected to {self._port}")

            return True

        except Exception as e:

            print(f"[Serial] Connect failed: {e}")

            return False

    # ─────────────────────────────────────────
    # DISCONNECT
    # ─────────────────────────────────────────

    def disconnect(self):

        with self._lock:
            self._running = False

        if self._serial and self._serial.is_open:

            try:
                self._serial.close()

            except Exception:
                pass

        if self._thread and self._thread.is_alive():

            self._thread.join(timeout=1.0)

    # ─────────────────────────────────────────
    # SEND
    # ─────────────────────────────────────────

    def send(self, message: str):

        if not self._serial or not self._serial.is_open:
            return

        try:

            with self._lock:

                formatted = f"{message.strip()}\n".encode("utf-8")

                self._serial.write(formatted)

                self._serial.flush()

                print(f"[Serial] SENT → {message}")

        except Exception as e:

            print(f"[Serial] Write error: {e}")

            self.connection_lost.emit()

    # ─────────────────────────────────────────
    # HELPERS
    # ─────────────────────────────────────────

    def send_attack(self, idx: int):

        self.send(f"ATK:{idx}")

    def send_change(self, idx: int):

        self.send(f"CHG:{idx}")

    def send_team(self, team_name: str):

        self.send(f"TEAM:{team_name}")

    # ─────────────────────────────────────────
    # PORT LIST
    # ─────────────────────────────────────────

    @staticmethod
    def list_ports():

        return [
            p.device
            for p in serial.tools.list_ports.comports()
        ]

    # ─────────────────────────────────────────
    # READ LOOP
    # ─────────────────────────────────────────

    def _read_loop(self):

        while True:

            with self._lock:

                if not self._running:
                    break

            try:

                if self._serial.in_waiting == 0:

                    time.sleep(0.02)

                    continue

                raw = self._serial.readline()

                if not raw:
                    continue

                line = raw.decode(
                    "utf-8",
                    errors="ignore"
                ).strip()

                if not line:
                    continue

                print(f"[Serial] RECV ← {line}")

                if line.startswith("DBG:"):
                    continue

                self._parse(line)

            except serial.SerialException as e:

                print(f"[Serial] Read error: {e}")

                self.connection_lost.emit()

                break

    # ─────────────────────────────────────────
    # PARSER
    # ─────────────────────────────────────────

    def _parse(self, line: str):

        if line == "ACK":

            self.ack_received.emit()

        elif line == "READY":

            self.opponent_ready.emit()

        elif line == "GOT_READY":

            self.both_ready.emit()

        elif line.startswith("TEAM:"):

            try:

                team_name = line.split(":")[1].strip()

                self.opponent_team_received.emit(team_name)

            except Exception:

                print(f"[Serial] Bad TEAM packet: {line}")

        elif line.startswith("ATK:"):

            try:

                idx = int(line.split(":")[1])

                self.opponent_attacked.emit(idx)

            except ValueError:

                print(f"[Serial] Bad ATK packet: {line}")

        elif line.startswith("CHG:"):

            try:

                idx = int(line.split(":")[1])

                self.opponent_changed.emit(idx)

            except ValueError:

                print(f"[Serial] Bad CHG packet: {line}")

        elif line.startswith("ERR:"):

            print(f"[Serial] Arduino error: {line}")