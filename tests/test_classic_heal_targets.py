import unittest

from src.actions.action import PlayCardAction
from src.ai_agent.rule_based.rule_based_agent import RuleBasedAgent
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


def fixture(card_id):
    state = GameState([
        PlayerState(0, "A", Hero(hp=20), Deck(), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(hp=15), Deck(), "PRIEST"),
    ])
    for player in state.players:
        minion = Minion.from_card(CardInstance(10+player.player_id, CARD_REGISTRY["chillwind_yeti"]))
        minion.hp = 2
        player.board.append(minion)
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[card_id]))
    return state


class ClassicHealTargetsTests(unittest.TestCase):
    def test_any_character_heals_and_ai_prefers_friendly(self):
        for name, amount in (("healing_touch", 8), ("holy_light", 6), ("voodoo_doctor", 2)):
            with self.subTest(card=name):
                state = fixture(name)
                legal = LegalActionGenerator().get_legal_actions(state, 0)
                targets = {TargetRef(TargetKind.HERO, x) for x in (0, 1)} | {
                    TargetRef(TargetKind.MINION, x, 10+x) for x in (0, 1)}
                self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)}, targets)
                self.assertEqual(RuleBasedAgent().choose_action(state).target.player_id, 0)
                GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
                self.assertEqual(state.opponent.hero.hp, 15 + amount)

    def test_ancestral_healing_can_heal_either_side_minion_and_give_taunt(self):
        state = fixture("ancestral_healing")
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)}, {
            TargetRef(TargetKind.MINION, 0, 10), TargetRef(TargetKind.MINION, 1, 11)})
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 11)))
        target = state.opponent.board[0]
        self.assertEqual(target.hp, target.max_hp)
        self.assertIn("taunt", target.statuses)
