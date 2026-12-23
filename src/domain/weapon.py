from dataclasses import dataclass


@dataclass
class Weapon:
    weapon_id: str
    name: str
    attack: int
    durability: int
    heal_on_attack: int = 0
    windfury: bool = False
    attack_loss_on_minion: bool = False
    immune_while_attacking: bool = False

    def lose_durability(self, amount: int = 1) -> None:
        self.durability = max(0, self.durability - amount)

    @property
    def destroyed(self) -> bool:
        return self.durability <= 0 or (self.attack_loss_on_minion and self.attack <= 0)
