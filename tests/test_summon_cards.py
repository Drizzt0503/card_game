import unittest

from src.actions.action import PlayCardAction
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.effects.effect import SummonEffect
from src.engine.resolver import EffectResolver
from test_adjacent_battlecries import card, fixture


class SummonCardsTests(unittest.TestCase):
    def test_battlecry_position(self):
        for name, token in (("silver_hand_knight", "squire"), ("razorfen_hunter", "boar"),
                            ("murloc_tidehunter", "murloc_raider"), ("dragonling_mechanic", "mechanical_dragonling")):
            state = fixture(name)
            GameEngine().apply_action(state, PlayCardAction(0, position=1))
            self.assertEqual([m.card_id for m in state.current_player.board], ["wisp", name, token, "wisp"])

    def test_onyxia_fills_alternating_sides(self):
        state = fixture("onyxia")
        GameEngine().apply_action(state, PlayCardAction(0, position=1))
        self.assertEqual([m.card_id for m in state.current_player.board],
                         ["wisp", "whelp", "whelp", "onyxia", "whelp", "whelp", "wisp"])

    def test_leeroy_enemy_board_and_charge(self):
        state = fixture("leeroy_jenkins")
        EffectResolver().resolve(state, [SummonEffect(1, card("wisp", 20+i)) for i in range(6)])
        GameEngine().apply_action(state, PlayCardAction(0, position=1))
        self.assertTrue(state.player(0).board[1].can_attack)
        self.assertEqual(len(state.player(1).board), 7)
        self.assertEqual(state.player(1).board[-1].card_id, "whelp")

    def test_cenarius_both_choices(self):
        state = fixture("cenarius")
        GameEngine().apply_action(state, PlayCardAction(0, position=1, choice_index=0))
        self.assertEqual([(m.attack, m.hp) for m in state.player(0).board], [(3, 3), (5, 8), (3, 3)])
        state = fixture("cenarius")
        GameEngine().apply_action(state, PlayCardAction(0, position=1, choice_index=1))
        self.assertEqual([m.card_id for m in state.player(0).board], ["wisp", "taunt_treant", "cenarius", "taunt_treant", "wisp"])
        self.assertTrue(all("taunt" in m.statuses for m in state.player(0).board if m.card_id == "taunt_treant"))

    def test_hounds_requirement_and_cap(self):
        state = fixture("unleash_the_hounds")
        action = PlayCardAction(0)
        self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        with self.assertRaises(InvalidAction):
            GameEngine().apply_action(state, action)
        EffectResolver().resolve(state, [SummonEffect(1, card("wisp", 20+i)) for i in range(7)])
        GameEngine().apply_action(state, action)
        self.assertEqual(len(state.player(0).board), 7)
        self.assertTrue(all(m.can_attack for m in state.player(0).board[2:]))
