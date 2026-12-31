"""Classic stat enchantment spells."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect, Effect, SetAttackEffect


CLASSIC_STAT_SPELLS = [
    # VAN_CS1_129
    CardDefinition("inner_fire", "心靈之火", 1, 0, 0, card_class="PRIEST", rarity="COMMON",
                   card_type="SPELL", effect_id="inner_fire", target_rule="any_minion",
                   description_zh="使手下攻擊力等同目前生命值。",
                   description_en="Set a minion's Attack to its current Health."),
    # VAN_CS2_073
    CardDefinition("cold_blood", "冷血", 1, 0, 0, card_class="ROGUE", rarity="COMMON",
                   card_type="SPELL", effect_id="cold_blood", target_rule="any_minion",
                   description_zh="手下 +2 攻擊，連擊改為 +4。",
                   description_en="Give a minion +2 Attack, or +4 with Combo."),
    # VAN_CS2_104
    CardDefinition("rampage", "暴怒", 2, 0, 0, card_class="WARRIOR", rarity="COMMON",
                   card_type="SPELL", effect_id="rampage", target_rule="damaged_minion",
                   description_zh="使受傷手下獲得 +3/+3。",
                   description_en="Give a damaged minion +3/+3."),
    # VAN_EX1_355
    CardDefinition("blessed_champion", "勇者祝福", 5, 0, 0, card_class="PALADIN", rarity="RARE",
                   card_type="SPELL", effect_id="blessed_champion", target_rule="any_minion",
                   description_zh="使手下目前的攻擊力加倍。",
                   description_en="Double a minion's current Attack."),
]


class ResolveStatSpellEffect(Effect):
    """Read the target's stats after pre-spell triggers have resolved."""
    def __init__(self, target, stat: str):
        self.target = target
        self.stat = stat

    def apply(self, state):
        t = self.target
        minion = next((m for m in state.player(t.player_id).board if m.instance_id == t.entity_id), None)
        if minion is None or not minion.alive:
            return []
        if self.stat == "health_to_attack":
            return SetAttackEffect(t.player_id, t.entity_id, minion.hp).apply(state)
        return BuffEffect(t.player_id, "minion", t.entity_id, attack=minion.attack).apply(state)


def register_classic_stat_spells(registry):
    registry.register("inner_fire", lambda s, p, c, t, r: [
        ResolveStatSpellEffect(t, "health_to_attack")])
    registry.register("cold_blood", lambda s, p, c, t, r: [
        BuffEffect(t.player_id, "minion", t.entity_id, attack=4 if s.player(p).cards_played_this_turn else 2)])
    registry.register("rampage", lambda s, p, c, t, r: [
        BuffEffect(t.player_id, "minion", t.entity_id, attack=3, health=3)])
    registry.register("blessed_champion", lambda s, p, c, t, r: [
        ResolveStatSpellEffect(t, "double_attack")])
