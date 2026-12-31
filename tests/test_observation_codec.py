from dataclasses import replace
import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS
from src.core import GameConfig
from src.core.snapshot import state_snapshot
from src.agent_api import PlayerGameEnv,ObservationCodec,SHAPES
from src.agent_api.action_codec import ACTION_SPACE_SIZE
from src.agent_api.observation import ObservationBuilder
from src.agent_api.observation_codec import CARD_INDEX,MINION_FIELDS
from src.effects.effect import BuffEffect
from src.engine.resolver import EffectResolver
from test_adjacent_battlecries import card,fixture


class ObservationCodecTests(unittest.TestCase):
    def test_vocabulary_covers_current_catalog_and_shape(self):
        self.assertTrue(set(CARD_REGISTRY)|set(TOKEN_DEFINITIONS)<=set(CARD_INDEX))
        self.assertEqual(CARD_INDEX["<PAD>"],0)
        self.assertEqual(CARD_INDEX["<UNK>"],1)
        env=PlayerGameEnv(GameConfig(seed=4))
        obs=env.reset()
        encoded=env.encode_observation(obs.player_id)
        self.assertEqual(len(encoded.global_features),SHAPES["global_features"][0])
        self.assertEqual((len(encoded.players),len(encoded.players[0])),SHAPES["players"])
        self.assertEqual((len(encoded.board),len(encoded.board[0]),len(encoded.board[0][0])),SHAPES["board"])
        self.assertEqual((len(encoded.hand),len(encoded.hand[0])),SHAPES["hand"])
        self.assertEqual(len(encoded.action_mask),ACTION_SPACE_SIZE)
        self.assertEqual(encoded.board[0][0],(0,)*len(MINION_FIELDS))
        self.assertEqual(encoded,env.encode_observation(obs.player_id))

    def test_hidden_opponent_changes_do_not_change_vector(self):
        state=fixture("wisp")
        state.player(1).hand.add(card("fireball",40))
        state.player(1).secrets.append(card("counterspell",41))
        state.player(1).deck.cards.append(card("wisp",42))
        mask=(False,)*ACTION_SPACE_SIZE
        codec=ObservationCodec()
        old=codec.encode(ObservationBuilder.build(state_snapshot(state),0),mask)
        state.player(1).hand.cards[0]=card("chillwind_yeti",40)
        state.player(1).secrets[0]=card("mirror_entity",41)
        state.player(1).deck.cards[0]=card("frostbolt",42)
        self.assertEqual(old,codec.encode(ObservationBuilder.build(state_snapshot(state),0),mask))

    def test_dynamic_buff_and_relative_trigger_counts(self):
        s=fixture("wisp")
        EffectResolver().resolve(s,[BuffEffect(0,"minion",10,attack=2,health=3)])
        s.player(0).board[0].trigger_ids=("wisdom_draw_0","wisdom_draw_0","wisdom_draw_1")
        codec=ObservationCodec()
        for player_id,board_index,expected_self,expected_other in ((0,0,2,1),(1,1,1,2)):
            enc=codec.encode(ObservationBuilder.build(state_snapshot(s),player_id),(False,)*ACTION_SPACE_SIZE)
            row=dict(zip(MINION_FIELDS,enc.board[board_index][0]))
            self.assertEqual((row["attack"],row["hp"]),(3,4))
            self.assertEqual(row["trigger:wisdom_draw_self"],expected_self)
            self.assertEqual(row["trigger:wisdom_draw_opponent"],expected_other)

    def test_nonacting_player_cannot_have_nonzero_mask(self):
        env=PlayerGameEnv(GameConfig(seed=1))
        obs=env.reset()
        other=env.observe(1-obs.player_id)
        self.assertFalse(any(env.encode_observation(other.player_id).action_mask))
        with self.assertRaises(ValueError):
            ObservationCodec().encode(other,(True,)*ACTION_SPACE_SIZE)
