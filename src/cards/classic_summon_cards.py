"""Classic cards summoning tokens beside a source or at the board edge."""
from ..domain.card import CardDefinition
from ..effects.effect import Effect, SummonTokenEffect


CLASSIC_SUMMON_CARDS = [
    # VAN_CS2_151
    CardDefinition("silver_hand_knight", "白銀之手騎士", 5, 4, 4, rarity="COMMON", effect_id="silver_hand_knight",
                   description_zh="戰吼：召喚一個 2/2 侍從。", description_en="Battlecry: Summon a 2/2 Squire."),
    # VAN_EX1_116
    CardDefinition("leeroy_jenkins", "炸雞勇者", 4, 6, 2, rarity="LEGENDARY", effect_id="leeroy_jenkins",
                   initial_statuses=("charge",), description_zh="衝鋒。戰吼：替對手召喚兩個 1/1 幼龍。",
                   description_en="Charge. Battlecry: Summon two 1/1 Whelps for the opponent."),
    # VAN_EX1_562
    CardDefinition("onyxia", "奧妮克希亞", 9, 8, 8, tribe="DRAGON", rarity="LEGENDARY", effect_id="onyxia",
                   description_zh="戰吼：召喚 1/1 幼龍直到友方場地滿。",
                   description_en="Battlecry: Fill your board with 1/1 Whelps."),
    # VAN_EX1_538
    CardDefinition("unleash_the_hounds", "放狗", 3, 0, 0, card_type="SPELL", card_class="HUNTER",
                   rarity="COMMON", effect_id="unleash_the_hounds",
                   description_zh="每個敵方手下召喚一個 1/1 衝鋒獵犬。",
                   description_en="Summon a 1/1 Charge Hound for each enemy minion."),
]


class SummonHoundEffect(Effect):
    """Each token resolves separately so summon listeners and board caps apply."""
    def __init__(self, owner, index):
        self.owner, self.index = owner, index

    def apply(self, state):
        if self.index >= len(state.player(1-self.owner).board):
            return []
        return SummonTokenEffect(self.owner, "hound").apply(state)


def register_classic_summon_cards(registry):
    def hounds(s, p, c, t, r):
        if len(s.player(p).board) >= 7 or not s.player(1-p).board:
            raise ValueError("Requires room and an enemy minion")
        return [SummonHoundEffect(p, i) for i in range(7)]

    registry.register("silver_hand_knight", lambda s, p, c, t, r: [
        SummonTokenEffect(p, "squire", c.instance_id)])
    registry.register("leeroy_jenkins", lambda s, p, c, t, r: [
        SummonTokenEffect(1-p, "whelp") for _ in range(2)])
    registry.register("onyxia", lambda s, p, c, t, r: [
        SummonTokenEffect(p, "whelp", c.instance_id, left=bool(i % 2)) for i in range(6)])
    registry.register("unleash_the_hounds", hounds)
