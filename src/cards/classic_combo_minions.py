"""Classic Combo minions and their conditional targeting rule."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect, DamageEffect, ReturnToHandEffect, SummonTokenEffect


CLASSIC_COMBO_MINIONS = [
    # VAN_EX1_131
    CardDefinition("defias_ringleader", "迪菲亞頭目", 2, 2, 2, card_class="ROGUE", rarity="COMMON",
                   effect_id="defias_ringleader", description_zh="連擊：召喚一個 2/1 迪菲亞強盜。",
                   description_en="Combo: Summon a 2/1 Defias Bandit."),
    # VAN_EX1_134
    CardDefinition("si7_agent", "軍情七處密探", 3, 3, 3, card_class="ROGUE", rarity="RARE",
                   effect_id="si7_agent", target_rule="any_character", description_zh="連擊：造成 2 傷害。",
                   description_en="Combo: Deal 2 damage."),
    # VAN_EX1_613
    CardDefinition("edwin_vancleef", "艾德溫‧范克里夫", 3, 2, 2, card_class="ROGUE", rarity="LEGENDARY",
                   effect_id="edwin_vancleef", description_zh="連擊：本回合先前每出一張牌，獲得 +2/+2。",
                   description_en="Combo: Gain +2/+2 for every earlier card played this turn."),
    # VAN_NEW1_005
    CardDefinition("kidnapper", "綁匪", 6, 5, 3, card_class="ROGUE", rarity="EPIC",
                   effect_id="kidnapper", target_rule="any_minion", description_zh="連擊：將一個手下返回手牌。",
                   description_en="Combo: Return a minion to its owner's hand."),
]

COMBO_MINION_IDS = frozenset(card.card_id for card in CLASSIC_COMBO_MINIONS)


def combo_active(state, player_id, card):
    return card.card_id not in COMBO_MINION_IDS or state.player(player_id).cards_played_this_turn > 0


def register_classic_combo_minions(registry):
    def edwin(s,p,c,t,r):
        n = s.player(p).cards_played_this_turn
        return [BuffEffect(p,"minion",c.instance_id,attack=2*n,health=2*n)]

    registry.register("defias_ringleader", lambda s,p,c,t,r: [SummonTokenEffect(p,"defias_bandit",c.instance_id)])
    registry.register("si7_agent", lambda s,p,c,t,r: [
        DamageEffect(t.player_id,2,target_kind=t.kind.value,target_id=t.entity_id,source_player_id=p,source_id=c.instance_id)])
    registry.register("edwin_vancleef", edwin)
    registry.register("kidnapper", lambda s,p,c,t,r: [ReturnToHandEffect(p,t.player_id,t.entity_id)])
