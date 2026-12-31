"""Classic Battlecries with board-wide stat and control interactions."""
from ..domain.card import CardDefinition
from ..effects.effect import (BuffEffect, DamageEffect, DestroyEffect, Effect,
                              RandomEnemyControlEffect, SetAttackEffect, SetHealthEffect)
from ..events.event import Event


CLASSIC_SPECIAL_BATTLECRIES = [
    # VAN_EX1_059
    CardDefinition("crazed_alchemist", "瘋狂的鍊金師", 2, 2, 2, rarity="RARE", effect_id="crazed_alchemist",
                   target_rule="any_minion", description_zh="戰吼：交換一個手下目前的攻擊力和生命值。",
                   description_en="Battlecry: Swap a minion's current Attack and Health."),
    # VAN_EX1_085
    CardDefinition("mind_control_tech", "精神控制技師", 3, 3, 3, rarity="RARE", effect_id="mind_control_tech",
                   description_zh="戰吼：敵方至少四個手下時，隨機控制其中一個。",
                   description_en="Battlecry: If the opponent has at least four minions, take one at random."),
    # VAN_EX1_103
    CardDefinition("coldlight_seer", "冷光先知", 3, 2, 3, tribe="MURLOC", rarity="RARE", effect_id="coldlight_seer",
                   description_zh="戰吼：所有其他魚人 +2 生命。", description_en="Battlecry: All other Murlocs gain 2 Health."),
    # VAN_EX1_561
    CardDefinition("alexstrasza", "雅立史卓莎", 9, 8, 8, tribe="DRAGON", rarity="LEGENDARY",
                   effect_id="alexstrasza", target_rule="any_hero", description_zh="戰吼：將一個英雄目前生命設為 15。",
                   description_en="Battlecry: Set a hero's remaining Health to 15."),
    # VAN_EX1_590
    CardDefinition("blood_knight", "血騎士", 3, 3, 3, rarity="EPIC", effect_id="blood_knight",
                   description_zh="戰吼：移除所有手下的聖盾，每個聖盾使本手下 +3/+3。",
                   description_en="Battlecry: Remove all minion Divine Shields; gain +3/+3 for each."),
    # VAN_EX1_603
    CardDefinition("cruel_taskmaster", "殘酷的監工", 2, 2, 2, card_class="WARRIOR", rarity="COMMON",
                   effect_id="cruel_taskmaster", target_rule="any_minion", description_zh="戰吼：對手下造成 1 傷害並給予 +2 攻擊。",
                   description_en="Battlecry: Deal 1 damage to a minion and grant it +2 Attack."),
    # VAN_NEW1_030
    CardDefinition("deathwing", "死亡之翼", 10, 12, 12, tribe="DRAGON", rarity="LEGENDARY", effect_id="deathwing",
                   description_zh="戰吼：摧毀其他所有手下，棄掉自己的手牌。",
                   description_en="Battlecry: Destroy every other minion and discard your hand."),
]


class SwapStatsEffect(Effect):
    def __init__(self, target):
        self.target = target

    def apply(self, state):
        t = self.target
        m = next((m for m in state.player(t.player_id).board if m.instance_id == t.entity_id and m.alive), None)
        if m is None:
            return []
        attack, health = m.attack, m.hp
        return SetAttackEffect(t.player_id, t.entity_id, health).apply(state) + SetHealthEffect(t.player_id, t.entity_id, attack).apply(state)


class ConditionalStealEffect(Effect):
    def __init__(self, owner, rng):
        self.owner, self.rng = owner, rng

    def apply(self, state):
        if sum(m.alive for m in state.player(1-self.owner).board) < 4:
            return []
        return RandomEnemyControlEffect(self.owner, self.rng).apply(state)


class MurlocHealthEffect(Effect):
    def __init__(self, source):
        self.source = source

    def apply(self, state):
        return [e for p in state.players for m in p.board if m.alive and m.tribe == "MURLOC" and m.instance_id != self.source
                for e in BuffEffect(p.player_id, "minion", m.instance_id, health=2).apply(state)]


class SetHeroHealthEffect(Effect):
    def __init__(self, target, health):
        self.target, self.health = target, health

    def apply(self, state):
        hero = state.player(self.target).hero
        hero.hp = min(hero.max_hp, self.health)
        return [Event("health_set", target_player_id=self.target, amount=hero.hp, data={"target_kind": "hero"})]


class ConsumeShieldsEffect(Effect):
    def __init__(self, owner, source):
        self.owner, self.source = owner, source

    def apply(self, state):
        events = []
        for p in state.players:
            for m in p.board:
                if m.alive and "divine_shield" in m.statuses:
                    m.statuses.remove("divine_shield")
                    events.append(Event("divine_shield_lost", source_player_id=self.owner, source_id=self.source,
                                        target_player_id=p.player_id, target_id=m.instance_id,
                                        data={"target_kind": "minion", "prevented": 0}))
        n = len(events)
        if n:
            events.extend(BuffEffect(self.owner, "minion", self.source, attack=3*n, health=3*n).apply(state))
        return events


class DeathwingEffect(Effect):
    def __init__(self, owner, source):
        self.owner, self.source = owner, source

    def apply(self, state):
        events = [e for p in state.players for m in p.board if m.alive and m.instance_id != self.source
                  for e in DestroyEffect(p.player_id, m.instance_id).apply(state)]
        hand = state.player(self.owner).hand.cards
        events.extend(Event("card_discarded", target_player_id=self.owner, card_id=c.card_id) for c in hand)
        hand.clear()
        return events


def register_classic_special_battlecries(registry):
    registry.register("crazed_alchemist", lambda s, p, c, t, r: [SwapStatsEffect(t)])
    registry.register("mind_control_tech", lambda s, p, c, t, r: [ConditionalStealEffect(p, r)])
    registry.register("coldlight_seer", lambda s, p, c, t, r: [MurlocHealthEffect(c.instance_id)])
    registry.register("alexstrasza", lambda s, p, c, t, r: [SetHeroHealthEffect(t.player_id, 15)])
    registry.register("blood_knight", lambda s, p, c, t, r: [ConsumeShieldsEffect(p, c.instance_id)])
    registry.register("cruel_taskmaster", lambda s, p, c, t, r: [
        DamageEffect(t.player_id, 1, target_kind="minion", target_id=t.entity_id, source_player_id=p, source_id=c.instance_id),
        BuffEffect(t.player_id, "minion", t.entity_id, attack=2)])
    registry.register("deathwing", lambda s, p, c, t, r: [DeathwingEffect(p, c.instance_id)])
