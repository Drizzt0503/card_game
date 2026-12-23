import random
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
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    state.current_player.hand.add(card(name, 1))
    return state


class RandomSpellsTests(unittest.TestCase):
    def test_forked_lightning_requires_two_and_has_overload(self):
        state = fixture("forked_lightning")
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(1, card("chillwind_yeti", 2))])
        self.assertNotIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        resolver.resolve(state, [SummonEffect(1, card("chillwind_yeti", 3))])
        GameEngine(random.Random(2)).apply_action(state, PlayCardAction(0))
        self.assertEqual([m.hp for m in state.opponent.board], [3, 3])
        self.assertEqual(state.current_player.overload_pending, 2)

    def test_lightning_storm_rolls_per_minion_and_applies_spellpower(self):
        state = fixture("lightning_storm")
        EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2))] +
                                 [SummonEffect(1, card("chillwind_yeti", n)) for n in range(3, 6)])
        rng = random.Random(7)
        expected = [5-rng.randint(2, 3)-1 for _ in range(3)]
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        self.assertEqual([m.hp for m in state.opponent.board], expected)

    def test_avenging_wrath_spellpower_adds_hits_not_damage_per_hit(self):
        state = fixture("avenging_wrath")
        EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2))])
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        self.assertEqual(state.opponent.hero.hp, 21)

    def test_brawl_keeps_one_original_minion_and_deathrattles_summon_after(self):
        state = fixture("brawl")
        EffectResolver().resolve(state, [SummonEffect(0, card("harvest_golem", 2)),
                                         SummonEffect(1, card("wisp", 3)),
                                         SummonEffect(1, card("chillwind_yeti", 4))])
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        board = [m for p in state.players for m in p.board]
        self.assertEqual(sum(m.instance_id in (2, 3, 4) for m in board), 1)
        self.assertIn("damaged_golem", [m.card_id for m in board])

    def test_deadly_shot_can_hit_stealth_and_requires_an_enemy(self):
        state = fixture("deadly_shot")
        self.assertNotIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        EffectResolver().resolve(state, [SummonEffect(1, card("worgen_infiltrator", 2))])
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        self.assertEqual(state.opponent.board, [])
