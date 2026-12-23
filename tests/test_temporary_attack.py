import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.auras.aura import recalculate_auras
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import BuffEffect, SetAttackEffect
from src.engine.game_engine import GameEngine


def card(card_id, instance_id):
    return CardInstance(instance_id, CARD_REGISTRY[card_id])


def fixture(player_class):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), player_class, mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.board.append(Minion.from_card(card("bloodfen_raptor", 1), can_attack=True))
    return state


class TemporaryAttackTests(unittest.TestCase):
    def test_bloodlust_stacks_then_expires_without_removing_permanent_or_aura(self):
        state = fixture("SHAMAN")
        player = state.current_player
        minion = player.board[0]
        player.board.append(Minion.from_card(card("raid_leader", 2)))
        BuffEffect(0, "minion", minion.instance_id, attack=1).apply(state)
        recalculate_auras(state)
        original = minion.attack
        self.assertEqual(original, 5)
        player.hand.add(card("bloodlust", 10))
        player.hand.add(card("bloodlust", 11))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(minion.attack, original + 6)
        self.assertEqual(state_snapshot(state).players[0].board[0].temporary_attack, 6)
        events = engine.apply_action_with_events(state, EndTurnAction()).events
        self.assertEqual(minion.attack, original)
        self.assertEqual(minion.temporary_attack, 0)
        self.assertEqual(minion.buff_attack, 1)
        self.assertEqual(minion.aura_attack, 1)
        self.assertTrue(any(e.event_type == "temporary_attack_expired" and e.target_id == minion.instance_id and e.amount == 6 for e in events))

    def test_savage_roar_applies_to_existing_characters_only(self):
        state = fixture("DRUID")
        player = state.current_player
        player.hand.add(card("savage_roar", 10))
        player.hand.add(card("bloodfen_raptor", 11))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.hero.attack, 2)
        self.assertEqual(player.board[0].attack, 5)
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.board[1].attack, 3)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(player.hero.attack, 0)
        self.assertEqual([m.attack for m in player.board], [3, 3])

    def test_set_attack_overrides_prior_temporary_amount_without_later_subtraction(self):
        state = fixture("SHAMAN")
        minion = state.current_player.board[0]
        BuffEffect(0, "minion", minion.instance_id, attack=3, temporary=True).apply(state)
        SetAttackEffect(0, minion.instance_id, 1).apply(state)
        recalculate_auras(state)
        self.assertEqual(minion.attack, 1)
        self.assertEqual(minion.temporary_attack, 0)
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual(minion.attack, 1)

    def test_turn_bound_buff_expires_even_if_controller_changes(self):
        state = fixture("SHAMAN")
        minion = state.current_player.board[0]
        BuffEffect(0, "minion", minion.instance_id, attack=3, temporary=True).apply(state)
        state.opponent.board.append(state.current_player.board.pop())
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual(minion.attack, 3)


if __name__ == "__main__":
    unittest.main()
