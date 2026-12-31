"""Turn-boundary reactions in original summon order."""
from ..domain.game_state import GameState
from ..domain.card import CardInstance
from ..cards.tokens import TOKEN_DEFINITIONS
from ..cards.classic_dream_cards import DREAM_TOKEN_IDS
from ..cards.classic_inventions import HomingChickenEffect,RepairBotEffect,RandomInventionMinionEffect
from ..effects.minion_copy import minion_definition
from ..effects.composite import CompositeEffect, LivingSourceEffect
from ..effects.random_target import RandomEnemyDamageEffect
from ..effects.effect import (BuffEffect, DamageAllOtherCharactersEffect, DamageEffect, DestroyEffect, DrawEffect, Effect, GenerateCardEffect, RandomChoiceEffect, HealEffect, HealAllFriendlyMinionsEffect,
                              RandomOtherFriendlyHealthBuffEffect, SummonEffect, SummonTokenEffect)
from ..events.event import Event
from ..targeting.target import TargetKind, TargetRef


def end_turn_reactions(state: GameState, event: Event, rng) -> list[Effect]:
    if event.event_type != "turn_ended":
        return []
    sources = sorted(((p.player_id, m) for p in state.players for m in p.board if m.alive),
                     key=lambda pair: pair[1].summon_order)
    effects = []
    for owner, minion in sources:
        triggers = minion.trigger_ids
        def add(effect):
            effects.append(LivingSourceEffect(owner, minion.instance_id, effect))
        if "every_end_turn_buff_self" in triggers:
            add(BuffEffect(owner, "minion", minion.instance_id, attack=1, health=1))
        if owner != event.source_player_id:
            continue
        if "end_turn_buff_random_other_health" in triggers:
            add(RandomOtherFriendlyHealthBuffEffect(owner, minion.instance_id, 1, rng))
        if "end_turn_buff_random_other_attack" in triggers:
            add(RandomOtherFriendlyHealthBuffEffect(owner, minion.instance_id, 1, rng, attack=True))
        if "end_turn_heal_friendly_minions" in triggers:
            add(HealAllFriendlyMinionsEffect(owner, 1, source_id=minion.instance_id))
        if "end_turn_buff_if_secret" in triggers and state.player(owner).secrets:
            add(SecretDependentBuffEffect(owner, minion.instance_id))
        if "end_turn_repair_bot" in triggers:
            add(RepairBotEffect(owner,minion.instance_id,rng))
        if "end_turn_embolden" in triggers:
            add(RandomInventionMinionEffect(rng))
        if "end_turn_generate_dream" in triggers:
            add(RandomChoiceEffect([GenerateCardEffect(owner,TOKEN_DEFINITIONS[k]) for k in DREAM_TOKEN_IDS],rng))
        if "end_turn_draw" in triggers:
            add(DrawEffect(owner))
        if "end_turn_summon_gnoll" in triggers:
            add(SummonTokenEffect(owner, "gnoll", minion.instance_id))
        if "end_turn_damage_all_other_2" in triggers:
            add(DamageAllOtherCharactersEffect(owner, minion.instance_id, 2))
        if "end_turn_random_enemy_damage_8" in triggers:
            add(RandomEnemyDamageEffect(owner, minion.instance_id, 8, rng))
        if "end_turn_damage_self_summon_imp" in triggers:
            reaction = ImpMasterDamageEffect(owner, minion.instance_id)
            effects.extend([reaction, ImpMasterSummonEffect(reaction)])
    return effects


class RandomDamagedFriendlyHealEffect(Effect):
    def __init__(self, owner, rng):
        self.owner, self.rng = owner, rng

    def apply(self, state):
        player = state.player(self.owner)
        targets = [TargetRef(TargetKind.MINION, self.owner, m.instance_id) for m in player.board if m.alive and m.hp < m.max_hp]
        if player.hero.alive and player.hero.hp < player.hero.max_hp:
            targets.append(TargetRef(TargetKind.HERO, self.owner))
        if not targets:
            return []
        target = self.rng.choice(targets)
        return HealEffect(target.player_id, 3, target.kind.value, target.entity_id, source_player_id=self.owner).apply(state)


