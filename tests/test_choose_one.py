import copy
import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.agent_api.action_codec import ActionCodec, MODE_PLAY_START, PLAY_START
from src.agent_api.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", 20)]), "DRUID", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(card(name, 1))
    return state


class ChooseOneTests(unittest.TestCase):
    def test_wrath_modes_apply_correct_damage_and_draw(self):
        for mode, damage, drawn in ((0, 3, 0), (1, 1, 1)):
            state = fixture("wrath")
            state.opponent.board.append(Minion.from_card(card("chillwind_yeti", 3)))
            state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 4)))
            result = GameEngine().apply_action_with_events(
                state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 3), choice_index=mode))
            self.assertEqual(state.opponent.board[0].hp, 5-damage-1)
            self.assertEqual(len(state.current_player.hand), drawn)
            event = next(e for e in result.events if e.event_type == "card_played")
            self.assertEqual(event.data["choice_index"], mode)

    def test_mark_of_nature_modes_buff_distinct_stats(self):
        for mode, stats in ((0, (8, 5, False)), (1, (4, 9, True))):
            state = fixture("mark_of_nature")
            target = Minion.from_card(card("chillwind_yeti", 2))
            state.current_player.board.append(target)
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2), choice_index=mode))
            self.assertEqual((target.attack, target.hp, "taunt" in target.statuses), stats)

    def test_starfall_mode_specific_targets_and_codec_round_trip(self):
        state = fixture("starfall")
        state.opponent.board.append(Minion.from_card(card("chillwind_yeti", 2)))
        obs = ObservationBuilder.build(state_snapshot(state), 0)
        self.assertEqual(len(obs.hand[0].choice_modes), 2)
        codec = ActionCodec()
        actions = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertEqual(actions, [PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2), choice_index=0),
                                   PlayCardAction(0, choice_index=1)])
        ids = codec.legal_ids(actions, obs)
        self.assertTrue(all(i >= MODE_PLAY_START for i in ids))
        self.assertEqual({codec.decode(i, obs) for i in ids}, set(actions))
        self.assertEqual(codec.encode(PlayCardAction(0), obs), PLAY_START)  # old ID semantics
        GameEngine().apply_action(state, actions[1])
        self.assertEqual(state.opponent.board[0].hp, 3)

    def test_invalid_mode_or_target_rejected_without_mutation(self):
        state = fixture("wrath")
        engine = GameEngine()
        before = copy.deepcopy(state)
        for action in (PlayCardAction(0), PlayCardAction(0, choice_index=True),
                       PlayCardAction(0, choice_index=2),
                       PlayCardAction(0, TargetRef(TargetKind.HERO, 1), choice_index=0)):
            self.assertFalse(engine.validate_action(state, action).is_legal)
        self.assertEqual(state, before)
        self.assertFalse(any(isinstance(a, PlayCardAction) for a in LegalActionGenerator().get_legal_actions(state, 0)))

    def test_starfall_untargeted_mode_legal_with_empty_board(self):
        state = fixture("starfall")
        self.assertEqual([a for a in LegalActionGenerator().get_legal_actions(state, 0)
                          if isinstance(a, PlayCardAction)], [PlayCardAction(0, choice_index=1)])

class ResourceChooseOneTests(unittest.TestCase):
    def test_power_of_wild_full_board_only_allows_buff_mode(self):
        state = fixture("power_of_the_wild")
        state.current_player.board.extend(Minion.from_card(card("wisp", i)) for i in range(10, 17))
        state.opponent.board.append(Minion.from_card(card("wisp", 30)))
        actions = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertEqual(actions, [PlayCardAction(0, choice_index=0)])
        GameEngine().apply_action(state, actions[0])
        self.assertEqual([(m.attack, m.hp) for m in state.current_player.board], [(2, 2)]*7)
        self.assertEqual(state.opponent.board[0].attack, 1)

    def test_power_of_wild_panther(self):
        state = fixture("power_of_the_wild")
        GameEngine().apply_action(state, PlayCardAction(0, choice_index=1))
        token = state.current_player.board[0]
        self.assertEqual((token.card_id, token.attack, token.hp, token.tribe), ("panther", 3, 2, "BEAST"))

    def test_nourish_fills_only_new_crystals_under_cap(self):
        for initial, expected in ((5, (7, 2)), (9, (10, 5)), (10, (10, 5))):
            state = fixture("nourish")
            state.current_player.max_mana = initial
            state.current_player.mana = initial
            GameEngine().apply_action(state, PlayCardAction(0, choice_index=0))
            self.assertEqual((state.current_player.max_mana, state.current_player.mana), expected)

    def test_nourish_draw_three_separate_from_mana_gain(self):
        state = fixture("nourish")
        state.current_player.max_mana = 10
        state.current_player.deck.cards.extend([card("wisp", 21), card("wisp", 22)])
        GameEngine().apply_action(state, PlayCardAction(0, choice_index=1))
        self.assertEqual(len(state.current_player.hand), 3)
        self.assertEqual(state.current_player.mana, 5)

class MinionChooseOneTests(unittest.TestCase):
    def test_ancient_of_war_modes_and_placement_codec(self):
        for mode, stats in ((0, (10, 5, False)), (1, (5, 10, True))):
            state = fixture("ancient_of_war")
            state.current_player.board.append(Minion.from_card(card("wisp", 3)))
            action = PlayCardAction(0, position=0, choice_index=mode)
            obs = ObservationBuilder.build(state_snapshot(state), 0)
            codec = ActionCodec()
            self.assertEqual(codec.decode(codec.encode(action, obs), obs), action)
            GameEngine().apply_action(state, action)
            ancient = state.current_player.board[0]
            self.assertEqual((ancient.attack, ancient.hp, "taunt" in ancient.statuses), stats)

    def test_keeper_can_use_silence_mode_without_legal_target(self):
        state = fixture("keeper_of_the_grove")
        action = PlayCardAction(0, choice_index=1)
        self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        GameEngine().apply_action(state, action)
        self.assertEqual(state.current_player.board[0].card_id, "keeper_of_the_grove")

    def test_keeper_damage_mode_no_spell_bonus(self):
        state = fixture("keeper_of_the_grove")
        state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 3)))
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1), choice_index=0))
        self.assertEqual(state.opponent.hero.hp, 28)

    def test_keeper_silence_mode_removes_taunt(self):
        state = fixture("keeper_of_the_grove")
        state.opponent.board.append(Minion.from_card(card("senjin_shieldmasta", 2)))
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2), choice_index=1))
        self.assertNotIn("taunt", state.opponent.board[0].statuses)

    def test_ancient_of_lore_draw_or_heal(self):
        for mode in (0, 1):
            state = fixture("ancient_of_lore")
            state.current_player.deck.cards.append(card("wisp", 21))
            state.current_player.hero.hp = 20
            target = TargetRef(TargetKind.HERO, 0) if mode else None
            GameEngine().apply_action(state, PlayCardAction(0, target, choice_index=mode))
            self.assertEqual(len(state.current_player.hand), 0 if mode else 2)
            self.assertEqual(state.current_player.hero.hp, 25 if mode else 20)
