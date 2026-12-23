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


def fixture(card_id):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10, max_mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.board.append(Minion.from_card(CardInstance(10, CARD_REGISTRY["kobold_geomancer"])))
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[card_id]))
    return state


class ClassicDirectDamageSpellTests(unittest.TestCase):
    def test_mind_blast_hits_enemy_hero_without_target_and_gets_spell_bonus(self):
        state = fixture("mind_blast")
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual([a for a in legal if isinstance(a, PlayCardAction)], [PlayCardAction(0)])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.opponent.hero.hp, 24)
        self.assertEqual(state.current_player.hero.hp, 30)

    def test_lava_burst_damage_overload_and_friendly_target(self):
        state = fixture("lava_burst")
        target = TargetRef(TargetKind.HERO, 0)
        self.assertIn(PlayCardAction(0, target), LegalActionGenerator().get_legal_actions(state, 0))
        GameEngine().apply_action(state, PlayCardAction(0, target))
        self.assertEqual(state.current_player.hero.hp, 24)
        self.assertEqual(state.current_player.overload_pending, 2)
        self.assertEqual(state.current_player.mana, 7)

    def test_pyroblast_damages_hero_and_includes_spell_bonus(self):
        state = fixture("pyroblast")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.opponent.hero.hp, 19)
        self.assertEqual(state.current_player.mana, 0)


if __name__ == "__main__":
    unittest.main()
