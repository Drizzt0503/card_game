"""Classic spells using seeded randomness or simultaneous board clearing."""
from ..domain.card import CardDefinition
from ..effects.effect import (DamageEffect, DestroyEffect, Effect, RandomEnemyMinionDamageEffect,
                              SplitEnemyDamageEffect)
from ..effects.random_target import RandomEnemyDestroyEffect


CLASSIC_RANDOM_SPELLS = [
    # VAN_EX1_251
    CardDefinition("forked_lightning", "叉狀閃電", 1, 0, 0, card_class="SHAMAN", rarity="COMMON", card_type="SPELL",
                   effect_id="forked_lightning", overload=2,
                   description_zh="兩個隨機敵方手下各受 2 傷害。超載：(2)。",
                   description_en="Deal 2 damage to two random enemy minions. Overload: (2)."),
    # VAN_EX1_259
    CardDefinition("lightning_storm", "閃電風暴", 3, 0, 0, card_class="SHAMAN", rarity="RARE", card_type="SPELL",
                   effect_id="lightning_storm", overload=2, description_zh="敵方手下各受 2–3 傷害。超載：(2)。",
                   description_en="Deal 2–3 damage to each enemy minion. Overload: (2)."),
    # VAN_EX1_384
    CardDefinition("avenging_wrath", "復仇之怒", 6, 0, 0, card_class="PALADIN", rarity="EPIC", card_type="SPELL",
                   effect_id="avenging_wrath", description_zh="8 點傷害隨機分配到敵方角色。",
                   description_en="Randomly split 8 damage among enemy characters."),
    # VAN_EX1_407
    CardDefinition("brawl", "鬥毆", 5, 0, 0, card_class="WARRIOR", rarity="EPIC", card_type="SPELL",
                   effect_id="brawl", description_zh="摧毀全部手下，只留隨機一個。",
                   description_en="Destroy all minions except one randomly chosen survivor."),
    # VAN_EX1_617
    CardDefinition("deadly_shot", "致命射擊", 3, 0, 0, card_class="HUNTER", rarity="COMMON", card_type="SPELL",
                   effect_id="deadly_shot", description_zh="摧毀一個隨機敵方手下。",
                   description_en="Destroy a random enemy minion."),
]


class LightningStormEffect(Effect):
    def __init__(self, owner, source_id, rng):
        self.owner, self.source_id, self.rng = owner, source_id, rng

    def apply(self, state):
        enemy = state.player(1-self.owner)
        events = []
        for minion in enemy.board:
            if minion.alive:
                events.extend(DamageEffect(enemy.player_id, self.rng.randint(2, 3), target_kind="minion",
                                           target_id=minion.instance_id, source_player_id=self.owner,
                                           source_id=self.source_id, spell_damage=True).apply(state))
        return events


class BrawlEffect(Effect):
    def __init__(self, rng):
        self.rng = rng

    def apply(self, state):
        candidates = [(p.player_id, m.instance_id) for p in state.players for m in p.board if m.alive]
        if len(candidates) <= 1:
            return []
        survivor = self.rng.choice(candidates)
        return [event for owner, entity_id in candidates if (owner, entity_id) != survivor
                for event in DestroyEffect(owner, entity_id).apply(state)]


def register_classic_random_spells(registry):
    def forked(s, p, c, t, rng):
        if sum(m.alive for m in s.player(1-p).board) < 2:
            raise ValueError("Requires two enemy minions")
        return [RandomEnemyMinionDamageEffect(p, 2, 2, rng)]

    def brawl(s, p, c, t, rng):
        if sum(m.alive for player in s.players for m in player.board) < 2:
            raise ValueError("Requires at least two minions")
        return [BrawlEffect(rng)]

    def deadly(s, p, c, t, rng):
        if not any(m.alive for m in s.player(1-p).board):
            raise ValueError("Requires an enemy minion")
        return [RandomEnemyDestroyEffect(p, rng)]

    registry.register("forked_lightning", forked)
    registry.register("lightning_storm", lambda s, p, c, t, r: [LightningStormEffect(p, c.instance_id, r)])
    registry.register("avenging_wrath", lambda s, p, c, t, r: [SplitEnemyDamageEffect(p, 8, r)])
    registry.register("brawl", brawl)
    registry.register("deadly_shot", deadly)
