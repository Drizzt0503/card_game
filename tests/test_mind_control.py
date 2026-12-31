import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import BuffEffect, StealMinionEffect, ReturnToHandEffect
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name="chillwind_yeti"):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    minion = Minion.from_card(card(name, 10), can_attack=True)
    state.opponent.board.append(minion)
    state.current_player.hand.add(card("mind_control", 1))
    return state, minion


class MindControlTests(unittest.TestCase):
    def test_control_keeps_buffs_but_applies_summoning_sickness(self):
        state, minion = fixture()
        BuffEffect(1, "minion", 10, attack=2, health=1).apply(state)
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        self.assertEqual(state.current_player.board, [minion])
        self.assertEqual((minion.attack, minion.hp), (6, 6))
        self.assertTrue(minion.summoning_sick)
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        EffectResolver().resolve(state, [ReturnToHandEffect(1, 0, 10)])
        self.assertEqual(state.player(0).hand.cards[0].instance_id, 10)
        self.assertEqual(state.player(0).hand.cards[0].definition.attack, 4)
        self.assertEqual(len(state.player(1).hand), 0)

    def test_controlled_charge_minion_can_attack_unless_frozen(self):
        for frozen in (False, True):
            state, minion = fixture("stonetusk_boar")
            if frozen:
                minion.statuses.add("frozen")
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
            self.assertEqual(AttackAction(0, "hero") in LegalActionGenerator().get_legal_actions(state, 0),
                             not frozen)

    def test_full_board_rejects_direct_spell_but_late_trigger_destroys_target(self):
        state, minion = fixture()
        own = state.current_player
        own.board.extend(Minion.from_card(card("chillwind_yeti", i)) for i in range(20, 27))
        action = PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10))
        self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        with self.assertRaises(InvalidAction):
            GameEngine().apply_action(state, action)
        self.assertEqual((own.mana, len(own.hand)), (10, 1))
        result = EffectResolver().resolve(state, [StealMinionEffect(0, 1, 10)])
        self.assertFalse(minion.alive)
        self.assertEqual(len(own.board), 7)
        self.assertIn("minion_died", [e.event_type for e in result])
