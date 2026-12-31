from abc import ABC, abstractmethod

from ..actions.action import Action
from ..domain.game_state import GameState


class AIAgent(ABC):
    """Legacy full-state interface; public policies use agent_api observations."""

    @abstractmethod
    def choose_action(self, state: GameState) -> Action:
        """Choose one legal action candidate for the current state."""
