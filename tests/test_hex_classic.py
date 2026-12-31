import json
from pathlib import Path
import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import BuffEffect
from src.engine.game_engine import GameEngine
from src.targeting.target import TargetKind, TargetRef


class HexClassicTests(unittest.TestCase):
    def test_hex_three_mana_and_0_1_taunt_beast(self):
        state = GameState([
            PlayerState(0, "Shaman", Hero(), Deck(), "SHAMAN", mana=3),
            PlayerState(1, "Enemy", Hero(), Deck(), "MAGE"),
        ])
        player, opponent = state.players
        player.hand.add(CardInstance(1, CARD_REGISTRY["hex"]))
        player.board.append(Minion.from_card(CardInstance(10, CARD_REGISTRY["bloodfen_raptor"]), can_attack=True))
        target = Minion.from_card(CardInstance(20, CARD_REGISTRY["chillwind_yeti"]))
        opponent.board.append(target)
        BuffEffect(1, "minion", 20, attack=3, health=2, status="divine_shield").apply(state)
        engine = GameEngine()
        action = PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 20))
        self.assertTrue(engine.validate_action(state, action).is_legal)
        result = engine.apply_action_with_events(state, action)
        frog = opponent.board[0]
        self.assertEqual(player.mana, 0)
        self.assertEqual((frog.card_id, frog.instance_id, frog.attack, frog.hp, frog.max_hp), ("frog", 20, 0, 1, 1))
        self.assertEqual(frog.tribe, "BEAST")
        self.assertEqual(frog.statuses, {"taunt"})
        self.assertNotIn("minion_died", [e.event_type for e in result.events])
        self.assertFalse(engine.validate_action(state, AttackAction(0, "hero")).is_legal)
        self.assertTrue(engine.validate_action(state, AttackAction(0, "minion:0")).is_legal)

    def test_data_and_runtime_definitions_agree(self):
        root = Path(__file__).resolve().parents[1]
        cards = {c["card_id"]: c for c in json.loads((root / "data/cards.json").read_text(encoding="utf-8"))}
        tokens = {c["card_id"]: c for c in json.loads((root / "data/tokens.json").read_text(encoding="utf-8"))}
        self.assertEqual(cards["hex"]["cost"], CARD_REGISTRY["hex"].cost)
        self.assertEqual(tokens["frog"]["initial_statuses"], list(TOKEN_DEFINITIONS["frog"].initial_statuses))
        self.assertEqual(tokens["frog"]["tribe"], TOKEN_DEFINITIONS["frog"].tribe)


if __name__ == "__main__":
    unittest.main()
