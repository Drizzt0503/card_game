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
from src.agent_api.observation import ObservationBuilder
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

class AttackCancelSecretTests(unittest.TestCase):
    def prepare(self, secrets):
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, idx+1) for idx, name in enumerate(secrets)]
        engine = GameEngine()
        for _ in secrets:
            engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_vaporize_destroys_attacker_and_later_secret_stays_armed(self):
        state, engine = self.prepare(["vaporize", "ice_barrier"])
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 3), can_attack=True))
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.current_player.board, [])
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["ice_barrier"])
        self.assertIn("attack_cancelled", [e.event_type for e in result.events])
        self.assertNotIn("damage_dealt", [e.event_type for e in result.events])

    def test_vaporize_does_not_trigger_on_hero_attack(self):
        state, engine = self.prepare(["vaporize"])
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.opponent.hero.hp, 27)
        self.assertEqual(len(state.opponent.secrets), 1)

    def test_explosive_trap_kills_attacker_and_damages_other_enemies(self):
        state, engine = self.prepare(["explosive_trap"])
        state.current_player.board.extend(Minion.from_card(card(name, idx), can_attack=True)
                                          for name, idx in [("wisp", 3), ("chillwind_yeti", 4)])
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.hero.hp, 28)
        self.assertEqual([m.hp for m in state.current_player.board], [3])
        self.assertIn("attack_cancelled", [e.event_type for e in result.events])

    def test_explosive_trap_uses_current_spell_damage(self):
        state, engine = self.prepare(["explosive_trap"])
        state.opponent.board.append(Minion.from_card(card("kobold_geomancer", 3)))
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 4), can_attack=True))
        engine.apply_action(state, AttackAction(0, "hero"))
        self.assertEqual(state.current_player.hero.hp, 27)
        self.assertEqual(state.current_player.board[0].hp, 2)

    def test_explosive_trap_surviving_attacker_continues(self):
        state, engine = self.prepare(["explosive_trap"])
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 3), can_attack=True))
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.opponent.hero.hp, 26)
        self.assertEqual(state.current_player.board[0].hp, 3)
        self.assertNotIn("attack_cancelled", [e.event_type for e in result.events])

class MinionPlaySecretTests(unittest.TestCase):
    def prepare(self, secrets, played):
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, idx+1) for idx, name in enumerate(secrets)]
        engine = GameEngine()
        for _ in secrets:
            engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        state.current_player.hand.add(card(played, 10))
        return state, engine

    def test_snipe_uses_current_spell_damage(self):
        state, engine = self.prepare(["snipe"], "chillwind_yeti")
        state.opponent.board.append(Minion.from_card(card("kobold_geomancer", 3)))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board, [])

    def test_snipe_waits_for_battlecry_and_does_not_hit_summoned_token(self):
        state, engine = self.prepare(["snipe"], "razorfen_hunter")
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual([m.card_id for m in state.current_player.board], ["boar"])
        self.assertEqual(state.opponent.secrets, [])
        token_summon = next(i for i, e in enumerate(result.events) if e.event_type == "minion_summoned" and e.source_id != 10)
        reveal = next(i for i, e in enumerate(result.events) if e.event_type == "secret_revealed")
        self.assertLess(token_summon, reveal)

    def test_repentance_only_targets_played_minion_does_not_consume_shield(self):
        state, engine = self.prepare(["repentance"], "silvermoon_guardian")
        engine.apply_action(state, PlayCardAction(0))
        minion = state.current_player.board[0]
        self.assertEqual((minion.hp, minion.max_hp), (1, 1))
        self.assertIn("divine_shield", minion.statuses)

    def test_snipe_cancels_later_repentance_if_minion_dies(self):
        state, engine = self.prepare(["snipe", "repentance"], "wisp")
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["repentance"])

    def test_summon_spell_does_not_trigger_minion_play_secret(self):
        state, engine = self.prepare(["snipe"], "mirror_image")
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(len(state.current_player.board), 2)
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["snipe"])

