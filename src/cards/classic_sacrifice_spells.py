"""Classic weapon or minion sacrifice and mass stat-setting spells."""
from ..domain.card import CardDefinition
from ..events.event import Event
from ..effects.effect import (DamageAllEnemiesEffect, DamageAllEnemyMinionsEffect, DestroyEffect,
                              DestroyWeaponEffect, Effect, HealEffect, SetHealthEffect)


CLASSIC_SACRIFICE_SPELLS = [
    # VAN_CS2_233
    CardDefinition("blade_flurry", "劍刃亂舞", 2, 0, 0, card_class="ROGUE", rarity="RARE", card_type="SPELL",
                   effect_id="blade_flurry", description_zh="摧毀武器，對所有敵方角色造成等同其攻擊的傷害。",
                   description_en="Destroy your weapon and deal its Attack as damage to all enemies."),
    # VAN_EX1_303
    CardDefinition("shadowflame", "暗影之焰", 4, 0, 0, card_class="WARLOCK", rarity="RARE", card_type="SPELL",
                   effect_id="shadowflame", target_rule="friendly_minion",
                   description_zh="犧牲友方手下，對全部敵方手下造成等同其攻擊的傷害。",
                   description_en="Destroy a friendly minion and deal its Attack as damage to enemy minions."),
    # VAN_EX1_619
    CardDefinition("equality", "一視同仁", 2, 0, 0, card_class="PALADIN", rarity="RARE", card_type="SPELL",
                   effect_id="equality", description_zh="全部手下生命值改為 1。",
                   description_en="Set all minions' Health to 1."),
    # VAN_NEW1_003
    CardDefinition("sacrificial_pact", "犧牲契印", 0, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="sacrificial_pact", target_rule="any_demon",
                   description_zh="摧毀一個惡魔，英雄恢復 5 生命。",
                   description_en="Destroy a Demon and heal your hero for 5."),
]


class BladeFlurryEffect(Effect):
    def __init__(self, owner):
        self.owner = owner

    def apply(self, state):
        weapon = state.player(self.owner).hero.weapon
        if weapon is None:
            return []
        amount = weapon.effective_attack
        return DestroyWeaponEffect(self.owner).apply(state) + DamageAllEnemiesEffect(self.owner, amount).apply(state)


class ShadowflameEffect(Effect):
    def __init__(self, owner, target):
        self.owner, self.target = owner, target

    def apply(self, state):
        t = self.target
        minion = next((m for m in state.player(t.player_id).board if m.alive and m.instance_id == t.entity_id), None)
        if minion is None:
            return []
        # Damage is calculated while the sacrificed minion's Spell Damage
        # and any aura are still active; death processing happens after both.
        events = DamageAllEnemyMinionsEffect(self.owner, minion.attack).apply(state)
        events.extend(DestroyEffect(t.player_id, t.entity_id).apply(state))
        return events


class EqualityEffect(Effect):
    def apply(self, state):
        return [event for p in state.players for m in p.board if m.alive
                for event in SetHealthEffect(p.player_id, m.instance_id, 1).apply(state)]


class SacrificeDemonEffect(Effect):
    def __init__(self,target):
        self.target=target

    def apply(self,state):
        t=self.target
        if t.kind.value=="hero":
            hero=state.player(t.player_id).hero
            if hero.hero_id!="lord_jaraxxus":
                return []
            hero.hp=0
            return [Event("destroyed",target_player_id=t.player_id,data={"target_kind":"hero"})]
        return DestroyEffect(t.player_id,t.entity_id).apply(state)


def register_classic_sacrifice_spells(registry):
    def blade(s, p, c, t, r):
        if s.player(p).hero.weapon is None:
            raise ValueError("Requires a weapon")
        return [BladeFlurryEffect(p)]

    registry.register("blade_flurry", blade)
    registry.register("shadowflame", lambda s, p, c, t, r: [ShadowflameEffect(p, t)])
    registry.register("equality", lambda s, p, c, t, r: [EqualityEffect()])
    registry.register("sacrificial_pact", lambda s, p, c, t, r: [
        SacrificeDemonEffect(t), HealEffect(p, 5, "hero", source_player_id=p, source_id=c.instance_id, source_kind="SPELL")])
