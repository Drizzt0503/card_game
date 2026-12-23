"""Classic minions whose prices are derived from board and player state."""
from ..domain.card import CardDefinition


CLASSIC_CONDITIONAL_COSTS = [
    # VAN_EX1_076
    CardDefinition("pint_sized_summoner", "迷你召喚師", 2, 2, 2, rarity="RARE",
                   aura_ids=("first_minion_cost_minus_1",),
                   description_zh="每回合打出的第一個手下減少 1 費。",
                   description_en="Your first minion each turn costs 1 less."),
    # VAN_EX1_105
    CardDefinition("mountain_giant", "山嶺巨人", 12, 8, 8, rarity="EPIC",
                   description_zh="每張其他手牌使費用減少 1。",
                   description_en="Costs 1 less per other card in your hand."),
    # VAN_EX1_586
    CardDefinition("sea_giant", "海巨人", 10, 8, 8, rarity="EPIC",
                   description_zh="場上每個其他手下使費用減少 1。",
                   description_en="Costs 1 less per minion on the board."),
    # VAN_EX1_620
    CardDefinition("molten_giant", "熔火巨人", 20, 8, 8, rarity="EPIC",
                   description_zh="英雄每損失 1 生命，費用減少 1。",
                   description_en="Costs 1 less per missing Health on your hero."),
    # VAN_NEW1_022
    CardDefinition("dread_corsair", "驚懼海盜", 4, 3, 3, tribe="PIRATE", rarity="COMMON",
                   initial_statuses=("taunt",), description_zh="嘲諷。依武器攻擊力減費。",
                   description_en="Taunt. Costs 1 less per Attack of your weapon."),
]
