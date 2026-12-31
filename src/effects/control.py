"""Temporary control and movement between boards."""
from .effect import Effect, StealMinionEffect


RETURN_PREFIX = "shadow_madness_from_"
TEMPORARY_CHARGE = "shadow_madness_charge"


def temporary_owner(minion):
    return next((int(s[len(RETURN_PREFIX):]) for s in minion.statuses if s.startswith(RETURN_PREFIX)), None)


def return_control(state, minion, current_owner, original_owner):
    if TEMPORARY_CHARGE in minion.statuses:
        minion.statuses.discard("charge")
    minion.statuses.discard(TEMPORARY_CHARGE)
    minion.statuses.discard(f"{RETURN_PREFIX}{original_owner}")
    if original_owner == current_owner:
        return []
    return StealMinionEffect(original_owner,current_owner,minion.instance_id).apply(state)


class ShadowMadnessEffect(Effect):
    def __init__(self,owner,target):
        self.owner,self.target=owner,target

    def apply(self,state):
        t=self.target
        if len(state.player(self.owner).board)>=7:
            return []
        events=StealMinionEffect(self.owner,t.player_id,t.entity_id).apply(state)
        m=next((m for m in state.player(self.owner).board if m.alive and m.instance_id==t.entity_id),None)
        if m is not None:
            m.statuses.add(f"{RETURN_PREFIX}{t.player_id}")
            if "charge" not in m.statuses:
                m.statuses.update(("charge",TEMPORARY_CHARGE))
            m.summoning_sick=False
            m.can_attack=m.attacks_remaining>0 and "frozen" not in m.statuses
        return events


class ReturnTemporaryControlEffect(Effect):
    def apply(self,state):
        events=[]
        pending=[(p.player_id,m,temporary_owner(m)) for p in state.players for m in p.board
                 if m.alive and temporary_owner(m) is not None]
        for owner,m,original in pending:
            events.extend(return_control(state,m,owner,original))
        return events
