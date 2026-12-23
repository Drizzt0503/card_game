"""Gelbin's four inventors' tokens and their seeded random effects."""
from ..domain.card import CardDefinition
from ..effects.effect import Effect,BuffEffect,DestroyEffect,DrawEffect,HealEffect,RandomChoiceEffect,SummonTokenEffect,TransformMinionEffect
from .tokens import TOKEN_DEFINITIONS


CLASSIC_INVENTIONS = [
    # VAN_EX1_112
    CardDefinition("gelbin_mekkatorque","傑爾賓‧梅卡托克",6,6,6,rarity="LEGENDARY",effect_id="gelbin_mekkatorque",
                   description_zh="戰吼：召喚隨機一種超讚發明。",
                   description_en="Battlecry: Summon one random AWESOME invention."),
]


INVENTION_IDS=("homing_chicken","repair_bot","emboldener_3000","poultryizer")


class HomingChickenEffect(Effect):
    def __init__(self,owner,source):
        self.owner,self.source=owner,source

    def apply(self,state):
        return DestroyEffect(self.owner,self.source).apply(state)+DrawEffect(self.owner,3).apply(state)


class RepairBotEffect(Effect):
    def __init__(self,owner,source,rng):
        self.owner,self.source,self.rng=owner,source,rng

    def apply(self,state):
        targets=[(p.player_id,"minion",m.instance_id) for p in state.players for m in p.board if m.alive and m.hp<m.max_hp]
        targets.extend((p.player_id,"hero",None) for p in state.players if p.hero.alive and p.hero.hp<p.hero.max_hp)
        if not targets:
            return []
        owner,kind,entity=self.rng.choice(targets)
        return HealEffect(owner,6,kind,entity,source_player_id=self.owner,source_id=self.source).apply(state)


class RandomInventionMinionEffect(Effect):
    def __init__(self,rng,transform=False):
        self.rng,self.transform=rng,transform

    def apply(self,state):
        targets=[(p.player_id,m.instance_id) for p in state.players for m in p.board if m.alive]
        if not targets:
            return []
        owner,entity=self.rng.choice(targets)
        if self.transform:
            return TransformMinionEffect(owner,entity,TOKEN_DEFINITIONS["invention_chicken"]).apply(state)
        return BuffEffect(owner,"minion",entity,attack=1,health=1).apply(state)


def register_classic_inventions(registry):
    registry.register("gelbin_mekkatorque",lambda s,p,c,t,r:[
        RandomChoiceEffect([SummonTokenEffect(p,k,c.instance_id) for k in INVENTION_IDS],r)])
