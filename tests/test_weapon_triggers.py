import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.effects.effect import SummonEffect


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PALADIN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "HUNTER", mana=10),
    ])
    state.current_player.hand.add(card(name, 1))
    return state


class WeaponTriggerTests(unittest.TestCase):
    def test_sword_of_justice_buffs_only_friendly_summons(self):
        state = fixture("sword_of_justice")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        EffectResolver().resolve(state, [SummonEffect(1, card("wisp", 2)),
                                         SummonEffect(0, card("wisp", 3))])
        self.assertEqual(state.opponent.board[0].attack, 1)
        self.assertEqual((state.current_player.board[0].attack, state.current_player.board[0].hp), (2, 2))
        self.assertEqual(state.current_player.hero.weapon.durability, 4)

    def test_sword_does_not_buff_more_summons_than_remaining_durability(self):
        state = fixture("sword_of_justice")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player.hero.weapon.durability = 1
        state.current_player.hand.add(card("mirror_image", 2))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(sorted((m.attack, m.hp) for m in state.current_player.board), [(0, 2), (1, 3)])
        self.assertIsNone(state.current_player.hero.weapon)

    def test_classic_eaglehorn_bow_gains_durability_on_either_secret_reveal(self):
        state = fixture("eaglehorn_bow")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player.hand.add(card("ice_barrier", 2))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.hero.weapon.durability, 2)
        state.current_player_id = 1
        state.current_player.hero.weapon = Weapon("eaglehorn_bow", "Eaglehorn Bow", 3, 2)
        state.current_player.board.append(Minion.from_card(card("wisp", 3), can_attack=True))
        engine.apply_action(state, AttackAction(0, "hero"))
        self.assertEqual([p.hero.weapon.durability for p in state.players], [3, 3])
