"""Reproducible untargeted damage to a living enemy character."""
from ..targeting.target import TargetKind, TargetRef
from .effect import Effect, DamageEffect


class RandomEnemyDamageEffect(Effect):
    def __init__(self, owner, source_id, amount, rng):
        self.owner, self.source_id, self.amount, self.rng = owner, source_id, amount, rng

    def apply(self, state):
        enemy = state.player(1-self.owner)
        targets = [TargetRef(TargetKind.MINION, enemy.player_id, m.instance_id) for m in enemy.board if m.alive]
        if enemy.hero.alive:
            targets.append(TargetRef(TargetKind.HERO, enemy.player_id))
        if not targets:
            return []
        target = self.rng.choice(targets)
        return DamageEffect(target.player_id, self.amount, target_kind=target.kind.value,
                            target_id=target.entity_id, source_player_id=self.owner,
                            source_id=self.source_id).apply(state)
