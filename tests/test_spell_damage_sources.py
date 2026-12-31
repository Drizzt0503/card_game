import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.targeting.target import TargetKind, TargetRef


def card(name, instance):
    return CardInstance(instance, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 10)))
    return state


class SpellDamageSourcesTests(unittest.TestCase):
    def test_damage_battlecries_not_increased_by_spell_power(self):
        for name, amount in (("elven_archer", 1), ("ironforge_rifleman", 1), ("stormpike_commando", 2)):
            with self.subTest(card=name):
                state = fixture()
                victim = Minion.from_card(card("chillwind_yeti", 2))
                state.opponent.board.append(victim)
                state.current_player.hand.add(card(name, 1))
                result = GameEngine().apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2)))
                damage = next(e for e in result.events if e.event_type == "damage_dealt")
                self.assertEqual(damage.source_id, 1)
                self.assertEqual(victim.hp, 5-amount)

    def test_dread_infernal_battlecry_does_not_gain_spell_power(self):
        state = fixture()
        state.current_player.hand.add(card("dread_infernal", 1))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.player(0).hero.hp, 29)
        self.assertEqual(state.player(1).hero.hp, 29)
        self.assertEqual(state.player(0).board[-1].hp, 6)

    def test_spell_damage_uses_numeric_total(self):
        state = fixture()
        state.current_player.board[0].spell_power = 2
        state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 11)))
        state.current_player.hand.add(card("fireball", 1))
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.opponent.hero.hp, 21)

    def test_sinister_strike_spell_damage_but_not_nightblade_battlecry(self):
        for name, expected in (("sinister_strike", 4), ("nightblade", 3)):
            with self.subTest(card=name):
                state = fixture()
                state.current_player.hand.add(card(name, 1))
                result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
                self.assertEqual(state.opponent.hero.hp, 30 - expected)
                damage = next(e for e in result.events if e.event_type == "damage_dealt")
                self.assertEqual((damage.amount, damage.source_id), (expected, 1))


if __name__ == "__main__":
    unittest.main()
