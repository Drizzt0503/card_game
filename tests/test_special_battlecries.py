import unittest

from src.actions.action import PlayCardAction
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef
from test_adjacent_battlecries import card, fixture


class SpecialBattlecryTests(unittest.TestCase):
    def test_alchemist_swaps_current_stats_and_kills_zero_attack(self):
        state = fixture("crazed_alchemist", "chillwind_yeti", "shieldbearer")
        state.player(0).board[0].hp = 2
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual((state.player(0).board[0].attack, state.player(0).board[0].hp), (2, 4))
        state = fixture("crazed_alchemist", "shieldbearer")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertNotIn("shieldbearer", [m.card_id for m in state.player(0).board])

    def test_mct_requires_four_and_can_steal_stealth(self):
        for n in (3, 4):
            state = fixture("mind_control_tech")
            EffectResolver().resolve(state, [SummonEffect(1, card("worgen_infiltrator", 20+i)) for i in range(n)])
            GameEngine().apply_action(state, PlayCardAction(0))
            self.assertEqual(len(state.player(1).board), 3)
            self.assertEqual(len(state.player(0).board), 3 + (n==4))

    def test_seer_buffs_both_boards_except_self(self):
        state = fixture("coldlight_seer", "murloc_tidehunter")
        EffectResolver().resolve(state, [SummonEffect(1, card("murloc_tidehunter", 20))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.hp for m in state.player(0).board], [3, 1, 3])
        self.assertEqual(state.player(1).board[0].hp, 3)

    def test_alexstrasza_only_heroes_and_preserves_armor(self):
        state = fixture("alexstrasza")
        state.player(1).hero.armor = 8
        actions = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertTrue(actions)
        self.assertTrue(all(a.target.kind == TargetKind.HERO for a in actions))
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual((state.player(1).hero.hp,state.player(1).hero.armor), (15,8))

    def test_blood_knight_removes_both_sides_shields(self):
        state = fixture("blood_knight", "argent_squire")
        EffectResolver().resolve(state, [SummonEffect(1, card("argent_squire", 20))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.player(0).board[-1].attack, state.player(0).board[-1].hp), (9,9))
        self.assertFalse(any("divine_shield" in m.statuses for p in state.players for m in p.board))

    def test_taskmaster_nonspell_damage_then_buff(self):
        state = fixture("cruel_taskmaster", "chillwind_yeti", "kobold_geomancer")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION,0,10)))
        self.assertEqual((state.player(0).board[0].attack,state.player(0).board[0].hp), (6,4))

    def test_deathwing_death_batch_discard_then_deathrattle(self):
        state = fixture("deathwing", "harvest_golem")
        state.player(0).hand.add(card("wisp",30))
        EffectResolver().resolve(state, [SummonEffect(1, card("wisp", 20))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.card_id for m in state.player(0).board], ["damaged_golem","deathwing"])
        self.assertEqual(len(state.player(0).hand),0)
        self.assertEqual(len(state.player(1).board),0)
