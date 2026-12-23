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


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE", max_mana=5)])
    state.current_player.hand.add(card(name, 1))
    return state


class ResourceBattlecryTests(unittest.TestCase):
    def test_twilight_drake_counts_remaining_hand_after_play(self):
        state = fixture("twilight_drake")
        for i in range(10, 13):
            state.current_player.hand.add(card("wisp", i))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.current_player.board[0].hp, state.current_player.board[0].max_hp), (4, 4))

    def test_brewmasters_bounce_friend_with_original_id(self):
        for name in ("youthful_brewmaster", "ancient_brewmaster"):
            state = fixture(name)
            EffectResolver().resolve(state, [SummonEffect(0, card("chillwind_yeti", 2))])
            state.current_player.board[0].hp = 2
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
            self.assertEqual([m.card_id for m in state.current_player.board], [name])
            self.assertEqual(state.current_player.hand.cards[0].instance_id, 2)

    def test_coldlight_oracle_draws_two_for_both(self):
        state = fixture("coldlight_oracle")
        for p in state.players:
            p.deck.cards.extend(card("wisp", p.player_id*100 + i) for i in (10, 11))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([len(p.hand) for p in state.players], [2, 2])

    def test_arcane_golem_grants_enemy_mana_capacity_and_charge(self):
        state = fixture("arcane_golem")
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.opponent.max_mana, 6)
        self.assertTrue(state.current_player.board[0].can_attack)
