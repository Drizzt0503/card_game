import random
import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.effects.effect import SplitEnemyDamageEffect
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.domain.player_state import PlayerState


def card(name, i):
    return CardInstance(i, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 10)))
    return state


class FirstChoice:
    def choice(self, targets):
        return targets[0]


class RandomDamageTests(unittest.TestCase):
    def test_arcane_missiles_spell_damage_adds_hits_not_damage_per_hit(self):
        state = fixture()
        state.current_player.hand.add(card("arcane_missiles", 1))
        result = GameEngine(random.Random(1)).apply_action_with_events(state, PlayCardAction(0))
        events = [e for e in result.events if e.event_type == "damage_dealt"]
        self.assertEqual(len(events), 4)
        self.assertEqual([e.amount for e in events], [1, 1, 1, 1])
        self.assertEqual(state.opponent.hero.hp, 26)

    def test_missiles_do_not_retarget_dead_minions(self):
        state = fixture()
        victim = Minion.from_card(card("bloodfen_raptor", 20))
        victim.hp = 1
        state.opponent.board.append(victim)
        events = SplitEnemyDamageEffect(0, 3, FirstChoice()).apply(state)
        self.assertEqual([e.target_id for e in events], [20, None, None, None])
        self.assertEqual(state.opponent.hero.hp, 27)

    def test_two_distinct_minions_are_hit_once_each_with_spell_damage(self):
        for name, amount in (("multi_shot", 4), ("cleave", 3)):
            state = fixture()
            for i in (20, 21):
                state.opponent.board.append(Minion.from_card(card("chillwind_yeti", i)))
            state.current_player.hand.add(card(name, 1))
            result = GameEngine(random.Random(7)).apply_action_with_events(state, PlayCardAction(0))
            events = [e for e in result.events if e.event_type == "damage_dealt"]
            self.assertEqual({e.target_id for e in events}, {20, 21})
            self.assertEqual([e.amount for e in events], [amount, amount])
            self.assertEqual([m.hp for m in state.opponent.board], [5-amount, 5-amount])

    def test_fewer_than_two_enemy_minions_is_illegal(self):
        for name in ("multi_shot", "cleave"):
            state = fixture()
            state.opponent.board.append(Minion.from_card(card("chillwind_yeti", 20)))
            state.current_player.hand.add(card(name, 1))
            engine = GameEngine(random.Random(1))
            rng = engine.rng.getstate()
            action = PlayCardAction(0)
            self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))
            with self.assertRaises(InvalidAction):
                engine.apply_action(state, action)
            self.assertEqual(state.current_player.mana, 10)
            self.assertEqual(engine.rng.getstate(), rng)


if __name__ == "__main__":
    unittest.main()
