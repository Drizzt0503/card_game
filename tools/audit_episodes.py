"""Exercise full seeded matches with trusted state and RL-view invariants.

A policy receives only its own observation, legal action IDs and RNG.
Failure records contain the seed, class pair and action history for reproduction.
"""
import argparse
from collections import Counter
import json
import random

from src.cards.classic_presets import preset_decks
from src.cards.starter_decks import CLASSES
from src.core import GameConfig, GameCore
from src.agent_api.action_codec import ActionCodec
from src.agent_api.observation import ObservationBuilder
from src.agent_api.observation_codec import ObservationCodec
from src.ai_agent.policies import POLICIES


def check_state(state):
    ids = []
    orders = []
    if tuple(p.player_id for p in state.players) != (0, 1):
        raise AssertionError("Invalid player IDs")
    if state.current_player_id not in (0, 1) or state.turn_number < 1:
        raise AssertionError("Invalid turn")
    if state.phase not in ("MULLIGAN", "ACTION", "CHOICE", "GAME_OVER"):
        raise AssertionError("Invalid phase")
    if state.game_over != (state.phase == "GAME_OVER"):
        raise AssertionError("Terminal phase mismatch")
    if state.game_over:
        alive = [p.player_id for p in state.players if p.hero.hp > 0]
        if len(alive) > 1 or state.winner_id != (alive[0] if len(alive) == 1 else None):
            raise AssertionError("Winner inconsistent with hero health")
    elif state.winner_id is not None or any(p.hero.hp <= 0 for p in state.players):
        raise AssertionError("Unresolved hero death")
    for p in state.players:
        if not 0 <= p.mana <= 10 or not 0 <= p.max_mana <= 10:
            raise AssertionError("Mana outside bounds")
        if len(p.board) > 7 or len(p.hand) > 10 or len(p.secrets) > 5:
            raise AssertionError("Zone capacity exceeded")
        if not 0 <= p.hero.hp <= p.hero.max_hp or p.hero.armor < 0:
            raise AssertionError("Invalid hero health or armor")
        if p.hero.weapon is not None and p.hero.weapon.durability <= 0:
            raise AssertionError("Destroyed weapon remains equipped")
        if len({s.card_id for s in p.secrets}) != len(p.secrets):
            raise AssertionError("Duplicate active secret")
        for m in p.board:
            if not 0 < m.hp <= m.max_hp or m.attacks_remaining < 0:
                raise AssertionError(f"Invalid live minion {m.card_id}")
            orders.append(m.summon_order)
        for zone in (p.hand, p.deck, p.board, p.secrets, p.pending_spell_returns):
            ids.extend(c.instance_id for c in zone)
    choice = state.pending_choice
    if (choice is not None) != (state.phase == "CHOICE"):
        raise AssertionError("Pending choice phase mismatch")
    if choice is not None:
        if choice.player_id != state.current_player_id or not 1 <= len(choice.options) <= 3:
            raise AssertionError("Invalid pending choice")
        ids.extend(c.instance_id for c in choice.options)
    if len(ids) != len(set(ids)) or len(orders) != len(set(orders)):
        raise AssertionError("Duplicate live entity ID or summon order")


def check_views(core, state):
    codec = ActionCodec()
    actor = state.current_player_id
    active = None
    for player_id in (0, 1):
        obs = ObservationBuilder.build(state, player_id)
        own, enemy = state.player(player_id), state.player(1 - player_id)
        if obs.hand != own.hand or obs.secrets != own.secrets:
            raise AssertionError("Private self zones mismatch")
        if (obs.opponent.hand_count != len(enemy.hand) or obs.opponent.deck_count != len(enemy.deck)
                or obs.opponent.secret_count != len(enemy.secrets)):
            raise AssertionError("Opponent public counts mismatch")
        expected_choices = state.pending_choice.options if state.pending_choice and actor == player_id else ()
        if obs.choice_options != expected_choices:
            raise AssertionError("Private choice visibility mismatch")
        actions = core.get_legal_actions(player_id)
        ids = codec.legal_ids(actions, obs)
        mask = codec.action_mask(actions, obs)
        encoded = ObservationCodec().encode(obs, mask)
        if encoded.action_mask != mask or tuple(i for i, allowed in enumerate(mask) if allowed) != ids:
            raise AssertionError("Action mask mismatch")
        if len(actions) != len(ids) or {codec.decode(i, obs) for i in ids} != set(actions):
            raise AssertionError("Action codec round-trip mismatch")
        if bool(ids) != (player_id == actor and not state.game_over):
            raise AssertionError("Legal actions offered to wrong player or phase")
        if player_id == actor:
            active = (obs, ids)
    return active


def audit_episodes(games=81, seed=7, max_steps=500, fixed=False, policies=("random", "random")):
    if games <= 0 or max_steps <= 0:
        raise ValueError("games and max_steps must be positive")
    counts = Counter()
    failures = []
    classes = tuple(CLASSES)
    for i in range(games):
        pair = (classes[i % len(classes)], classes[(i + i // len(classes)) % len(classes)])
        match_seed = seed + i
        core = GameCore()
        rng = [random.Random(match_seed * 2 + p) for p in (0, 1)]
        history = []
        try:
            state = core.reset(GameConfig(seed=match_seed, player_classes=pair,
                                          deck_lists=preset_decks(pair) if fixed else None))
            while True:
                check_state(state)
                obs, ids = check_views(core, state)
                counts["checked_states"] += 1
                if state.game_over:
                    counts["terminated"] += 1
                    break
                if len(history) >= max_steps:
                    counts["truncated"] += 1
                    break
                actor = obs.player_id
                action_id = POLICIES[policies[actor]](obs, ids, rng[actor])
                if action_id not in ids:
                    raise AssertionError("Policy selected illegal action")
                history.append(action_id)
                result = core.apply_action(ActionCodec().decode(action_id, obs))
                if not result.accepted:
                    raise AssertionError(f"Legal action rejected: {result.error}")
                state = result.state
                counts["steps"] += 1
        except Exception as exc:
            failures.append({"seed": match_seed, "classes": pair, "actions": history,
                             "error": f"{type(exc).__name__}: {exc}"})
    return {"games": games, "seed": seed, "fixed": fixed, "policies": policies,
            "terminated": counts["terminated"], "truncated": counts["truncated"],
            "checked_states": counts["checked_states"], "steps": counts["steps"],
            "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=81)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--preset-decks", action="store_true")
    parser.add_argument("--policies", nargs=2, choices=POLICIES, default=("random", "random"))
    args = parser.parse_args()
    if args.games <= 0 or args.max_steps <= 0:
        parser.error("games and max-steps must be positive")
    result = audit_episodes(args.games, args.seed, args.max_steps, args.preset_decks, tuple(args.policies))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["failures"] or result["truncated"]))


if __name__ == "__main__":
    raise SystemExit(main())
