from dataclasses import dataclass
from enum import Enum

from ..domain.game_state import GameState


class TargetKind(str, Enum):
    HERO = "hero"
    MINION = "minion"


class TargetRule(str, Enum):
    NO_TARGET = "no_target"
    SELF_HERO = "self_hero"
    ENEMY_HERO = "enemy_hero"
    ANY_HERO = "any_hero"
    FRIENDLY_MINION = "friendly_minion"
    FRIENDLY_BEAST = "friendly_beast"
    ANY_BEAST = "any_beast"
    ENEMY_MINION = "enemy_minion"
    ANY_MINION = "any_minion"
    ANY_MURLOC = "any_murloc"
    ANY_DEMON = "any_demon"
    ENEMY_TAUNT = "enemy_taunt"
    ANY_MINION_ATTACK_GE_7 = "any_minion_attack_ge_7"
    ENEMY_MINION_ATTACK_LE_2 = "enemy_minion_attack_le_2"
    FRIENDLY_CHARACTER = "friendly_character"
    ENEMY_CHARACTER = "enemy_character"
    ANY_CHARACTER = "any_character"
    ALL_FRIENDLY_MINIONS = "all_friendly_minions"
    ALL_ENEMY_MINIONS = "all_enemy_minions"
    ALL_CHARACTERS = "all_characters"
    DAMAGED_ENEMY_MINION = "damaged_enemy_minion"
    DAMAGED_MINION = "damaged_minion"
    ENEMY_MINION_ATTACK_LE_3 = "enemy_minion_attack_le_3"
    UNDAMAGED_ENEMY_MINION = "undamaged_enemy_minion"
    ENEMY_MINION_ATTACK_GE_5 = "enemy_minion_attack_ge_5"
    ANY_MINION_ATTACK_LE_3 = "any_minion_attack_le_3"
    ANY_MINION_ATTACK_GE_5 = "any_minion_attack_ge_5"
    UNDAMAGED_MINION = "undamaged_minion"


@dataclass(frozen=True)
class TargetRef:
    kind: TargetKind
    player_id: int
    entity_id: int | None = None


