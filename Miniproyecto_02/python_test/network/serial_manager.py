# serial_manager.py
#
# Protocol (plain ASCII lines, terminated with '\n'):
#
#   PC  → Arduino:
#       ATK:<0-3>    – player attacked
#       CHG:<0-5>    – player switched pokemon
#       READY        – handshake: this PC is ready to start
#
#   Arduino → PC:
#       ATK:<0-3>    – opponent attacked
#       CHG:<0-5>    – opponent switched pokemon
#       READY        – handshake: opponent is ready to start
#       ACK          – Arduino relayed our message
#       ERR:<msg>    – error

import threading
import time
import serial
import serial.tools.list_ports
from PyQt5 import QtCore


class SerialManager(QtCore.QObject):
    """
    Signals
    -------
    opponent_attacked(int)  – opponent chose attack index
    opponent_changed(int)   – opponent switched to pokemon index
    opponent_ready()        – opponent sent READY handshake
    connection_lost()       – serial port disconnected unexpectedly
    error_received(str)     – Arduino reported an error
    """

    opponent_attacked = QtCore.pyqtSignal(int)
    opponent_changed  = QtCore.pyqtSignal(int)
    opponent_ready    = QtCore.pyqtSignal()
    connection_lost   = QtCore.pyqtSignal()
    error_received    = QtCore.pyqtSignal(str)

    def __init__(self, port: str, baudrate: int = 9600, parent=None):
        super().__init__(parent)
        self._port     = port
        self._baudrate = baudrate
        self._serial   = None
        self._running  = False
        self._thread   = None
        self._lock     = threading.Lock()

    # ── PUBLIC API ────────────────────────────────────────────────────

    def connect(self) -> bool:
        """Open the serial port. Returns True on success."""
        try:
            # Open with dsrdtr/rtscts disabled to prevent auto-reset
            # on some Arduino clones, then force a clean reset manually.
            self._serial = serial.Serial(
                port=self._port,
                baudrate=self._baudrate,
                timeout=1,
            )

            # Force Arduino hardware reset via DTR toggle
            # DTR low → reset pin pulled low → Arduino resets
            self._serial.setDTR(False)
            time.sleep(0.1)
            self._serial.setDTR(True)

            # Wait for Arduino to finish booting after reset
            time.sleep(2.5)

            # Flush ALL buffers — discard any leftover bytes from
            # previous sessions (old READY messages, garbage, etc.)
            self._serial.reset_input_buffer()
            self._serial.reset_output_buffer()

            print(f"[SerialManager] Connected to {self._port}, buffers cleared.")

            self._running = True
            self._thread = threading.Thread(
                target=self._read_loop,
                daemon=True,
                name=f"SerialReader-{self._port}",
            )
            self._thread.start()
            return True
        except serial.SerialException as e:
            print(f"[SerialManager] Could not open {self._port}: {e}")
            return False

    def disconnect(self):
        """Close the serial port cleanly so next session starts fresh."""
        self._running = False
        if self._serial and self._serial.is_open:
            try:
                # Flush before closing so the Arduino gets a clean state
                self._serial.reset_input_buffer()
                self._serial.reset_output_buffer()
                self._serial.close()
                print(f"[SerialManager] Disconnected from {self._port}.")
            except Exception:
                pass

    def send_ready(self):
        """Send the READY handshake to the opponent."""
        self._send("READY")

    def send_attack(self, attack_index: int):
        self._send(f"ATK:{attack_index}")

    def send_change(self, pokemon_index: int):
        self._send(f"CHG:{pokemon_index}")

    def is_connected(self) -> bool:
        return self._serial is not None and self._serial.is_open

    @staticmethod
    def list_ports() -> list:
        return [p.device for p in serial.tools.list_ports.comports()]

    # ── INTERNAL ──────────────────────────────────────────────────────

    def _send(self, message: str):
        if not self.is_connected():
            print(f"[SerialManager] Not connected – cannot send: {message}")
            return
        with self._lock:
            try:
                line = (message.strip() + "\n").encode("ascii")
                self._serial.write(line)
                self._serial.flush()
                print(f"[SerialManager] SENT → {message}")
            except serial.SerialException as e:
                print(f"[SerialManager] Write error: {e}")
                self.connection_lost.emit()

    def _read_loop(self):
        while self._running:
            try:
                if not self._serial or not self._serial.is_open:
                    break
                raw = self._serial.readline()
                if not raw:
                    continue
                line = raw.decode("ascii", errors="ignore").strip()
                if not line:
                    continue
                print(f"[SerialManager] RECV ← {line}")
                self._parse(line)
            except serial.SerialException as e:
                print(f"[SerialManager] Read error: {e}")
                self.connection_lost.emit()
                break

    def _parse(self, line: str):
        if line == "ACK":
            return

        if line == "READY":
            self.opponent_ready.emit()

        elif line.startswith("ATK:"):
            try:
                self.opponent_attacked.emit(int(line.split(":")[1]))
            except ValueError:
                self.error_received.emit(f"Bad ATK message: {line}")

        elif line.startswith("CHG:"):
            try:
                self.opponent_changed.emit(int(line.split(":")[1]))
            except ValueError:
                self.error_received.emit(f"Bad CHG message: {line}")

        elif line.startswith("ERR:"):
            # Silently ignore I2C errors during handshake —
            # the READY retry timer will resend automatically.
            # Only forward real errors to the battle window.
            msg = line[4:]
            if "I2C" not in msg:
                self.error_received.emit(msg)
            else:
                print(f"[SerialManager] I2C error ignored (will retry): {msg}")

        else:
            print(f"[SerialManager] Unknown message: {line}")