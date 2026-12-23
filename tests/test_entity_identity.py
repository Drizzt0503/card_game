import copy
import random
import unittest

from src.actions.action import PlayCardAction
from src.actions.hero_power import HeroPowerAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import CopyRandomHandCardEffect, SummonTokenEffect
from src.engine.game_engine import GameEngine
from src.session.game_session import new_game


def fixture(player_class="MAGE"):
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), player_class, mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class EntityIdentityTests(unittest.TestCase):
    def test_repeated_copy_of_same_card_has_unique_fresh_ids(self):
        state = fixture()
        original = CardInstance(50, CARD_REGISTRY["bloodfen_raptor"])
        state.opponent.hand.add(original)
        for _ in range(2):
            CopyRandomHandCardEffect(0, 1, random.Random(1)).apply(state)
        ids = [card.instance_id for card in state.current_player.hand.cards]
        self.assertEqual(len(set(ids)), 2)
        self.assertLess(ids[0], ids[1])
        self.assertNotIn(original.instance_id, ids)

    def test_allocates_above_all_live_zones_and_never_reuses_removed_id(self):
        state = fixture("PALADIN")
        state.opponent.deck.cards.append(CardInstance(123456, CARD_REGISTRY["bloodfen_raptor"]))
        engine = GameEngine()
        before = copy.deepcopy(state)
        for _ in range(3):
            self.assertTrue(engine.validate_action(state, HeroPowerAction()).is_legal)
        self.assertEqual(state, before)
        engine.apply_action(state, HeroPowerAction())
        player = state.current_player
        first = player.board.pop().instance_id
        self.assertGreater(first, 123456)
        player.hero.hero_power_used = False
        engine.apply_action(state, HeroPowerAction())
        self.assertGreater(player.board[-1].instance_id, first)

    def test_multi_token_and_original_hand_minion_identity(self):
        state = fixture()
        state.current_player.hand.add(CardInstance(2, CARD_REGISTRY["mirror_image"]))
        state.current_player.hand.add(CardInstance(3, CARD_REGISTRY["bloodfen_raptor"]))
        engine = GameEngine()
        self.assertTrue(engine.validate_action(state, PlayCardAction(0)).is_legal)
        engine.apply_action(state, PlayCardAction(0))
        ids = [m.instance_id for m in state.current_player.board]
        self.assertEqual(len(set(ids)), 2)
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[-1].instance_id, 3)

    def test_full_board_attempt_does_not_allocate_token(self):
        state = fixture()
        for i in range(7):
            state.current_player.board.append(Minion.from_card(
                CardInstance(100+i, CARD_REGISTRY["bloodfen_raptor"]),
            ))
        before = copy.deepcopy(state)
        self.assertEqual(SummonTokenEffect(0, "mirror_image_token").apply(state), [])
        self.assertEqual(state, before)

    def test_deck_and_opening_coin_unique_and_seed_reproducible(self):
        one, _ = new_game(seed=7)
        two, _ = new_game(seed=7)
        self.assertEqual(one, two)
        ids = [entity.instance_id for p in one.players
               for zone in (p.deck.cards, p.hand.cards, p.board) for entity in zone]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
