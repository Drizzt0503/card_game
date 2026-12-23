import random
import unittest

from src.actions.action import EndTurnAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", i) for i in range(50, 55)]), "SHAMAN"),
        PlayerState(1, "B", Hero(), Deck([card("wisp", i) for i in range(60, 65)]), "MAGE"),
    ])


class TurnListenerTests(unittest.TestCase):
    def test_mana_tide_draws_on_owners_end_turn_only(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("mana_tide_totem", 1)),
                                         SummonEffect(1, card("mana_tide_totem", 2))])
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual([len(p.hand) for p in state.players], [1, 1])  # other player normal turn draw

    def test_gruul_grows_on_both_turn_ends(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("gruul", 1))])
        engine = GameEngine()
        for expected in (8, 9):
            engine.apply_action(state, EndTurnAction())
            minion = state.player(0).board[0]
            self.assertEqual((minion.attack, minion.hp), (expected, expected))

    def test_hogger_summons_taunt_only_when_room(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("hogger", 1))])
        GameEngine().apply_action(state, EndTurnAction())
        gnoll = state.player(0).board[1]
        self.assertEqual((gnoll.card_id, gnoll.attack, gnoll.hp), ("gnoll", 2, 2))
        self.assertIn("taunt", gnoll.statuses)
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("hogger", 1))] +
                                 [SummonEffect(0, card("wisp", i)) for i in range(10, 16)])
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual(len(state.player(0).board), 7)
        self.assertNotIn("gnoll", [m.card_id for m in state.player(0).board])

    def test_priestess_and_swordsmith_never_buff_themselves(self):
        for name, stats in (("young_priestess", (1, 2)), ("master_swordsmith", (2, 1))):
            state = fixture()
            EffectResolver().resolve(state, [SummonEffect(0, card(name, 1)),
                                             SummonEffect(0, card("wisp", 2))])
            GameEngine(random.Random(1)).apply_action(state, EndTurnAction())
            self.assertEqual((state.player(0).board[1].attack, state.player(0).board[1].hp), stats)

class StartTurnListenerTests(unittest.TestCase):
    def test_nat_pagle_seeded_extra_draw_before_normal_draw(self):
        for seed, expected in ((7, 2), (2, 1)):
            state = fixture()
            EffectResolver().resolve(state, [SummonEffect(0, card("nat_pagle", 1))])
            state.current_player_id = 1
            GameEngine(random.Random(seed)).apply_action(state, EndTurnAction())
            self.assertEqual(len(state.player(0).hand), expected)

    def test_doomsayer_deathrattle_token_survives_and_cannot_attack_this_turn(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("doomsayer", 1)),
                                         SummonEffect(0, card("harvest_golem", 2)),
                                         SummonEffect(1, card("wisp", 3))])
        state.current_player_id = 1
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual([m.card_id for m in state.player(0).board], ["damaged_golem"])
        self.assertTrue(state.player(0).board[0].summoning_sick)
        self.assertFalse(state.player(0).board[0].can_attack)
        self.assertEqual(state.player(1).board, [])

    def test_lightwell_targets_damaged_friendly_hero(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("lightwell", 1))])
        state.player(0).hero.hp = 24
        state.player(1).hero.hp = 20
        state.current_player_id = 1
        GameEngine(random.Random(1)).apply_action(state, EndTurnAction())
        self.assertEqual(state.player(0).hero.hp, 27)
        self.assertEqual(state.player(1).hero.hp, 20)

    def test_demolisher_lethal_before_normal_turn_draw(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("demolisher", 1))])
        state.player(1).hero.hp = 2
        state.current_player_id = 1
        GameEngine(random.Random(1)).apply_action(state, EndTurnAction())
        self.assertTrue(state.game_over)
        self.assertEqual(state.winner_id, 0)
        self.assertEqual(len(state.player(0).hand), 0)

class EndTurnDamageTests(unittest.TestCase):
    def test_ragnaros_cannot_attack_but_deals_damage_and_silence_allows_attack(self):
        from src.actions.action import AttackAction
        from src.engine.legal_actions import LegalActionGenerator
        from src.effects.silence import SilenceEffect
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("ragnaros_the_firelord", 1))])
        state.current_player_id = 1
        engine = GameEngine(random.Random(7))
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.player(1).hero.hp, 22)
        engine.apply_action(state, EndTurnAction())
        resolver.resolve(state, [SilenceEffect(0, 1)])
        self.assertIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_barons_damage_is_nonspell_and_excludes_self(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("baron_geddon", 1)),
                                         SummonEffect(0, card("kobold_geomancer", 2)),
                                         SummonEffect(1, card("chillwind_yeti", 3))])
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual(state.player(0).board[0].hp, 5)
        self.assertEqual(len(state.player(0).board), 1)
        self.assertEqual(state.player(1).board[0].hp, 3)
        self.assertEqual([p.hero.hp for p in state.players], [28, 28])

    def test_imp_master_summons_after_lethal_self_damage_frees_slot(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("imp_master", 1))] +
                                 [SummonEffect(0, card("wisp", i)) for i in range(10, 16)])
        state.player(0).board[0].hp = 1
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual(len(state.player(0).board), 7)
        self.assertEqual(state.player(0).board[-1].card_id, "imp")
        self.assertNotIn("imp_master", [m.card_id for m in state.player(0).board])
