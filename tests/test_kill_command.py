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
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


class KillCommandTests(unittest.TestCase):
    def test_requires_living_friendly_beast_and_adds_spell_damage(self):
        for beast_owner, beast_alive, extra, expected in [
            (None, True, False, 3),
            (1, True, False, 3),
            (0, False, False, 3),
            (0, True, False, 5),
            (0, True, True, 6),
            (1, True, True, 4),
        ]:
            with self.subTest(owner=beast_owner, alive=beast_alive, spell_power=extra):
                state = GameState([
                    PlayerState(0, "A", Hero(), Deck(), "HUNTER", mana=3),
                    PlayerState(1, "B", Hero(), Deck(), "MAGE"),
                ])
                state.current_player.hand.add(card("kill_command", 1))
                if beast_owner is not None:
                    beast = Minion.from_card(card("bloodfen_raptor", 10))
                    if not beast_alive:
                        beast.hp = 0
                    state.player(beast_owner).board.append(beast)
                if extra:
                    state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 11)))
                target = TargetRef(TargetKind.HERO, 1)
                result = GameEngine().apply_action_with_events(state, PlayCardAction(0, target))
                self.assertEqual(state.opponent.hero.hp, 30 - expected)
                events = [e for e in result.events if e.event_type == "damage_dealt"]
                self.assertEqual(events[0].amount, expected)
