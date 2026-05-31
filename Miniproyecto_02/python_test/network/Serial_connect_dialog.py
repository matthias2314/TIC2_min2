# serial_connect_dialog.py
#
# Step 1 – port selection dialog
# Step 2 – waiting screen (shows spinner until opponent sends READY)
# Step 3 – battle starts automatically on both PCs simultaneously

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtCore, QtWidgets

from network.serial_manager import SerialManager
from battle_window_JvsJ import BattleWindowJvsJ


# ──────────────────────────────────────────────────────────────────────────────
# Step 1 – Connection settings dialog
# ──────────────────────────────────────────────────────────────────────────────

class SerialConnectDialog(QtWidgets.QDialog):

    def __init__(self, my_team, opponent_team, my_team_type, parent=None):
        super().__init__(parent)
        self.my_team       = my_team
        self.opponent_team = opponent_team
        self.my_team_type  = my_team_type
        self.battle_window = None

        self.setWindowTitle("Connect to Arduino")
        self.setFixedSize(440, 320)
        self.setStyleSheet(
            "background:#0f0535; color:white;"
            "font-size:14px; font-family:'MS Shell Dlg 2';"
        )
        self._build_ui()

    # ------------------------------------------------------------------

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(28, 28, 28, 28)

        # ── COM port ──────────────────────────────────────────────────
        port_row = QtWidgets.QHBoxLayout()
        port_row.addWidget(QtWidgets.QLabel("COM port:"))
        self.port_combo = QtWidgets.QComboBox()
        self.port_combo.setStyleSheet(self._combo_style())
        self._refresh_ports()
        port_row.addWidget(self.port_combo)

        refresh_btn = QtWidgets.QPushButton("↻")
        refresh_btn.setFixedWidth(36)
        refresh_btn.setStyleSheet(
            "QPushButton { background:#3d2e8c; border-radius:6px;"
            " color:white; font-size:18px; }"
            "QPushButton:hover { background:#5c35e8; }"
        )
        refresh_btn.clicked.connect(self._refresh_ports)
        port_row.addWidget(refresh_btn)
        layout.addLayout(port_row)

        # ── Baud rate ─────────────────────────────────────────────────
        baud_row = QtWidgets.QHBoxLayout()
        baud_row.addWidget(QtWidgets.QLabel("Baud rate:"))
        self.baud_combo = QtWidgets.QComboBox()
        self.baud_combo.setStyleSheet(self._combo_style())
        for b in ["9600", "19200", "38400", "57600", "115200"]:
            self.baud_combo.addItem(b)
        baud_row.addWidget(self.baud_combo)
        layout.addLayout(baud_row)

        # ── Who goes first ────────────────────────────────────────────
        self.goes_first_cb = QtWidgets.QCheckBox(
            "I go first  (only ONE player should tick this)"
        )
        self.goes_first_cb.setChecked(False)
        self.goes_first_cb.setStyleSheet("color:#d3a7ff;")
        layout.addWidget(self.goes_first_cb)

        # ── Offline / test mode ───────────────────────────────────────
        self.offline_cb = QtWidgets.QCheckBox(
            "Offline / test mode  (no Arduino)"
        )
        self.offline_cb.setStyleSheet("color:#888888;")
        self.offline_cb.stateChanged.connect(self._toggle_offline)
        layout.addWidget(self.offline_cb)

        # ── Status label ──────────────────────────────────────────────
        self.status_lbl = QtWidgets.QLabel("")
        self.status_lbl.setStyleSheet("color:#ff8888; font-size:12px;")
        layout.addWidget(self.status_lbl)

        layout.addStretch()

        # ── Connect button ────────────────────────────────────────────
        self.connect_btn = QtWidgets.QPushButton("Connect & Wait for Opponent")
        self.connect_btn.setStyleSheet(
            "QPushButton { background:#5c35e8; border-radius:10px;"
            " color:white; font-size:15px; font-weight:bold; padding:10px; }"
            "QPushButton:hover { background:#7c5cfc; }"
            "QPushButton:pressed { background:#3d1ea8; }"
        )
        self.connect_btn.clicked.connect(self._on_connect)
        layout.addWidget(self.connect_btn)

    # ------------------------------------------------------------------

    def _combo_style(self):
        return (
            "QComboBox { background:#1a0a60; border:1px solid #7c5cfc;"
            " border-radius:6px; padding:4px 8px; color:white; }"
        )

    def _refresh_ports(self):
        self.port_combo.clear()
        ports = SerialManager.list_ports()
        for p in ports:
            self.port_combo.addItem(p)
        if not ports:
            self.port_combo.addItem("(no ports found)")

    def _toggle_offline(self, state):
        offline = state == QtCore.Qt.Checked
        self.port_combo.setEnabled(not offline)
        self.baud_combo.setEnabled(not offline)

    # ------------------------------------------------------------------

    def _on_connect(self):
        offline        = self.offline_cb.isChecked()
        goes_first     = self.goes_first_cb.isChecked()
        serial_manager = None

        if not offline:
            port = self.port_combo.currentText()
            baud = int(self.baud_combo.currentText())
            serial_manager = SerialManager(port=port, baudrate=baud)

            if not serial_manager.connect():
                self.status_lbl.setStyleSheet("color:#ff8888; font-size:12px;")
                self.status_lbl.setText(
                    f"❌  Could not open {port}. Check the port and try again."
                )
                return

        # ── Open the waiting screen ───────────────────────────────────
        self.hide()

        waiting = WaitingDialog(
            my_team        = self.my_team,
            opponent_team  = self.opponent_team,
            my_team_type   = self.my_team_type,
            serial_manager = serial_manager,
            goes_first     = goes_first,
            parent         = self.parent(),
        )

        result = waiting.exec_()

        if result == QtWidgets.QDialog.Accepted:
            self.battle_window = waiting.battle_window
            self.accept()
        else:
            # Cancelled or timed out – go back to this dialog
            if serial_manager:
                serial_manager.disconnect()
            self.show()


