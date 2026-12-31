import unittest

from src.actions.action import PlayCardAction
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
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    for player in state.players:
        player.board.append(Minion.from_card(CardInstance(10+player.player_id, CARD_REGISTRY["boulderfist_ogre"])))
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[card_id]))
    return state


class ClassicDamageTargetsTests(unittest.TestCase):
    def test_unrestricted_damage_spells_and_battlecry(self):
        cards = {"arcane_shot": 2, "holy_smite": 2, "hammer_of_wrath": 3,
                 "lightning_bolt": 3, "drain_life": 2, "holy_fire": 5,
                 "shiv": 1, "stormpike_commando": 2}
        for card_id, amount in cards.items():
            with self.subTest(card=card_id):
                state = fixture(card_id)
                legal = LegalActionGenerator().get_legal_actions(state, 0)
                targets = [TargetRef(TargetKind.HERO, x) for x in (0, 1)] + [
                    TargetRef(TargetKind.MINION, x, 10+x) for x in (0, 1)]
                self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)}, set(targets))
                result = GameEngine().apply_action_with_events(state, PlayCardAction(0, targets[2]))
                self.assertEqual(state.current_player.board[0].hp, 7 - amount)
                self.assertEqual(next(e for e in result.events if e.event_type == "damage_dealt").amount, amount)

    def test_shadow_bolt_can_target_either_side_minion_not_hero(self):
        state = fixture("shadow_bolt")
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)}, {
            TargetRef(TargetKind.MINION, 0, 10), TargetRef(TargetKind.MINION, 1, 11)})
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual(state.current_player.board[0].hp, 3)

    def test_stealth_and_enemy_only_damage_remain_restricted(self):
        state = fixture("arcane_shot")
        state.opponent.board[0].statuses.add("stealth")
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertNotIn(PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 11)), legal)
        state = fixture("frost_shock")
        self.assertNotIn(PlayCardAction(0, TargetRef(TargetKind.HERO, 0)),
                         LegalActionGenerator().get_legal_actions(state, 0))
