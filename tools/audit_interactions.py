"""Run reproducible trigger-heavy interaction fixtures, in addition to ordinary games.

These are synthetic in-engine states; they exercise mixed copied/generated cards
and do not claim to be historical Blizzard recordings or legal deck lists.
"""
import argparse
from collections import Counter
from copy import deepcopy
import json
import random

from src.actions.action import AttackAction, ChoiceAction, EndTurnAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.actions.hero_power import HeroPowerAction
from src.auras.aura import recalculate_auras
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.minion import Minion
from src.domain.weapon import Weapon
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.agent_api.action_codec import ActionCodec
from src.agent_api.observation import ObservationBuilder
from tools.audit_episodes import check_state
from tools.audit_playability import fixture

# Member sequence is also the original summon order, so changes in reaction
# order can be reproduced independently of Python dict/set iteration.
SCENARIOS = {
    "death_wave": (
        ("armorsmith", "acolyte_of_pain", "loot_hoarder", "abomination", "stormwind_champion"),
        ("cairne_bloodhoof", "harvest_golem", "sylvanas_windrunner", "leper_gnome", "cult_master"),
        ("redemption", "eye_for_an_eye"), ("death",)),
    "spell_wave": (
        ("mana_wyrm", "gadgetzan_auctioneer", "wild_pyromancer", "violet_teacher", "prophet_velen", "kobold_geomancer"),
        ("lorewalker_cho", "knife_juggler", "auchenai_soulpriest", "lightwarden"),
        (), ("spell",)),
    "secrets": (
        ("tundra_rhino", "knife_juggler", "warsong_commander", "dire_wolf_alpha"),
        ("malygos", "acolyte_of_pain", "wisp", "shieldbearer"),
        ("spellbender", "mirror_entity", "snipe", "repentance", "freezing_trap"), ("weapons",)),
    "damage_floor": (
        ("frothing_berserker", "acolyte_of_pain", "raging_worgen", "water_elemental"),
        ("gurubashi_berserker", "twilight_drake", "argent_squire", "patient_assassin"),
        ("ice_block", "explosive_trap", "noble_sacrifice"), ("floor",)),
}


def interaction_fixture(definition, scenario):
    state = fixture(definition)
    own, enemy = state.players
    own_names, enemy_names, secrets, flags = SCENARIOS[scenario]
    for player, names in zip(state.players, (own_names, enemy_names)):
        player.board.clear()
        for name in names:
            minion = Minion.from_card(CardInstance(state.allocate_entity_id(), CARD_REGISTRY[name]),
                                      can_attack=True)
            minion.summon_order = state.allocate_summon_order()
            minion.entered_turn = 0
            minion.attacks_remaining = minion.attack_limit
            player.board.append(minion)
    enemy.secrets[:] = [CardInstance(state.allocate_entity_id(), CARD_REGISTRY[name]) for name in secrets]
    recalculate_auras(state)
    if "death" in flags:
        for p in state.players:
            for m in p.board:
                if m.card_id != "stormwind_champion":
                    m.hp = 1
    if "floor" in flags:
        own.damage_floor_turn = state.turn_number
        own.board[1].hp = 1
        own.board[2].hp = 1
        enemy.hero.hp = 4
    if "weapons" in flags:
        own.hero.weapon = Weapon("sword_of_justice", "Sword of Justice", 1, 2)
        enemy.hero.weapon = Weapon("eaglehorn_bow", "Eaglehorn Bow", 3, 1)
    return state


def check_actions(state):
    """Validate the actual current player's legal mask against the engine."""
    snapshot = state_snapshot(state)
    check_state(snapshot)
    actor = state.current_player_id
    obs = ObservationBuilder.build(snapshot, actor)
    legal = LegalActionGenerator().get_legal_actions(state, actor)
    codec = ActionCodec()
    ids = codec.legal_ids(legal, obs)
    if len(ids) != len(legal) or {codec.decode(i, obs) for i in ids} != set(legal):
        raise AssertionError("Legal action codec round-trip mismatch")
    if not state.game_over and not ids:
        raise AssertionError("Live state without any legal action")
    return legal


def select_actions(legal, sample, rng):
    plays = [action for action in legal if isinstance(action, PlayCardAction) and action.hand_index == 0]
    if not plays:
        return []
    if sample == 0 or len(plays) <= sample:
        return plays
    # Sample target/position diversity, not just the first legal action.
    return rng.sample(plays, sample)


def audit_interactions(seed=7, sample=4, card_ids=None, scenarios=None):
    if sample < 0:
        raise ValueError("sample must be nonnegative")
    scenario_names = tuple(scenarios or SCENARIOS)
    definitions = (*CARD_REGISTRY.values(), *TOKEN_DEFINITIONS.values())
    if card_ids is not None:
        definitions = tuple(d for d in definitions if d.card_id in card_ids)
    counts = Counter()
    failures = []
    rng = random.Random(seed)
    def run_action(state, definition, scenario, action):
        match_seed = rng.randrange(2**31)
        match = deepcopy(state)
        engine = GameEngine(random.Random(match_seed))
        try:
            engine.apply_action_with_events(match, action)
            # Check the actual intermediate observation, then resolve one
            # valid choice if present.
            check_actions(match)
            if match.phase == "CHOICE":
                engine.apply_action_with_events(match, ChoiceAction(0))
                check_actions(match)
            counts["actions"] += 1
            counts[type(action).__name__] += 1
        except Exception as exc:
            failures.append({"card": definition.card_id, "scenario": scenario,
                             "seed": match_seed, "action": repr(action),
                             "error": f"{type(exc).__name__}: {exc}"})

    for definition in definitions:
        for scenario in scenario_names:
            state = interaction_fixture(definition, scenario)
            legal = check_actions(state)
            actions = select_actions(legal, sample, rng)
            counts["fixtures"] += 1
            if not actions:
                counts["unplayable"] += 1
            for action in actions:
                run_action(state, definition, scenario, action)

    # Dedicated combat/turn suite independent of card choice. Use one
    # representative printed card of each class, not 440 duplicate fixtures.
    by_class = {}
    for d in CARD_REGISTRY.values():
        if d.card_class != "NEUTRAL":
            by_class.setdefault(d.card_class, d)
    for definition in by_class.values():
        for scenario in scenario_names:
            state = interaction_fixture(definition, scenario)
            for action in check_actions(state):
                if isinstance(action, (AttackAction, HeroAttackAction, HeroPowerAction, EndTurnAction)):
                    run_action(state, definition, scenario, action)
    return {"seed": seed, "definitions": len(definitions), "scenarios": scenario_names,
            "fixtures": counts["fixtures"], "unplayable": counts["unplayable"],
            "actions": counts["actions"],
            "action_types": {k: counts[k] for k in ("PlayCardAction", "AttackAction", "HeroAttackAction", "HeroPowerAction", "EndTurnAction")},
            "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--sample", type=int, default=4, help="Legal plays per fixture; 0 means all")
    args = parser.parse_args()
    result = audit_interactions(args.seed, args.sample)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
