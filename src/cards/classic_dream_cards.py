"""Ysera and the five playable Classic Dream tokens."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect,DamageEffect,Effect,ReturnToHandEffect
from ..auras.effect_modifiers import damage_amount


CLASSIC_DREAM_CARDS = [
    # VAN_EX1_572
    CardDefinition("ysera","伊瑟拉",9,4,12,tribe="DRAGON",rarity="LEGENDARY",
                   trigger_ids=("end_turn_generate_dream",),
                   description_zh="你的回合結束時，隨機獲得一張夢境牌。",
                   description_en="At the end of your turn, add a random Dream Card to your hand."),
]


DREAM_TOKEN_IDS=("laughing_sister","ysera_awakens","emerald_drake","dream","nightmare")


class YseraAwakensEffect(Effect):
    def __init__(self,owner,source):
        self.owner,self.source=owner,source

    def apply(self,state):
        amount=damage_amount(state,self.owner,5,spell=True)
        targets=[(p.player_id,"hero",None) for p in state.players]
        targets.extend((p.player_id,"minion",m.instance_id) for p in state.players for m in p.board
                       if m.alive and m.card_id!="ysera")
        return [e for owner,kind,entity in targets for e in DamageEffect(owner,amount,target_kind=kind,
                     target_id=entity,source_player_id=self.owner,source_id=self.source).apply(state)]


def register_classic_dream_cards(registry):
    registry.register("dream",lambda s,p,c,t,r:[ReturnToHandEffect(p,t.player_id,t.entity_id)])
    registry.register("nightmare",lambda s,p,c,t,r:[BuffEffect(t.player_id,"minion",t.entity_id,attack=5,health=5,
                                                            status=f"nightmare_until_{p}")])
    registry.register("ysera_awakens",lambda s,p,c,t,r:[YseraAwakensEffect(p,c.instance_id)])
