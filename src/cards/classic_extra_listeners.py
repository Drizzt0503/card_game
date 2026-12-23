"""Classic minions reacting to turn boundaries and paid card plays."""
from ..domain.card import CardDefinition


CLASSIC_EXTRA_LISTENERS = [
    # VAN_EX1_006
    CardDefinition("alarm_o_bot","警報機器人",3,0,3,tribe="MECHANICAL",rarity="RARE",
                   trigger_ids=("start_turn_swap_minion",),
                   description_zh="回合開始時，和手中隨機手下交換。",
                   description_en="At the start of your turn, swap with a random minion in hand."),
    # VAN_EX1_274
    CardDefinition("ethereal_arcanist","以太秘法師",4,3,3,card_class="MAGE",rarity="RARE",
                   trigger_ids=("end_turn_buff_if_secret",),
                   description_zh="自己的回合結束時若控制秘密，獲得 +2/+2。",
                   description_en="At your turn end, gain +2/+2 if you control a Secret."),
    # VAN_EX1_614
    CardDefinition("illidan_stormrage","伊利丹‧怒風",6,7,5,tribe="DEMON",rarity="LEGENDARY",
                   trigger_ids=("summon_flame_on_card_play",),
                   description_zh="每當你打出一張牌，召喚一個 2/1 埃辛諾斯之焰。",
                   description_en="Whenever you play a card, summon a 2/1 Flame of Azzinoth."),
]