# ──────────────────────────────────────────────────────────────────────────────
# Step 2 – Waiting for opponent screen
# ──────────────────────────────────────────────────────────────────────────────

class WaitingDialog(QtWidgets.QDialog):
    """
    Shown after connecting to the Arduino.
    Both PCs send READY immediately and wait until they receive READY back.
    Once both sides have exchanged READY the battle opens automatically.
    """

    def __init__(
        self,
        my_team,
        opponent_team,
        my_team_type,
        serial_manager,
        goes_first,
        parent=None,
    ):
        super().__init__(parent)
        self.my_team       = my_team
        self.opponent_team = opponent_team
        self.my_team_type  = my_team_type
        self.serial        = serial_manager
        self.goes_first    = goes_first
        self.battle_window = None

        self.setWindowTitle("Waiting for opponent…")
        self.setFixedSize(420, 260)
        self.setStyleSheet(
            "background:#0f0535; color:white;"
            "font-size:14px; font-family:'MS Shell Dlg 2';"
        )
        self._build_ui()
        self._start_handshake()

    # ------------------------------------------------------------------

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(36, 36, 36, 36)

        self.title_lbl = QtWidgets.QLabel("⏳  Waiting for opponent…")
        self.title_lbl.setStyleSheet(
            "font-size:18px; font-weight:bold; color:#d3a7ff;"
        )
        self.title_lbl.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.title_lbl)

        self.detail_lbl = QtWidgets.QLabel(
            "Your Arduino is ready.\n"
            "Waiting for the other PC to connect…"
        )
        self.detail_lbl.setAlignment(QtCore.Qt.AlignCenter)
        self.detail_lbl.setStyleSheet("color:#aaaaaa; font-size:13px;")
        layout.addWidget(self.detail_lbl)

        # Animated dots timer
        self._dot_count = 0
        self._dot_timer = QtCore.QTimer(self)
        self._dot_timer.setInterval(500)
        self._dot_timer.timeout.connect(self._animate_dots)
        self._dot_timer.start()

        layout.addStretch()

        # Cancel button
        cancel_btn = QtWidgets.QPushButton("Cancel")
        cancel_btn.setStyleSheet(
            "QPushButton { background:#3d2e8c; border-radius:8px;"
            " color:white; font-size:14px; padding:8px; }"
            "QPushButton:hover { background:#5c35e8; }"
        )
        cancel_btn.clicked.connect(self.reject)
        layout.addWidget(cancel_btn)

    # ------------------------------------------------------------------

    def _start_handshake(self):
        if self.serial:
            self._opponent_ready_received = False

            # Connect signals before sending anything
            self.serial.opponent_ready.connect(self._on_opponent_ready)
            self.serial.connection_lost.connect(self._on_connection_lost)

            # Keep sending READY every 1 second until we receive one back.
            # This handles timing differences between the two PCs —
            # whichever PC connects first will keep retrying until the
            # other PC is also ready and its READY message arrives.
            self._ready_timer = QtCore.QTimer(self)
            self._ready_timer.setInterval(1000)
            self._ready_timer.timeout.connect(self._send_ready_again)
            self._ready_timer.start()

            # Send the first READY immediately
            self.serial.send_ready()
            self.detail_lbl.setText(
                "✅  Your READY sent.\n"
                "Waiting for the opponent's READY…"
            )
        else:
            # Offline mode – no handshake needed, start immediately
            QtCore.QTimer.singleShot(0, self._launch_battle)

    def _send_ready_again(self):
        """Retransmit READY every second until opponent responds."""
        if not self._opponent_ready_received:
            # Random jitter (0-400ms) so both PCs don't transmit at exactly
            # the same time and cause I2C collisions
            import random
            jitter = random.randint(0, 400)
            QtCore.QTimer.singleShot(jitter, self._do_send_ready)

    def _do_send_ready(self):
        if not self._opponent_ready_received:
            self.serial.send_ready()

    def _animate_dots(self):
        self._dot_count = (self._dot_count + 1) % 4
        dots = "." * self._dot_count
        self.title_lbl.setText(f"⏳  Waiting for opponent{dots}")

    # ------------------------------------------------------------------

    def _on_opponent_ready(self):
        """Called when the opponent's PC sends READY via serial."""
        # Guard: ignore duplicate READY signals
        if self._opponent_ready_received:
            return
        self._opponent_ready_received = True

        # Disconnect immediately so queued duplicate signals are ignored
        try:
            self.serial.opponent_ready.disconnect(self._on_opponent_ready)
        except Exception:
            pass

        # Stop both timers
        self._dot_timer.stop()
        if hasattr(self, '_ready_timer'):
            self._ready_timer.stop()

        self.title_lbl.setText("✅  Opponent is ready!")
        self.detail_lbl.setText("Starting battle…")
        QtWidgets.QApplication.processEvents()

        # Small delay so the player can see the "Starting battle" message
        QtCore.QTimer.singleShot(800, self._launch_battle)

    def _on_connection_lost(self):
        self._dot_timer.stop()
        if hasattr(self, '_ready_timer'):
            self._ready_timer.stop()
        QtWidgets.QMessageBox.critical(
            self,
            "Connection lost",
            "The serial connection was lost before the battle started."
        )
        self.reject()

    def closeEvent(self, event):
        """Clean up if user closes the waiting dialog."""
        if hasattr(self, '_ready_timer'):
            self._ready_timer.stop()
        if hasattr(self, '_dot_timer'):
            self._dot_timer.stop()
        if self.serial:
            try:
                self.serial.disconnect()
            except Exception:
                pass
        event.accept()

    def _launch_battle(self):
        self.battle_window = BattleWindowJvsJ(
            my_team            = self.my_team,
            opponent_team      = self.opponent_team,
            my_team_type       = self.my_team_type,
            serial_manager     = self.serial,
            player1_goes_first = self.goes_first,
        )
        self.battle_window.show()
        self.accept()