class ChanceDrawEffect(Effect):
    def __init__(self, owner, rng):
        self.owner, self.rng = owner, rng

    def apply(self, state):
        return DrawEffect(self.owner).apply(state) if self.rng.random() < 0.5 else []


class DestroyAllMinionsEffect(Effect):
    def apply(self, state):
        return CompositeEffect([DestroyEffect(p.player_id, m.instance_id)
                                for p in state.players for m in p.board]).apply(state)


def start_turn_reactions(state: GameState, event: Event, rng) -> list[Effect]:
    if event.event_type != "turn_started":
        return []
    owner = event.source_player_id
    sources = sorted(state.player(owner).board, key=lambda m: m.summon_order)
    effects = []
    for minion in sources:
        if not minion.alive or minion.entered_turn == state.turn_number:
            continue
        triggers = minion.trigger_ids
        def add(effect):
            effects.append(LivingSourceEffect(owner, minion.instance_id, effect))
        if "start_turn_random_enemy_damage_2" in triggers:
            add(RandomEnemyDamageEffect(owner, minion.instance_id, 2, rng))
        if "start_turn_heal_random_damaged" in triggers:
            add(RandomDamagedFriendlyHealEffect(owner, rng))
        if "start_turn_chance_draw" in triggers:
            add(ChanceDrawEffect(owner, rng))
        if "start_turn_homing_chicken" in triggers:
            add(HomingChickenEffect(owner,minion.instance_id))
        if "start_turn_poultryize" in triggers:
            add(RandomInventionMinionEffect(rng,transform=True))
        if "start_turn_swap_minion" in triggers and any(c.definition.card_type == "MINION" for c in state.player(owner).hand.cards):
            add(AlarmSwapEffect(owner, minion.instance_id, rng))
        if "start_turn_destroy_all" in triggers:
            add(DestroyAllMinionsEffect())
    return effects


class ImpMasterDamageEffect(Effect):
    def __init__(self, owner, source_id):
        self.owner, self.source_id = owner, source_id
        self.triggered = False

    def apply(self, state):
        if not any(m.alive and m.instance_id == self.source_id for m in state.player(self.owner).board):
            return []
        self.triggered = True
        return DamageEffect(self.owner, 1, target_kind="minion", target_id=self.source_id,
                            source_player_id=self.owner, source_id=self.source_id).apply(state)


class ImpMasterSummonEffect(Effect):
    def __init__(self, reaction):
        self.reaction = reaction

    def apply(self, state):
        return SummonTokenEffect(self.reaction.owner, "imp").apply(state) if self.reaction.triggered else []

class SecretDependentBuffEffect(Effect):
    def __init__(self, owner, source_id):
        self.owner, self.source_id = owner, source_id

    def apply(self, state):
        if not state.player(self.owner).secrets:
            return []
        return BuffEffect(self.owner, "minion", self.source_id, attack=2, health=2).apply(state)


class AlarmSwapEffect(Effect):
    def __init__(self, owner, source_id, rng):
        self.owner, self.source_id, self.rng = owner, source_id, rng

    def apply(self, state):
        p = state.player(self.owner)
        index = next((i for i,m in enumerate(p.board) if m.instance_id == self.source_id and m.alive), None)
        candidates = [i for i,c in enumerate(p.hand.cards) if c.definition.card_type == "MINION"]
        if index is None or not candidates:
            return []
        bot = p.board[index]
        definition = minion_definition(bot.card_id)
        if definition is None:
            return []
        coming = p.hand.remove(self.rng.choice(candidates))
        p.board.pop(index)
        p.hand.add(CardInstance(bot.instance_id, definition))
        events = [Event("minion_returned",target_player_id=self.owner,target_id=bot.instance_id)]
        events.extend(SummonEffect(self.owner,coming,index).apply(state))
        return events
