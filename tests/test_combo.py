import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.actions.hero_power import HeroPowerAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.agent_api.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "ROGUE", mana=10, max_mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    return state


class ComboTests(unittest.TestCase):
    def test_eviscerate_cannot_enable_its_own_combo(self):
        state = fixture()
        state.current_player.hand.cards.extend([card("eviscerate", 1), card("eviscerate", 2)])
        engine = GameEngine()
        target = TargetRef(TargetKind.HERO, 1)
        for _ in range(4):
            LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual(state.current_player.cards_played_this_turn, 0)
        engine.apply_action(state, PlayCardAction(0, target))
        self.assertEqual(state.opponent.hero.hp, 28)
        engine.apply_action(state, PlayCardAction(0, target))
        self.assertEqual(state.opponent.hero.hp, 24)
        obs = ObservationBuilder.build(state_snapshot(state), 1)
        self.assertEqual(obs.opponent.cards_played_this_turn, 2)

    def test_coin_enables_combo_but_hero_power_does_not(self):
        for first_card in (True, False):
            state = fixture()
            own = state.current_player
            own.hand.add(card("eviscerate", 1))
            engine = GameEngine()
            if first_card:
                own.hand.add(card("the_coin", 2))
                engine.apply_action(state, PlayCardAction(1))
            else:
                engine.apply_action(state, HeroPowerAction())
            engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
            self.assertEqual(state.opponent.hero.hp, 26 if first_card else 28)

    def test_combo_resets_on_new_turn(self):
        state = fixture()
        state.current_player.hand.cards.extend([card("the_coin", 1), card("eviscerate", 2)])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.current_player.cards_played_this_turn, 0)
        before = state.opponent.hero.hp
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.opponent.hero.hp, before - 2)
