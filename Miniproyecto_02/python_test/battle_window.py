# battle_window.py

import random
from PyQt5 import QtWidgets, QtGui, QtCore

from interface.BattleInterface import Ui_MainWindow
from pokemon_selection import PokemonSelectionDialog


class BattleWindow(QtWidgets.QMainWindow):

    def __init__(self, player_team, all_pokemon, team_type, parent=None):

        super().__init__(parent)

        # ─────────────────────────────────────────────
        # UI
        # ─────────────────────────────────────────────

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.setMinimumSize(1200, 700)
        self.showMaximized()

        # Combat log
        self.ui.combatlog.clear()

        self.ui.combatlog.setAlignment(
            QtCore.Qt.AlignTop
        )

        # ─────────────────────────────────────────────
        # TEAMS
        # ─────────────────────────────────────────────

        self.player_team = player_team
        self.all_pokemon = all_pokemon
        self.team_type = team_type

        self.player_active_index = 0

        self.player_pokemon = (
            self.player_team[
                self.player_active_index
            ]
        )

        enemies = [

            p for p in all_pokemon
            if p.team != team_type
        ]

        self.enemy_pokemon = random.choice(
            enemies
        )

        # ─────────────────────────────────────────────
        # TURN SYSTEM
        # ─────────────────────────────────────────────

        self.turn_number = 1

        # ─────────────────────────────────────────────
        # SAVE ORIGINAL GEOMETRY
        # ─────────────────────────────────────────────

        self.base_width = self.width()
        self.base_height = self.height()

        self.widgets_geometry = {}

        self.save_geometry()

        # ─────────────────────────────────────────────
        # BUTTONS
        # ─────────────────────────────────────────────

        self.ui.Ataque1.clicked.connect(
            lambda: self.player_attack(0)
        )

        self.ui.Ataque2.clicked.connect(
            lambda: self.player_attack(1)
        )

        self.ui.Ataque3.clicked.connect(
            lambda: self.player_attack(2)
        )

        self.ui.Ataque4.clicked.connect(
            lambda: self.player_attack(3)
        )

        self.ui.CambiarPokemon_boton.clicked.connect(
            self.change_pokemon
        )

        # ─────────────────────────────────────────────
        # INITIAL UI
        # ─────────────────────────────────────────────

        self.update_player_team_ui()
        self.update_main_ui()

        self.add_log(
            "¡La batalla ha comenzado!"
        )

        self.add_turn_separator()

    # ─────────────────────────────────────────────
    # SAVE GEOMETRY
    # ─────────────────────────────────────────────

    def save_geometry(self):

        widgets = self.findChildren(
            QtWidgets.QWidget
        )

        for widget in widgets:

            self.widgets_geometry[widget] = (
                widget.geometry()
            )

    # ─────────────────────────────────────────────
    # RESPONSIVE RESIZE
    # ─────────────────────────────────────────────

    def resizeEvent(self, event):

        if not hasattr(self, "base_width"):

            super().resizeEvent(event)
            return

        scale_x = (
            self.width() / self.base_width
        )

        scale_y = (
            self.height() / self.base_height
        )

        for widget, geo in (
            self.widgets_geometry.items()
        ):

            new_x = int(geo.x() * scale_x)
            new_y = int(geo.y() * scale_y)

            new_w = int(geo.width() * scale_x)
            new_h = int(geo.height() * scale_y)

            widget.setGeometry(
                new_x,
                new_y,
                new_w,
                new_h
            )

        super().resizeEvent(event)

    # ─────────────────────────────────────────────
    # TURN SEPARATOR
    # ─────────────────────────────────────────────

    def add_turn_separator(self):

        self.ui.combatlog.append("")

        self.ui.combatlog.append(
            f"""
            <div style="
                background-color:#442266;
                color:white;
                font-size:20px;
                font-weight:bold;
                padding-left:12px;
                padding-top:6px;
                padding-bottom:6px;
                margin-top:12px;
                margin-bottom:12px;
                border-radius:6px;
            ">
                Turno {self.turn_number}
            </div>
            """
        )

        scrollbar = (
            self.ui.combatlog
            .verticalScrollBar()
        )

        scrollbar.setValue(
            scrollbar.maximum()
        )

    # ─────────────────────────────────────────────
    # UPDATE MAIN UI
    # ─────────────────────────────────────────────

    def update_main_ui(self):

        # PLAYER

        self.ui.PokemonActivo.setPixmap(
            QtGui.QPixmap(
                self.player_pokemon.image
            )
        )

        self.ui.PokemonActivo.setScaledContents(
            True
        )

        self.ui.PokemonActivo_name.setText(
            self.player_pokemon.name
        )

        self.ui.hp_pokemonActivo.setText(
            f"{self.player_pokemon.current_hp}/"
            f"{self.player_pokemon.max_hp}"
        )

        player_percent = int(
            self.player_pokemon.hp_ratio() * 100
        )

        self.ui.progressBar_2.setValue(
            player_percent
        )

        # ENEMY

        self.ui.Dummy.setPixmap(
            QtGui.QPixmap(
                self.enemy_pokemon.image
            )
        )

        self.ui.Dummy.setScaledContents(True)

        self.ui.Dummy_name.setText(
            self.enemy_pokemon.name
        )

        self.ui.hp_dummy.setText(
            f"{self.enemy_pokemon.current_hp}/"
            f"{self.enemy_pokemon.max_hp}"
        )

        enemy_percent = int(
            self.enemy_pokemon.hp_ratio() * 100
        )

        self.ui.progressBar_3.setValue(
            enemy_percent
        )

        # ATTACK BUTTONS

        buttons = [

            self.ui.Ataque1,
            self.ui.Ataque2,
            self.ui.Ataque3,
            self.ui.Ataque4
        ]

        for i, attack in enumerate(
            self.player_pokemon.attacks
        ):

            text = (
                f"{attack['name']}     "
                f"{attack['damage']}"
            )

            buttons[i].setText(text)

        self.update_attack_button_colors()

    # ─────────────────────────────────────────────
    # UPDATE TEAM UI
    # ─────────────────────────────────────────────

    def update_player_team_ui(self):

        image_labels = [

            self.ui.team1,
            self.ui.team2,
            self.ui.team3,
            self.ui.team4,
            self.ui.team5,
            self.ui.team6
        ]

        hp_labels = [

            self.ui.hp_pokemon1,
            self.ui.hp_pokemon2,
            self.ui.hp_pokemon3,
            self.ui.hp_pokemon4,
            self.ui.hp_pokemon5,
            self.ui.hp_pokemon6
        ]

        hp_bars = [

            self.ui.hpBar_pok1,
            self.ui.hpBar_pok2,
            self.ui.hpBar_pok3,
            self.ui.hpBar_pok4,
            self.ui.hpBar_pok5,
            self.ui.hpBar_pok6
        ]

        for i, pokemon in enumerate(
            self.player_team
        ):

            image_labels[i].setPixmap(
                QtGui.QPixmap(
                    pokemon.image
                )
            )

            image_labels[i].setScaledContents(
                True
            )

            hp_labels[i].setText(
                f"{pokemon.current_hp}/"
                f"{pokemon.max_hp}"
            )

            percent = int(
                pokemon.hp_ratio() * 100
            )

            hp_bars[i].setValue(percent)

    # ─────────────────────────────────────────────
    # PLAYER ATTACK
    # ─────────────────────────────────────────────

    def player_attack(self, attack_index):

        if not self.player_pokemon.is_alive():
            return

        if not self.enemy_pokemon.is_alive():
            return

        attack = (
            self.player_pokemon.attacks[
                attack_index
            ]
        )

        damage, multiplier = (
            self.player_pokemon.calculate_damage(
                attack_index,
                self.enemy_pokemon
            )
        )

        self.enemy_pokemon.take_damage(
            damage
        )

        self.add_log(
            f"{self.player_pokemon.name} usó "
            f"{attack['name']} "
            f"e hizo {damage} de daño!"
        )

        if multiplier > 1:

            self.add_log(
                "¡Es súper efectivo!"
            )

        elif multiplier < 1:

            self.add_log(
                "No es muy efectivo..."
            )

        self.update_main_ui()

        # Enemy fainted

        if not self.enemy_pokemon.is_alive():

            self.add_log(
                f"{self.enemy_pokemon.name} "
                f"se debilitó!"
            )

            QtWidgets.QMessageBox.information(
                self,
                "Victoria",
                "¡Ganaste la batalla!"
            )

            return

        self.enemy_attack()

    # ─────────────────────────────────────────────
    # ENEMY ATTACK
    # ─────────────────────────────────────────────

    def enemy_attack(self):

        if not self.enemy_pokemon.is_alive():
            return

        attack_index = random.randint(
            0,
            len(self.enemy_pokemon.attacks) - 1
        )

        attack = (
            self.enemy_pokemon.attacks[
                attack_index
            ]
        )

        damage, multiplier = (
            self.enemy_pokemon.calculate_damage(
                attack_index,
                self.player_pokemon
            )
        )

        self.player_pokemon.take_damage(
            damage
        )

        self.add_log(
            f"{self.enemy_pokemon.name} usó "
            f"{attack['name']} "
            f"e hizo {damage} de daño!"
        )

        if multiplier > 1:

            self.add_log(
                "¡Es súper efectivo!"
            )

        elif multiplier < 1:

            self.add_log(
                "No es muy efectivo..."
            )

        self.update_main_ui()
        self.update_player_team_ui()

        # Player fainted

        if not self.player_pokemon.is_alive():

            self.add_log(
                f"{self.player_pokemon.name} "
                f"se debilitó!"
            )

            alive = [

                p for p in self.player_team
                if p.is_alive()
            ]

            if len(alive) == 0:

                QtWidgets.QMessageBox.information(
                    self,
                    "Derrota",
                    "¡Todos tus Pokémon "
                    "se debilitaron!"
                )

                return

            self.force_change_pokemon()

        # NEXT TURN

        self.turn_number += 1

        self.add_turn_separator()

    # ─────────────────────────────────────────────
    # CHANGE POKEMON
    # ─────────────────────────────────────────────

    def change_pokemon(self):

        dialog = PokemonSelectionDialog(
            self.player_team,
            self.player_active_index,
            self
        )

        result = dialog.exec_()

        if (
            result == QtWidgets.QDialog.Accepted
            and dialog.confirmed
        ):

            new_index = dialog.selected_index

            if (
                new_index ==
                self.player_active_index
            ):

                return

            if not self.player_team[
                new_index
            ].is_alive():

                QtWidgets.QMessageBox.warning(
                    self,
                    "Advertencia",
                    "¡Ese Pokémon "
                    "está debilitado!"
                )

                return

            self.player_active_index = (
                new_index
            )

            self.player_pokemon = (
                self.player_team[new_index]
            )

            self.add_log(
                f"¡Cambiaste a "
                f"{self.player_pokemon.name}!"
            )

            self.update_main_ui()
            self.update_player_team_ui()

            if self.enemy_pokemon.is_alive():

                self.enemy_attack()

    # ─────────────────────────────────────────────
    # FORCE CHANGE
    # ─────────────────────────────────────────────

    def force_change_pokemon(self):

        while True:

            dialog = PokemonSelectionDialog(
                self.player_team,
                self.player_active_index,
                self
            )

            result = dialog.exec_()

            if (
                result == QtWidgets.QDialog.Accepted
                and dialog.confirmed
            ):

                new_index = (
                    dialog.selected_index
                )

                if (
                    new_index ==
                    self.player_active_index
                ):

                    continue

                if not self.player_team[
                    new_index
                ].is_alive():

                    continue

                self.player_active_index = (
                    new_index
                )

                self.player_pokemon = (
                    self.player_team[new_index]
                )

                self.add_log(
                    f"{self.player_pokemon.name} "
                    f"entra al combate!"
                )

                self.update_main_ui()
                self.update_player_team_ui()

                break

    # ─────────────────────────────────────────────
    # BUTTON COLORS
    # ─────────────────────────────────────────────

    def update_attack_button_colors(self):

        colors = {

            "fairy": {
                "bg": "#f7b6d2",
                "border": "#d97ca8",
                "hover": "#ffc7df",
                "pressed": "#e89cbc",
                "text": "#4a2140"
            },

            "fight": {
                "bg": "#f4a261",
                "border": "#d97706",
                "hover": "#f7b267",
                "pressed": "#e68a3f",
                "text": "#4a2a12"
            },

            "steel": {
                "bg": "#c0c0c0",
                "border": "#7a7a7a",
                "hover": "#d6d6d6",
                "pressed": "#9e9e9e",
                "text": "#2e2e2e"
            }
        }

        poke_type = (
            self.player_pokemon.type
        )

        c = colors.get(
            poke_type,
            colors["fairy"]
        )

        style = f"""
        QPushButton {{
            background-color: {c['bg']};
            border: 3px solid {c['border']};
            border-radius: 12px;

            color: {c['text']};

            font-size: 18px;
            font-weight: bold;

            padding-left: 15px;
            text-align: left;
        }}

        QPushButton:hover {{
            background-color: {c['hover']};
        }}

        QPushButton:pressed {{
            background-color: {c['pressed']};
        }}
        """

        buttons = [

            self.ui.Ataque1,
            self.ui.Ataque2,
            self.ui.Ataque3,
            self.ui.Ataque4
        ]

        for btn in buttons:

            btn.setStyleSheet(style)

    # ─────────────────────────────────────────────
    # LOG
    # ─────────────────────────────────────────────

    def add_log(self, text):

        self.ui.combatlog.append(text)

        scrollbar = (
            self.ui.combatlog
            .verticalScrollBar()
        )

        scrollbar.setValue(
            scrollbar.maximum()
        )