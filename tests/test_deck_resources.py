import random
import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import event_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.agent_api.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "PRIEST", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    state.current_player.hand.add(card(name, 1))
    return state


class DeckResourceTests(unittest.TestCase):
    def test_sense_demons_draws_matching_card_and_generates_fallback_without_fatigue(self):
        state = fixture("sense_demons")
        state.current_player.deck.cards.extend([card("wisp", 10), card("voidwalker", 11)])
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        self.assertEqual([c.card_id for c in state.current_player.hand.cards], ["voidwalker", "worthless_imp"])
        self.assertEqual([c.card_id for c in state.current_player.deck.cards], ["wisp"])
        self.assertEqual(state.current_player.fatigue, 0)

    def test_parrot_draws_only_pirate(self):
        state = fixture("captains_parrot")
        state.current_player.deck.cards.extend([card("wisp", 10), card("southsea_deckhand", 11)])
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        self.assertEqual([c.card_id for c in state.current_player.hand.cards], ["southsea_deckhand"])

    def test_thoughtsteal_copies_distinct_cards_with_new_ids_private(self):
        state = fixture("thoughtsteal")
        state.opponent.deck.cards.extend([card("fireball", 10), card("wisp", 11)])
        result = GameEngine(random.Random(7)).apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual({c.card_id for c in state.current_player.hand.cards}, {"fireball", "wisp"})
        self.assertEqual(len(state.opponent.deck.cards), 2)
        self.assertTrue(all(c.instance_id not in (10, 11) for c in state.current_player.hand.cards))
        visible = ObservationBuilder.events_for_player(tuple(event_snapshot(e) for e in result.events), 1)
        self.assertTrue(all(e.card_id is None for e in visible if e.event_type == "card_copied"))

    def test_mindgames_summons_minion_without_battlecry_or_removing_deck_card(self):
        state = fixture("mindgames")
        state.opponent.deck.cards.extend([card("injured_blademaster", 10), card("fireball", 11)])
        GameEngine(random.Random(7)).apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[0].hp, 7)
        self.assertEqual(len(state.opponent.deck.cards), 2)
        state = fixture("mindgames")
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[0].card_id, "shadow_of_nothing")

    def test_divine_favor_draws_difference_after_play(self):
        state = fixture("divine_favor")
        for i in range(10, 13):
            state.opponent.hand.add(card("wisp", i))
            state.current_player.deck.cards.append(card("wisp", i+10))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(len(state.current_player.hand), 3)

    def test_holy_wrath_uses_drawn_card_cost_and_no_nil_damage(self):
        state = fixture("holy_wrath")
        state.current_player.deck.cards.append(card("molten_giant", 10))
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.opponent.hero.hp, 10)
        self.assertEqual(state.current_player.hand.cards[0].card_id, "molten_giant")
        state = fixture("holy_wrath")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertEqual(state.current_player.hero.hp, 29)
