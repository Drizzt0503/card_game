"""Printed weapon stats are the source of truth for equipped weapons."""
from ..domain.card import CardDefinition
from ..domain.weapon import Weapon
from ..effects.effect import EquipWeaponEffect


CLASSIC_WEAPON_CARDS = [
    # VAN_CS2_080
    CardDefinition("assassins_blade", "刺客之刃", 5, 3, 0, card_class="ROGUE", card_type="WEAPON",
                   effect_id="assassins_blade", durability=4,
                   description_zh="3 攻擊力，4 耐久度。", description_en="3 Attack, 4 Durability."),
    # VAN_EX1_247
    CardDefinition("stormforged_axe", "風暴冶煉之斧", 2, 2, 0, card_class="SHAMAN", rarity="COMMON",
                   card_type="WEAPON", effect_id="stormforged_axe", durability=3, overload=1,
                   description_zh="2 攻擊力，3 耐久度。超載：(1)。",
                   description_en="2 Attack, 3 Durability. Overload: (1)."),
    # VAN_EX1_567
    CardDefinition("doomhammer", "末日錘", 5, 2, 0, card_class="SHAMAN", rarity="EPIC",
                   card_type="WEAPON", effect_id="doomhammer", durability=8, overload=2,
                   initial_statuses=("windfury",), description_zh="風怒。超載：(2)。",
                   description_en="Windfury. Overload: (2)."),
]


WEAPON_PROFILES = {
    "fiery_war_axe": ("Fiery War Axe", 0),
    "arcanite_reaper": ("Arcanite Reaper", 0),
    "lights_justice": ("Light's Justice", 0),
    "truesilver_champion": ("Truesilver Champion", 2),
    "assassins_blade": ("Assassin's Blade", 0),
    "stormforged_axe": ("Stormforged Axe", 0),
    "doomhammer": ("Doomhammer", 0),
}


def _equip(state, player_id, card, target, rng):
    definition = card.definition
    name, heal_on_attack = WEAPON_PROFILES[card.card_id]
    return [EquipWeaponEffect(player_id, Weapon(card.card_id, name,
                                               definition.attack, definition.durability,
                                               heal_on_attack=heal_on_attack,
                                               windfury="windfury" in definition.initial_statuses))]


def register_classic_weapons(registry):
    for card_id in WEAPON_PROFILES:
        registry.register(card_id, _equip)
