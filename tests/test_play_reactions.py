import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE", mana=10),
    ])


class PlayReactionTests(unittest.TestCase):
    def test_questing_adventurer_does_not_trigger_on_its_own_play_or_tokens(self):
        state = fixture()
        state.current_player.hand.add(card("questing_adventurer", 1))
        state.current_player.hand.add(card("mirror_image", 2))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[0].attack, 2)
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[0].attack, 3)
        self.assertEqual(len(state.current_player.board), 3)

    def test_mana_wyrm_and_addict_spell_only_temporary_buff_expires(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("mana_wyrm", 1)),
                                         SummonEffect(0, card("mana_addict", 2)),
                                         SummonEffect(1, card("mana_wyrm", 3))])
        state.current_player.hand.add(card("arcane_intellect", 4))
        state.current_player.hand.add(card("wisp", 5))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(1))
        self.assertEqual([m.attack for m in state.current_player.board[:2]], [1, 1])
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual([m.attack for m in state.current_player.board[:2]], [2, 3])
        self.assertEqual(state.opponent.board[0].attack, 1)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.player(0).board[1].attack, 1)

    def test_secretkeeper_tracks_either_side_secret_play_not_reveal(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("secretkeeper", 1)),
                                         SummonEffect(1, card("secretkeeper", 2))])
        state.current_player.hand.add(card("ice_barrier", 3))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([(p.board[0].attack, p.board[0].hp) for p in state.players], [(2, 3), (2, 3)])

    def test_unbound_elemental_counts_overload_weapon(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("unbound_elemental", 1))])
        state.current_player.hand.add(card("stormforged_axe", 2))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.current_player.board[0].attack, state.current_player.board[0].hp), (3, 5))
        self.assertEqual(state.current_player.overload_pending, 1)

    def test_spell_uses_updated_stats_after_cast_listener(self):
        from src.targeting.target import TargetKind, TargetRef
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("mana_wyrm", 1))])
        state.current_player.hand.add(card("blessed_champion", 2))
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 1)))
        self.assertEqual(state.current_player.board[0].attack, 4)

class SpellResourceReactionTests(unittest.TestCase):
    def test_auctioneer_draws_before_spell_draw(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("gadgetzan_auctioneer", 1))])
        state.current_player.deck.cards.extend(card("wisp", i) for i in range(10, 13))
        state.current_player.hand.add(card("arcane_intellect", 2))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([c.instance_id for c in state.current_player.hand.cards], [10, 11, 12])

    def test_antonidas_generates_fireball_not_on_minion_play(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("archmage_antonidas", 1))])
        state.current_player.hand.add(card("wisp", 2))
        state.current_player.hand.add(card("the_coin", 3))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual([c.card_id for c in state.current_player.hand.cards], ["the_coin"])
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual([c.card_id for c in state.current_player.hand.cards], ["fireball"])

    def test_cho_copies_secret_for_other_player_with_new_id(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("lorewalker_cho", 1))])
        state.current_player.hand.add(card("ice_barrier", 2))
        GameEngine().apply_action(state, PlayCardAction(0))
        copied = state.opponent.hand.cards[0]
        self.assertEqual(copied.card_id, "ice_barrier")
        self.assertNotEqual(copied.instance_id, 2)
        self.assertEqual([c.card_id for c in state.current_player.secrets], ["ice_barrier"])

    def test_teacher_apprentice_is_included_in_cast_board_buff(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("violet_teacher", 1))])
        state.current_player.hand.add(card("power_of_the_wild", 2))
        GameEngine().apply_action(state, PlayCardAction(0, choice_index=0))
        self.assertEqual([(m.card_id, m.attack, m.hp) for m in state.current_player.board],
                         [("violet_teacher", 4, 6), ("violet_apprentice", 2, 2)])

class AfterSpellReactionTests(unittest.TestCase):
    def test_pyromancer_damage_is_after_spell_and_not_spell_damage(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("wild_pyromancer", 1)),
                                         SummonEffect(0, card("kobold_geomancer", 2)),
                                         SummonEffect(1, card("chillwind_yeti", 3))])
        state.current_player.hand.add(card("the_coin", 4))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.hp for m in state.current_player.board], [1, 1])
        self.assertEqual(state.opponent.board[0].hp, 4)

    def test_tracking_defers_pyromancer_until_choice_resolved(self):
        from src.actions.action import ChoiceAction
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("wild_pyromancer", 1))])
        state.current_player.deck.cards.extend([card("wisp", 10), card("wisp", 11)])
        state.current_player.hand.add(card("tracking", 2))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.phase, "CHOICE")
        self.assertEqual(state.current_player.board[0].hp, 2)
        engine.apply_action(state, ChoiceAction(0))
        self.assertEqual(state.current_player.board[0].hp, 1)
        self.assertIsNone(state.pending_spell_resolution)
        self.assertEqual(state.phase, "ACTION")

    def test_countered_spell_never_triggers_pyromancer(self):
        from src.targeting.target import TargetKind, TargetRef
        state = fixture()
        engine = GameEngine()
        state.current_player_id = 1
        state.current_player.hand.add(card("counterspell", 2))
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 0
        EffectResolver().resolve(state, [SummonEffect(0, card("wild_pyromancer", 1))])
        state.current_player.hand.add(card("fireball", 3))
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.current_player.board[0].hp, 2)
