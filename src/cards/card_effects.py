from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..domain.player_state import MAX_MANA
from ..effects.effect import (BuffEffect, BuffFriendlyBoardEffect, DamageAllCharactersEffect,
                              DamageAllOtherCharactersEffect,
                              DamageAllMinionsEffect, DamageOtherEnemyCharactersEffect,
                              DamageAllEnemyMinionsEffect, DamageAllEnemiesEffect, DamageEffect,
                              DamageThenDrawIfKilledEffect, DestroyEffect, DestroyWeaponEffect,
                              DiscardRandomEffect, DrawEffect, FreezeAllEnemyMinionsEffect,
                              FreezeEffect, RandomChoiceEffect, RandomEnemyMinionDamageEffect, SplitEnemyDamageEffect,
                              GainArmorEffect, GenerateCardEffect, HealAllFriendlyCharactersEffect, HealEffect,
                              DrawPerDamagedFriendlyMinionEffect, GrantChargeEffect, GrantWindfuryEffect,
                              ModifyManaEffect, ModifyWeaponEffect, SetHealthEffect,
                              MultiplyHealthEffect, SetAttackEffect, StealMinionEffect,
                              CopyRandomHandCardEffect, ReturnAllMinionsEffect, ReturnToHandEffect,
                              CorruptEffect,
                              TransformMinionEffect,
                              SummonEffect, SummonTokenEffect)
from ..effects.choices import BeginTrackingEffect
from ..targeting.target import TargetKind, TargetRef, TargetRule, TargetingService
from .tokens import make_token, TOKEN_DEFINITIONS
from .effect_registry import EffectBuilderRegistry
from .classic_battlecries import register_classic_battlecries
from .classic_silence import register_classic_silence
from .classic_damage_spells import register_classic_damage_spells
from .classic_destroy_spells import register_classic_destroy_spells
from .classic_freeze_spells import register_classic_freeze_spells
from .classic_heal_spells import register_classic_heal_spells
from .classic_adjacent_spells import register_classic_adjacent_spells
from .classic_secrets import register_classic_secrets
from .classic_cost_spells import register_classic_cost_spells
from .classic_weapons import register_classic_weapons
from .classic_choose_one import build_choose_one_effects
from .classic_stat_spells import register_classic_stat_spells
from .classic_timed_costs import register_classic_timed_costs
from .classic_adjacent_battlecries import register_classic_adjacent_battlecries
from .classic_removal_battlecries import register_classic_removal_battlecries
from .classic_resource_battlecries import register_classic_resource_battlecries
from .classic_weapon_battlecries import register_classic_weapon_battlecries
from .classic_conditional_damage import register_classic_conditional_damage
from .classic_random_spells import register_classic_random_spells
from .classic_sacrifice_spells import register_classic_sacrifice_spells
from .classic_deck_resources import register_classic_deck_resources
from .classic_summon_cards import register_classic_summon_cards
from .classic_special_battlecries import register_classic_special_battlecries
from .classic_combo_minions import combo_active, register_classic_combo_minions
from .classic_poison import register_classic_poison
from .classic_death_enchantments import register_classic_death_enchantments
from .classic_timed_spells import register_classic_timed_spells
from .classic_misc_spells import register_classic_misc_spells
from .classic_transform_cards import register_classic_transform_cards
from .classic_combat_auras import register_classic_combat_auras
from .classic_hero_replacements import register_classic_hero_replacements
from .classic_random_battlecries import register_classic_random_battlecries
from .classic_dream_cards import register_classic_dream_cards
from .classic_promo_spells import register_classic_promo_spells
from .classic_inventions import register_classic_inventions
from ..effects.minion_copy import CopyMinionEffect
from .play_rules import effective_target_rule


EFFECT_BUILDERS = EffectBuilderRegistry()


