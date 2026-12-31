"""Spells attaching stackable deathrattles to current minions."""
from ..domain.card import CardDefinition
from ..effects.effect import Effect
from ..events.event import Event


CLASSIC_DEATH_ENCHANTMENTS = [
    # VAN_CS2_038
    CardDefinition("ancestral_spirit", "先祖之魂", 2, 0, 0, card_class="SHAMAN", rarity="RARE",
                   card_type="SPELL", effect_id="ancestral_spirit", target_rule="any_minion",
                   description_zh="指定一個手下，死亡時以原始型態重新召喚。",
                   description_en="Give a minion a deathrattle that summons a fresh copy of itself."),
    # VAN_EX1_158
    CardDefinition("soul_of_the_forest", "森林之魂", 4, 0, 0, card_class="DRUID", rarity="COMMON",
                   card_type="SPELL", effect_id="soul_of_the_forest",
                   description_zh="賦予每個友方手下死亡之聲：召喚 2/2 樹人。",
                   description_en="Give friendly minions a deathrattle that summons a 2/2 Treant."),
]


class GrantDeathrattleEffect(Effect):
    def __init__(self, owner, trigger_id, target_id=None):
        self.owner, self.trigger_id, self.target_id = owner, trigger_id, target_id

    def apply(self, state):
        events=[]
        for m in state.player(self.owner).board:
            if m.alive and (self.target_id is None or m.instance_id == self.target_id):
                m.trigger_ids += (self.trigger_id,)
                events.append(Event("deathrattle_granted",target_player_id=self.owner,target_id=m.instance_id,
                                    data={"trigger_id":self.trigger_id}))
        return events


def register_classic_death_enchantments(registry):
    registry.register("ancestral_spirit", lambda s,p,c,t,r: [
        GrantDeathrattleEffect(t.player_id,"deathrattle_resummon_self",t.entity_id)])
    registry.register("soul_of_the_forest", lambda s,p,c,t,r: [
        GrantDeathrattleEffect(p,"deathrattle_summon_treant")])
