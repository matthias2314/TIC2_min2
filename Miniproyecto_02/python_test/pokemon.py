# pokemon.py
# Type effectiveness chart
# fairy > fight (2x), fairy < steel (0.5x), fight > steel (2x)
# steel < fight (0.5x), steel > fairy (2x), fight < fairy (0.5x)

TYPE_EFFECTIVENESS = {
    ("fairy", "fight"): 2.0,
    ("fairy", "steel"): 0.5,
    ("fairy", "fairy"): 1.0,
    ("fight", "fairy"): 0.5,
    ("fight", "steel"): 2.0,
    ("fight", "fight"): 1.0,
    ("steel", "fairy"): 2.0,
    ("steel", "fight"): 0.5,
    ("steel", "steel"): 1.0,
}


class Pokemon:
    def __init__(self, data: dict):
        self.name = data["name"]
        self.type = data["type"]
        self.team = data["team"]
        self.max_hp = data["max_hp"]
        self.current_hp = data["max_hp"]
        self.image = data["image"]
        self.attacks = data["attacks"]  # list of {"name": ..., "damage": ...}

        # Derived stats for display in selection dialog
        # Base ATK ~ average damage, DEF ~ max_hp // 3, VIT ~ max_hp // 2
        avg_dmg = sum(a["damage"] for a in self.attacks) / len(self.attacks)
        self.atk = int(avg_dmg)
        self.defense = self.max_hp // 3
        self.vit = self.max_hp // 2

    def is_alive(self) -> bool:
        return self.current_hp > 0

    def take_damage(self, damage: int):
        self.current_hp = max(0, self.current_hp - damage)

    def hp_ratio(self) -> float:
        return self.current_hp / self.max_hp

    def calculate_damage(self, attack_index: int, defender: "Pokemon") -> tuple[int, float]:
        """Returns (final_damage, effectiveness_multiplier)."""
        base_damage = self.attacks[attack_index]["damage"]
        multiplier = TYPE_EFFECTIVENESS.get((self.type, defender.type), 1.0)
        final = int(base_damage * multiplier)
        return final, multiplier

    def reset_hp(self):
        self.current_hp = self.max_hp

    def __repr__(self):
        return f"Pokemon({self.name}, {self.type}, HP={self.current_hp}/{self.max_hp})"