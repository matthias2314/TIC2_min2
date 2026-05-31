# battle_window_JvsJ.py
#
# Player vs Player battle window.
# This PC is always "Player 1" on its own screen.
# The opponent's actions arrive via SerialManager signals.
#
# Turn order:
#   Player 1 acts  →  action sent over serial  →  opponent's PC receives it
#   Opponent acts  →  action arrives via serial →  this PC processes it
#   repeat
#
# On startup the main menu must decide who goes first (e.g. by coin flip) and
# pass  player1_goes_first=True/False  to this window.

import random

from PyQt5 import QtCore, QtGui, QtWidgets

from interface.JvsJ import Ui_MainWindow          # <-- your JvsJ UI file
from pokemon import Pokemon
from pokemon_selection import PokemonSelectionDialog
from network.serial_manager import SerialManager


# ──────────────────────────────────────────────────────────────────────────────
# Attack-button colour themes (same as JvsIA)
# ──────────────────────────────────────────────────────────────────────────────

TYPE_COLORS = {
    "fairy": {
        "bg":      "#f7b6d2",
        "border":  "#d97ca8",
        "hover":   "#ffc7df",
        "pressed": "#e89cbc",
        "text":    "#4a2140",
    },
    "fight": {
        "bg":      "#f4a261",
        "border":  "#d97706",
        "hover":   "#f7b267",
        "pressed": "#e68a3f",
        "text":    "#4a2a12",
    },
    "steel": {
        "bg":      "#c0c0c0",
        "border":  "#7a7a7a",
        "hover":   "#d6d6d6",
        "pressed": "#9e9e9e",
        "text":    "#2e2e2e",
    },
}


def _attack_style(team_type: str) -> str:
    c = TYPE_COLORS.get(team_type, TYPE_COLORS["fairy"])
    return (
        f"QPushButton {{"
        f"  background-color:{c['bg']};"
        f"  border:3px solid {c['border']};"
        f"  border-radius:12px;"
        f"  color:{c['text']};"
        f"  font-size:18px; font-weight:bold;"
        f"  padding-left:15px; text-align:left;"
        f"}}"
        f"QPushButton:hover {{ background-color:{c['hover']}; }}"
        f"QPushButton:pressed {{ background-color:{c['pressed']}; }}"
    )


# ──────────────────────────────────────────────────────────────────────────────
# BattleWindowJvsJ
# ──────────────────────────────────────────────────────────────────────────────

