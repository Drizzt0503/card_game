"""Classic hero and Hero Power replacement effects."""
from ..domain.card import CardDefinition
from ..domain.weapon import Weapon
from ..effects.effect import Effect,EquipWeaponEffect
from ..events.event import Event


CLASSIC_HERO_REPLACEMENTS = [
    # VAN_EX1_323
    CardDefinition("lord_jaraxxus","賈拉克瑟斯領主",9,3,15,tribe="DEMON",card_class="WARLOCK",rarity="LEGENDARY",
                   effect_id="lord_jaraxxus",description_zh="戰吼：成為賈拉克瑟斯，取代自己的英雄。",
                   description_en="Battlecry: Replace your hero with Lord Jaraxxus."),
    # VAN_EX1_625
    CardDefinition("shadowform","暗影形態",3,0,0,card_class="PRIEST",rarity="EPIC",card_type="SPELL",
                   effect_id="shadowform",description_zh="英雄技能改為造成 2 傷害；再次施放改為 3 傷害。",
                   description_en="Replace your Hero Power with 2 damage; a second Shadowform upgrades it to 3."),
]


class ShadowformEffect(Effect):
    def __init__(self,owner):
        self.owner=owner

    def apply(self,state):
        hero=state.player(self.owner).hero
        if hero.hero_power_id=="mind_shatter":
            return []
        hero.hero_power_id="mind_shatter" if hero.hero_power_id=="mind_spike" else "mind_spike"
        hero.hero_power_used=False
        return [Event("hero_power_replaced",target_player_id=self.owner,data={"power_id":hero.hero_power_id})]


class JaraxxusEffect(Effect):
    def __init__(self,owner,source):
        self.owner,self.source=owner,source

    def apply(self,state):
        p=state.player(self.owner)
        i=next((i for i,m in enumerate(p.board) if m.alive and m.instance_id==self.source),None)
        if i is None:
            return []
        p.board.pop(i)
        h=p.hero
        h.hero_id="lord_jaraxxus"
        h.hero_power_id="inferno"
        h.hp=h.max_hp=15
        h.armor=h.temporary_attack=0
        h.statuses.clear()
        h.ice_block_active=False
        h.hero_power_used=False
        p.player_class="WARLOCK"
        events=[Event("hero_replaced",source_player_id=self.owner,source_id=self.source,card_id="lord_jaraxxus"),
                Event("hero_power_replaced",target_player_id=self.owner,data={"power_id":"inferno"})]
        events.extend(EquipWeaponEffect(self.owner,Weapon("blood_fury","Blood Fury",3,8)).apply(state))
        return events


def register_classic_hero_replacements(registry):
    registry.register("shadowform",lambda s,p,c,t,r:[ShadowformEffect(p)])
    registry.register("lord_jaraxxus",lambda s,p,c,t,r:[JaraxxusEffect(p,c.instance_id)])
