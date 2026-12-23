import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import event_snapshot, state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.rl.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(temporary_attack=3), Deck(), "MAGE", mana=10),
    ])
    state.current_player.hand.add(card("ice_barrier", 1))
    return state


class SecretTests(unittest.TestCase):
    def test_secret_identity_private_until_reveal(self):
        state = fixture()
        engine = GameEngine()
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        snap = state_snapshot(state)
        own = ObservationBuilder.build(snap, 0)
        other = ObservationBuilder.build(snap, 1)
        self.assertEqual([c.card_id for c in own.secrets], ["ice_barrier"])
        self.assertEqual(other.secrets, ())
        self.assertEqual(other.opponent.secret_count, 1)
        events = tuple(event_snapshot(e) for e in result.events)
        self.assertEqual(ObservationBuilder.events_for_player(events, 0)[0].card_id, "ice_barrier")
        hidden = ObservationBuilder.events_for_player(events, 1)[0]
        self.assertEqual(hidden.event_type, "secret_played")
        self.assertIsNone(hidden.card_id)
        self.assertIsNone(hidden.source_id)
        self.assertNotIn("寒冰護體", " ".join(result.logs))
        self.assertEqual(state.player(0).mana, 7)

    def test_hero_attack_gains_armor_before_damage_and_reveals(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        result = engine.apply_action_with_events(state, HeroAttackAction("hero"))
        self.assertEqual(state.player(0).hero.hp, 30)
        self.assertEqual(state.player(0).hero.armor, 5)
        self.assertEqual(state.player(0).secrets, [])
        kinds = [e.event_type for e in result.events]
        self.assertLess(kinds.index("secret_revealed"), kinds.index("armor_gained"))
        self.assertLess(kinds.index("armor_gained"), kinds.index("damage_dealt"))
        revealed = ObservationBuilder.events_for_player(tuple(event_snapshot(e) for e in result.events), 1)
        self.assertEqual(next(e.card_id for e in revealed if e.event_type == "secret_revealed"), "ice_barrier")

    def test_minion_attack_only_triggers_on_hero_not_other_minion(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.player(0).board.append(Minion.from_card(card("wisp", 3)))
        state.player(1).board.extend(Minion.from_card(card("chillwind_yeti", i), can_attack=True)
                                    for i in (4, 5))
        state.current_player_id = 1
        engine.apply_action(state, AttackAction(0, "minion:0"))
        self.assertEqual(len(state.player(0).secrets), 1)
        engine.apply_action(state, AttackAction(1, "hero"))
        self.assertEqual(state.player(0).hero.hp, 30)
        self.assertEqual(state.player(0).hero.armor, 4)
        self.assertEqual(state.player(0).secrets, [])

    def test_damage_spell_does_not_trigger_ice_barrier(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        state.current_player.hand.add(card("fireball", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual(state.player(0).hero.hp, 24)
        self.assertEqual(len(state.player(0).secrets), 1)

    def test_duplicate_and_full_secret_zone_reject_without_consuming_mana(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player.hand.add(card("ice_barrier", 2))
        self.assertNotIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        self.assertEqual(state.current_player.mana, 7)
        # Synthetic full zone: test capacity independently of duplicate handling.
        state.current_player.secrets[:] = [card("wisp", n) for n in range(10, 15)]
        self.assertFalse(engine.validate_action(state, PlayCardAction(0)).is_legal)
        self.assertEqual(state.current_player.mana, 7)
