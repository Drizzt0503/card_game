import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import make_token
from src.core.snapshot import state_snapshot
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


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "ROGUE", mana=10),
    ])
    state.current_player.hand.add(card(name, 1))
    return state


class CardCostModifierTests(unittest.TestCase):
    def test_far_sight_discounts_drawn_instance_not_other_copies(self):
        state = fixture("far_sight")
        state.current_player.deck.cards.append(card("fireball", 2))
        state.current_player.hand.add(card("fireball", 3))
        GameEngine().apply_action(state, PlayCardAction(0))
        obs = ObservationBuilder.build(state_snapshot(state), 0)
        self.assertEqual([c.cost for c in obs.hand], [4, 1])
        self.assertEqual(CARD_REGISTRY["fireball"].cost, 4)
        state.current_player.mana = 1
        plays = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertTrue(plays)
        self.assertTrue(all(a.hand_index == 1 for a in plays))

    def test_cost_never_below_zero_and_does_not_change_fatigue(self):
        state = fixture("far_sight")
        state.current_player.deck.cards.append(card("wisp", 2))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.hand.cards[0].cost, 0)
        state = fixture("far_sight")
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.current_player.fatigue, state.current_player.hero.hp), (1, 29))

    def test_shadowstep_discount_and_resummon_resets_existing_enchantments(self):
        state = fixture("shadowstep")
        victim = Minion.from_card(card("chillwind_yeti", 2))
        victim.hp = 1
        state.current_player.board.append(victim)
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        self.assertEqual(state.current_player.hand.cards[0].cost, 2)
        self.assertEqual(state.current_player.hand.cards[0].instance_id, 2)
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.mana, 8)
        self.assertEqual(state.current_player.board[0].hp, 5)
        self.assertEqual(state_snapshot(state).players[0].board[0].card.cost, 4)

    def test_freezing_trap_bounces_attacker_and_adds_cost(self):
        state = fixture("freezing_trap")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        state.current_player.board.append(Minion.from_card(card("chillwind_yeti", 2), can_attack=True))
        result = engine.apply_action_with_events(state, AttackAction(0, "hero"))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.board, [])
        self.assertEqual(state.current_player.hand.cards[0].cost, 6)
        self.assertIn("attack_cancelled", [e.event_type for e in result.events])

    def test_token_bounce_does_not_turn_mirror_image_minion_into_spell(self):
        state = fixture("freezing_trap")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        minion = Minion.from_card(make_token("mirror_image_token", 2), can_attack=True)
        minion.attack = 1
        state.current_player.board.append(minion)
        self.assertEqual(state_snapshot(state).players[1].board[0].card.card_type, "MINION")
        engine.apply_action(state, AttackAction(0, "hero"))
        bounced = state.current_player.hand.cards[0]
        self.assertEqual((bounced.definition.card_type, bounced.cost), ("MINION", 2))
