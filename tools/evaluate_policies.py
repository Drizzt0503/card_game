"""Paired seeded evaluation of player-view-only RL baseline policies.

Swap policies (not decks or seat assignments) for each seed and class pair.
Report all results, including draws and truncations, without training models.
"""
import argparse
from collections import Counter, defaultdict
import json

from src.cards.classic_presets import preset_decks
from src.cards.starter_decks import CLASSES
from src.ai_agent.policies import POLICIES
from src.agent_api.self_play import run_policy_match


def evaluate(policy_a="heuristic", policy_b="random", *, seed=7, pairs=81,
             max_steps=500, fixed=True, verify_codec=False):
    if pairs <= 0 or max_steps <= 0:
        raise ValueError("pairs and max_steps must be positive")
    strategies = (POLICIES[policy_a], POLICIES[policy_b])
    totals = Counter()
    by_class = defaultdict(Counter)
    matches = []
    for i in range(pairs):
        classes = (CLASSES[i % len(CLASSES)], CLASSES[(i + i // len(CLASSES)) % len(CLASSES)])
        match_seed = seed + i
        decks = preset_decks(classes) if fixed else None
        for a_seat in (0, 1):
            assigned = strategies if a_seat == 0 else strategies[::-1]
            match = run_policy_match(match_seed, classes, max_steps,
                                     policies=assigned, deck_lists=decks, verify_codec=verify_codec)
            if match.truncated:
                outcome = "truncated"
            elif match.winner_id is None:
                outcome = "draw"
            else:
                outcome = "a_win" if match.winner_id == a_seat else "b_win"
            totals[outcome] += 1
            row = by_class[classes[a_seat]]
            row[outcome] += 1
            matches.append({"seed": match_seed, "classes": classes, "a_seat": a_seat,
                            "outcome": outcome, "steps": match.steps, "turns": match.turns})
    names = ("a_win", "b_win", "draw", "truncated")

    def summarize(counts):
        n = sum(counts.values())
        completed = n - counts["truncated"]
        return {"games": n, **{k: counts[k] for k in names},
                "a_win_rate_completed": counts["a_win"] / completed if completed else None}
    return {"policy_a": policy_a, "policy_b": policy_b, "fixed_decks": fixed,
            "seed": seed, "max_steps": max_steps, "verify_codec": verify_codec,
            "summary": summarize(totals),
            "a_by_class": {name: summarize(by_class[name]) for name in CLASSES},
            "total_steps": sum(m["steps"] for m in matches), "matches": matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy-a", choices=POLICIES, default="heuristic")
    parser.add_argument("--policy-b", choices=POLICIES, default="random")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--pairs", type=int, default=81)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--random-decks", action="store_true")
    parser.add_argument("--verify-codec", action="store_true")
    args = parser.parse_args()
    if args.pairs <= 0 or args.max_steps <= 0:
        parser.error("--pairs and --max-steps must be positive")
    print(json.dumps(evaluate(args.policy_a, args.policy_b, seed=args.seed,
                              pairs=args.pairs, max_steps=args.max_steps,
                              fixed=not args.random_decks, verify_codec=args.verify_codec), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