def can_skip_battlecry_target(state: GameState, player_id: int, card: CardInstance) -> bool:
    """A targeted battlecry minion can be played if there is no valid target."""
    definition = card.definition
    if definition.card_type != "MINION" or definition.effect_id is None:
        return False
    rule = effective_target_rule(state, player_id, card)
    return rule != TargetRule.NO_TARGET and not TargetingService().legal_targets(state, player_id, rule)


def build_play_effects(state: GameState, player_id: int, card: CardInstance,
                       target: TargetRef | None, rng, position: int | None = None,
                       choice_index: int | None = None, validate_target: bool = True):
    if card.definition.choice_modes:
        return build_choose_one_effects(state, player_id, card, target, choice_index, position)
    if card.definition.card_type == "MINION":
        if card.card_id == "faceless_manipulator" and target is not None:
            if not TargetingService().is_legal_target(state,player_id,TargetRule.ANY_MINION,target):
                raise ValueError("Invalid minion to copy")
            return [CopyMinionEffect(player_id,target.player_id,target.entity_id,card,position)]
        summon = SummonEffect(player_id, card, position)
        if not combo_active(state, player_id, card) or card.definition.effect_id is None or (target is None and can_skip_battlecry_target(state, player_id, card)):
            return [summon]
        return [summon] + _build_card_effects(state, player_id, card, target, rng)
    return _build_card_effects(state, player_id, card, target, rng, validate_target)


