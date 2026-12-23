import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import BuffEffect, SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    target = Minion.from_card(card("chillwind_yeti", 10))
    state.current_player.board.append(target)
    state.current_player.hand.add(card(name, 1))
    return state, target


class StatChangesTests(unittest.TestCase):
    def test_humility_overrides_previous_attack_buffs_but_not_aura(self):
        state, target = fixture("humility")
        resolver = EffectResolver()
        resolver.resolve(state, [BuffEffect(0, "minion", 10, attack=3),
                                 BuffEffect(0, "minion", 10, attack=2, temporary=True),
                                 SummonEffect(0, card("raid_leader", 11))])
        self.assertEqual(target.attack, 10)
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual((target.attack, target.buff_attack, target.temporary_attack), (2, 0, 0))
        resolver.resolve(state, [BuffEffect(0, "minion", 10, attack=3)])
        self.assertEqual(target.attack, 5)

    def test_hunters_mark_sets_health_after_previous_buffs(self):
        state, target = fixture("hunters_mark")
        resolver = EffectResolver()
        resolver.resolve(state, [BuffEffect(0, "minion", 10, health=2),
                                 SummonEffect(0, card("stormwind_champion", 11))])
        self.assertEqual(target.max_hp, 8)
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual((target.hp, target.max_hp, target.buff_health), (2, 2, 0))
        self.assertNotIn("damage_dealt", [e.event_type for e in result.events])

    def test_divine_spirit_doubles_current_health_without_erasing_damage(self):
        state, target = fixture("divine_spirit")
        target.hp = 2
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual((target.hp, target.max_hp), (4, 7))
        self.assertNotIn("healed", [e.event_type for e in result.events])
