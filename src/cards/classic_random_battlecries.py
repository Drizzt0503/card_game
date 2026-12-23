"""Classic random Battlecry damage and generated cards."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect,DamageEffect,Effect,GenerateCardEffect
from ..targeting.target import TargetKind,TargetRef
from .tokens import TOKEN_DEFINITIONS


CLASSIC_RANDOM_BATTLECRIES = [
    # VAN_EX1_014
    CardDefinition("king_mukla","穆克拉",3,5,5,tribe="BEAST",rarity="LEGENDARY",effect_id="king_mukla",
                   description_zh="戰吼：給對手兩張香蕉。",description_en="Battlecry: Give the opponent two Bananas."),
    # VAN_EX1_082
    CardDefinition("mad_bomber","瘋狂炸彈客",2,3,2,rarity="COMMON",effect_id="mad_bomber",
                   description_zh="戰吼：將 3 點傷害隨機分配給其他角色。",
                   description_en="Battlecry: Split 3 damage randomly among all other characters."),
]


class MadBomberEffect(Effect):
    def __init__(self,owner,source,rng):
        self.owner,self.source,self.rng=owner,source,rng

    def apply(self,state):
        events=[]
        for _ in range(3):
            targets=[TargetRef(TargetKind.MINION,p.player_id,m.instance_id)
                     for p in state.players for m in p.board if m.alive and m.instance_id!=self.source]
            targets.extend(TargetRef(TargetKind.HERO,p.player_id) for p in state.players if p.hero.alive)
            if not targets:
                break
            t=self.rng.choice(targets)
            events.extend(DamageEffect(t.player_id,1,target_kind=t.kind.value,target_id=t.entity_id,
                                       source_player_id=self.owner,source_id=self.source).apply(state))
        return events


def register_classic_random_battlecries(registry):
    registry.register("king_mukla",lambda s,p,c,t,r:[GenerateCardEffect(1-p,TOKEN_DEFINITIONS["bananas"]) for _ in range(2)])
    registry.register("mad_bomber",lambda s,p,c,t,r:[MadBomberEffect(p,c.instance_id,r)])
    registry.register("bananas",lambda s,p,c,t,r:[BuffEffect(t.player_id,"minion",t.entity_id,attack=1,health=1)])
