import unittest

from src.actions.action import AttackAction, EndTurnAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.actions.hero_power import HeroPowerAction
from src.ai_agent.rule_based.rule_based_agent import RuleBasedAgent
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import DamageEffect
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(temporary_attack=1), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    own = Minion.from_card(card("chillwind_yeti", 11), can_attack=True)
    enemy = Minion.from_card(card("chillwind_yeti", 21))
    enemy.statuses.update(("stealth", "taunt"))
    state.current_player.board.append(own)
    state.opponent.board.append(enemy)
    return state, own, enemy


class StealthTests(unittest.TestCase):
    def test_enemy_cannot_target_stealth_and_stealth_taunt_does_not_block(self):
        state, own, enemy = fixture()
        state.current_player.hand.add(card("fireball", 1))
        target = TargetRef(TargetKind.MINION, 1, enemy.instance_id)
        invalid = [PlayCardAction(0, target), HeroPowerAction(target),
                   AttackAction(0, "minion:0"), HeroAttackAction("minion:0")]
        actions = LegalActionGenerator().get_legal_actions(state, 0)
        for action in invalid:
            self.assertNotIn(action, actions)
            with self.assertRaises(InvalidAction):
                GameEngine().apply_action(state, action)
        self.assertIn(AttackAction(0, "hero"), actions)
        self.assertIn(HeroAttackAction("hero"), actions)
        visible_taunt = Minion.from_card(card("senjin_shieldmasta", 22))
        state.opponent.board.append(visible_taunt)
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_area_and_friendly_targeting_ignore_stealth_protection(self):
        state, own, enemy = fixture()
        own.statuses.add("stealth")
        state.current_player.hand.add(card("flamestrike", 1))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(enemy.hp, 1)
        self.assertIn("stealth", enemy.statuses)
        self.assertIn(HeroPowerAction(TargetRef(TargetKind.MINION, 0, own.instance_id)),
                      LegalActionGenerator().get_legal_actions(state, 0))

    def test_attack_reveals_even_if_damage_shielded(self):
        state, own, enemy = fixture()
        own.statuses.update(("stealth", "taunt"))
        enemy.statuses = {"divine_shield"}
        events = GameEngine().apply_action_with_events(state, AttackAction(0, "minion:0")).events
        self.assertNotIn("stealth", own.statuses)
        self.assertIn("stealth_lost", [e.event_type for e in events])
        GameEngine().apply_action(state, EndTurnAction())
        self.assertIn(AttackAction(0, "minion:0"), LegalActionGenerator().get_legal_actions(state, 1))

    def test_minion_ability_damage_breaks_classic_stealth(self):
        state, own, enemy = fixture()
        own.statuses.add("stealth")
        events = DamageEffect(1, 1, target_kind="hero", source_player_id=0,
                              source_id=own.instance_id).apply(state)
        self.assertNotIn("stealth", own.statuses)
        self.assertEqual([e.event_type for e in events], ["damage_dealt", "stealth_lost"])

    def test_baseline_agent_avoids_stealth_targets(self):
        state, _, _ = fixture()
        action = RuleBasedAgent().choose_action(state)
        self.assertEqual(action, AttackAction(0, "hero"))
