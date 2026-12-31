import copy
import random
import unittest
from unittest.mock import patch

from src.actions.action import ChoiceAction, EndTurnAction, PlayCardAction
from src.ai_agent.rule_based.rule_based_agent import RuleBasedAgent
from src.cards.card_registry import CARD_REGISTRY
from src.cli.input_handler import read_action
from src.core.snapshot import event_snapshot, state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.agent_api.action_codec import ActionCodec, CHOICE_START, ACTION_SPACE_SIZE
from src.agent_api.observation import ObservationBuilder
from src.agent_api.player_environment import PlayerGameEnv, InvalidPlayerAction


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(count=4):
    deck = Deck([card(name, i+10) for i, name in enumerate(
        ("bloodfen_raptor", "arcane_shot", "kill_command", "chillwind_yeti")[:count])])
    state = GameState([
        PlayerState(0, "A", Hero(), deck, "HUNTER", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(card("tracking", 1))
    return state


class TrackingChoiceTests(unittest.TestCase):
    def test_explicit_choice_selects_one_and_removes_others(self):
        state = fixture()
        engine = GameEngine()
        events = engine.apply_action_with_events(state, PlayCardAction(0)).events
        self.assertEqual(state.phase, "CHOICE")
        self.assertEqual(state.current_player_id, 0)
        self.assertEqual([c.instance_id for c in state.pending_choice.options], [10, 11, 12])
        self.assertEqual([c.instance_id for c in state.current_player.deck.cards], [13])
        self.assertEqual([e.event_type for e in events], ["card_played", "choice_opened"])
        self.assertEqual(LegalActionGenerator().get_legal_actions(state, 0),
                         [ChoiceAction(0), ChoiceAction(1), ChoiceAction(2)])
        self.assertEqual(LegalActionGenerator().get_legal_actions(state, 1), [])
        before = copy.deepcopy(state)
        for invalid in (ChoiceAction(3), ChoiceAction(True), EndTurnAction()):
            with self.assertRaises(InvalidAction):
                engine.apply_action(state, invalid)
            self.assertEqual(state, before)
        result = engine.apply_action_with_events(state, ChoiceAction(1))
        self.assertEqual(state.phase, "ACTION")
        self.assertIsNone(state.pending_choice)
        self.assertEqual([c.instance_id for c in state.current_player.hand.cards], [11])
        self.assertEqual([c.instance_id for c in state.current_player.deck.cards], [13])
        self.assertEqual([e.event_type for e in result.events], ["card_drawn", "choice_resolved"])

    def test_choice_options_private_and_action_ids_appended(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        snapshot = state_snapshot(state)
        obs = ObservationBuilder.build(snapshot, 0)
        opponent = ObservationBuilder.build(snapshot, 1)
        self.assertEqual([c.instance_id for c in obs.choice_options], [10, 11, 12])
        self.assertEqual(opponent.choice_options, ())
        codec = ActionCodec()
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual(CHOICE_START, 268)
        self.assertEqual(ACTION_SPACE_SIZE, 3671)
        self.assertEqual(codec.legal_ids(legal, obs), (268, 269, 270))
        self.assertEqual(codec.decode(269, obs), ChoiceAction(1))
        result = engine.apply_action_with_events(state, ChoiceAction(1))
        visible = ObservationBuilder.events_for_player(tuple(event_snapshot(e) for e in result.events), 1)
        self.assertTrue(all(e.card_id is None for e in visible))

    def test_short_or_empty_deck_no_fatigue(self):
        for count in (0, 1, 2):
            with self.subTest(count=count):
                state = fixture(count)
                engine = GameEngine()
                engine.apply_action(state, PlayCardAction(0))
                if count:
                    self.assertEqual(len(state.pending_choice.options), count)
                    engine.apply_action(state, ChoiceAction(count-1))
                    self.assertEqual(len(state.current_player.hand), 1)
                self.assertEqual(state.phase, "ACTION")
                self.assertEqual(state.current_player.hero.hp, 30)
                self.assertEqual(state.current_player.fatigue, 0)

    def test_terminal_and_baseline_can_select(self):
        state = fixture()
        GameEngine().apply_action(state, PlayCardAction(0))
        with patch("builtins.input", return_value="2"), patch("builtins.print"):
            self.assertEqual(read_action(state), ChoiceAction(1))
        self.assertIn(RuleBasedAgent(random.Random(7)).choose_action(state),
                      [ChoiceAction(0), ChoiceAction(1), ChoiceAction(2)])

    def test_player_environment_choice_step_id_and_privacy(self):
        # Inject a deterministic scenario into the trusted match runner.
        env = PlayerGameEnv()
        env._core._state, env._core._engine = fixture(), GameEngine()
        result = env.step(0, PlayCardAction(0))
        self.assertEqual(result.next_player_id, 0)
        self.assertEqual(len(result.observation.choice_options), 3)
        self.assertEqual(env.observe(1).choice_options, ())
        self.assertEqual(env.get_legal_action_ids(0), (268, 269, 270))
        with self.assertRaises(InvalidPlayerAction):
            env.step_id(1, 268)
        result = env.step_id(0, 270)
        self.assertEqual(result.observation.phase, "ACTION")
        self.assertEqual(result.observation.hand[0].card_id, "kill_command")
        self.assertEqual(result.observation.choice_options, ())
