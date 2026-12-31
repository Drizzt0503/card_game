"""Printed weapon stats are the source of truth for equipped weapons."""
from ..domain.card import CardDefinition
from ..domain.weapon import Weapon
from ..effects.effect import DamageEffect, EquipWeaponEffect, ModifyWeaponEffect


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
    # VAN_EX1_411
    CardDefinition("gorehowl", "血吼之斧", 7, 7, 0, card_class="WARRIOR", rarity="EPIC",
                   card_type="WEAPON", effect_id="gorehowl", durability=1,
                   description_zh="攻擊手下時消耗 1 點攻擊力而非耐久。",
                   description_en="Spend 1 Attack instead of Durability when attacking minions."),
    # VAN_EX1_409
    CardDefinition("upgrade", "升級！", 1, 0, 0, card_class="WARRIOR", rarity="RARE",
                   card_type="SPELL", effect_id="upgrade",
                   description_zh="武器獲得 +1/+1；沒有武器時裝備 1/3 武器。",
                   description_en="Give your weapon +1/+1, or equip a 1/3 weapon if you have none."),
    # VAN_EX1_366
    CardDefinition("sword_of_justice", "正義之劍", 3, 1, 0, card_class="PALADIN", rarity="EPIC",
                   card_type="WEAPON", effect_id="sword_of_justice", durability=5,
                   description_zh="召喚友方手下後，使其 +1/+1 並失去 1 耐久。",
                   description_en="After you summon a minion, buff it +1/+1; lose 1 Durability."),
    # VAN_EX1_536 (June 2014 before friendly-secret-only change)
    CardDefinition("eaglehorn_bow", "鷹角弓", 3, 3, 0, card_class="HUNTER", rarity="RARE",
                   card_type="WEAPON", effect_id="eaglehorn_bow", durability=2,
                   description_zh="任何秘密揭露時獲得 1 點耐久。",
                   description_en="Gain 1 Durability whenever a Secret is revealed."),
    # VAN_DS1_188
    CardDefinition("gladiators_longbow", "鬥士長弓", 7, 5, 0, card_class="HUNTER", rarity="EPIC",
                   card_type="WEAPON", effect_id="gladiators_longbow", durability=2,
                   description_zh="英雄攻擊期間免疫傷害。",
                   description_en="Your hero is Immune while attacking."),
    # VAN_EX1_133
    CardDefinition("perditions_blade", "墮滅之刃", 3, 2, 0, card_class="ROGUE", rarity="RARE",
                   card_type="WEAPON", effect_id="perditions_blade", durability=2,
                   target_rule="any_character", description_zh="戰吼：造成 1 點傷害。連擊：改為 2 點。",
                   description_en="Battlecry: Deal 1 damage, or 2 if Combo is active."),
]


WEAPON_PROFILES = {
    "fiery_war_axe": ("Fiery War Axe", 0),
    "arcanite_reaper": ("Arcanite Reaper", 0),
    "lights_justice": ("Light's Justice", 0),
    "truesilver_champion": ("Truesilver Champion", 2),
    "assassins_blade": ("Assassin's Blade", 0),
    "stormforged_axe": ("Stormforged Axe", 0),
    "doomhammer": ("Doomhammer", 0),
    "gorehowl": ("Gorehowl", 0),
    "sword_of_justice": ("Sword of Justice", 0),
    "eaglehorn_bow": ("Eaglehorn Bow", 0),
    "gladiators_longbow": ("Gladiator's Longbow", 0),
    "perditions_blade": ("Perdition's Blade", 0),
}


def _equip(state, player_id, card, target, rng):
    definition = card.definition
    name, heal_on_attack = WEAPON_PROFILES[card.card_id]
    return [EquipWeaponEffect(player_id, Weapon(card.card_id, name,
                                               definition.attack, definition.durability,
                                               heal_on_attack=heal_on_attack,
                                               windfury="windfury" in definition.initial_statuses,
                                               attack_loss_on_minion=card.card_id == "gorehowl",
                                               immune_while_attacking=card.card_id == "gladiators_longbow"))]


def _upgrade(state, player_id, card, target, rng):
    if state.player(player_id).hero.weapon is not None:
        return [ModifyWeaponEffect(player_id, 1, durability=1)]
    return [EquipWeaponEffect(player_id, Weapon("heavy_axe", "Heavy Axe", 1, 3))]


def _perditions_blade(state, player_id, card, target, rng):
    amount = 2 if state.player(player_id).cards_played_this_turn else 1
    return _equip(state, player_id, card, target, rng) + [
        DamageEffect(target.player_id, amount, target_kind=target.kind.value,
                     target_id=target.entity_id, source_player_id=player_id,
                     source_id=card.instance_id)]


def register_classic_weapons(registry):
    for card_id in WEAPON_PROFILES:
        registry.register(card_id, _perditions_blade if card_id == "perditions_blade" else _equip)
    registry.register("upgrade", _upgrade)
