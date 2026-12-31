"""Public policy registry shared by CLI, headless matches and RL training."""
from .rule_based.heuristic import random_policy, heuristic_policy, action_score

POLICIES={"random":random_policy,"heuristic":heuristic_policy}


def ai_v2(obs,legal_ids,rng):
    """Bounded, non-learning tactical turn planner."""
    from .rule_based.ai_v2 import ai_v2 as plan
    return plan(obs,legal_ids,rng)


POLICIES["ai_v2"]=ai_v2
# Compatibility with the original tactical prototype CLI name.
POLICIES["tactical"]=ai_v2
