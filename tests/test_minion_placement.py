import copy
import unittest
from unittest.mock import patch

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cli.input_handler import read_card_position
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.agent_api.action_codec import ActionCodec, PLAY_START, POSITION_PLAY_START
from src.agent_api.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    EffectResolver().resolve(state, [SummonEffect(0, card("wisp", 10)),
                                     SummonEffect(0, card("wisp", 11))])
    state.current_player.hand.add(card("flametongue_totem", 1))
    return state


class MinionPlacementTests(unittest.TestCase):
    def test_middle_placement_updates_both_adjacent_aura_recipients(self):
        state = fixture()
        GameEngine().apply_action(state, PlayCardAction(0, position=1))
        self.assertEqual([m.instance_id for m in state.current_player.board], [10, 1, 11])
        self.assertEqual([m.attack for m in state.current_player.board], [3, 0, 3])

    def test_default_append_still_works_and_only_one_neighbor_gains_aura(self):
        state = fixture()
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.instance_id for m in state.current_player.board], [10, 11, 1])
        self.assertEqual([m.attack for m in state.current_player.board], [1, 3, 0])

    def test_position_mask_unique_roundtrip_and_legacy_id(self):
        state = fixture()
        obs = ObservationBuilder.build(state_snapshot(state), 0)
        codec = ActionCodec()
        plays = [a for a in LegalActionGenerator().get_legal_actions(state, 0)
                 if isinstance(a, PlayCardAction)]
        self.assertEqual(plays, [PlayCardAction(0), PlayCardAction(0, position=0),
                                  PlayCardAction(0, position=1)])
        ids = codec.legal_ids(plays, obs)
        self.assertEqual(ids, (PLAY_START, POSITION_PLAY_START, POSITION_PLAY_START + 1))
        self.assertEqual([codec.decode(i, obs) for i in ids], plays)
        self.assertEqual(codec.encode(PlayCardAction(0, position=2), obs), PLAY_START)
        with self.assertRaises(ValueError):
            codec.decode(POSITION_PLAY_START + 2, obs)

    def test_targeted_battlecry_keeps_target_id_after_board_shift(self):
        state = fixture()
        state.current_player.hand.cards[0] = card("shattered_sun_cleric", 1)
        engine = GameEngine()
        target = TargetRef(TargetKind.MINION, 0, 11)
        action = PlayCardAction(0, target, 0)
        obs = ObservationBuilder.build(state_snapshot(state), 0)
        codec = ActionCodec()
        self.assertEqual(codec.decode(codec.encode(action, obs), obs), action)
        engine.apply_action(state, action)
        self.assertEqual([m.instance_id for m in state.current_player.board], [1, 10, 11])
        self.assertEqual(state.current_player.board[-1].attack, 2)

    def test_invalid_position_rejected_without_state_change(self):
        state = fixture()
        state.current_player.hand.add(card("fireball", 2))
        before = copy.deepcopy(state)
        engine = GameEngine()
        for action in (PlayCardAction(0, position=-1), PlayCardAction(0, position=3),
                       PlayCardAction(0, position=True), PlayCardAction(1, TargetRef(TargetKind.HERO, 1), 0)):
            self.assertFalse(engine.validate_action(state, action).is_legal)
        self.assertEqual(state, before)

    def test_cli_placement(self):
        state = fixture()
        with patch("builtins.input", return_value="1"):
            self.assertEqual(read_card_position(state, 0), 1)
        with patch("builtins.input", return_value=""):
            self.assertIsNone(read_card_position(state, 0))
