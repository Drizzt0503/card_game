"""Headless terminal entry point for reproducible random-policy matches."""
import argparse
import json
import random
from dataclasses import asdict, dataclass
from collections.abc import Callable, Sequence

from ..cards.starter_decks import CLASSES
from ..cards.classic_presets import preset_decks
from ..core import GameConfig
from .player_environment import PlayerGameEnv
from .action_codec import ActionCodec
from ..ai_agent.policies import POLICIES,random_policy


@dataclass(frozen=True)
class MatchSummary:
    seed: int
    player_classes: tuple[str, str]
    steps: int
    turns: int
    terminated: bool
    truncated: bool
    winner_id: int | None
    rewards: tuple[float, float]


def run_policy_match(
    seed: int = 7,
    player_classes: tuple[str, str] = ("MAGE", "WARRIOR"),
    max_steps: int = 500,
    *,
    trace: Callable[[str], None] | None = None,
    verify_codec: bool = False,
    policies=(random_policy,random_policy),
    deck_lists=None,
) -> MatchSummary:
    env = PlayerGameEnv(GameConfig(seed=seed, player_classes=player_classes, deck_lists=deck_lists), max_steps=max_steps)
    policy_rng = [random.Random(seed * 2 + player_id) for player_id in (0, 1)]
    observation = env.reset()
    steps = 0

    while True:
        player_id = observation.player_id
        action_ids = env.get_legal_action_ids(player_id)
        if not action_ids:
            raise RuntimeError("No legal action in a non-terminal episode")
        if verify_codec:
            actions = env.get_legal_actions(player_id)
            codec = ActionCodec()
            mask = env.get_action_mask(player_id)
            if (len(actions) != len(action_ids)
                    or tuple(i for i, allowed in enumerate(mask) if allowed) != action_ids
                    or {codec.decode(i, observation) for i in action_ids} != set(actions)):
                raise RuntimeError(f"Action mask or round-trip mismatch at step {steps}")
        # Baseline only: no access to the full state or opponent's hidden cards.
        action_id = policies[player_id](observation,action_ids,policy_rng[player_id])
        if action_id not in action_ids:
            raise RuntimeError(f"Policy returned an illegal action at step {steps}")
        result = env.step_id(player_id, action_id)
        steps += 1
        if trace is not None:
            event_types = ",".join(event.event_type for event in result.events)
            trace(f"step={steps} player={player_id} action={action_id} events={event_types}")
        if result.done:
            return MatchSummary(
                seed, player_classes, steps, result.observation.turn_number,
                result.terminated, result.truncated, result.observation.winner_id, result.rewards,
            )
        observation = env.observe(result.next_player_id)


def run_random_match(seed=7,player_classes=("MAGE","WARRIOR"),max_steps=500,*,trace=None,verify_codec=False):
    return run_policy_match(seed,player_classes,max_steps,trace=trace,verify_codec=verify_codec)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--classes", nargs=2, choices=CLASSES, default=("MAGE", "WARRIOR"))
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--policies",nargs=2,choices=POLICIES,default=("random","random"))
    parser.add_argument("--preset-decks",action="store_true",help="Use fixed Classic archetype fixtures")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--verify-codec", action="store_true")
    parser.add_argument("--json", action="store_true", help="Print one JSON match summary")
    args = parser.parse_args(argv)
    if args.max_steps <= 0:
        parser.error("--max-steps must be positive")
    if args.json and args.verbose:
        parser.error("--json and --verbose cannot be combined")

    result = run_policy_match(
        args.seed, tuple(args.classes), args.max_steps,
        trace=print if args.verbose else None, verify_codec=args.verify_codec,
        policies=tuple(POLICIES[name] for name in args.policies),
        deck_lists=preset_decks(args.classes) if args.preset_decks else None,
    )
    if args.json:
        print(json.dumps(asdict(result), ensure_ascii=False, sort_keys=True))
    else:
        print(f"Seed: {result.seed} | {result.player_classes[0]} vs {result.player_classes[1]}")
        print(f"Steps: {result.steps} | Turns: {result.turns}")
        outcome = (
            "Truncated" if result.truncated
            else "Draw" if result.winner_id is None
            else f"Player {result.winner_id} wins"
        )
        print(f"Result: {outcome} | Rewards: {result.rewards}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
