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
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=1),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    player = state.current_player
    player.hand.add(CardInstance(1, CARD_REGISTRY["rockbiter_weapon"]))
    player.board.append(Minion.from_card(CardInstance(2, CARD_REGISTRY["bloodfen_raptor"])))
    state.opponent.board.append(Minion.from_card(CardInstance(3, CARD_REGISTRY["bloodfen_raptor"])))
    return state


class RockbiterTests(unittest.TestCase):
    def test_only_friendly_characters_are_legal(self):
        state = fixture()
        actions = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual(set(a for a in actions if isinstance(a, PlayCardAction)), {
            PlayCardAction(0, TargetRef(TargetKind.HERO, 0)),
            PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)),
        })

    def test_both_friendly_targets_receive_temporary_attack(self):
        for target in (TargetRef(TargetKind.HERO, 0), TargetRef(TargetKind.MINION, 0, 2)):
            with self.subTest(target=target):
                state = fixture()
                engine = GameEngine()
                engine.apply_action(state, PlayCardAction(0, target))
                player = state.current_player
                self.assertEqual(player.mana, 0)
                self.assertEqual(player.hero.attack, 3 if target.kind == TargetKind.HERO else 0)
                self.assertEqual(player.board[0].attack, 6 if target.kind == TargetKind.MINION else 3)
                engine.apply_action(state, EndTurnAction())
                self.assertEqual(player.hero.attack, 0)
                self.assertEqual(player.board[0].attack, 3)


if __name__ == "__main__":
    unittest.main()
