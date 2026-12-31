"""Classic utility spells covering control and returned spell identity."""
from ..domain.card import CardDefinition,CardInstance
from ..effects.control import ShadowMadnessEffect
from ..effects.effect import DamageEffect,DrawEffect,Effect
from ..events.event import Event


CLASSIC_MISC_SPELLS = [
    # VAN_EX1_137
    CardDefinition("headcrack","碎顱",3,0,0,card_class="ROGUE",rarity="RARE",card_type="SPELL",effect_id="headcrack",
                   description_zh="對敵方英雄造成 2 傷害；連擊：下回合可再使用此牌。",
                   description_en="Deal 2 damage to the enemy hero. Combo: Return this card for your next turn."),
    # VAN_EX1_334
    CardDefinition("shadow_madness","暗影狂亂",4,0,0,card_class="PRIEST",rarity="RARE",card_type="SPELL",effect_id="shadow_madness",
                   target_rule="enemy_minion_attack_le_3",description_zh="取得攻擊力最多 3 的敵方手下控制權直到回合結束。",
                   description_en="Take control of an enemy minion with up to 3 Attack for this turn."),
    # VAN_EX1_544
    CardDefinition("flare","照明彈",1,0,0,card_class="HUNTER",rarity="RARE",card_type="SPELL",effect_id="flare",
                   description_zh="移除所有潛行，摧毀敵方秘密，抽一張牌。",
                   description_en="Remove all minion Stealth, destroy enemy Secrets, and draw a card."),
]


class QueueSpellReturnEffect(Effect):
    def __init__(self,owner,card):
        self.owner,self.card=owner,CardInstance(card.instance_id,card.definition)

    def apply(self,state):
        state.player(self.owner).pending_spell_returns.append(self.card)
        state.note_entity_id(self.card.instance_id)
        return [Event("spell_return_queued",source_player_id=self.owner,source_id=self.card.instance_id,card_id=self.card.card_id)]


class FlareEffect(Effect):
    def __init__(self,owner):
        self.owner=owner

    def apply(self,state):
        events=[]
        for p in state.players:
            for m in p.board:
                if "stealth" in m.statuses:
                    m.statuses.remove("stealth")
                    events.append(Event("stealth_lost",target_player_id=p.player_id,target_id=m.instance_id))
                m.statuses.difference_update(s for s in tuple(m.statuses) if s.startswith("conceal_until_"))
        enemy=state.player(1-self.owner)
        # Destroy, do not reveal: the identity remains hidden and Eaglehorn
        # Bow does not receive a secret-revealed trigger.
        events.extend(Event("secret_destroyed",target_player_id=enemy.player_id) for _ in enemy.secrets)
        enemy.secrets.clear()
        return events


def register_classic_misc_spells(registry):
    def headcrack(s,p,c,t,r):
        effects=[DamageEffect(1-p,2,target_kind="hero",source_player_id=p,source_id=c.instance_id,spell_damage=True)]
        if s.player(p).cards_played_this_turn:
            effects.append(QueueSpellReturnEffect(p,c))
        return effects

    def shadow_madness(s,p,c,t,r):
        if len(s.player(p).board)>=7:
            raise ValueError("Requires room to take control of a minion")
        return [ShadowMadnessEffect(p,t)]

    registry.register("headcrack",headcrack)
    registry.register("shadow_madness",shadow_madness)
    registry.register("flare",lambda s,p,c,t,r:[FlareEffect(p),DrawEffect(p)])
