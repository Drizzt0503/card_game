import random
import unittest

from src.actions.action import PlayCardAction, EndTurnAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.classic_battlecries import CLASSIC_BATTLECRY_CARDS
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(hp=20), Deck([card("wisp", 100)]), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    own = Minion.from_card(card("chillwind_yeti", 11), can_attack=True)
    own.hp = 1
    state.current_player.board.append(own)
    enemy = Minion.from_card(card("chillwind_yeti", 21))
    state.opponent.board.append(enemy)
    state.current_player.hand.cards.extend([card(name, 1), card("wisp", 2), card("wisp", 3)])
    return state


class ClassicBattlecryCardsTests(unittest.TestCase):
    def test_direct_battlecry_damage_not_spell_damage_and_self_damage(self):
        for name, expected in (("fire_elemental", 3), ("pit_lord", 5), ("flame_imp", 3),
                               ("injured_blademaster", 4)):
            with self.subTest(card=name):
                state = fixture(name)
                state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 12)))
                target = TargetRef(TargetKind.HERO, 1) if name == "fire_elemental" else None
                result = GameEngine().apply_action_with_events(state, PlayCardAction(0, target))
                damage = next(e for e in result.events if e.event_type == "damage_dealt")
                self.assertEqual((damage.amount, damage.source_id), (expected, 1))
                if name == "injured_blademaster":
                    self.assertEqual(state.current_player.board[-1].hp, 3)

    def test_targeted_battlecries_apply_expected_effect(self):
        for name, kind, owner, entity in (
            ("earthen_ring_farseer", TargetKind.MINION, 0, 11),
            ("abusive_sergeant", TargetKind.MINION, 0, 11),
            ("dark_iron_dwarf", TargetKind.MINION, 0, 11),
            ("argent_protector", TargetKind.MINION, 0, 11),
            ("aldor_peacekeeper", TargetKind.MINION, 1, 21),
            ("frost_elemental", TargetKind.HERO, 1, None),
            ("windspeaker", TargetKind.MINION, 0, 11),
            ("temple_enforcer", TargetKind.MINION, 0, 11),
            ("master_of_disguise", TargetKind.MINION, 0, 11),
        ):
            with self.subTest(card=name):
                state = fixture(name)
                engine = GameEngine()
                engine.apply_action(state, PlayCardAction(0, TargetRef(kind, owner, entity)))
                own = state.current_player.board[0]
                if name == "earthen_ring_farseer":
                    self.assertEqual(own.hp, 4)
                elif name in {"abusive_sergeant", "dark_iron_dwarf"}:
                    self.assertEqual(own.attack, 6)
                    engine.apply_action(state, EndTurnAction())
                    self.assertEqual(own.attack, 4)
                elif name == "argent_protector":
                    self.assertIn("divine_shield", own.statuses)
                elif name == "aldor_peacekeeper":
                    self.assertEqual(state.opponent.board[0].attack, 1)
                elif name == "frost_elemental":
                    self.assertIn("frozen", state.opponent.hero.statuses)
                elif name == "windspeaker":
                    self.assertEqual(own.attacks_remaining, 2)
                elif name == "temple_enforcer":
                    self.assertEqual((own.hp, own.max_hp), (4, 8))
                elif name == "master_of_disguise":
                    self.assertIn("stealth", own.statuses)

    def test_draw_discard_and_hero_heal(self):
        for name in ("azure_drake", "felstalker", "doomguard", "priestess_of_elune"):
            with self.subTest(card=name):
                state = fixture(name)
                GameEngine(random.Random(4)).apply_action(state, PlayCardAction(0))
                own = state.current_player
                if name == "azure_drake":
                    self.assertEqual(len(own.hand), 3)
                    self.assertEqual(own.board[-1].spell_power, 1)
                elif name == "felstalker":
                    self.assertEqual(len(own.hand), 1)
                elif name == "doomguard":
                    self.assertEqual(len(own.hand), 0)
                    self.assertTrue(own.board[-1].can_attack)
                else:
                    self.assertEqual(own.hero.hp, 24)

    def test_all_new_cards_have_exercised_effects(self):
        self.assertEqual(len(CLASSIC_BATTLECRY_CARDS), 17)
