"""Classic weapon attack aura and explicit attack-trigger enchantment."""
from ..domain.card import CardDefinition
from ..effects.effect import Effect
from ..events.event import Event


CLASSIC_COMBAT_AURAS = [
    # VAN_CS2_221
    CardDefinition("spiteful_smith","惡毒的鐵匠",5,4,6,rarity="COMMON",
                   aura_ids=("enrage_weapon_attack_2",),description_zh="狂怒：你的武器 +2 攻擊。",
                   description_en="Enrage: Your weapon gains 2 Attack."),
    # VAN_EX1_363
    CardDefinition("blessing_of_wisdom","智慧祝福",1,0,0,card_class="PALADIN",rarity="COMMON",card_type="SPELL",
                   target_rule="any_minion",effect_id="blessing_of_wisdom",
                   description_zh="指定手下，每當它攻擊時你抽一張牌。",
                   description_en="Choose a minion. Draw a card whenever it attacks."),
]


class GrantWisdomEffect(Effect):
    def __init__(self, caster, target):
        self.caster,self.target=caster,target

    def apply(self,state):
        t=self.target
        m=next((m for m in state.player(t.player_id).board if m.alive and m.instance_id==t.entity_id),None)
        if m is None:
            return []
        tag=f"wisdom_draw_{self.caster}"
        m.trigger_ids+=(tag,)
        return [Event("attack_trigger_granted",source_player_id=self.caster,target_player_id=t.player_id,target_id=t.entity_id,
                      data={"trigger_id":tag})]


def register_classic_combat_auras(registry):
    registry.register("blessing_of_wisdom",lambda s,p,c,t,r:[GrantWisdomEffect(p,t)])
