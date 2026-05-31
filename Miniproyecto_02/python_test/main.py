# main.py

import json
import sys

from PyQt5 import QtGui, QtWidgets

from pokemon import Pokemon
from battle_window import BattleWindow
from network.Serial_connect_dialog import SerialConnectDialog


# ─────────────────────────────────────────────
# LOAD DATA
# ─────────────────────────────────────────────

def load_pokemon_data(path: str = "cards.json") -> list[dict]:

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_team(data: list[dict], team_name: str) -> list[Pokemon]:

    return [
        Pokemon(d)
        for d in data
        if d.get("team") == team_name
    ]


def build_all_pokemon(data: list[dict]) -> list[Pokemon]:

    return [Pokemon(d) for d in data]


# ─────────────────────────────────────────────
# MAIN MENU
# ─────────────────────────────────────────────

class MainMenuWindow(QtWidgets.QMainWindow):

    def __init__(self, pokemon_data):

        super().__init__()

        self.pokemon_data = pokemon_data

        self.selected_mode = None
        self.selected_team = None

        self._setup_ui()

    # ─────────────────────────────────────────
    # UI
    # ─────────────────────────────────────────

    def _setup_ui(self):

        self.setWindowTitle("Pokémon Battle")

        self.setMinimumSize(900, 700)

        # ─────────────────────────────────────
        # CENTRAL WIDGET
        # ─────────────────────────────────────

        self.central = QtWidgets.QWidget(self)

        self.setCentralWidget(self.central)

        # ─────────────────────────────────────
        # BACKGROUND
        # ─────────────────────────────────────

        self.bg = QtWidgets.QLabel(self.central)

        self.bg.setPixmap(
            QtGui.QPixmap(
                "fig/mainMenu/Background_mainMenu.png"
            )
        )

        self.bg.setScaledContents(True)

        # ─────────────────────────────────────
        # MODE BUTTONS
        # ─────────────────────────────────────

        self.btn_JvsIA = self._make_image_btn(
            "fig/mainMenu/JvsIA.png"
        )

        self.btn_JvsIA.clicked.connect(
            lambda: self._select_mode("JvsIA")
        )

        self.btn_JvsJ = self._make_image_btn(
            "fig/mainMenu/JvsJ.png"
        )

        # JvsJ is now fully enabled
        self.btn_JvsJ.clicked.connect(
            lambda: self._select_mode("JvsJ")
        )

        # ─────────────────────────────────────
        # TEAM BUTTONS
        # ─────────────────────────────────────

        self.btn_fairy = self._make_image_btn(
            "fig/mainMenu/tipoHada.png"
        )

        self.btn_fight = self._make_image_btn(
            "fig/mainMenu/tipoLucha.png"
        )

        self.btn_steel = self._make_image_btn(
            "fig/mainMenu/tipoAcero.png"
        )

        self.btn_fairy.clicked.connect(
            lambda: self._select_team("fairy")
        )

        self.btn_fight.clicked.connect(
            lambda: self._select_team("fight")
        )

        self.btn_steel.clicked.connect(
            lambda: self._select_team("steel")
        )

        # ─────────────────────────────────────
        # START BUTTON
        # ─────────────────────────────────────

        self.btn_start = self._make_image_btn(
            "fig/mainMenu/botonComenzar.png"
        )

        self.btn_start.clicked.connect(
            self._start_battle
        )

        # ─────────────────────────────────────
        # DICTIONARIES
        # ─────────────────────────────────────

        self.team_buttons = {
            "fairy": self.btn_fairy,
            "fight": self.btn_fight,
            "steel": self.btn_steel,
        }

        self.mode_buttons = {
            "JvsIA": self.btn_JvsIA,
            "JvsJ":  self.btn_JvsJ,
        }

        self.mode_images = {
            "JvsIA": "fig/mainMenu/JvsIA.png",
            "JvsJ":  "fig/mainMenu/JvsJ.png",
        }

        # ─────────────────────────────────────
        # INITIAL POSITIONING
        # ─────────────────────────────────────

        self.reposition_widgets()

        self.showMaximized()

    # ─────────────────────────────────────────
    # IMAGE BUTTON
    # ─────────────────────────────────────────

    def _make_image_btn(self, image_path):

        btn = QtWidgets.QPushButton(self.central)

        btn.setText("")

        btn.setStyleSheet(
            f"""
            QPushButton {{
                border-image: url({image_path});
                border: none;
            }}

            QPushButton:hover {{
                background-color: rgba(255,255,255,30);
            }}

            QPushButton:pressed {{
                background-color: rgba(0,0,0,60);
            }}
            """
        )

        return btn

    # ─────────────────────────────────────────
    # RESPONSIVE POSITIONS
    # ─────────────────────────────────────────

    def reposition_widgets(self):

        w = self.width()
        h = self.height()

        self.bg.setGeometry(0, 0, w, h)

        self.btn_JvsIA.setGeometry(
            int(w * 0.05),
            int(h * 0.28),
            int(w * 0.16),
            int(h * 0.18)
        )

        self.btn_JvsJ.setGeometry(
            int(w * 0.05),
            int(h * 0.50),
            int(w * 0.16),
            int(h * 0.18)
        )

        self.btn_fairy.setGeometry(
            int(w * 0.27),
            int(h * 0.20),
            int(w * 0.20),
            int(h * 0.58)
        )

        self.btn_fight.setGeometry(
            int(w * 0.49),
            int(h * 0.20),
            int(w * 0.20),
            int(h * 0.58)
        )

        self.btn_steel.setGeometry(
            int(w * 0.71),
            int(h * 0.20),
            int(w * 0.20),
            int(h * 0.58)
        )

        self.btn_start.setGeometry(
            int(w * 0.17),
            int(h * 0.82),
            int(w * 0.67),
            int(h * 0.11)
        )

    # ─────────────────────────────────────────
    # RESIZE EVENT
    # ─────────────────────────────────────────

    def resizeEvent(self, event):

        if hasattr(self, "bg"):
            self.reposition_widgets()

        super().resizeEvent(event)

    # ─────────────────────────────────────────
    # MODE SELECTION
    # ─────────────────────────────────────────

    def _select_mode(self, mode):

        self.selected_mode = mode

        for m, btn in self.mode_buttons.items():

            img = self.mode_images[m]

            if m == mode:

                btn.setStyleSheet(
                    f"""
                    QPushButton {{
                        border-image: url({img});
                        border: none;
                        background-color: rgba(0,0,0,100);
                        border-radius: 10px;
                    }}

                    QPushButton:hover {{
                        background-color: rgba(0,0,0,120);
                    }}

                    QPushButton:pressed {{
                        background-color: rgba(0,0,0,150);
                    }}
                    """
                )

            else:

                btn.setStyleSheet(
                    f"""
                    QPushButton {{
                        border-image: url({img});
                        border: none;
                    }}

                    QPushButton:hover {{
                        background-color: rgba(255,255,255,30);
                    }}

                    QPushButton:pressed {{
                        background-color: rgba(0,0,0,60);
                    }}
                    """
                )

    # ─────────────────────────────────────────
    # TEAM SELECTION
    # ─────────────────────────────────────────

    def _select_team(self, team):

        self.selected_team = team

        img_map = {
            "fairy": "fig/mainMenu/tipoHada.png",
            "fight": "fig/mainMenu/tipoLucha.png",
            "steel": "fig/mainMenu/tipoAcero.png",
        }

        for t, btn in self.team_buttons.items():

            img = img_map[t]

            if t == team:

                btn.setStyleSheet(
                    f"""
                    QPushButton {{
                        border-image: url({img});
                        border: none;
                        background-color: rgba(0,0,0,100);
                    }}

                    QPushButton:hover {{
                        background-color: rgba(0,0,0,120);
                    }}

                    QPushButton:pressed {{
                        background-color: rgba(0,0,0,150);
                    }}
                    """
                )

            else:

                btn.setStyleSheet(
                    f"""
                    QPushButton {{
                        border-image: url({img});
                        border: none;
                    }}

                    QPushButton:hover {{
                        background-color: rgba(255,255,255,30);
                    }}

                    QPushButton:pressed {{
                        background-color: rgba(0,0,0,60);
                    }}
                    """
                )

    # ─────────────────────────────────────────
    # START BATTLE
    # ─────────────────────────────────────────

    def _start_battle(self):

        if self.selected_mode is None:

            QtWidgets.QMessageBox.warning(
                self,
                "Advertencia",
                "Debes seleccionar un modo de juego."
            )

            return

        if self.selected_team is None:

            QtWidgets.QMessageBox.warning(
                self,
                "Advertencia",
                "Debes seleccionar un equipo."
            )

            return

        if self.selected_mode == "JvsIA":
            self._start_JvsIA()

        elif self.selected_mode == "JvsJ":
            self._start_JvsJ()

    # ─────────────────────────────────────────
    # JvsIA
    # ─────────────────────────────────────────

    def _start_JvsIA(self):

        player_team = build_team(
            self.pokemon_data,
            self.selected_team
        )

        all_pokemon = build_all_pokemon(
            self.pokemon_data
        )

        self.battle_win = BattleWindow(
            player_team=player_team,
            all_pokemon=all_pokemon,
            team_type=self.selected_team,
            parent=None,
        )

        self.battle_win.show()

        self.hide()

    # ─────────────────────────────────────────
    # JvsJ
    # ─────────────────────────────────────────

    def _start_JvsJ(self):

        # Each PC picks its own team in its own menu.
        # The opponent's team shown here is a placeholder seeded
        # with a different type — the real HP sync happens over serial.
        # If you later want both players to pick the same type,
        # just remove the opponent_types filter below.

        my_team = build_team(
            self.pokemon_data,
            self.selected_team
        )

        all_types = ["fairy", "fight", "steel"]

        opponent_types = [
            t for t in all_types
            if t != self.selected_team
        ]

        # Use the first available different type as the opponent placeholder
        opponent_team = build_team(
            self.pokemon_data,
            opponent_types[0]
        )

        dlg = SerialConnectDialog(
            my_team=my_team,
            opponent_team=opponent_team,
            my_team_type=self.selected_team,
            parent=self,
        )

        result = dlg.exec_()

        # Battle window is already shown by the dialog on Accept.
        # Just hide the menu so it doesn't sit in the background.
        if result == QtWidgets.QDialog.Accepted:
            self.hide()


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():

    app = QtWidgets.QApplication(sys.argv)

    try:

        data = load_pokemon_data("cards.json")

    except FileNotFoundError:

        QtWidgets.QMessageBox.critical(
            None,
            "Error",
            "No se encontró cards.json"
        )

        sys.exit(1)

    window = MainMenuWindow(data)

    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":

    main()