class TargetingService:
    def legal_targets(
        self,
        state: GameState,
        source_player_id: int,
        rule: TargetRule,
        source_kind: str | None = None,
    ) -> list[TargetRef]:
        targets = self._rule_targets(state, source_player_id, rule)
        # Untargetability applies to explicit selection, not AoE or combat.
        prohibited = {"SPELL": "cant_be_targeted_by_spells",
                      "HERO_POWER": "cant_be_targeted_by_hero_powers"}.get(source_kind)
        if prohibited is None or rule in (TargetRule.ALL_CHARACTERS, TargetRule.ALL_ENEMY_MINIONS,
                                         TargetRule.ALL_FRIENDLY_MINIONS):
            return targets
        return [t for t in targets if t.kind == TargetKind.HERO or not any(
            m.instance_id == t.entity_id and prohibited in m.statuses for m in state.player(t.player_id).board)]

    def _rule_targets(
        self,
        state: GameState,
        source_player_id: int,
        rule: TargetRule,
    ) -> list[TargetRef]:
        source = state.player(source_player_id)
        enemy = state.player(1 - source_player_id)

        friendly_hero = TargetRef(TargetKind.HERO, source_player_id)
        enemy_hero = TargetRef(TargetKind.HERO, enemy.player_id)
        friendly_minions = [
            TargetRef(TargetKind.MINION, source_player_id, minion.instance_id)
            for minion in source.board if minion.alive
        ]
        enemy_minions = [
            TargetRef(TargetKind.MINION, enemy.player_id, minion.instance_id)
            for minion in enemy.board if minion.targetable_by_enemy
        ]

        if rule == TargetRule.NO_TARGET:
            return []
        if rule == TargetRule.SELF_HERO:
            return [friendly_hero]
        if rule == TargetRule.ENEMY_HERO:
            return [enemy_hero]
        if rule == TargetRule.ANY_HERO:
            return [friendly_hero, enemy_hero]
        if rule == TargetRule.FRIENDLY_MINION:
            return friendly_minions
        if rule == TargetRule.FRIENDLY_BEAST:
            return [
                TargetRef(TargetKind.MINION, source_player_id, minion.instance_id)
                for minion in source.board if minion.alive and minion.tribe == "BEAST"
            ]
        if rule == TargetRule.ANY_BEAST:
            return [t for t in friendly_minions + enemy_minions if any(
                m.instance_id == t.entity_id and m.tribe == "BEAST" for m in state.player(t.player_id).board)]
        if rule == TargetRule.ENEMY_MINION:
            return enemy_minions
        if rule == TargetRule.ANY_MINION:
            return friendly_minions + enemy_minions
        if rule == TargetRule.FRIENDLY_CHARACTER:
            return [friendly_hero] + friendly_minions
        if rule == TargetRule.ENEMY_CHARACTER:
            return [enemy_hero] + enemy_minions
        if rule == TargetRule.ANY_CHARACTER:
            return [friendly_hero, enemy_hero] + friendly_minions + enemy_minions
        if rule == TargetRule.ALL_FRIENDLY_MINIONS:
            return friendly_minions
        if rule in (TargetRule.ALL_ENEMY_MINIONS, TargetRule.ALL_CHARACTERS):
            all_enemy_minions = [TargetRef(TargetKind.MINION, enemy.player_id, minion.instance_id)
                                 for minion in enemy.board if minion.alive]
            if rule == TargetRule.ALL_ENEMY_MINIONS:
                return all_enemy_minions
            return [friendly_hero, enemy_hero] + friendly_minions + all_enemy_minions
        if rule in (TargetRule.ANY_MURLOC, TargetRule.ANY_DEMON, TargetRule.ANY_MINION_ATTACK_GE_7,
                    TargetRule.ENEMY_TAUNT, TargetRule.ENEMY_MINION_ATTACK_LE_2):
            candidates = enemy_minions if rule in (TargetRule.ENEMY_TAUNT, TargetRule.ENEMY_MINION_ATTACK_LE_2) else friendly_minions + enemy_minions
            def qualifies(minion):
                if rule == TargetRule.ANY_MURLOC:
                    return minion.tribe == "MURLOC"
                if rule == TargetRule.ANY_DEMON:
                    return minion.tribe == "DEMON"
                if rule == TargetRule.ANY_MINION_ATTACK_GE_7:
                    return minion.attack >= 7
                if rule == TargetRule.ENEMY_TAUNT:
                    return "taunt" in minion.statuses
                return minion.attack <= 2
            selected = [t for t in candidates if qualifies(next(m for m in state.player(t.player_id).board if m.instance_id == t.entity_id))]
            if rule == TargetRule.ANY_DEMON:
                selected.extend(TargetRef(TargetKind.HERO,p.player_id) for p in state.players if p.hero.hero_id=="lord_jaraxxus")
            return selected
        if rule in (TargetRule.ANY_MINION_ATTACK_LE_3, TargetRule.ANY_MINION_ATTACK_GE_5,
                    TargetRule.UNDAMAGED_MINION, TargetRule.DAMAGED_MINION):
            def matches(minion):
                if rule == TargetRule.ANY_MINION_ATTACK_LE_3:
                    return minion.attack <= 3
                if rule == TargetRule.ANY_MINION_ATTACK_GE_5:
                    return minion.attack >= 5
                if rule == TargetRule.DAMAGED_MINION:
                    return minion.hp < minion.max_hp
                return minion.hp == minion.max_hp
            return [target for target in friendly_minions + enemy_minions
                    if matches(next(m for m in state.player(target.player_id).board
                                    if m.instance_id == target.entity_id))]
        if rule == TargetRule.DAMAGED_ENEMY_MINION:
            return [
                target for target in enemy_minions
                if next(m for m in enemy.board if m.instance_id == target.entity_id).hp
                < next(m for m in enemy.board if m.instance_id == target.entity_id).max_hp
            ]
        if rule == TargetRule.ENEMY_MINION_ATTACK_LE_3:
            return [
                target for target in enemy_minions
                if next(m for m in enemy.board if m.instance_id == target.entity_id).attack <= 3
            ]
        if rule == TargetRule.UNDAMAGED_ENEMY_MINION:
            return [
                target for target in enemy_minions
                if next(m for m in enemy.board if m.instance_id == target.entity_id).hp
                == next(m for m in enemy.board if m.instance_id == target.entity_id).max_hp
            ]
        if rule == TargetRule.ENEMY_MINION_ATTACK_GE_5:
            return [
                target for target in enemy_minions
                if next(m for m in enemy.board if m.instance_id == target.entity_id).attack >= 5
            ]
        raise ValueError(f"Unknown target rule: {rule}")

    def is_legal_target(
        self,
        state: GameState,
        source_player_id: int,
        rule: TargetRule,
        target: TargetRef,
        source_kind: str | None = None,
    ) -> bool:
        return target in self.legal_targets(state, source_player_id, rule, source_kind)
