# pokemon_selection.py

from PyQt5 import QtGui, QtWidgets

from pokemon import Pokemon
from interface.SelectionInterface import Ui_Dialog


class PokemonSelectionDialog(QtWidgets.QDialog):
    """
    Pokemon selection dialog using SelectionInterface.py
    """

    def __init__(self, team: list, active_index: int, parent=None):
        super().__init__(parent)

        self.ui = Ui_Dialog()
        self.ui.setupUi(self)

        self.team = team
        self.active_index = active_index
        self.selected_index = active_index
        self.confirmed = False

        # ---------------------------------------------------------
        # BUTTONS / ARRAYS
        # ---------------------------------------------------------

        self.poke_buttons = [
            self.ui.pushButton,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_6,
        ]

        self.poke_imgs = [
            self.ui.pokemon1,
            self.ui.pokemon2,
            self.ui.pokemon3,
            self.ui.pokemon4,
            self.ui.pokemon5,
            self.ui.pokemon6,
        ]

        self.poke_names = [
            self.ui.name_pok1,
            self.ui.name_pok2,
            self.ui.name_pok3,
            self.ui.name_pok4,
            self.ui.name_pok5,
            self.ui.name_pok6,
        ]

        self.poke_bars = [
            self.ui.progressBar_2,
            self.ui.progressBar_3,
            self.ui.progressBar_4,
            self.ui.progressBar_5,
            self.ui.progressBar_6,
            self.ui.progressBar_7,
        ]

        self.poke_hps = [
            self.ui.hp_pokemon1,
            self.ui.hp_pokemon2,
            self.ui.hp_pokemon3,
            self.ui.hp_pokemon4,
            self.ui.hp_pokemon5,
            self.ui.hp_pokemon6,
        ]

        # ---------------------------------------------------------
        # CONNECT BUTTONS
        # ---------------------------------------------------------

        for i, btn in enumerate(self.poke_buttons):
            btn.clicked.connect(
                lambda checked, idx=i: self._on_pokemon_clicked(idx)
            )

        self.ui.CancelarBoton.clicked.connect(self.reject)
        self.ui.ConfirmarBoton.clicked.connect(self._on_confirm)

        # ---------------------------------------------------------
        # REFRESH
        # ---------------------------------------------------------

        self._refresh_panels()

    # =============================================================
    # STYLES
    # =============================================================

    def _btn_style_normal(self):
        return (
            "QPushButton {"
            "background-color:#180a50;"
            "border: 2px solid #7c5cfc;"
            "border-radius: 20px;"
            "color: white;"
            "font-size: 18px;"
            "font-weight: bold;"
            "}"
            ""
            "QPushButton:hover {"
            "background-color: rgba(220, 190, 255, 0.35);"
            "border: 3px solid white;"
            "}"
            ""
            "QPushButton:pressed {"
            "background-color: rgba(140, 90, 255, 0.5);"
            "}"
        )

    def _btn_style_selected(self):
        return (
            "QPushButton {"
            "background-color: rgba(120,70,255,0.6);"
            "border:3px solid #d3a7ff;"
            "border-radius:20px;"
            "color:white;"
            "font-size:18px;"
            "font-weight:bold;"
            "}"
            ""
            "QPushButton:hover {"
            "background-color: rgba(140,90,255,0.7);"
            "}"
        )

    def _btn_style_active(self):
        return (
            "QPushButton {"
            "background-color: rgba(60,40,100,0.4);"
            "border:2px dashed #5c35e8;"
            "border-radius:20px;"
            "color:#666;"
            "}"
        )

    # =============================================================
    # REFRESH UI
    # =============================================================

    def _refresh_panels(self):

        for i, pok in enumerate(self.team):

            # -----------------------------------------------------
            # IMAGE
            # -----------------------------------------------------

            pixmap = QtGui.QPixmap(pok.image)
            self.poke_imgs[i].setPixmap(pixmap)

            # -----------------------------------------------------
            # NAME
            # -----------------------------------------------------

            self.poke_names[i].setText(pok.name)

            # -----------------------------------------------------
            # HP
            # -----------------------------------------------------

            ratio = int(pok.hp_ratio() * 100)

            self.poke_bars[i].setValue(ratio)

            self.poke_hps[i].setText(
                f"{pok.current_hp} / {pok.max_hp}"
            )

            # -----------------------------------------------------
            # BUTTON STYLE
            # -----------------------------------------------------

            if i == self.active_index:

                self.poke_buttons[i].setStyleSheet(
                    self._btn_style_active()
                )

                self.poke_buttons[i].setEnabled(False)

            elif i == self.selected_index:

                self.poke_buttons[i].setStyleSheet(
                    self._btn_style_selected()
                )

                self.poke_buttons[i].setEnabled(True)

            else:

                self.poke_buttons[i].setStyleSheet(
                    self._btn_style_normal()
                )

                self.poke_buttons[i].setEnabled(True)

        # ---------------------------------------------------------
        # ACTIVE POKEMON PANEL
        # ---------------------------------------------------------

        active = self.team[self.active_index]

        self._fill_active_panel(active)

        # ---------------------------------------------------------
        # SELECTED POKEMON PANEL
        # ---------------------------------------------------------

        selected = self.team[self.selected_index]

        self._fill_selected_panel(selected)

        # ---------------------------------------------------------
        # STATUS TEXT
        # ---------------------------------------------------------

        self.ui.EntrarSalir_texto.setText(
            f"Actualmente en combate: {active.name}\n"
            f"Selecciona otro Pokémon."
        )

    # =============================================================
    # ACTIVE PANEL
    # =============================================================

    def _fill_active_panel(self, pok: Pokemon):

        self.ui.name_pokActual.setText(pok.name)

        self.ui.hpBar_pokActual.setValue(
            int(pok.hp_ratio() * 100)
        )

        self.ui.hp_pokActual.setText(
            f"{pok.current_hp} / {pok.max_hp}"
        )

        self.ui.atk_pokActual.setText(
            f"ATK  {pok.atk}"
        )

        self.ui.def_pokActual.setText(
            f"DEF  {pok.defense}"
        )

        self.ui.vit_pokActual.setText(
            f"VIT  {pok.vit}"
        )

        self.ui.label_11.setPixmap(
            QtGui.QPixmap(pok.image)
        )

    # =============================================================
    # SELECTED PANEL
    # =============================================================

    def _fill_selected_panel(self, pok: Pokemon):

        self.ui.name_pokSeleccionado.setText(pok.name)

        self.ui.hpBar_pokSeleccionado.setValue(
            int(pok.hp_ratio() * 100)
        )

        self.ui.hp_pokSeleccionado.setText(
            f"{pok.current_hp} / {pok.max_hp}"
        )

        self.ui.atk_pokSeleccionado.setText(
            f"ATK  {pok.atk}"
        )

        self.ui.def_pokSeleccionado.setText(
            f"DEF  {pok.defense}"
        )

        self.ui.vit_pokSeleccionado.setText(
            f"VIT  {pok.vit}"
        )

        self.ui.label_17.setPixmap(
            QtGui.QPixmap(pok.image)
        )

    # =============================================================
    # CLICK POKEMON
    # =============================================================

    def _on_pokemon_clicked(self, idx: int):

        if idx == self.active_index:
            return

        self.selected_index = idx

        self._refresh_panels()

    # =============================================================
    # CONFIRM
    # =============================================================

    def _on_confirm(self):

        if self.selected_index == self.active_index:

            QtWidgets.QMessageBox.warning(
                self,
                "Advertencia",
                "Ese Pokémon ya está en combate!"
            )

            return

        self.confirmed = True

        self.accept()