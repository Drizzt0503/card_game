"""Collect reproducible offline player-relative decision transitions (.npz)."""
import argparse
import json
from pathlib import Path

from src.cards.classic_presets import preset_decks
from src.cards.starter_decks import CLASSES
from src.core import GameConfig
from src.rl.dataset import build_dataset, load_dataset, save_dataset
from src.ai_agent.policies import POLICIES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--episodes", type=int, default=4)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--classes", nargs=2, choices=CLASSES, default=("MAGE", "WARRIOR"))
    parser.add_argument("--policies", nargs=2, choices=POLICIES, default=("heuristic", "random"))
    parser.add_argument("--preset-decks", action="store_true")
    args = parser.parse_args()
    if args.episodes <= 0 or args.max_steps <= 0:
        parser.error("episodes and max-steps must be positive")
    if args.output.exists():
        parser.error("output already exists")
    pair = tuple(args.classes)
    deck_lists = preset_decks(pair) if args.preset_decks else None
    configs = [GameConfig(seed=args.seed+i, player_classes=pair, deck_lists=deck_lists) for i in range(args.episodes)]
    data = build_dataset(configs, policies=tuple(args.policies), max_steps=args.max_steps)
    save_dataset(args.output, data)
    verified = load_dataset(args.output)
    a = verified.arrays
    print(json.dumps({"episodes": args.episodes, "transitions": len(a["actions"]),
                      "terminated_transitions": int(a["terminated"].sum()),
                      "truncated_transitions": int(a["truncated"].sum()),
                      "bytes": args.output.stat().st_size, "schema": verified.metadata["dataset_version"],
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
