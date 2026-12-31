"""Battlecries that inspect the minion's actual placement after summoning."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect, DestroyEffect, Effect


CLASSIC_ADJACENT_BATTLECRIES = [
    # VAN_EX1_058
    CardDefinition("sunfury_protector", "日怒保衛者", 2, 2, 3, rarity="RARE",
                   effect_id="sunfury_protector",
                   description_zh="戰吼：相鄰手下獲得嘲諷。",
                   description_en="Battlecry: Give adjacent minions Taunt."),
    # VAN_EX1_093
    CardDefinition("defender_of_argus", "阿古斯防衛者", 4, 2, 3, rarity="RARE",
                   effect_id="defender_of_argus",
                   description_zh="戰吼：相鄰手下獲得 +1/+1 及嘲諷。",
                   description_en="Battlecry: Give adjacent minions +1/+1 and Taunt."),
    # VAN_EX1_584
    CardDefinition("ancient_mage", "老邁的法師", 4, 2, 5, rarity="RARE",
                   effect_id="ancient_mage",
                   description_zh="戰吼：相鄰手下獲得法術傷害 +1。",
                   description_en="Battlecry: Give adjacent minions Spell Damage +1."),
    # VAN_EX1_304
    CardDefinition("void_terror", "虛無恐獸", 3, 3, 3, tribe="DEMON", card_class="WARLOCK", rarity="RARE",
                   effect_id="void_terror",
                   description_zh="戰吼：摧毀相鄰手下，獲得其攻擊力和生命值。",
                   description_en="Battlecry: Destroy adjacent minions and gain their Attack and Health."),
]


class AdjacentBattlecryEffect(Effect):
    def __init__(self, owner_id, source_id, kind):
        self.owner_id, self.source_id, self.kind = owner_id, source_id, kind

    def apply(self, state):
        board = state.player(self.owner_id).board
        index = next((i for i, m in enumerate(board) if m.instance_id == self.source_id and m.alive), None)
        if index is None:
            return []
        adjacent = [m for m in board[max(0, index-1):index+2] if m.instance_id != self.source_id and m.alive]
        events = []
        if self.kind == "void_terror":
            attack, hp = sum(m.attack for m in adjacent), sum(m.hp for m in adjacent)
            for minion in adjacent:
                events.extend(DestroyEffect(self.owner_id, minion.instance_id).apply(state))
            if adjacent:
                events.extend(BuffEffect(self.owner_id, "minion", self.source_id,
                                         attack=attack, health=hp).apply(state))
        else:
            for minion in adjacent:
                if self.kind == "ancient_mage":
                    minion.spell_power += 1
                    from ..events.event import Event
                    events.append(Event("spell_power_granted", target_player_id=self.owner_id,
                                        target_id=minion.instance_id, amount=1))
                else:
                    amount = int(self.kind == "defender_of_argus")
                    events.extend(BuffEffect(self.owner_id, "minion", minion.instance_id,
                                             attack=amount, health=amount, status="taunt").apply(state))
        return events


def register_classic_adjacent_battlecries(registry):
    for card in CLASSIC_ADJACENT_BATTLECRIES:
        registry.register(card.card_id, lambda s, p, c, t, r: [AdjacentBattlecryEffect(p, c.instance_id, c.card_id)])