def _build_card_effects(state: GameState, player_id: int, card: CardInstance,
                        target: TargetRef | None, rng, validate_target: bool = True):
    definition = card.definition
    rule = effective_target_rule(state, player_id, card)
    if validate_target and rule != TargetRule.NO_TARGET:
        if target is None or not TargetingService().is_legal_target(state, player_id, rule, target, definition.card_type):
            raise ValueError("卡牌目標不合法")

    if definition.effect_id in {"mirror_image", "animal_companion", "feral_spirit"}:
        if len(state.player(player_id).board) >= 7:
            raise ValueError("Requires room to summon a minion")

    registered = EFFECT_BUILDERS.get(definition.effect_id)
    if registered is not None:
        return registered(state, player_id, card, target, rng)

    if definition.effect_id is None:
        return [SummonEffect(player_id, card)]
    if definition.effect_id == "arcane_intellect":
        return [DrawEffect(player_id, 2)]
    if definition.effect_id == "the_coin":
        return [ModifyManaEffect(player_id, 1)]
    if definition.effect_id == "felguard":
        return [ModifyManaEffect(player_id, -1, maximum=True)]
    if definition.effect_id == "fireball":
        return [_damage_from_target(target, 6, player_id)]
    if definition.effect_id == "frostbolt":
        return [_damage_from_target(target, 3, player_id),
                FreezeEffect(target.player_id, target.entity_id, target.kind.value)]
    if definition.effect_id == "mirror_image":
        return [SummonTokenEffect(player_id, "mirror_image_token"),
                SummonTokenEffect(player_id, "mirror_image_token")]
    if definition.effect_id == "innervate":
        return [ModifyManaEffect(player_id, 2)]
    if definition.effect_id == "wild_growth":
        if state.player(player_id).max_mana >= MAX_MANA:
            return [GenerateCardEffect(player_id, TOKEN_DEFINITIONS["excess_mana"])]
        return [ModifyManaEffect(player_id, 1, maximum=True)]
    if definition.effect_id == "excess_mana":
        return [DrawEffect(player_id)]
    if definition.effect_id == "healing_touch":
        return [HealEffect(target.player_id, 8, target.kind.value, target.entity_id, source_player_id=player_id, source_id=card.instance_id, source_kind=definition.card_type)]
    if definition.effect_id == "claw":
        return [BuffEffect(player_id, "hero", attack=2, temporary=True), GainArmorEffect(player_id, 2)]
    if definition.effect_id == "execute":
        return [DestroyEffect(target.player_id, target.entity_id)]
    if definition.effect_id == "shield_block":
        return [GainArmorEffect(player_id, 5), DrawEffect(player_id)]
    if definition.effect_id == "arcane_shot":
        return [_damage_from_target(target, 2, player_id)]
    if definition.effect_id == "hunters_mark":
        return [SetHealthEffect(target.player_id, target.entity_id, 1)]
    if definition.effect_id == "holy_smite":
        return [_damage_from_target(target, 2, player_id)]
    if definition.effect_id == "power_word_shield":
        return [BuffEffect(target.player_id, "minion", target.entity_id, health=2),
                DrawEffect(player_id)]
    if definition.effect_id == "shadow_word_pain":
        return [DestroyEffect(target.player_id, target.entity_id)]
    if definition.effect_id == "holy_nova":
        return [DamageAllEnemiesEffect(player_id, 2),
                HealAllFriendlyCharactersEffect(player_id, 2, definition.card_type, card.instance_id)]
    if definition.effect_id == "blessing_of_might":
        return [BuffEffect(target.player_id, "minion", target.entity_id, attack=3)]
    if definition.effect_id == "holy_light":
        return [HealEffect(target.player_id, 6, target.kind.value, target.entity_id, source_player_id=player_id, source_id=card.instance_id, source_kind=definition.card_type)]
    if definition.effect_id == "consecration":
        return [DamageAllEnemiesEffect(player_id, 2)]
    if definition.effect_id == "hammer_of_wrath":
        return [_damage_from_target(target, 3, player_id), DrawEffect(player_id)]
    if definition.effect_id == "hand_of_protection":
        return [BuffEffect(target.player_id, "minion", target.entity_id, status="divine_shield")]
    if definition.effect_id == "deadly_poison":
        if state.player(player_id).hero.weapon is None:
            raise ValueError("Requires an equipped weapon")
        return [ModifyWeaponEffect(player_id, 2)]
    if definition.effect_id == "eviscerate":
        amount = 4 if state.player(player_id).cards_played_this_turn > 0 else 2
        return [_damage_from_target(target, amount, player_id)]
    if definition.effect_id == "backstab":
        return [_damage_from_target(target, 2, player_id)]
    if definition.effect_id == "sinister_strike":
        return [_damage_from_target(TargetRef(TargetKind.HERO, 1 - player_id), 3, player_id,
                                    source_id=card.instance_id)]
    if definition.effect_id == "acidic_swamp_ooze":
        return [DestroyWeaponEffect(1 - player_id)]
    if definition.effect_id == "elven_archer":
        return [_damage_from_target(target, 1, player_id, spell_damage=False, source_id=card.instance_id)]
    if definition.effect_id == "darkscale_healer":
        return [HealAllFriendlyCharactersEffect(player_id, 2, definition.card_type, card.instance_id)]
    if definition.effect_id == "dragonling_mechanic":
        return [SummonTokenEffect(player_id, "mechanical_dragonling", card.instance_id)]
    if definition.effect_id in {"gnomish_inventor", "novice_engineer"}:
        return [DrawEffect(player_id)]
    if definition.effect_id == "ironforge_rifleman":
        return [_damage_from_target(target, 1, player_id, spell_damage=False, source_id=card.instance_id)]
    if definition.effect_id == "nightblade":
        return [_damage_from_target(TargetRef(TargetKind.HERO, 1 - player_id), 3, player_id,
                                    spell_damage=False, source_id=card.instance_id)]
    if definition.effect_id == "murloc_tidehunter":
        return [SummonTokenEffect(player_id, "murloc_scout", card.instance_id)]
    if definition.effect_id == "razorfen_hunter":
        return [SummonTokenEffect(player_id, "boar", card.instance_id)]
    if definition.effect_id == "shattered_sun_cleric":
        return [BuffEffect(target.player_id, "minion", target.entity_id, attack=1, health=1)]
    if definition.effect_id == "stormpike_commando":
        return [_damage_from_target(target, 2, player_id, spell_damage=False, source_id=card.instance_id)]
    if definition.effect_id == "voodoo_doctor":
        return [HealEffect(target.player_id, 2, target.kind.value, target.entity_id, source_player_id=player_id, source_id=card.instance_id, source_kind=definition.card_type)]
    if definition.effect_id == "frostwolf_warlord":
        # The effect plan is built before the Warlord is summoned, so all
        # existing living friendly minions are "other" minions.
        amount = sum(minion.alive for minion in state.player(player_id).board)
        return [BuffEffect(player_id, "minion", card.instance_id, attack=amount, health=amount)]
    if definition.effect_id == "lightning_bolt":
        return [_damage_from_target(target, 3, player_id)]
    if definition.effect_id == "rockbiter_weapon":
        return [BuffEffect(target.player_id, target.kind.value, target.entity_id, attack=3, temporary=True)]
    if definition.effect_id == "frost_shock":
        return [_damage_from_target(target, 1, player_id),
                FreezeEffect(target.player_id, target.entity_id, target.kind.value)]
    if definition.effect_id == "bloodlust":
        return [BuffFriendlyBoardEffect(player_id, attack=3, temporary=True)]
    if definition.effect_id == "feral_spirit":
        return [SummonTokenEffect(player_id, "spirit_wolf"),
                SummonTokenEffect(player_id, "spirit_wolf")]
    if definition.effect_id == "mortal_coil":
        return [DamageThenDrawIfKilledEffect(player_id, target.player_id,
                                             target.entity_id, 1)]
    if definition.effect_id == "shadow_bolt":
        return [_damage_from_target(target, 4, player_id)]
    if definition.effect_id == "drain_life":
        return [_damage_from_target(target, 2, player_id),
                HealEffect(player_id, 2, "hero", source_player_id=player_id, source_id=card.instance_id, source_kind=definition.card_type)]
    if definition.effect_id == "hellfire":
        return [DamageAllCharactersEffect(player_id, 3)]
    if definition.effect_id == "soulfire":
        return [_damage_from_target(target, 4, player_id), DiscardRandomEffect(player_id, rng)]
    if definition.effect_id == "arcane_missiles":
        return [SplitEnemyDamageEffect(player_id, 3, rng)]
    if definition.effect_id == "arcane_explosion":
        return [DamageAllEnemyMinionsEffect(player_id, 1)]
    if definition.effect_id == "frost_nova":
        return [FreezeAllEnemyMinionsEffect(player_id)]
    if definition.effect_id == "polymorph":
        return [TransformMinionEffect(target.player_id, target.entity_id,
                                      make_token("sheep", target.entity_id).definition)]
    if definition.effect_id == "flamestrike":
        return [DamageAllEnemyMinionsEffect(player_id, 4)]
    if definition.effect_id == "multi_shot":
        if sum(minion.alive for minion in state.player(1 - player_id).board) < 2:
            raise ValueError("Requires two enemy minions")
        return [RandomEnemyMinionDamageEffect(player_id, 3, 2, rng)]
    if definition.effect_id == "kill_command":
        has_beast = any(m.alive and m.tribe == "BEAST" for m in state.player(player_id).board)
        return [_damage_from_target(target, 5 if has_beast else 3, player_id)]
    if definition.effect_id == "animal_companion":
        return [RandomChoiceEffect([
            SummonTokenEffect(player_id, "huffer"),
            SummonTokenEffect(player_id, "misha"),
            SummonTokenEffect(player_id, "leokk"),
        ], rng)]
    if definition.effect_id == "houndmaster":
        return [BuffEffect(target.player_id, "minion", target.entity_id,
                           attack=2, health=2, status="taunt")]
    if definition.effect_id == "sap":
        return [ReturnToHandEffect(player_id, target.player_id, target.entity_id)]
    if definition.effect_id == "shiv":
        return [_damage_from_target(target, 1, player_id), DrawEffect(player_id)]
    if definition.effect_id == "fan_of_knives":
        return [DamageAllEnemyMinionsEffect(player_id, 1), DrawEffect(player_id)]
    if definition.effect_id == "assassinate":
        return [DestroyEffect(target.player_id, target.entity_id)]
    if definition.effect_id == "sprint":
        return [DrawEffect(player_id, 4)]
    if definition.effect_id == "vanish":
        return [ReturnAllMinionsEffect(player_id)]
    if definition.effect_id == "corruption":
        return [CorruptEffect(player_id, target.player_id, target.entity_id)]
    if definition.effect_id == "ancestral_healing":
        return [HealEffect(target.player_id, None, "minion", target.entity_id, source_player_id=player_id, source_id=card.instance_id, source_kind="SPELL"),
                BuffEffect(target.player_id, "minion", target.entity_id, status="taunt")]
    if definition.effect_id == "hex":
        return [TransformMinionEffect(target.player_id, target.entity_id,
                                      make_token("frog", target.entity_id).definition)]
    if definition.effect_id == "totemic_might":
        return [BuffFriendlyBoardEffect(player_id, health=2, tribe="TOTEM")]
    if definition.effect_id == "windfury":
        return [GrantWindfuryEffect(target.player_id, target.entity_id)]
    if definition.effect_id == "dread_infernal":
        return [DamageAllOtherCharactersEffect(player_id, card.instance_id, 1)]
    if definition.effect_id == "divine_spirit":
        return [MultiplyHealthEffect(target.player_id, target.entity_id, 2)]
    if definition.effect_id == "shadow_word_death":
        return [DestroyEffect(target.player_id, target.entity_id)]
    if definition.effect_id == "holy_fire":
        return [_damage_from_target(target, 5, player_id), HealEffect(player_id, 5, "hero", source_player_id=player_id, source_id=card.instance_id, source_kind=definition.card_type)]
    if definition.effect_id == "mind_control":
        if len(state.player(player_id).board) >= 7:
            raise ValueError("Requires room for the controlled minion")
        return [StealMinionEffect(player_id, target.player_id, target.entity_id)]
    if definition.effect_id == "mind_vision":
        return [CopyRandomHandCardEffect(player_id, 1 - player_id, rng)]
    if definition.effect_id == "blessing_of_kings":
        return [BuffEffect(target.player_id, "minion", target.entity_id, attack=4, health=4)]
    if definition.effect_id == "humility":
        return [SetAttackEffect(target.player_id, target.entity_id, 1)]
    if definition.effect_id == "guardian_of_kings":
        return [HealEffect(player_id, 6, "hero", source_player_id=player_id, source_id=card.instance_id, source_kind=definition.card_type)]
    if definition.effect_id == "moonfire":
        return [_damage_from_target(target, 1, player_id)]
    if definition.effect_id == "mark_of_the_wild":
        return [BuffEffect(target.player_id, "minion", target.entity_id,
                           attack=2, health=2, status="taunt")]
    if definition.effect_id == "savage_roar":
        return [BuffEffect(player_id, "hero", attack=2, temporary=True),
                BuffFriendlyBoardEffect(player_id, attack=2, temporary=True)]
    if definition.effect_id == "swipe":
        return [_damage_from_target(target, 4, player_id),
                DamageOtherEnemyCharactersEffect(player_id, target, 1)]
    if definition.effect_id == "starfire":
        return [_damage_from_target(target, 5, player_id), DrawEffect(player_id)]
    if definition.effect_id == "ironbark_protector":
        return [SummonEffect(player_id, card)]
    if definition.effect_id == "charge":
        return [BuffEffect(target.player_id, "minion", target.entity_id, attack=2),
                GrantChargeEffect(target.player_id, target.entity_id)]
    if definition.effect_id == "heroic_strike":
        return [BuffEffect(player_id, "hero", attack=4, temporary=True)]
    if definition.effect_id == "whirlwind":
        return [DamageAllMinionsEffect(player_id, 1)]
    if definition.effect_id == "cleave":
        if sum(minion.alive for minion in state.player(1 - player_id).board) < 2:
            raise ValueError("Requires two enemy minions")
        return [RandomEnemyMinionDamageEffect(player_id, 2, 2, rng)]
    if definition.effect_id == "battle_rage":
        return [DrawPerDamagedFriendlyMinionEffect(player_id)]
    raise ValueError(f"Unsupported card effect: {definition.effect_id}")


