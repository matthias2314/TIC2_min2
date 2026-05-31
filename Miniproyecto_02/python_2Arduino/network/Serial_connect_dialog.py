# network/Serial_connect_dialog.py
import os
import sys
from PyQt5 import QtCore, QtWidgets

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from network.serial_manager import SerialManager
from battle_window_JvsJ import BattleWindowJvsJ
from pokemon import Pokemon

def build_team(data: list[dict], team_name: str):

    return [
        Pokemon(d)
        for d in data
        if d.get("team") == team_name
    ]

class SerialConnectDialog(QtWidgets.QDialog):
    def __init__(self, my_team, opponent_team, my_team_type, parent=None):
        super().__init__(parent)
        self.my_team = my_team
        self.opponent_team = opponent_team
        self.my_team_type = my_team_type
        self.battle_window = None
        self.serial = None
        self.goes_first = False
        self.opponent_team_type = None
        self.pokemon_data = parent.pokemon_data

        self.setWindowTitle("Connect to Arduino")
        self.setFixedSize(440, 300)
        self.setStyleSheet(
            "background:#0f0535; color:white;"
            "font-size:14px; font-family:'MS Shell Dlg 2';"
        )
        self._build_ui()

    def _build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        self.title_lbl = QtWidgets.QLabel("🎮  Battle Setup", self)
        self.title_lbl.setStyleSheet("font-size:20px; font-weight:bold; color:#00ffcc;")
        layout.addWidget(self.title_lbl)

        self.detail_lbl = QtWidgets.QLabel("Select your Arduino configurations to link.", self)
        self.detail_lbl.setWordWrap(True)
        layout.addWidget(self.detail_lbl)

        form = QtWidgets.QFormLayout()
        form.setSpacing(10)

        self.port_combo = QtWidgets.QComboBox(self)
        import serial.tools.list_ports
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if not ports:
            self.port_combo.addItem("No COM ports found")
        else:
            self.port_combo.addItems(ports)
        self.port_combo.setStyleSheet("background:#221a4a; color:white; padding:4px; border:1px solid #443a7a;")
        form.addRow("Arduino Port:", self.port_combo)

        self.first_cb = QtWidgets.QCheckBox("I go first (Player 1 / Master)", self)
        self.first_cb.setChecked(True)
        form.addRow("", self.first_cb)
        layout.addLayout(form)

        layout.addSpacerItem(QtWidgets.QSpacerItem(20, 20, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding))

        btn_layout = QtWidgets.QHBoxLayout()
        self.cancel_btn = QtWidgets.QPushButton("Cancel", self)
        self.cancel_btn.setStyleSheet("background:#332a5a; color:white; padding:6px 15px; border:none;")
        self.cancel_btn.clicked.connect(self.reject)

        self.connect_btn = QtWidgets.QPushButton("Connect & Ready", self)
        self.connect_btn.setStyleSheet("background:#00ffcc; color:#0f0535; font-weight:bold; padding:6px 20px; border:none;")
        self.connect_btn.clicked.connect(self._on_connect_clicked)

        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.connect_btn)
        layout.addLayout(btn_layout)

    def _on_connect_clicked(self):
        port = self.port_combo.currentText()
        if port == "No COM ports found" or not port:
            QtWidgets.QMessageBox.warning(self, "Error", "Please select a valid COM port.")
            return

        self.goes_first = self.first_cb.isChecked()
        self.serial = SerialManager(port=port, baudrate=9600, parent=self)

        self.connect_btn.setEnabled(False)
        self.port_combo.setEnabled(False)
        self.first_cb.setEnabled(False)
        self.title_lbl.setText("🔌 Connecting...")
        self.detail_lbl.setText("Opening serial line and initializing synchronization protocols...")
        QtWidgets.QApplication.processEvents()

        if not self.serial.connect():
            QtWidgets.QMessageBox.critical(self, "Connection Error", f"Could not open port {port}.")
            self.connect_btn.setEnabled(True)
            self.port_combo.setEnabled(True)
            self.first_cb.setEnabled(True)
            self.title_lbl.setText("🎮  Battle Setup")
            return

        # Bind event slots safely
        self.serial.ack_received.connect(self._on_ack_received)
        self.serial.opponent_ready.connect(self._on_opponent_ready)
        self.serial.both_ready.connect(self._on_both_ready)
        self.serial.opponent_team_received.connect(
        self._on_opponent_team_received
    )
        self.serial.connection_lost.connect(self._on_connection_lost)

        self.title_lbl.setText("⏳ Synchronizing...")
        self.detail_lbl.setText("Broadcasting link handshakes over hardware lines...")

        self._dots = 0
        self._dot_timer = QtCore.QTimer(self)
        self._dot_timer.timeout.connect(self._update_dots)
        self._dot_timer.start(400)

        # Periodic interval sender targeting potential initialization race conditions
        self._retry_timer = QtCore.QTimer(self)
        self._retry_timer.timeout.connect(self._send_ready_packet)
        self._retry_timer.start(600)
        self._send_ready_packet()



    def _on_opponent_team_received(self, team_type: str):

        print(f"[TEAM] Opponent selected: {team_type}")

        self.opponent_team_type = team_type

        self.opponent_team = build_team(
            self.pokemon_data,
            team_type
        )

        self._launch_battle()


    def _send_ready_packet(self):
        if self.serial:
            self.serial.send("READY")

    def _update_dots(self):
        self._dots = (self._dots + 1) % 4
        dots_str = "." * self._dots
        if self.detail_lbl.text().startswith("Broadcasting"):
            self.detail_lbl.setText(f"Broadcasting link handshakes over hardware lines{dots_str}")
        elif self.detail_lbl.text().startswith("Waiting"):
            self.detail_lbl.setText(f"Waiting for peer connection acknowledgement{dots_str}")

    def _on_ack_received(self):
        if hasattr(self, '_retry_timer') and self._retry_timer.isActive():
            self._retry_timer.stop()
        self.detail_lbl.setText("Waiting for peer connection acknowledgement...")

    def _on_opponent_ready(self):
        if hasattr(self, '_retry_timer') and self._retry_timer.isActive():
            self._retry_timer.stop()
        
        # If Master captures a READY event from Slave, alert both endpoints
        if self.goes_first:
            self.serial.send("GOT_READY")
            self._on_both_ready()
        else:
            self.detail_lbl.setText("Acknowledged. Finalizing handshake configurations...")

    def _on_both_ready(self):
        if hasattr(self, '_retry_timer'):
            self._retry_timer.stop()
        self._dot_timer.stop()

        try:
            self.serial.opponent_ready.disconnect(self._on_opponent_ready)
            self.serial.both_ready.disconnect(self._on_both_ready)
        except Exception:
            pass

        self.title_lbl.setText("✅ Connection Ready!")
        self.detail_lbl.setText("Starting game session...")
        QtWidgets.QApplication.processEvents()
        self.serial.send_team(self.my_team_type)

        self.detail_lbl.setText(
            "Exchanging team information..."
        )

    def _on_connection_lost(self):
        self._dot_timer.stop()
        if hasattr(self, '_retry_timer'):
            self._retry_timer.stop()
        QtWidgets.QMessageBox.critical(self, "Link severed", "Serial connection dropped before initialization could finish.")
        self.reject()

    def _launch_battle(self):
        if self.serial:
            # 1. Disconnect dialog-specific handshake signals safely
            try:
                self.serial.ack_received.disconnect(self._on_ack_received)
                self.serial.opponent_ready.disconnect(self._on_opponent_ready)
                self.serial.both_ready.disconnect(self._on_both_ready)
            except Exception:
                pass

            # CRITICAL LIFECYCLE FIX: Detach the SerialManager object from this dialog
            # so it survives in memory when this setup window gets closed and deleted.
            self.serial.setParent(None)

            # BACKEND COMPATIBILITY FIX: Inject the missing attack/change helper methods 
            # dynamically so they map directly to your SerialManager's generic .send() tool.
            self.serial.send_attack = lambda idx: self.serial.send(f"ATK:{idx}")
            self.serial.send_change = lambda idx: self.serial.send(f"CHG:{idx}")

        self.battle_window = BattleWindowJvsJ(
            my_team=self.my_team,
            opponent_team=self.opponent_team,
            my_team_type=self.my_team_type,
            serial_manager=self.serial,
            player1_goes_first=self.goes_first,
            parent=self.parent(),  # Anchor to main window parent lifecycle
        )
        self.battle_window.show()
        self.accept()

    def closeEvent(self, event):
        if hasattr(self, '_retry_timer'):
            self._retry_timer.stop()
        if hasattr(self, '_dot_timer'):
            self._dot_timer.stop()
        super().closeEvent(event)