import random
import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "WARLOCK"),
    ])
    state.current_player.hand.add(card("blood_imp", 1))
    return state


class BloodImpTests(unittest.TestCase):
    def test_end_turn_buffs_one_other_friendly_minion_and_persists(self):
        state = fixture()
        engine = GameEngine(random.Random(7))
        own = state.current_player
        targets = [Minion.from_card(card("chillwind_yeti", i)) for i in (10, 11)]
        own.board.extend(targets)
        enemy = Minion.from_card(card("chillwind_yeti", 20))
        state.opponent.board.append(enemy)
        engine.apply_action(state, PlayCardAction(0))
        imp = own.board[-1]
        self.assertIn("stealth", imp.statuses)
        self.assertEqual(imp.tribe, "DEMON")
        self.assertEqual([m.hp for m in targets], [5, 5])
        events = engine.apply_action_with_events(state, EndTurnAction()).events
        buff = next(e for e in events if e.event_type == "buffed")
        self.assertEqual((buff.source_id, buff.amount), (1, 1))
        self.assertIn(buff.target_id, (10, 11))
        self.assertEqual(sum(m.hp for m in targets), 11)
        self.assertEqual(enemy.hp, 5)
        self.assertEqual(imp.hp, 1)
        own.board.remove(imp)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(sum(m.max_hp for m in targets), 11)

    def test_no_other_minion_does_not_consume_randomness_or_buff_self(self):
        state = fixture()
        engine = GameEngine(random.Random(7))
        engine.apply_action(state, PlayCardAction(0))
        before = engine.rng.getstate()
        events = engine.apply_action_with_events(state, EndTurnAction()).events
        self.assertNotIn("buffed", [e.event_type for e in events])
        self.assertEqual(engine.rng.getstate(), before)
        self.assertEqual(state.player(0).board[0].hp, 1)

    def test_only_current_player_end_turn_trigger_fires(self):
        state = fixture()
        state.opponent.board.append(Minion.from_card(card("blood_imp", 21)))
        state.opponent.board.append(Minion.from_card(card("chillwind_yeti", 22)))
        engine = GameEngine(random.Random(9))
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.player(1).board[1].hp, 5)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.player(1).board[1].hp, 6)
