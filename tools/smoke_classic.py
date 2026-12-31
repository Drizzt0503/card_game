"""Bounded deterministic cross-class matches for gameplay regression."""
import argparse
from collections import Counter
import json

from src.cards.starter_decks import CLASSES
from src.agent_api.self_play import run_random_match


def smoke_matches(games=36, seed=1, max_steps=500, verify_codec=True):
    if games <= 0 or max_steps <= 0:
        raise ValueError("games and max_steps must be positive")
    classes = tuple(CLASSES)
    counts = Counter()
    failures = []
    total_steps = 0
    for i in range(games):
        # Rotate opponent offset every nine games; reproducible coverage.
        players = (classes[i % len(classes)], classes[(i + i // len(classes) + 1) % len(classes)])
        match_seed = seed + i
        try:
            match = run_random_match(match_seed, players, max_steps, verify_codec=verify_codec)
        except Exception as exc:
            failures.append({"seed": match_seed, "classes": players, "error": f"{type(exc).__name__}: {exc}"})
            counts["failed"] += 1
        else:
            counts["terminated" if match.terminated else "truncated"] += 1
            total_steps += match.steps
    return {"games": games, "seed": seed, "max_steps": max_steps,
            "verify_codec": verify_codec, "terminated": counts["terminated"],
            "truncated": counts["truncated"], "failed": counts["failed"],
            "total_steps": total_steps, "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=36)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--skip-codec-checks", action="store_true")
    args = parser.parse_args()
    if args.games <= 0 or args.max_steps <= 0:
        parser.error("games and max-steps must be positive")
    result = smoke_matches(args.games, args.seed, args.max_steps, not args.skip_codec_checks)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["failed"] > 0 or result["truncated"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
