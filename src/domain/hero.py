from dataclasses import dataclass, field
from .weapon import Weapon


@dataclass
class Hero:
    hp: int = 30
    max_hp: int = 30
    armor: int = 0
    temporary_attack: int = 0
    weapon: Weapon | None = None
    hero_power_used: bool = False
    hero_attack_used: bool = False
    statuses: set[str] = field(default_factory=set)
    attacks_made: int = 0
    is_attacking: bool = False
    ice_block_active: bool = False
    hero_id: str | None = None
    hero_power_id: str | None = None

    @property
    def attack(self) -> int:
        return (self.weapon.effective_attack if self.weapon else 0) + self.temporary_attack

    @property
    def attack_limit(self) -> int:
        return 2 if self.weapon and self.weapon.windfury else 1

    @property
    def attacks_remaining(self) -> int:
        # Preserve callers that initialized the legacy flag.
        return max(0, self.attack_limit - max(self.attacks_made, int(self.hero_attack_used)))

    def record_attack(self) -> None:
        self.attacks_made = max(self.attacks_made, int(self.hero_attack_used)) + 1
        self.hero_attack_used = True

    @property
    def immune(self) -> bool:
        return self.ice_block_active or "immune" in self.statuses or bool(
            self.is_attacking and self.weapon and self.weapon.immune_while_attacking)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def take_damage(self, amount: int) -> None:
        absorbed = min(self.armor, amount)
        self.armor -= absorbed
        self.hp = max(0, self.hp - (amount - absorbed))