class SummonSecretTests(unittest.TestCase):
    def prepare(self, secrets):
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, idx+1) for idx, name in enumerate(secrets)]
        engine = GameEngine()
        for _ in secrets:
            engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_noble_sacrifice_redirects_and_defender_retaliates(self):
        state, engine = self.prepare(["noble_sacrifice", "ice_barrier"])
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 10), can_attack=True))
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.board[0].hp, 3)
        self.assertEqual(state.current_player.board[0].attacks_made, 1)
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["ice_barrier"])
        self.assertEqual(state.opponent.board, [])
        self.assertIn("attack_redirected", [e.event_type for e in result.events])

    def test_noble_sacrifice_on_hero_attacker_damage_is_redirected(self):
        state, engine = self.prepare(["noble_sacrifice"])
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.hero.hp, 28)
        self.assertTrue(state.current_player.hero.hero_attack_used)

    def test_full_board_keeps_summon_secret_armed(self):
        for secret, attack_target in (("noble_sacrifice", "hero"), ("snake_trap", "minion:0")):
            state, engine = self.prepare([secret])
            state.opponent.board.extend(Minion.from_card(card("wisp", 10+i)) for i in range(7))
            state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 20), can_attack=True))
            engine.apply_action(state, AttackAction(0, attack_target))
            self.assertEqual([s.card_id for s in state.opponent.secrets], [secret])

    def test_snake_trap_summons_only_available_slots_and_original_target_still_hit(self):
        state, engine = self.prepare(["snake_trap"])
        state.opponent.board.extend(Minion.from_card(card("wisp", 10+i)) for i in range(6))
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 20), can_attack=True))
        engine.apply_action(state, AttackAction(0, "minion:0"))
        self.assertEqual(sum(m.card_id == "snake" for m in state.opponent.board), 1)
        self.assertNotIn(10, [m.instance_id for m in state.opponent.board])
        self.assertEqual(state.opponent.secrets, [])

    def test_snake_trap_not_triggered_by_hero_target(self):
        state, engine = self.prepare(["snake_trap"])
        state.opponent.board.append(Minion.from_card(card("wisp", 10)))
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["snake_trap"])

class CounterspellTests(unittest.TestCase):
    def fixture(self):
        state = fixture()
        state.current_player.hand.cards[:] = [card("counterspell", 1)]
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_countered_spell_spends_mana_but_no_damage_or_overload(self):
        state, engine = self.fixture()
        state.current_player.hand.add(card("lava_burst", 2))
        result = engine.apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual(state.current_player.mana, 7)
        self.assertEqual(state.current_player.overload_pending, 0)
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.opponent.secrets, [])
        self.assertIn("card_countered", [e.event_type for e in result.events])
        self.assertNotIn("damage_dealt", [e.event_type for e in result.events])

    def test_countered_secret_not_armed_and_identity_now_public(self):
        state, engine = self.fixture()
        state.current_player.hand.add(card("ice_barrier", 2))
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual(state.current_player.secrets, [])
        views = ObservationBuilder.events_for_player(tuple(event_snapshot(e) for e in result.events), 0)
        self.assertEqual(next(e.card_id for e in views if e.event_type == "card_countered"), "ice_barrier")

    def test_countered_spell_does_not_award_cast_buff_and_counts_as_play(self):
        state, engine = self.fixture()
        state.current_player.board.extend(Minion.from_card(card(name, idx))
                                          for name, idx in [("mana_wyrm", 3), ("questing_adventurer", 4)])
        state.current_player.hand.add(card("fireball", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual([m.attack for m in state.current_player.board], [1, 3])
        self.assertEqual(state.current_player.cards_played_this_turn, 1)

    def test_counterspell_does_not_block_minion_or_hero_power(self):
        from src.actions.hero_power import HeroPowerAction
        state, engine = self.fixture()
        state.current_player.hand.add(card("wisp", 2))
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, HeroPowerAction(TargetRef(TargetKind.HERO, 0)))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["counterspell"])
        self.assertEqual(state.opponent.hero.hp, 29)

