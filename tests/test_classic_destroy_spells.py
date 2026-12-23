import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity):
    return CardInstance(entity, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=10),
        PlayerState(1, "B", Hero(), Deck([card("wisp", 20), card("wisp", 21)]), "MAGE"),
    ])
    state.current_player.hand.add(card(name, 1))
    return state


class ClassicDestroySpellTests(unittest.TestCase):
    def test_naturalize_can_destroy_a_friendly_minion_and_enemy_draws(self):
        state = fixture("naturalize")
        EffectResolver().resolve(state, [SummonEffect(0, card("argent_squire", 2))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        self.assertEqual(state.current_player.board, [])
        self.assertEqual(len(state.opponent.hand.cards), 2)
        self.assertEqual(len(state.opponent.deck.cards), 0)

    def test_siphon_soul_bypasses_divine_shield_and_heals_caster(self):
        state = fixture("siphon_soul")
        state.current_player.hero.hp = 22
        EffectResolver().resolve(state, [SummonEffect(1, card("argent_squire", 2))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2)))
        self.assertEqual(state.opponent.board, [])
        self.assertEqual(state.current_player.hero.hp, 25)

    def test_twisting_nether_removes_both_boards_before_deathrattle_summons(self):
        state = fixture("twisting_nether")
        EffectResolver().resolve(state, [SummonEffect(0, card("harvest_golem", 2)),
                                         SummonEffect(1, card("cairne_bloodhoof", 3)),
                                         SummonEffect(1, card("argent_squire", 4))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.card_id for m in state.current_player.board], ["damaged_golem"])
        self.assertEqual([m.card_id for m in state.opponent.board], ["baine_bloodhoof"])


if __name__ == "__main__":
    unittest.main()