def _damage_from_target(target: TargetRef, amount: int, source_player_id: int, *, spell_damage: bool = True, source_id: int | None = None):
    return DamageEffect(target.player_id, amount, target_kind=target.kind.value,
                        target_id=target.entity_id, source_player_id=source_player_id,
                        spell_damage=spell_damage, source_id=source_id)


# Data-driven builders for effects shared by many cards. More specialized
# cards can register their own builder without growing the dispatch function.
EFFECT_BUILDERS.register("arcane_intellect", lambda state, player_id, card, target, rng: [DrawEffect(player_id, 2)])
EFFECT_BUILDERS.register("tracking", lambda state, player_id, card, target, rng: [BeginTrackingEffect(player_id)])
EFFECT_BUILDERS.register("gnomish_inventor", lambda state, player_id, card, target, rng: [DrawEffect(player_id)])
EFFECT_BUILDERS.register("novice_engineer", lambda state, player_id, card, target, rng: [DrawEffect(player_id)])
EFFECT_BUILDERS.register("shield_block", lambda state, player_id, card, target, rng: [GainArmorEffect(player_id, 5), DrawEffect(player_id)])

register_classic_battlecries(EFFECT_BUILDERS)
register_classic_silence(EFFECT_BUILDERS)
register_classic_damage_spells(EFFECT_BUILDERS)
register_classic_destroy_spells(EFFECT_BUILDERS)
register_classic_freeze_spells(EFFECT_BUILDERS)
register_classic_heal_spells(EFFECT_BUILDERS)
register_classic_adjacent_spells(EFFECT_BUILDERS)
register_classic_secrets(EFFECT_BUILDERS)
register_classic_cost_spells(EFFECT_BUILDERS)
register_classic_weapons(EFFECT_BUILDERS)
register_classic_stat_spells(EFFECT_BUILDERS)
register_classic_timed_costs(EFFECT_BUILDERS)
register_classic_adjacent_battlecries(EFFECT_BUILDERS)
register_classic_removal_battlecries(EFFECT_BUILDERS)
register_classic_resource_battlecries(EFFECT_BUILDERS)
register_classic_weapon_battlecries(EFFECT_BUILDERS)
register_classic_conditional_damage(EFFECT_BUILDERS)
register_classic_random_spells(EFFECT_BUILDERS)
register_classic_sacrifice_spells(EFFECT_BUILDERS)
register_classic_deck_resources(EFFECT_BUILDERS)
register_classic_summon_cards(EFFECT_BUILDERS)
register_classic_special_battlecries(EFFECT_BUILDERS)
register_classic_combo_minions(EFFECT_BUILDERS)
register_classic_poison(EFFECT_BUILDERS)
register_classic_death_enchantments(EFFECT_BUILDERS)
register_classic_timed_spells(EFFECT_BUILDERS)
register_classic_misc_spells(EFFECT_BUILDERS)
register_classic_transform_cards(EFFECT_BUILDERS)
register_classic_combat_auras(EFFECT_BUILDERS)
register_classic_hero_replacements(EFFECT_BUILDERS)
register_classic_random_battlecries(EFFECT_BUILDERS)
register_classic_dream_cards(EFFECT_BUILDERS)
register_classic_promo_spells(EFFECT_BUILDERS)
register_classic_inventions(EFFECT_BUILDERS)
