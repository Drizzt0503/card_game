import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import HealEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def card(card_id, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[card_id])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "PRIEST"),
    ])
    for player in state.players:
        player.board.append(Minion.from_card(card("northshire_cleric", 10 + player.player_id)))
        player.deck.cards.extend(card("bloodfen_raptor", 100 + 10 * player.player_id + i)
                                 for i in range(5))
    return state


class HealingTests(unittest.TestCase):
    def test_both_clerics_draw_when_either_side_minion_is_healed(self):
        for owner in (0, 1):
            state = fixture()
            target = state.player(owner).board[0]
            target.hp = 2
            events = EffectResolver().resolve(state, [HealEffect(owner, 2, "minion", target.instance_id)])
            self.assertEqual(target.hp, 3)
            self.assertEqual([len(p.hand) for p in state.players], [1, 1])
            self.assertEqual(events[0].amount, 1)

    def test_full_health_and_hero_healing_do_not_trigger_cleric(self):
        state = fixture()
        events = EffectResolver().resolve(state, [HealEffect(0, 2, "minion", 10)])
        self.assertEqual(events, [])
        state.player(0).hero.hp = 29
        events = EffectResolver().resolve(state, [HealEffect(0, 2, "hero")])
        self.assertEqual([e.event_type for e in events], ["healed"])
        self.assertEqual([len(p.hand) for p in state.players], [0, 0])

    def test_area_healing_emits_one_event_per_actually_healed_character(self):
        state = fixture()
        player = state.current_player
        player.hero.hp = 28
        player.board[0].hp = 2
        second = Minion.from_card(card("chillwind_yeti", 20))
        second.hp = 1
        player.board.append(second)
        player.hand.add(card("darkscale_healer", 1))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
        heal = [e for e in result.events if e.event_type == "healed"]
        self.assertEqual([(e.target_id, e.amount) for e in heal], [(None, 2), (10, 1), (20, 2)])
        self.assertEqual([len(p.hand) for p in state.players], [2, 2])
        self.assertEqual(player.board[-1].hp, player.board[-1].max_hp)

    def test_healing_cannot_revive_dead_minions_or_heroes(self):
        state = fixture()
        state.player(0).board[0].hp = 0
        state.player(0).hero.hp = 0
        self.assertEqual(HealEffect(0, 2, "hero").apply(state), [])
        self.assertEqual(HealEffect(0, 2, "minion", 10).apply(state), [])
        self.assertEqual(state.player(0).board[0].hp, 0)
        self.assertEqual(state.player(0).hero.hp, 0)
