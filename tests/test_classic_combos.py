"""Executable 2014 deck-archetype sequences, through the same legal RL codec."""
import random
import unittest

from src.actions.action import AttackAction, EndTurnAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect, DamageEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.agent_api.action_codec import ActionCodec
from src.agent_api.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef
from tools.audit_episodes import check_state


def target(player, instance=None):
    return TargetRef(TargetKind.HERO if instance is None else TargetKind.MINION, player, instance)


class ComboHarness:
    def __init__(self, player_class, hand, *, mana=10, own_hp=30, enemy_hp=30, enemy_class="MAGE"):
        p = PlayerState(0, "Combo", Hero(hp=own_hp), Deck(), player_class, mana=mana, max_mana=10)
        q = PlayerState(1, "Opponent", Hero(hp=enemy_hp), Deck(), enemy_class, mana=10, max_mana=10)
        self.state = GameState([p, q], turn_number=13)
        self.engine = GameEngine(random.Random(2014))
        for i, name in enumerate(hand, 1):
            p.hand.add(CardInstance(i, CARD_REGISTRY[name]))
        for player in self.state.players:
            player.deck.cards.extend(CardInstance(self.state.allocate_entity_id(), CARD_REGISTRY["wisp"])
                                     for _ in range(15))
        self.events = []

    @property
    def own(self):
        return self.state.player(0)

    @property
    def enemy(self):
        return self.state.player(1)

    def summon(self, player, *names):
        for name in names:
            EffectResolver().resolve(self.state, [
                SummonEffect(player, CardInstance(self.state.allocate_entity_id(), CARD_REGISTRY[name]))
            ])

    def act(self, action):
        obs = ObservationBuilder.build(state_snapshot(self.state), self.state.current_player_id)
        codec = ActionCodec()
        legal = LegalActionGenerator().get_legal_actions(self.state, obs.player_id)
        aid = codec.encode(action, obs)
        if aid not in codec.legal_ids(legal, obs):
            raise AssertionError(f"Combo action not legal: {action}")
        decoded = codec.decode(aid, obs)
        result = self.engine.apply_action_with_events(self.state, decoded)
        self.events.extend(result.events)
        check_state(state_snapshot(self.state))
        return result.events

    def play(self, name, ref=None):
        index = next(i for i, c in enumerate(self.own.hand.cards) if c.card_id == name)
        return self.act(PlayCardAction(index, ref))


