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
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def card(name, i):
    return CardInstance(i, CARD_REGISTRY[name])


def fixture(victim_player, hp, shield=False, spell_power=False):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=1),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    player = state.current_player
    player.hand.add(card("mortal_coil", 1))
    player.deck.cards.append(card("bloodfen_raptor", 2))
    victim = Minion.from_card(card("chillwind_yeti", 20))
    victim.hp = hp
    if shield:
        victim.statuses.add("divine_shield")
    state.player(victim_player).board.append(victim)
    if spell_power:
        player.board.append(Minion.from_card(card("kobold_geomancer", 10)))
    return state, victim


class MortalCoilTests(unittest.TestCase):
    def test_any_minion_can_be_targeted(self):
        for owner in (0, 1):
            state, victim = fixture(owner, 1)
            action = PlayCardAction(0, TargetRef(TargetKind.MINION, owner, 20))
            self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
            result = GameEngine().apply_action_with_events(state, action)
            self.assertFalse(victim.alive)
            self.assertEqual(state.player(0).hand.cards[0].card_id, "bloodfen_raptor")
            self.assertIn("card_drawn", [e.event_type for e in result.events])

    def test_spell_damage_can_make_coil_lethal(self):
        state, victim = fixture(1, 2, spell_power=True)
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 20)))
        self.assertFalse(victim.alive)
        self.assertEqual(len(state.player(0).hand), 1)

    def test_divine_shield_prevents_damage_and_draw(self):
        state, victim = fixture(1, 1, shield=True)
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 20)))
        self.assertTrue(victim.alive)
        self.assertNotIn("divine_shield", victim.statuses)
        self.assertEqual(len(state.player(0).hand), 0)
        self.assertIn("divine_shield_lost", [e.event_type for e in result.events])

    def test_non_lethal_does_not_draw(self):
        state, victim = fixture(1, 2)
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 20)))
        self.assertEqual(victim.hp, 1)
        self.assertEqual(len(state.player(0).hand), 0)


if __name__ == "__main__":
    unittest.main()
