import unittest

from src.actions.action import AttackAction, EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "SHAMAN"),
    ])
    state.current_player.board.append(Minion.from_card(card("bloodfen_raptor", 10), can_attack=True))
    return state


class AttackBudgetTests(unittest.TestCase):
    def test_gain_windfury_after_attacking_grants_one_extra_attack(self):
        state = fixture()
        engine = GameEngine()
        own = state.current_player
        own.hand.cards.extend([card("windfury", 1), card("windfury", 2)])
        attack = AttackAction(0, "hero")
        target = TargetRef(TargetKind.MINION, 0, 10)
        engine.apply_action(state, attack)
        self.assertEqual(own.board[0].attacks_made, 1)
        engine.apply_action(state, PlayCardAction(0, target))
        self.assertIn(attack, LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, attack)
        engine.apply_action(state, PlayCardAction(0, target))
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, attack)
        self.assertEqual(state.opponent.hero.hp, 24)
        self.assertEqual(state_snapshot(state).player(0).board[0].attacks_made, 2)

    def test_windfury_does_not_remove_summoning_sickness_or_freeze(self):
        for frozen in (False, True):
            state = fixture()
            target = state.current_player.board[0]
            target.can_attack = False
            target.summoning_sick = not frozen
            if frozen:
                target.statuses.add("frozen")
            state.current_player.hand.add(card("windfury", 1))
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
            self.assertFalse(target.can_attack)
            self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_windfury_can_target_enemy_and_refreshes_next_turn(self):
        state = fixture()
        enemy = Minion.from_card(card("bloodfen_raptor", 20))
        state.opponent.board.append(enemy)
        state.current_player.hand.add(card("windfury", 1))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 20)))
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(enemy.attacks_remaining, 2)
        engine.apply_action(state, AttackAction(0, "hero"))
        engine.apply_action(state, AttackAction(0, "hero"))
        self.assertEqual(enemy.attacks_remaining, 0)

    def test_charge_cannot_refill_a_spent_attack(self):
        state = fixture()
        state.current_player.hand.add(card("charge", 1))
        engine = GameEngine()
        engine.apply_action(state, AttackAction(0, "hero"))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertFalse(state.current_player.board[0].can_attack)
        self.assertEqual(state.current_player.board[0].attacks_remaining, 0)
