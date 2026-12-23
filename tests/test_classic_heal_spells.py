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
    state = GameState([
        PlayerState(0, "A", Hero(hp=15), Deck([card("wisp", n) for n in range(20, 25)]), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(hp=15), Deck([card("wisp", n) for n in range(30, 35)]), "PRIEST"),
    ])
    state.current_player.hand.add(card(name, 1))
    return state


class ClassicHealSpellTests(unittest.TestCase):
    def test_lay_on_hands_can_heal_enemy_and_draw_for_caster(self):
        state = fixture("lay_on_hands")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.opponent.hero.hp, 23)
        self.assertEqual(state.current_player.hero.hp, 15)
        self.assertEqual(len(state.current_player.hand), 3)
        self.assertEqual(len(state.opponent.hand), 0)

    def test_lay_on_hands_draws_even_if_target_at_full_health(self):
        state = fixture("lay_on_hands")
        state.current_player.hero.hp = 30
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual(len(state.current_player.hand), 3)

    def test_circle_heals_both_boards_and_triggers_each_cleric_per_real_heal(self):
        state = fixture("circle_of_healing")
        EffectResolver().resolve(state, [SummonEffect(0, card("northshire_cleric", 2)),
                                         SummonEffect(1, card("northshire_cleric", 3)),
                                         SummonEffect(1, card("chillwind_yeti", 4))])
        state.current_player.board[0].hp = 1
        state.opponent.board[1].hp = 1
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[0].hp, 3)
        self.assertEqual(state.opponent.board[1].hp, 5)
        self.assertEqual([len(p.hand) for p in state.players], [2, 2])
        self.assertEqual([p.hero.hp for p in state.players], [15, 15])