class CopyResurrectSecretTests(unittest.TestCase):
    def prepare(self, name):
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, 1)]
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_mirror_entity_copies_battlecry_damaged_minion_without_repeating_battlecry(self):
        state, engine = self.prepare("mirror_entity")
        state.current_player.hand.add(card("injured_blademaster", 2))
        engine.apply_action(state, PlayCardAction(0))
        original = state.current_player.board[0]
        clone = state.opponent.board[0]
        self.assertEqual((original.hp, clone.hp), (3, 3))
        self.assertNotEqual(original.instance_id, clone.instance_id)
        self.assertEqual(clone.card_id, original.card_id)
        self.assertEqual(state.opponent.secrets, [])

    def test_mirror_entity_full_board_does_not_reveal(self):
        state, engine = self.prepare("mirror_entity")
        state.opponent.board.extend(Minion.from_card(card("wisp", i)) for i in range(10, 17))
        state.current_player.hand.add(card("wisp", 2))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["mirror_entity"])
        self.assertEqual(len(state.opponent.board), 7)

    def test_redemption_resurrects_only_one_in_simultaneous_batch_and_has_new_id(self):
        state, engine = self.prepare("redemption")
        state.opponent.board.extend(Minion.from_card(card("wisp", i)) for i in range(10, 12))
        state.current_player.hand.add(card("whirlwind", 2))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(len(state.opponent.board), 1)
        self.assertNotIn(state.opponent.board[0].instance_id, (10, 11))
        self.assertEqual(state.opponent.board[0].hp, 1)
        self.assertEqual(state.opponent.secrets, [])

    def test_redemption_does_not_trigger_on_own_turn(self):
        from src.effects.effect import DestroyEffect, SummonEffect
        from src.engine.resolver import EffectResolver
        state, engine = self.prepare("redemption")
        state.current_player_id = 0
        EffectResolver().resolve(state, [SummonEffect(0, card("wisp", 10)), DestroyEffect(0, 10)])
        self.assertEqual(state.player(0).board, [])
        self.assertEqual([s.card_id for s in state.player(0).secrets], ["redemption"])

class HeroDamageSecretTests(unittest.TestCase):
    def prepare(self, name):
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, 1)]
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_ice_block_prevents_fatal_damage_including_armor_and_grants_immunity(self):
        from src.actions.action import EndTurnAction
        state, engine = self.prepare("ice_block")
        state.opponent.hero.hp = 4
        state.opponent.hero.armor = 2
        state.current_player.hand.add(card("fireball", 2))
        state.current_player.hand.add(card("fireball", 3))
        target = TargetRef(TargetKind.HERO, 0)
        result = engine.apply_action_with_events(state, PlayCardAction(0, target))
        self.assertEqual((state.opponent.hero.hp, state.opponent.hero.armor), (4, 2))
        self.assertTrue(state.opponent.hero.ice_block_active)
        self.assertIn("damage_prevented", [e.event_type for e in result.events])
        self.assertEqual(state.opponent.secrets, [])
        engine.apply_action(state, PlayCardAction(0, target))
        self.assertEqual(state.opponent.hero.hp, 4)
        engine.apply_action(state, EndTurnAction())
        self.assertFalse(state.current_player.hero.ice_block_active)

    def test_ice_block_nonfatal_damage_does_not_trigger(self):
        state, engine = self.prepare("ice_block")
        state.opponent.hero.hp = 7
        state.current_player.hand.add(card("fireball", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual(state.opponent.hero.hp, 1)
        self.assertEqual(len(state.opponent.secrets), 1)

    def test_eye_for_an_eye_reflects_hero_damage_even_if_armor_absorbs(self):
        state, engine = self.prepare("eye_for_an_eye")
        state.opponent.hero.armor = 8
        state.current_player.hand.add(card("fireball", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.opponent.hero.armor, 2)
        self.assertEqual(state.current_player.hero.hp, 24)

    def test_eye_for_an_eye_uses_spell_damage_at_reveal(self):
        for minions, damage in ((("kobold_geomancer",), 7), (("malygos", "prophet_velen"), 22)):
            with self.subTest(minions=minions):
                state, engine = self.prepare("eye_for_an_eye")
                state.opponent.board.extend(Minion.from_card(card(name, i + 10))
                                            for i, name in enumerate(minions))
                state.current_player.hand.add(card("fireball", 2))
                engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
                self.assertEqual(state.opponent.hero.hp, 24)
                self.assertEqual(state.current_player.hero.hp, 30 - damage)

    def test_eye_for_an_eye_can_produce_mutual_lethal(self):
        state, engine = self.prepare("eye_for_an_eye")
        state.opponent.hero.hp = state.current_player.hero.hp = 6
        state.current_player.hand.add(card("fireball", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertTrue(state.game_over)
        self.assertIsNone(state.winner_id)
        self.assertEqual([p.hero.hp for p in state.players], [0, 0])

class MisdirectionTests(unittest.TestCase):
    def prepare(self, secrets):
        import random
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, i+1) for i, name in enumerate(secrets)]
        engine = GameEngine(random.Random(7))
        for _ in secrets:
            engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_misdirected_minion_hits_own_hero_and_weapon_retaliates(self):
        from src.domain.weapon import Weapon
        state, engine = self.prepare(["misdirection"])
        state.current_player.hero.weapon = Weapon("test", "Weapon", 5, 2)
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 10), can_attack=True))
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.hero.hp, 26)
        self.assertEqual(state.current_player.board, [])
        self.assertEqual(state.current_player.hero.weapon.durability, 2)
        redirect = next(e for e in result.events if e.event_type == "attack_redirected")
        self.assertEqual((redirect.target_player_id, redirect.target_id), (1, None))

    def test_hero_attack_redirects_to_only_other_minion(self):
        state, engine = self.prepare(["misdirection"])
        state.opponent.board.append(Minion.from_card(card("wisp", 10)))
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.hero.hp, 29)
        self.assertEqual(state.opponent.board, [])

    def test_hero_attack_without_other_character_does_not_reveal(self):
        state, engine = self.prepare(["misdirection"])
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.opponent.hero.hp, 27)
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["misdirection"])

    def test_later_freezing_trap_still_cancels_redirected_minion_attack(self):
        state, engine = self.prepare(["misdirection", "freezing_trap"])
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 10), can_attack=True))
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.current_player.hero.hp, 30)
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.hand.cards[0].cost, 6)
        self.assertEqual(state.opponent.secrets, [])
        self.assertIn("attack_cancelled", [e.event_type for e in result.events])

