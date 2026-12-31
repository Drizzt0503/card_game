"""Effects that occur on a committed minion attack, not on retaliation."""
from ..effects.effect import DrawEffect


def attack_reactions(state, attacker):
    board=state.player(attacker.player_id).board
    m=next((m for m in board if m.alive and m.instance_id==attacker.entity_id),None)
    if m is None:
        return []
    return [DrawEffect(int(tag[-1])) for tag in m.trigger_ids if tag in ("wisdom_draw_0","wisdom_draw_1")]
