"""Classic minions interacting with equipped weapons."""
from ..domain.card import CardDefinition
from ..domain.weapon import Weapon
from ..effects.effect import BuffEffect, DestroyWeaponEffect, DrawEffect, Effect, EquipWeaponEffect, ModifyWeaponEffect


CLASSIC_WEAPON_MINIONS = [
    # VAN_CS2_146
    CardDefinition("southsea_deckhand", "南海水手", 1, 2, 1, tribe="PIRATE", rarity="COMMON",
                   aura_ids=("grant_self_charge_with_weapon",),
                   description_zh="當你裝備武器時，擁有衝鋒。",
                   description_en="Has Charge while you have a weapon."),
    # VAN_EX1_398
    CardDefinition("arathi_weaponsmith", "阿拉希武器鍛造師", 4, 3, 3, card_class="WARRIOR", rarity="COMMON",
                   effect_id="arathi_weaponsmith", description_zh="戰吼：裝備 2/2 武器。",
                   description_en="Battlecry: Equip a 2/2 weapon."),
    # VAN_EX1_558
    CardDefinition("harrison_jones", "哈里遜‧瓊斯", 5, 5, 4, rarity="LEGENDARY",
                   effect_id="harrison_jones", description_zh="戰吼：摧毀敵方武器並依耐久度抽牌。",
                   description_en="Battlecry: Destroy the enemy weapon; draw cards equal to its Durability."),
    # VAN_NEW1_018
    CardDefinition("bloodsail_raider", "血帆劫掠者", 2, 2, 3, tribe="PIRATE", rarity="COMMON",
                   effect_id="bloodsail_raider", description_zh="戰吼：獲得等同武器攻擊力的攻擊。",
                   description_en="Battlecry: Gain Attack equal to your weapon's Attack."),
    # VAN_NEW1_024
    CardDefinition("captain_greenskin", "綠皮船長", 5, 5, 4, tribe="PIRATE", rarity="LEGENDARY",
                   effect_id="captain_greenskin", description_zh="戰吼：武器獲得 +1/+1。",
                   description_en="Battlecry: Give your weapon +1/+1."),
    # VAN_NEW1_025
    CardDefinition("bloodsail_corsair", "血帆海寇", 1, 1, 2, tribe="PIRATE", rarity="RARE",
                   effect_id="bloodsail_corsair", description_zh="戰吼：對手武器失去 1 耐久。",
                   description_en="Battlecry: Remove 1 Durability from the enemy weapon."),
]


class HarrisonEffect(Effect):
    def __init__(self, owner):
        self.owner = owner

    def apply(self, state):
        enemy_id = 1 - self.owner
        weapon = state.player(enemy_id).hero.weapon
        if weapon is None:
            return []
        amount = weapon.durability
        return DestroyWeaponEffect(enemy_id).apply(state) + DrawEffect(self.owner, amount).apply(state)


class RaiderEffect(Effect):
    def __init__(self, owner, source_id):
        self.owner, self.source_id = owner, source_id

    def apply(self, state):
        weapon = state.player(self.owner).hero.weapon
        if weapon is None:
            return []
        return BuffEffect(self.owner, "minion", self.source_id, attack=weapon.effective_attack).apply(state)


def register_classic_weapon_battlecries(registry):
    registry.register("arathi_weaponsmith", lambda s, p, c, t, r: [EquipWeaponEffect(p, Weapon("battle_axe", "Battle Axe", 2, 2))])
    registry.register("harrison_jones", lambda s, p, c, t, r: [HarrisonEffect(p)])
    registry.register("bloodsail_raider", lambda s, p, c, t, r: [RaiderEffect(p, c.instance_id)])
    registry.register("captain_greenskin", lambda s, p, c, t, r: [ModifyWeaponEffect(p, 1, durability=1)])
    registry.register("bloodsail_corsair", lambda s, p, c, t, r: [ModifyWeaponEffect(1-p, 0, durability=-1)])
