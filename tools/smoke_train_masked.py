"""Compatibility CLI for the bounded REINFORCE training smoke test."""
from src.rl.training.masked_reinforce import (
    Decision, FEATURE_VERSION, MaskedLinearPolicy, features, main, train_smoke,
)

if __name__ == "__main__":
    main()
