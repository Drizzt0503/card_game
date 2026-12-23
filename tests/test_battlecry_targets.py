import unittest
from unittest.mock import patch

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cli.input_handler import read_card_target
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def card(name, instance):
    return CardInstance(instance, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(card("shattered_sun_cleric", 1))
    state.current_player.hand.add(card("blessing_of_might", 2))
    return state


class BattlecryTargetTests(unittest.TestCase):
    def test_no_valid_target_still_allows_minion_battlecry_play(self):
        state = fixture()
        engine = GameEngine()
        actions = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertIn(PlayCardAction(0), actions)
        self.assertNotIn(PlayCardAction(1), actions)
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, PlayCardAction(1))
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        minion = state.current_player.board[0]
        self.assertEqual(minion.card_id, "shattered_sun_cleric")
        self.assertEqual(minion.attack, minion._base_attack)
        self.assertEqual(minion.max_hp, minion._base_max_hp)
        self.assertEqual([e.event_type for e in result.events], ["card_played", "minion_summoned"])

    def test_existing_target_must_be_selected_and_receives_buff(self):
        state = fixture()
        player = state.current_player
        minion = Minion.from_card(card("bloodfen_raptor", 3))
        player.board.append(minion)
        engine = GameEngine()
        target = TargetRef(TargetKind.MINION, 0, 3)
        self.assertNotIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        self.assertIn(PlayCardAction(0, target), LegalActionGenerator().get_legal_actions(state, 0))
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, PlayCardAction(0, target))
        self.assertEqual((minion.attack, minion.hp), (4, 3))

    def test_cli_empty_target_returns_without_prompt_and_minion_target_works(self):
        state = fixture()
        with patch("builtins.input", side_effect=AssertionError("must not prompt")):
            self.assertIsNone(read_card_target(state, 0))
        state.current_player.board.append(Minion.from_card(card("bloodfen_raptor", 3)))
        with patch("builtins.input", return_value="0"), patch("builtins.print"):
            self.assertEqual(read_card_target(state, 0), TargetRef(TargetKind.MINION, 0, 3))

    def test_houndmaster_targets_only_friendly_beasts(self):
        state = fixture()
        own = state.current_player
        own.hand.cards[:] = [card("houndmaster", 1)]
        beast = Minion.from_card(card("bloodfen_raptor", 3))
        other = Minion.from_card(card("chillwind_yeti", 4))
        enemy = Minion.from_card(card("bloodfen_raptor", 5))
        own.board.extend([beast, other])
        state.opponent.board.append(enemy)
        target = TargetRef(TargetKind.MINION, 0, 3)
        choices = [a for a in LegalActionGenerator().get_legal_actions(state, 0)
                   if isinstance(a, PlayCardAction)]
        self.assertEqual(choices, [PlayCardAction(0, target), PlayCardAction(0, target, 0), PlayCardAction(0, target, 1)])
        engine = GameEngine()
        for invalid in (TargetRef(TargetKind.MINION, 0, 4), TargetRef(TargetKind.MINION, 1, 5)):
            with self.assertRaises(InvalidAction):
                engine.apply_action(state, PlayCardAction(0, invalid))
        engine.apply_action(state, PlayCardAction(0, target))
        self.assertEqual((beast.attack, beast.hp), (5, 4))
        self.assertIn("taunt", beast.statuses)

    def test_houndmaster_without_friendly_beast_can_still_be_summoned(self):
        state = fixture()
        own = state.current_player
        own.hand.cards[:] = [card("houndmaster", 1)]
        own.board.append(Minion.from_card(card("chillwind_yeti", 4)))
        state.opponent.board.append(Minion.from_card(card("bloodfen_raptor", 5)))
        self.assertIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(own.board[-1].card_id, "houndmaster")
        self.assertEqual(own.board[0].hp, 5)


if __name__ == "__main__":
    unittest.main()
