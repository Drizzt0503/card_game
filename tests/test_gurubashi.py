import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import DamageEffect, HealEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARRIOR", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    target = Minion.from_card(CardInstance(10, CARD_REGISTRY["gurubashi_berserker"]))
    state.current_player.board.append(target)
    return state, target


class GurubashiTests(unittest.TestCase):
    def test_each_actual_damage_event_grants_three_attack(self):
        state, target = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [DamageEffect(0, 2, target_kind="minion", target_id=10),
                                 DamageEffect(0, 1, target_kind="minion", target_id=10),
                                 HealEffect(0, 2, "minion", 10)])
        self.assertEqual((target.attack, target.hp), (8, 6))
        self.assertEqual(target.buff_attack, 6)

    def test_shield_zero_damage_and_lethal_do_not_grant_attack(self):
        state, target = fixture()
        target.statuses.add("divine_shield")
        resolver = EffectResolver()
        resolver.resolve(state, [DamageEffect(0, 0, target_kind="minion", target_id=10),
                                 DamageEffect(0, 2, target_kind="minion", target_id=10)])
        self.assertEqual(target.attack, 2)
        events = resolver.resolve(state, [DamageEffect(0, 7, target_kind="minion", target_id=10)])
        self.assertNotIn("buffed", [e.event_type for e in events])
        self.assertEqual(state.current_player.board, [])

    def test_whirlwind_triggers_friendly_berserker(self):
        state, target = fixture()
        state.current_player.hand.add(CardInstance(1, CARD_REGISTRY["whirlwind"]))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((target.attack, target.hp), (5, 6))
