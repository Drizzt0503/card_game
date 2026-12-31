"""Turn-bound statuses and effects; no wall-clock timers."""
from .effect import BuffEffect, DestroyEffect, Effect
from ..events.event import Event


class ConcealEffect(Effect):
    def __init__(self, owner):
        self.owner=owner

    def apply(self,state):
        events=[]
        for m in state.player(self.owner).board:
            if m.alive and "stealth" not in m.statuses:
                m.statuses.update(("stealth", f"conceal_until_{self.owner}"))
                events.append(Event("buffed",target_player_id=self.owner,target_id=m.instance_id,data={"temporary":True}))
        return events


class ExpireConcealEffect(Effect):
    def __init__(self, owner):
        self.owner=owner

    def apply(self,state):
        events=[]
        marker=f"conceal_until_{self.owner}"
        for p in state.players:
            for m in p.board:
                if marker in m.statuses:
                    m.statuses.discard(marker)
                    if "stealth" in m.statuses:
                        m.statuses.remove("stealth")
                        events.append(Event("stealth_lost",target_player_id=p.player_id,target_id=m.instance_id))
        return events


class BestialWrathEffect(Effect):
    def __init__(self,target):
        self.target=target

    def apply(self,state):
        t=self.target
        m=next((m for m in state.player(t.player_id).board if m.alive and m.instance_id==t.entity_id),None)
        if m is None:
            return []
        events=BuffEffect(t.player_id,"minion",t.entity_id,attack=2,temporary=True).apply(state)
        if "immune" not in m.statuses:
            m.statuses.update(("immune","immune_until_turn_end"))
            events.append(Event("immune_granted",target_player_id=t.player_id,target_id=t.entity_id))
        return events


class PowerOverwhelmingEffect(Effect):
    def __init__(self,target):
        self.target=target

    def apply(self,state):
        t=self.target
        return BuffEffect(t.player_id,"minion",t.entity_id,attack=4,health=4,status="destroy_at_turn_end").apply(state)


class CommandingShoutEffect(Effect):
    def __init__(self,owner):
        self.owner=owner

    def apply(self,state):
        state.player(self.owner).damage_floor_turn=state.turn_number
        return [Event("damage_floor_granted",target_player_id=self.owner)]


class ExpireTurnEffects(Effect):
    """Resolve late end-of-turn destruction together, then expire immunity."""
    def apply(self,state):
        events=[]
        for p in state.players:
            if p.damage_floor_turn==state.turn_number:
                p.damage_floor_turn=None
                events.append(Event("damage_floor_expired",target_player_id=p.player_id))
            for m in p.board:
                if "immune_until_turn_end" in m.statuses:
                    m.statuses.difference_update(("immune","immune_until_turn_end"))
                    events.append(Event("immune_expired",target_player_id=p.player_id,target_id=m.instance_id))
                if m.alive and "destroy_at_turn_end" in m.statuses:
                    events.extend(DestroyEffect(p.player_id,m.instance_id).apply(state))
        return events


class ReturnQueuedSpellsEffect(Effect):
    def __init__(self,owner):
        self.owner=owner

    def apply(self,state):
        p=state.player(self.owner)
        events=[]
        for card in p.pending_spell_returns:
            if p.hand.add(card):
                events.append(Event("spell_returned",target_player_id=self.owner,target_id=card.instance_id,card_id=card.card_id))
            else:
                events.append(Event("card_burned",target_player_id=self.owner,card_id=card.card_id))
        p.pending_spell_returns.clear()
        return events
