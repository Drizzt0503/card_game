import json
import unittest
from dataclasses import asdict
from pathlib import Path

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator


def fixture(name, count):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    own = state.current_player
    own.board.extend(Minion.from_card(CardInstance(i+10, CARD_REGISTRY["chillwind_yeti"]))
                     for i in range(count))
    own.hand.add(CardInstance(1, CARD_REGISTRY[name]))
    return state


class SummonSpellCapacityTests(unittest.TestCase):
    def test_pure_summon_spells_not_playable_with_full_board(self):
        for name in ("mirror_image", "animal_companion", "feral_spirit"):
            with self.subTest(card=name):
                state = fixture(name, 7)
                action = PlayCardAction(0)
                self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))
                with self.assertRaises(InvalidAction):
                    GameEngine().apply_action(state, action)
                self.assertEqual((state.current_player.mana, len(state.current_player.hand)), (10, 1))
                self.assertEqual(state.current_player.overload_pending, 0)

    def test_single_free_slot_allows_partial_summon_and_overload(self):
        for name, overload in (("mirror_image", 0), ("animal_companion", 0), ("feral_spirit", 2)):
            state = fixture(name, 6)
            result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
            self.assertEqual(len(state.current_player.board), 7)
            self.assertEqual(state.current_player.overload_pending, overload)
            self.assertEqual([e.event_type for e in result.events].count("minion_summoned"), 1)

    def test_json_tokens_match_runtime_including_generated_spell(self):
        path = Path(__file__).resolve().parents[1] / "data" / "tokens.json"
        rows = {row["card_id"]: row for row in json.loads(path.read_text(encoding="utf-8"))}
        self.assertEqual(set(rows), set(TOKEN_DEFINITIONS))
        for card_id, card in TOKEN_DEFINITIONS.items():
            for field, expected in asdict(card).items():
                value = rows[card_id].get(field, 0 if field in {"overload", "durability"} else [] if field == "choice_modes" else None)
                self.assertEqual(value, list(expected) if isinstance(expected, tuple) else expected,
                                 f"{card_id}: {field}")