class SpellbenderTests(unittest.TestCase):
    def prepare(self, secrets):
        state = fixture()
        state.current_player.hand.cards[:] = [card(name, i+1) for i, name in enumerate(secrets)]
        engine = GameEngine()
        for _ in secrets:
            engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        return state, engine

    def test_spellbender_redirects_damage_and_original_target_survives(self):
        state, engine = self.prepare(["spellbender"])
        state.opponent.board.append(Minion.from_card(card("chillwind_yeti", 10)))
        state.current_player.hand.add(card("fireball", 2))
        result = engine.apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual([(m.card_id, m.hp) for m in state.opponent.board], [("chillwind_yeti", 5)])
        self.assertEqual(state.opponent.secrets, [])
        self.assertIn("spell_redirected", [e.event_type for e in result.events])

    def test_spellbender_can_intercept_friendly_only_buff_without_revalidating_faction(self):
        state, engine = self.prepare(["spellbender"])
        state.current_player.board.append(Minion.from_card(card("wisp", 10)))
        state.current_player.hand.add(card("rockbiter_weapon", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        self.assertEqual(state.current_player.board[0].attack, 1)
        self.assertEqual(state.opponent.board[0].attack, 4)

    def test_redirected_combo_does_not_enable_itself(self):
        state, engine = self.prepare(["spellbender"])
        state.current_player.board.append(Minion.from_card(card("wisp", 10)))
        state.current_player.hand.add(card("cold_blood", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        self.assertEqual(state.opponent.board[0].attack, 3)

    def test_counterspell_stops_spell_before_spellbender(self):
        state, engine = self.prepare(["spellbender", "counterspell"])
        state.opponent.board.append(Minion.from_card(card("chillwind_yeti", 10)))
        state.current_player.hand.add(card("fireball", 3))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["spellbender"])
        self.assertEqual(state.opponent.board[0].hp, 5)

    def test_full_board_and_hero_target_do_not_trigger_spellbender(self):
        state, engine = self.prepare(["spellbender"])
        state.opponent.board.extend(Minion.from_card(card("chillwind_yeti", i)) for i in range(10, 17))
        state.current_player.hand.add(card("fireball", 2))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["spellbender"])
        state.current_player.hand.add(card("frostbolt", 3))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        self.assertEqual([s.card_id for s in state.opponent.secrets], ["spellbender"])
