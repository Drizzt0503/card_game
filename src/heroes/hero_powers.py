from dataclasses import dataclass

from ..domain.game_state import GameState
from ..domain.weapon import Weapon
from ..effects.effect import (
    DamageEffect, DrawEffect, EquipWeaponEffect, GainArmorEffect,
    HealEffect, RandomChoiceEffect, SummonTokenEffect, TemporaryAttackEffect,
)
from ..targeting.target import TargetKind, TargetRef, TargetRule, TargetingService


@dataclass(frozen=True)
class HeroPowerDefinition:
    power_id: str
    name: str
    cost: int
    target_rule: TargetRule


BASIC_TOTEMS = (
    "healing_totem",
    "stoneclaw_totem",
    "searing_totem",
    "wrath_of_air_totem",
)


HERO_POWERS = {
    "DRUID": HeroPowerDefinition("shapeshift", "Shapeshift", 2, TargetRule.NO_TARGET),
    "HUNTER": HeroPowerDefinition("steady_shot", "Steady Shot", 2, TargetRule.NO_TARGET),
    "MAGE": HeroPowerDefinition("fireblast", "Fireblast", 2, TargetRule.ANY_CHARACTER),
    "PALADIN": HeroPowerDefinition("reinforce", "Reinforce", 2, TargetRule.NO_TARGET),
    "PRIEST": HeroPowerDefinition("lesser_heal", "Lesser Heal", 2, TargetRule.ANY_CHARACTER),
    "ROGUE": HeroPowerDefinition("dagger_mastery", "Dagger Mastery", 2, TargetRule.NO_TARGET),
    "SHAMAN": HeroPowerDefinition("totemic_call", "Totemic Call", 2, TargetRule.NO_TARGET),
    "WARLOCK": HeroPowerDefinition("life_tap", "Life Tap", 2, TargetRule.NO_TARGET),
    "WARRIOR": HeroPowerDefinition("armor_up", "Armor Up!", 2, TargetRule.NO_TARGET),
}


REPLACEMENT_POWERS = {
    "mind_spike": HeroPowerDefinition("mind_spike","Mind Spike",2,TargetRule.ANY_CHARACTER),
    "mind_shatter": HeroPowerDefinition("mind_shatter","Mind Shatter",2,TargetRule.ANY_CHARACTER),
    "inferno": HeroPowerDefinition("inferno","INFERNO!",2,TargetRule.NO_TARGET),
}


def hero_power_for(player_class: str, override: str | None = None) -> HeroPowerDefinition:
    try:
        return REPLACEMENT_POWERS[override] if override is not None else HERO_POWERS[player_class]
    except KeyError:
        raise ValueError(f"No hero power for class: {player_class}") from None


def build_effects(state: GameState, player_id: int, target: TargetRef | None, rng):
    player = state.player(player_id)
    definition = hero_power_for(player.player_class, player.hero.hero_power_id)
    if definition.target_rule != TargetRule.NO_TARGET:
        if target is None or not TargetingService().is_legal_target(
            state, player_id, definition.target_rule, target, "HERO_POWER"
        ):
            raise ValueError("Hero power target is illegal")

    if definition.power_id == "shapeshift":
        return [TemporaryAttackEffect(player_id, 1), GainArmorEffect(player_id, 1)]
    if definition.power_id == "steady_shot":
        return [DamageEffect(1 - player_id, 2, target_kind="hero", source_player_id=player_id, hero_power=True)]
    if definition.power_id == "fireblast":
        return [DamageEffect(target.player_id, 1, target_kind=target.kind.value,
                             target_id=target.entity_id, source_player_id=player_id, hero_power=True)]
    if definition.power_id in ("mind_spike","mind_shatter"):
        return [DamageEffect(target.player_id,2 if definition.power_id=="mind_spike" else 3,
                             target_kind=target.kind.value,target_id=target.entity_id,source_player_id=player_id,hero_power=True)]
    if definition.power_id == "inferno":
        if len(player.board)>=7:
            raise ValueError("Requires room to summon an Infernal")
        return [SummonTokenEffect(player_id,"infernal")]
    if definition.power_id == "reinforce":
        return [SummonTokenEffect(player_id, "silver_hand_recruit")]
    if definition.power_id == "lesser_heal":
        return [HealEffect(target.player_id, 2, target.kind.value, target.entity_id, source_player_id=player_id, source_kind="HERO_POWER")]
    if definition.power_id == "dagger_mastery":
        return [EquipWeaponEffect(player_id, Weapon("basic_dagger", "Dagger", 1, 2))]
    if definition.power_id == "totemic_call":
        present = {minion.card_id for minion in player.board if minion.alive}
        available = [card_id for card_id in BASIC_TOTEMS if card_id not in present]
        if not available:
            raise ValueError("All four basic totems are already on the board")
        return [RandomChoiceEffect([
            SummonTokenEffect(player_id, card_id) for card_id in available
        ], rng)]
    if definition.power_id == "life_tap":
        return [DrawEffect(player_id), DamageEffect(player_id, 2, target_kind="hero", source_player_id=player_id, hero_power=True)]
    if definition.power_id == "armor_up":
        return [GainArmorEffect(player_id, 2)]
    raise ValueError(f"Unsupported hero power: {definition.power_id}")
