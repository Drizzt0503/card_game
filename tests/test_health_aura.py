import unittest

from src.actions.action import PlayCardAction
from src.auras.aura import recalculate_auras
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PALADIN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    yeti = Minion.from_card(card("chillwind_yeti", 10))
    yeti.hp = 2
    state.current_player.board.append(yeti)
    return state, yeti


class HealthAuraTests(unittest.TestCase):
    def test_new_aura_increases_current_health_and_does_not_repeat(self):
        state, yeti = fixture()
        state.current_player.hand.add(card("stormwind_champion", 1))
        events = GameEngine().apply_action_with_events(state, PlayCardAction(0)).events
        self.assertEqual((yeti.attack, yeti.hp, yeti.max_hp), (5, 3, 6))
        self.assertNotIn("healed", [e.event_type for e in events])
        for _ in range(4):
            recalculate_auras(state)
        self.assertEqual((yeti.hp, yeti.max_hp), (3, 6))

    def test_aura_stacks_and_new_summons_receive_health_within_resolver(self):
        state, yeti = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("stormwind_champion", 1)),
                                 SummonEffect(0, card("stormwind_champion", 2)),
                                 SummonEffect(0, card("bloodfen_raptor", 3))])
        self.assertEqual((yeti.hp, yeti.max_hp), (4, 7))
        raptor = state.current_player.board[-1]
        self.assertEqual((raptor.attack, raptor.hp, raptor.max_hp), (5, 4, 4))

    def test_removing_aura_caps_full_health_but_does_not_damage_wounded_minion(self):
        state, yeti = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("stormwind_champion", 1)),
                                 SummonEffect(0, card("bloodfen_raptor", 3))])
        raptor = state.current_player.board[-1]
        yeti.hp = 1
        events = resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertEqual((yeti.hp, yeti.max_hp), (1, 5))
        self.assertEqual((raptor.hp, raptor.max_hp), (2, 2))
        self.assertNotIn("damage_dealt", [e.event_type for e in events])