class BattleWindowJvsJ(QtWidgets.QMainWindow):
    """
    Parameters
    ----------
    my_team : list[Pokemon]
        The 6 pokemon belonging to this PC's player.
    opponent_team : list[Pokemon]
        The 6 pokemon belonging to the other player.
        Their HP is kept in sync through serial messages.
    my_team_type : str
        "fairy" | "fight" | "steel"  – controls attack button colours.
    serial : SerialManager
        Already-connected serial manager. May be None for offline testing
        (in that case the UI works but no data is sent/received).
    player1_goes_first : bool
        True  → this PC's player acts first.
        False → opponent acts first.
    """

    def __init__(
        self,
        my_team: list,
        opponent_team: list,
        my_team_type: str,
        serial_manager: SerialManager | None,
        player1_goes_first: bool = True,
        parent=None,
    ):
        super().__init__(parent)

        # ── data ─────────────────────────────────────────────────────
        self.my_team: list[Pokemon]       = my_team
        self.opponent_team: list[Pokemon] = opponent_team
        self.my_team_type                 = my_team_type
        self.serial                       = serial_manager

        self.my_active_idx       = 0
        self.opponent_active_idx = 0

        # Is it this player's turn to act?
        self.my_turn    = player1_goes_first
        self.turn_number = 1
        self.battle_over = False

        # ── UI ───────────────────────────────────────────────────────
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setMinimumSize(1200, 700)
        self.showMaximized()

        self.ui.combatlog.clear()

        # ── responsive resize bookkeeping ────────────────────────────
        self.base_width  = self.width()
        self.base_height = self.height()
        self._widgets_geo: dict = {}
        self._save_geometry()

        # ── connect local buttons ────────────────────────────────────
        self.ui.Ataque1.clicked.connect(lambda: self._on_my_attack(0))
        self.ui.Ataque2.clicked.connect(lambda: self._on_my_attack(1))
        self.ui.Ataque3.clicked.connect(lambda: self._on_my_attack(2))
        self.ui.Ataque4.clicked.connect(lambda: self._on_my_attack(3))
        self.ui.CambiarPokemon_boton.clicked.connect(self._on_my_change)

        # ── connect serial signals ───────────────────────────────────
        if self.serial:
            self.serial.opponent_attacked.connect(self._on_opponent_attack)
            self.serial.opponent_changed.connect(self._on_opponent_change)
            self.serial.connection_lost.connect(self._on_connection_lost)
            self.serial.error_received.connect(
                lambda msg: self._log(f"[Serial error] {msg}")
            )

        # ── initial render ───────────────────────────────────────────
        self._refresh_all()
        self._log("⚔️  Battle started!")
        self._add_turn_separator()
        self._apply_turn_lock()

    # ══════════════════════════════════════════════════════════════════
    # CONVENIENCE PROPERTIES
    # ══════════════════════════════════════════════════════════════════

    @property
    def my_pokemon(self) -> Pokemon:
        return self.my_team[self.my_active_idx]

    @property
    def opponent_pokemon(self) -> Pokemon:
        return self.opponent_team[self.opponent_active_idx]

    # ══════════════════════════════════════════════════════════════════
    # RESPONSIVE RESIZE
    # ══════════════════════════════════════════════════════════════════

    def _save_geometry(self):
        for w in self.findChildren(QtWidgets.QWidget):
            self._widgets_geo[w] = w.geometry()

    def resizeEvent(self, event):
        if not hasattr(self, "base_width"):
            super().resizeEvent(event)
            return
        sx = self.width()  / self.base_width
        sy = self.height() / self.base_height
        for w, g in self._widgets_geo.items():
            w.setGeometry(
                int(g.x() * sx), int(g.y() * sy),
                int(g.width() * sx), int(g.height() * sy),
            )
        super().resizeEvent(event)

    # ══════════════════════════════════════════════════════════════════
    # TURN LOCK / UNLOCK
    # ══════════════════════════════════════════════════════════════════

    def _apply_turn_lock(self):
        """Enable action buttons only when it is this player's turn."""
        enabled = self.my_turn and not self.battle_over
        for btn in (
            self.ui.Ataque1, self.ui.Ataque2,
            self.ui.Ataque3, self.ui.Ataque4,
            self.ui.CambiarPokemon_boton,
        ):
            btn.setEnabled(enabled)

        # Visual cue: dim the action area when locked
        opacity = 1.0 if enabled else 0.45
        effect = QtWidgets.QGraphicsOpacityEffect()
        effect.setOpacity(opacity)
        # Apply to the action section container (we dim each button individually
        # because the QTextBrowser must stay readable)
        for btn in (
            self.ui.Ataque1, self.ui.Ataque2,
            self.ui.Ataque3, self.ui.Ataque4,
            self.ui.CambiarPokemon_boton,
        ):
            eff = QtWidgets.QGraphicsOpacityEffect()
            eff.setOpacity(opacity)
            btn.setGraphicsEffect(eff)

    # ══════════════════════════════════════════════════════════════════
    # UI REFRESH
    # ══════════════════════════════════════════════════════════════════

    def _refresh_all(self):
        self._refresh_my_team_row()
        self._refresh_player1_panel()   # "JUGADOR 1" = always me
        self._refresh_player2_panel()   # "JUGADOR 2" = always opponent
        self._refresh_attack_buttons()

    def _refresh_my_team_row(self):
        img_labels = [
            self.ui.team1, self.ui.team2, self.ui.team3,
            self.ui.team4, self.ui.team5, self.ui.team6,
        ]
        hp_labels = [
            self.ui.hp_pokemon1, self.ui.hp_pokemon2, self.ui.hp_pokemon3,
            self.ui.hp_pokemon4, self.ui.hp_pokemon5, self.ui.hp_pokemon6,
        ]
        hp_bars = [
            self.ui.hpBar_pok1, self.ui.hpBar_pok2, self.ui.hpBar_pok3,
            self.ui.hpBar_pok4, self.ui.hpBar_pok5, self.ui.hpBar_pok6,
        ]
        for i, pok in enumerate(self.my_team):
            img_labels[i].setPixmap(QtGui.QPixmap(pok.image))
            img_labels[i].setScaledContents(True)
            hp_labels[i].setText(f"{pok.current_hp}/{pok.max_hp}")
            hp_bars[i].setValue(int(pok.hp_ratio() * 100))
            self._color_bar(hp_bars[i], pok.hp_ratio())
            # Grey out fainted pokemon
            eff = QtWidgets.QGraphicsOpacityEffect()
            eff.setOpacity(1.0 if pok.is_alive() else 0.3)
            img_labels[i].setGraphicsEffect(eff)

    def _refresh_player1_panel(self):
        pok = self.my_pokemon
        self.ui.PokemonActivo.setPixmap(QtGui.QPixmap(pok.image))
        self.ui.PokemonActivo.setScaledContents(True)
        self.ui.PokemonActivo_name.setText(pok.name)
        self.ui.hp_pokemonActivo.setText(
            f"{pok.current_hp}/{pok.max_hp}"
        )
        self.ui.progressBar_2.setValue(int(pok.hp_ratio() * 100))
        self._color_bar(self.ui.progressBar_2, pok.hp_ratio())

    def _refresh_player2_panel(self):
        pok = self.opponent_pokemon
        self.ui.Dummy.setPixmap(QtGui.QPixmap(pok.image))
        self.ui.Dummy.setScaledContents(True)
        self.ui.Dummy_name.setText(pok.name)
        self.ui.hp_dummy.setText(
            f"{pok.current_hp}/{pok.max_hp}"
        )
        self.ui.progressBar_3.setValue(int(pok.hp_ratio() * 100))
        self._color_bar(self.ui.progressBar_3, pok.hp_ratio())

    def _refresh_attack_buttons(self):
        buttons = [
            self.ui.Ataque1, self.ui.Ataque2,
            self.ui.Ataque3, self.ui.Ataque4,
        ]
        style = _attack_style(self.my_team_type)
        for i, btn in enumerate(buttons):
            atk = self.my_pokemon.attacks[i]
            btn.setText(f"{atk['name']}     {atk['damage']}")
            btn.setStyleSheet(style)

    def _color_bar(self, bar: QtWidgets.QProgressBar, ratio: float):
        if ratio > 0.5:
            color = "#5ccb5f"
        elif ratio > 0.25:
            color = "#e8b400"
        else:
            color = "#e83030"
        bar.setStyleSheet(
            f"QProgressBar {{ border:2px solid #1f2d25; border-radius:7px;"
            f" background-color:#d8d8d8; }}"
            f"QProgressBar::chunk {{ background-color:{color}; border-radius:5px; }}"
        )

    # ══════════════════════════════════════════════════════════════════
    # COMBAT LOG
    # ══════════════════════════════════════════════════════════════════

    def _log(self, text: str):
        self.ui.combatlog.append(text)
        sb = self.ui.combatlog.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _add_turn_separator(self):
        self.ui.combatlog.append(
            f"""
            <div style="
                background-color:#442266; color:white;
                font-size:20px; font-weight:bold;
                padding:6px 12px; margin:12px 0;
                border-radius:6px;
            ">Turn {self.turn_number}</div>
            """
        )
        sb = self.ui.combatlog.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ══════════════════════════════════════════════════════════════════
    # MY ACTIONS  (local player)
    # ══════════════════════════════════════════════════════════════════

    def _on_my_attack(self, attack_idx: int):
        if not self.my_turn or self.battle_over:
            return
        if not self.my_pokemon.is_alive():
            return

        # Calculate and apply damage
        dmg, mult = self.my_pokemon.calculate_damage(
            attack_idx, self.opponent_pokemon
        )
        self.opponent_pokemon.take_damage(dmg)

        atk_name = self.my_pokemon.attacks[attack_idx]["name"]
        self._log(
            f"You: {self.my_pokemon.name} used {atk_name}! "
            f"({dmg} dmg)"
        )
        self._effectiveness_log(mult)

        # Send to opponent's PC
        if self.serial:
            self.serial.send_attack(attack_idx)

        self._refresh_player2_panel()

        if not self.opponent_pokemon.is_alive():
            self._log(f"💀 {self.opponent_pokemon.name} fainted!")
            if not self._opponent_has_alive():
                self._end_battle(i_won=True)
                return
            # Opponent must switch – wait for their CHG message
            self._log("Waiting for opponent to send out a new Pokémon...")
            # Keep my_turn = False so I can't act until they switch
            self.my_turn = False
            self._apply_turn_lock()
            return

        # Pass turn to opponent
        self._end_my_turn()

    def _on_my_change(self):
        if not self.my_turn or self.battle_over:
            return

        dlg = PokemonSelectionDialog(
            self.my_team, self.my_active_idx, self
        )
        if dlg.exec_() != QtWidgets.QDialog.Accepted or not dlg.confirmed:
            return

        new_idx = dlg.selected_index
        if new_idx == self.my_active_idx:
            return
        if not self.my_team[new_idx].is_alive():
            QtWidgets.QMessageBox.warning(
                self, "Warning", "That Pokémon is fainted!"
            )
            return

        old_name = self.my_pokemon.name
        self.my_active_idx = new_idx
        self._log(
            f"You switched {old_name} → {self.my_pokemon.name}!"
        )

        if self.serial:
            self.serial.send_change(new_idx)

        self._refresh_all()
        self._end_my_turn()

    def _end_my_turn(self):
        """Hand control over to the opponent."""
        self.my_turn = False
        self._apply_turn_lock()
        self._log("⏳ Opponent's turn...")

    # ══════════════════════════════════════════════════════════════════
    # OPPONENT ACTIONS  (received via serial)
    # ══════════════════════════════════════════════════════════════════

    def _on_opponent_attack(self, attack_idx: int):
        """Called when the opponent's PC sends an ATK message."""
        if self.battle_over:
            return

        dmg, mult = self.opponent_pokemon.calculate_damage(
            attack_idx, self.my_pokemon
        )
        self.my_pokemon.take_damage(dmg)

        atk_name = self.opponent_pokemon.attacks[attack_idx]["name"]
        self._log(
            f"Opponent: {self.opponent_pokemon.name} used {atk_name}! "
            f"({dmg} dmg)"
        )
        self._effectiveness_log(mult)

        self._refresh_player1_panel()
        self._refresh_my_team_row()

        if not self.my_pokemon.is_alive():
            self._log(f"💀 {self.my_pokemon.name} fainted!")
            if not self._my_team_has_alive():
                self._end_battle(i_won=False)
                return
            # Force a switch – player must pick a replacement
            self._force_my_switch()
            return

        # Opponent's turn is over → my turn
        self._start_my_turn()

    def _on_opponent_change(self, pokemon_idx: int):
        """Called when the opponent's PC sends a CHG message."""
        if self.battle_over:
            return

        old_name = self.opponent_pokemon.name
        self.opponent_active_idx = pokemon_idx
        self._log(
            f"Opponent switched to {self.opponent_pokemon.name}!"
        )
        self._refresh_player2_panel()

        # If opponent switched because their pokemon fainted → still my turn
        # If opponent switched voluntarily (their action) → now my turn
        # In both cases we give the turn back to this player.
        self._start_my_turn()

    def _start_my_turn(self):
        """Begin this player's turn."""
        self.turn_number += 1
        self._add_turn_separator()
        self.my_turn = True
        self._apply_turn_lock()
        self._refresh_attack_buttons()   # attacks may have changed if pokemon switched
        self._log("Your turn — choose an action.")

    # ══════════════════════════════════════════════════════════════════
    # FORCED SWITCH (my pokemon fainted)
    # ══════════════════════════════════════════════════════════════════

    def _force_my_switch(self):
        QtWidgets.QMessageBox.information(
            self, "Pokémon fainted",
            f"{self.my_pokemon.name} fainted! Choose a replacement."
        )
        while True:
            dlg = PokemonSelectionDialog(
                self.my_team, self.my_active_idx, self
            )
            if dlg.exec_() == QtWidgets.QDialog.Accepted and dlg.confirmed:
                new_idx = dlg.selected_index
                if new_idx == self.my_active_idx:
                    continue
                if not self.my_team[new_idx].is_alive():
                    continue
                self.my_active_idx = new_idx
                self._log(
                    f"🔄 {self.my_pokemon.name} enters the battle!"
                )
                if self.serial:
                    self.serial.send_change(new_idx)
                self._refresh_all()
                # After a forced switch we give the turn to the opponent
                # (the opponent's PC will receive our CHG and start their turn)
                self.my_turn = False
                self._apply_turn_lock()
                self._log("⏳ Opponent's turn...")
                break
            # If dialog cancelled, keep looping

    # ══════════════════════════════════════════════════════════════════
    # HELPERS
    # ══════════════════════════════════════════════════════════════════

    def _effectiveness_log(self, mult: float):
        if mult >= 2.0:
            self._log("⚡ It's super effective!")
        elif mult <= 0.5:
            self._log("🛡️ It's not very effective...")

    def _my_team_has_alive(self) -> bool:
        return any(p.is_alive() for p in self.my_team)

    def _opponent_has_alive(self) -> bool:
        return any(p.is_alive() for p in self.opponent_team)

    # ══════════════════════════════════════════════════════════════════
    # END BATTLE
    # ══════════════════════════════════════════════════════════════════

    def _end_battle(self, i_won: bool):
        self.battle_over = True
        self._apply_turn_lock()

        if i_won:
            self._log("🏆 You won the battle!")
            msg = "🏆 You won!"
            title = "Victory!"
        else:
            self._log("💀 You lost the battle.")
            msg = "💀 You lost. Better luck next time!"
            title = "Defeat"

        # Disconnect serial cleanly before showing the message box
        # so the Arduino buffers are reset for the next session
        self._disconnect_serial()

        QtWidgets.QMessageBox.information(self, title, msg)

    def _disconnect_serial(self):
        """Disconnect serial cleanly — called on battle end and window close."""
        if self.serial:
            try:
                self.serial.disconnect()
            except Exception:
                pass
            self.serial = None

    # ══════════════════════════════════════════════════════════════════
    # SERIAL CONNECTION LOST
    # ══════════════════════════════════════════════════════════════════

    def _on_connection_lost(self):
        self._log("⚠️  Serial connection lost!")
        QtWidgets.QMessageBox.critical(
            self, "Connection lost",
            "The serial connection to the Arduino was lost.\n"
            "The game cannot continue."
        )
        self.battle_over = True
        self._apply_turn_lock()

    # ══════════════════════════════════════════════════════════════════
    # CLOSE EVENT — clean up serial on window close
    # ══════════════════════════════════════════════════════════════════

    def closeEvent(self, event):
        """Called when the user clicks the X button.
        Properly disconnect the serial port so the Arduino resets cleanly
        and the next session starts with empty buffers.
        """
        self._disconnect_serial()
        event.accept()