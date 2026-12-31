"""Compatibility import; implementation is in src.agent_api.self_play."""
from ..agent_api.self_play import *  # noqa: F401,F403

if __name__ == "__main__":
    raise SystemExit(main())
