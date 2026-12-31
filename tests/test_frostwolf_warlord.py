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


class FrostwolfWarlordTests(unittest.TestCase):
    def test_battlecry_counts_all_other_friendly_minions(self):
        for count in (0, 1, 3, 6):
            with self.subTest(count=count):
                state = GameState([
                    PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=5),
                    PlayerState(1, "B", Hero(), Deck(), "MAGE"),
                ])
                player = state.current_player
                player.hand.add(CardInstance(1, CARD_REGISTRY["frostwolf_warlord"]))
                for index in range(count):
                    player.board.append(Minion.from_card(CardInstance(10+index, CARD_REGISTRY["bloodfen_raptor"])))
                state.opponent.board.append(Minion.from_card(CardInstance(20, CARD_REGISTRY["bloodfen_raptor"])))
                GameEngine().apply_action(state, PlayCardAction(0))
                warlord = player.board[-1]
                self.assertEqual(warlord.card_id, "frostwolf_warlord")
                self.assertEqual((warlord.attack, warlord.hp, warlord.max_hp), (4+count, 4+count, 4+count))


if __name__ == "__main__":
    unittest.main()