class ClassicComboTests(unittest.TestCase):
    def test_druid_force_roar_fourteen_and_expiry(self):
        h = ComboHarness("DRUID", ["force_of_nature", "savage_roar"], mana=9)
        h.play("force_of_nature")
        h.play("savage_roar")
        self.assertEqual(h.own.mana, 0)
        self.assertEqual([m.attack for m in h.own.board], [4, 4, 4])
        for i in range(3):
            h.act(AttackAction(i, "hero"))
        h.act(HeroAttackAction("hero"))
        self.assertEqual(h.enemy.hero.hp, 16)
        h.act(EndTurnAction())
        self.assertEqual(h.own.board, [])
        self.assertEqual(h.own.hero.attack, 0)

    def test_druid_double_roar_twenty_two(self):
        h = ComboHarness("DRUID", ["force_of_nature", "innervate", "savage_roar", "savage_roar"])
        for name in ("force_of_nature", "innervate", "savage_roar", "savage_roar"):
            h.play(name)
        self.assertEqual(h.own.mana, 0)
        self.assertEqual([m.attack for m in h.own.board], [6, 6, 6])
        for i in range(3):
            h.act(AttackAction(i, "hero"))
        h.act(HeroAttackAction("hero"))
        self.assertEqual(h.enemy.hero.hp, 8)

    def test_rogue_leeroy_shadowstep_twenty_six(self):
        h = ComboHarness("ROGUE", ["leeroy_jenkins", "shadowstep", "shadowstep", "cold_blood", "cold_blood"])
        for attempt in range(3):
            h.play("leeroy_jenkins")
            self.assertTrue(h.own.board[0].can_attack)
            self.assertEqual(h.own.board[0].attack, 6)
            if attempt == 2:
                for _ in range(2):
                    h.play("cold_blood", target(0, h.own.board[0].instance_id))
            h.act(AttackAction(0, "hero"))
            if attempt < 2:
                h.play("shadowstep", target(0, h.own.board[0].instance_id))
        self.assertEqual((h.own.mana, h.enemy.hero.hp, len(h.enemy.board)), (0, 4, 6))

    def test_hunter_buzzard_unleash_four_draws(self):
        h = ComboHarness("HUNTER", ["starving_buzzard", "unleash_the_hounds"], mana=5)
        h.summon(1, "wisp", "wisp", "wisp", "wisp")
        h.play("starving_buzzard")
        before = len(h.own.deck.cards)
        h.play("unleash_the_hounds")
        self.assertEqual((h.own.mana, len(h.own.deck.cards), len(h.own.hand.cards)), (0, before - 4, 4))
        self.assertEqual(len(h.own.board), 5)
        self.assertTrue(all(m.can_attack for m in h.own.board[1:]))
        for i in range(1, 5):
            h.act(AttackAction(i, "hero"))
        self.assertEqual(h.enemy.hero.hp, 26)

    def test_warrior_warsong_frothing_whirlwind_charge_persists(self):
        h = ComboHarness("WARRIOR", ["warsong_commander", "frothing_berserker", "frothing_berserker", "whirlwind"])
        h.summon(1, "chillwind_yeti", "chillwind_yeti", "chillwind_yeti", "chillwind_yeti")
        for name in ("warsong_commander", "frothing_berserker", "frothing_berserker", "whirlwind"):
            h.play(name)
        self.assertEqual([m.attack for m in h.own.board[1:]], [9, 9])
        self.assertTrue(all(m.can_attack for m in h.own.board[1:]))
        for i in (1, 2):
            h.act(AttackAction(i, "hero"))
        self.assertEqual(h.enemy.hero.hp, 12)

    def test_rogue_miracle_preparation_auctioneer_and_conceal(self):
        h = ComboHarness("ROGUE", ["gadgetzan_auctioneer", "preparation", "fan_of_knives", "conceal"])
        h.summon(1, "wisp")
        h.play("gadgetzan_auctioneer")
        h.play("preparation")
        before = len(h.own.deck.cards)
        h.play("fan_of_knives")
        self.assertEqual(len(h.own.deck.cards), before - 2, "Auctioneer plus Fan of Knives draw")
        self.assertEqual(h.own.mana, 5)
        h.play("conceal")
        self.assertEqual(h.own.mana, 4)
        self.assertIn("stealth", h.own.board[0].statuses)
        self.assertEqual(len(h.own.deck.cards), before - 3)
        h.act(EndTurnAction())
        h.act(EndTurnAction())
        self.assertNotIn("stealth", h.own.board[0].statuses)

    def test_shaman_doomhammer_double_rockbiter_sixteen(self):
        h = ComboHarness("SHAMAN", ["doomhammer", "rockbiter_weapon", "rockbiter_weapon"])
        h.play("doomhammer")
        for _ in range(2):
            h.play("rockbiter_weapon", target(0))
        self.assertEqual(h.own.hero.attack, 8)
        for _ in range(2):
            h.act(HeroAttackAction("hero"))
        self.assertEqual((h.enemy.hero.hp, h.own.hero.weapon.durability, h.own.overload_pending), (14, 6, 2))
        h.act(EndTurnAction())
        h.act(EndTurnAction())
        self.assertEqual(h.own.mana, 8)
        self.assertEqual(h.own.hero.attack, 2)

    def test_paladin_equality_pyromancer_shield_and_deathrattle(self):
        h = ComboHarness("PALADIN", ["wild_pyromancer", "equality"], mana=4)
        h.summon(1, "cairne_bloodhoof", "argent_squire", "chillwind_yeti")
        h.play("wild_pyromancer")
        h.play("equality")
        self.assertEqual(h.own.board, [])
        self.assertEqual([m.card_id for m in h.enemy.board], ["baine_bloodhoof", "argent_squire"])
        self.assertEqual([m.hp for m in h.enemy.board], [5, 1])
        self.assertNotIn("divine_shield", h.enemy.board[-1].statuses)

    def test_warlock_molten_giant_uses_current_hero_max_health(self):
        h = ComboHarness("WARLOCK", ["molten_giant", "lord_jaraxxus", "molten_giant"], own_hp=10)
        self.assertEqual(state_snapshot(h.state).players[0].hand[0].cost, 0)
        h.play("molten_giant")
        h.play("lord_jaraxxus")
        self.assertEqual(state_snapshot(h.state).players[0].hand[0].cost, 20)
        EffectResolver().resolve(h.state,[DamageEffect(0,10,target_kind="hero")])
        self.assertEqual(state_snapshot(h.state).players[0].hand[0].cost, 10)

    def test_priest_auchenai_circle_is_damage_not_healing(self):
        h = ComboHarness("PRIEST", ["auchenai_soulpriest", "circle_of_healing"], mana=4)
        h.summon(0, "northshire_cleric")
        h.summon(1, "chillwind_yeti", "wisp")
        h.play("auchenai_soulpriest")
        before = len(h.own.deck.cards)
        effects = h.play("circle_of_healing")
        self.assertEqual(len(h.own.deck.cards), before, "Converted healing cannot draw via Northshire")
        self.assertFalse(any(e.event_type == "healed" for e in effects))
        self.assertEqual([(m.card_id, m.hp) for m in h.own.board], [("auchenai_soulpriest", 1)])
        self.assertEqual([(m.card_id, m.hp) for m in h.enemy.board], [("chillwind_yeti", 1)])

    def test_mage_alexstrasza_spell_burst_ice_block(self):
        h = ComboHarness("MAGE", ["alexstrasza", "frostbolt", "fireball", "ice_lance"])
        h.summon(0, "bloodmage_thalnos")
        h.play("alexstrasza", target(1))
        self.assertEqual(h.enemy.hero.hp, 15)
        h.act(EndTurnAction())
        h.enemy.secrets.append(CardInstance(h.state.allocate_entity_id(), CARD_REGISTRY["ice_block"]))
        h.act(EndTurnAction())
        h.play("frostbolt", target(1))
        self.assertEqual(h.enemy.hero.hp, 11)
        self.assertIn("frozen", h.enemy.hero.statuses)
        h.play("fireball", target(1))
        self.assertEqual(h.enemy.hero.hp, 4)
        blocked = h.play("ice_lance", target(1))
        self.assertTrue(h.enemy.hero.ice_block_active)
        self.assertEqual(h.enemy.hero.hp, 4)
        self.assertFalse(h.state.game_over)
        self.assertEqual([e.card_id for e in blocked if e.event_type=="secret_revealed"], ["ice_block"])
