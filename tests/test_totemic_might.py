import json
from pathlib import Path
import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS, make_token
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.heroes.hero_powers import BASIC_TOTEMS


class TotemicMightTests(unittest.TestCase):
    def test_only_friendly_totems_gain_health_and_costs_zero(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=0),
            PlayerState(1, "B", Hero(), Deck(), "SHAMAN"),
        ])
        player = state.current_player
        player.hand.add(CardInstance(1, CARD_REGISTRY["totemic_might"]))
        player.board.extend(Minion.from_card(make_token(card_id, 10+i)) for i, card_id in enumerate(BASIC_TOTEMS))
        player.board.append(Minion.from_card(CardInstance(20, CARD_REGISTRY["flametongue_totem"])))
        player.board.append(Minion.from_card(CardInstance(21, CARD_REGISTRY["bloodfen_raptor"])))
        state.opponent.board.append(Minion.from_card(make_token("healing_totem", 22)))
        before = [m.hp for m in player.board]
        enemy_hp = state.opponent.board[0].hp
        engine = GameEngine()
        action = PlayCardAction(0)
        self.assertTrue(engine.validate_action(state, action).is_legal)
        engine.apply_action(state, action)
        self.assertEqual(player.mana, 0)
        self.assertEqual([m.hp for m in player.board], [hp+2 for hp in before[:5]]+[before[-1]])
        self.assertEqual(state.opponent.board[0].hp, enemy_hp)

    def test_totem_metadata_matches_json(self):
        root = Path(__file__).resolve().parents[1]
        cards = {c["card_id"]: c for c in json.loads((root/"data/cards.json").read_text(encoding="utf-8"))}
        tokens = {c["card_id"]: c for c in json.loads((root/"data/tokens.json").read_text(encoding="utf-8"))}
        self.assertEqual(cards["totemic_might"]["cost"], 0)
        self.assertEqual(cards["flametongue_totem"]["tribe"], "TOTEM")
        for card_id in BASIC_TOTEMS:
            self.assertEqual(tokens[card_id]["tribe"], TOKEN_DEFINITIONS[card_id].tribe)
            self.assertEqual(TOKEN_DEFINITIONS[card_id].tribe, "TOTEM")


if __name__ == "__main__":
    unittest.main()
