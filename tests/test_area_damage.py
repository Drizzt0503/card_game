import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine


def card(name, instance_id):
    return CardInstance(instance_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 10)))
    return state


class AreaDamageTests(unittest.TestCase):
    def test_flamestrike_applies_spell_damage_and_respects_shield(self):
        state = fixture()
        player, enemy = state.players
        shielded = Minion.from_card(card("chillwind_yeti", 20))
        shielded.statuses.add("divine_shield")
        unshielded = Minion.from_card(card("chillwind_yeti", 21))
        enemy.board.extend([shielded, unshielded])
        player.hand.add(card("flamestrike", 1))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual(enemy.board, [shielded])
        self.assertEqual(shielded.hp, 5)
        self.assertNotIn("divine_shield", shielded.statuses)
        damage = next(e for e in result.events if e.event_type == "damage_dealt")
        self.assertEqual(damage.amount, 5)
        self.assertEqual(damage.target_id, 21)
        self.assertEqual([e.event_type for e in result.events], [
            "card_played", "divine_shield_lost", "damage_dealt", "damage_all_enemy_minions", "minion_died",
        ])

    def test_whirlwind_snapshots_spell_damage_before_batch_deaths(self):
        state = fixture()
        spell_damage_minion = state.current_player.board[0]
        spell_damage_minion.hp = 1
        enemy = Minion.from_card(card("chillwind_yeti", 20))
        state.opponent.board.append(enemy)
        state.current_player.hand.add(card("whirlwind", 1))
        events = GameEngine().apply_action_with_events(state, PlayCardAction(0)).events
        damage = [e for e in events if e.event_type == "damage_dealt"]
        self.assertEqual([e.amount for e in damage], [2, 2])
        self.assertEqual(enemy.hp, 3)
        self.assertFalse(state.current_player.board)
        self.assertEqual(events[-1].event_type, "minion_died")

    def test_hellfire_damage_is_one_batch_and_records_each_character(self):
        state = fixture()
        state.current_player.hand.add(card("hellfire", 5))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
        damage = [e for e in result.events if e.event_type == "damage_dealt"]
        self.assertEqual(len(damage), 3)
        self.assertEqual([e.amount for e in damage], [4, 4, 4])
        self.assertEqual((state.player(0).hero.hp, state.player(1).hero.hp), (26, 26))
        self.assertEqual(result.events[-1].event_type, "minion_died")

    def test_holy_nova_hits_enemy_hero_and_heals_friendly_characters(self):
        state = fixture()
        own, enemy = state.players
        own.hero.hp = 24
        own.board[0].hp = 1
        enemy.hero.armor = 1
        shielded = Minion.from_card(card("chillwind_yeti", 20))
        shielded.statuses.add("divine_shield")
        victim = Minion.from_card(card("bloodfen_raptor", 21))
        enemy.board.extend([shielded, victim])
        own.hand.add(card("holy_nova", 1))
        events = GameEngine().apply_action_with_events(state, PlayCardAction(0)).events
        self.assertEqual((enemy.hero.hp, enemy.hero.armor), (28, 0))
        self.assertEqual(enemy.board, [shielded])
        self.assertEqual(shielded.hp, 5)
        self.assertNotIn("divine_shield", shielded.statuses)
        self.assertEqual((own.hero.hp, own.board[0].hp), (26, 2))
        self.assertEqual([e.amount for e in events if e.event_type == "damage_dealt"], [3, 3])
        self.assertEqual([e.amount for e in events if e.event_type == "healed"], [2, 1])

    def test_consecration_damages_all_enemies_as_one_batch(self):
        state = fixture()
        state.opponent.board.append(Minion.from_card(card("bloodfen_raptor", 20)))
        state.current_player.hand.add(card("consecration", 1))
        events = GameEngine().apply_action_with_events(state, PlayCardAction(0)).events
        self.assertEqual(state.opponent.hero.hp, 27)
        self.assertEqual(state.current_player.hero.hp, 30)
        self.assertEqual(state.opponent.board, [])
        self.assertEqual([e.event_type for e in events], [
            "card_played", "damage_dealt", "damage_dealt", "damage_all_enemies", "minion_died",
        ])


if __name__ == "__main__":
    unittest.main()
