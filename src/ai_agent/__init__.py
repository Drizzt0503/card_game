"""Canonical AI package (rule-based and RL-based inference)."""
from .base import AIAgent
from .rule_based.rule_based_agent import RuleBasedAgent

__all__ = ["AIAgent", "RuleBasedAgent"]
