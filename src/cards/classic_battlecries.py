"""Classic Battlecry cards using existing composable effects."""
from ..domain.card import CardDefinition


CLASSIC_BATTLECRY_CARDS = [
    # VAN_CS2_042
    CardDefinition("fire_elemental", "火元素", 6, 6, 5,
                   card_class="SHAMAN", effect_id="fire_elemental", target_rule="any_character",
                   description_zh="戰吼：造成 3 點傷害。", description_en="Battlecry: Deal 3 damage."),
    # VAN_CS2_117
    CardDefinition("earthen_ring_farseer", "陶土議會先知", 3, 3, 3,
                   rarity="COMMON", effect_id="earthen_ring_farseer", target_rule="any_character",
                   description_zh="戰吼：恢復 3 點生命。", description_en="Battlecry: Restore 3 Health."),
    # VAN_CS2_181
    CardDefinition("injured_blademaster", "受傷的大劍師", 3, 4, 7,
                   rarity="RARE", effect_id="injured_blademaster", target_rule="no_target",
                   description_zh="戰吼：對自己造成 4 點傷害。", description_en="Battlecry: Deal 4 damage to itself."),
    # VAN_CS2_188
    CardDefinition("abusive_sergeant", "嚴厲的士官", 1, 2, 1,
                   rarity="COMMON", effect_id="abusive_sergeant", target_rule="any_minion",
                   description_zh="戰吼：本回合使一個手下獲得 +2 攻擊力。", description_en="Battlecry: Give a minion +2 Attack this turn."),
    # VAN_EX1_046
    CardDefinition("dark_iron_dwarf", "黑鐵矮人", 4, 4, 4,
                   rarity="COMMON", effect_id="dark_iron_dwarf", target_rule="any_minion",
                   description_zh="戰吼：本回合使一個手下獲得 +2 攻擊力。", description_en="Battlecry: Give a minion +2 Attack this turn."),
    # VAN_EX1_284
    CardDefinition("azure_drake", "蒼藍龍", 5, 4, 4,
                   tribe="DRAGON", rarity="RARE", spell_power=1, effect_id="azure_drake", target_rule="no_target",
                   description_zh="法術傷害 +1。戰吼：抽一張牌。", description_en="Spell Damage +1. Battlecry: Draw a card."),
    # VAN_EX1_306
    CardDefinition("felstalker", "惡魔潛獵者", 2, 4, 3,
                   tribe="DEMON", card_class="WARLOCK", effect_id="felstalker", target_rule="no_target",
                   description_zh="戰吼：隨機棄一張牌。", description_en="Battlecry: Discard a random card."),
    # VAN_EX1_310
    CardDefinition("doomguard", "末日守衛", 5, 5, 7,
                   tribe="DEMON", card_class="WARLOCK", rarity="RARE", initial_statuses=("charge",), effect_id="doomguard", target_rule="no_target",
                   description_zh="衝鋒。戰吼：隨機棄兩張牌。", description_en="Charge. Battlecry: Discard two random cards."),
    # VAN_EX1_313
    CardDefinition("pit_lord", "深淵領主", 4, 5, 6,
                   tribe="DEMON", card_class="WARLOCK", rarity="EPIC", effect_id="pit_lord", target_rule="no_target",
                   description_zh="戰吼：對你的英雄造成 5 點傷害。", description_en="Battlecry: Deal 5 damage to your hero."),
    # VAN_EX1_319
    CardDefinition("flame_imp", "烈焰小鬼", 1, 3, 2,
                   tribe="DEMON", card_class="WARLOCK", rarity="COMMON", effect_id="flame_imp", target_rule="no_target",
                   description_zh="戰吼：對你的英雄造成 3 點傷害。", description_en="Battlecry: Deal 3 damage to your hero."),
    # VAN_EX1_362
    CardDefinition("argent_protector", "銀色黎明保衛者", 2, 2, 2,
                   card_class="PALADIN", rarity="COMMON", effect_id="argent_protector", target_rule="friendly_minion",
                   description_zh="戰吼：使一個友方手下獲得聖盾。", description_en="Battlecry: Give a friendly minion Divine Shield."),
    # VAN_EX1_382
    CardDefinition("aldor_peacekeeper", "奧多爾保安官", 3, 3, 3,
                   card_class="PALADIN", rarity="RARE", effect_id="aldor_peacekeeper", target_rule="enemy_minion",
                   description_zh="戰吼：使一個敵方手下攻擊力變為 1。", description_en="Battlecry: Set an enemy minion's Attack to 1."),
    # VAN_EX1_583
    CardDefinition("priestess_of_elune", "伊露恩的女祭司", 6, 5, 4,
                   rarity="COMMON", effect_id="priestess_of_elune", target_rule="no_target",
                   description_zh="戰吼：恢復你的英雄 4 點生命。", description_en="Battlecry: Restore 4 Health to your hero."),
    # VAN_EX1_283
    CardDefinition("frost_elemental", "冰霜元素", 6, 5, 5,
                   rarity="COMMON", effect_id="frost_elemental", target_rule="any_character",
                   description_zh="戰吼：凍結一個角色。", description_en="Battlecry: Freeze a character."),
    # VAN_EX1_587
    CardDefinition("windspeaker", "語風者", 4, 3, 3,
                   card_class="SHAMAN", effect_id="windspeaker", target_rule="friendly_minion",
                   description_zh="戰吼：使一個友方手下獲得風怒。", description_en="Battlecry: Give a friendly minion Windfury."),
    # VAN_EX1_623
    CardDefinition("temple_enforcer", "神殿執行者", 6, 6, 6,
                   card_class="PRIEST", rarity="COMMON", effect_id="temple_enforcer", target_rule="friendly_minion",
                   description_zh="戰吼：使一個友方手下獲得 +3 生命。", description_en="Battlecry: Give a friendly minion +3 Health."),
    # VAN_NEW1_014
    CardDefinition("master_of_disguise", "偽裝大師", 4, 4, 4,
                   card_class="ROGUE", rarity="RARE", effect_id="master_of_disguise", target_rule="friendly_minion",
                   description_zh="戰吼：使一個友方手下獲得潛行。", description_en="Battlecry: Give a friendly minion Stealth."),
]


def register_classic_battlecries(registry):
    """Keep specialized registrations local to the card family."""
    from ..effects.effect import (BuffEffect, DamageEffect, DiscardRandomEffect, DrawEffect,
                                  FreezeEffect, GrantWindfuryEffect, HealEffect, SetAttackEffect)

    def target_damage(player_id, card, target, amount):
        return DamageEffect(target.player_id, amount, target_kind=target.kind.value,
                            target_id=target.entity_id, source_player_id=player_id,
                            source_id=card.instance_id)

    registry.register("fire_elemental", lambda s, p, c, t, r: [target_damage(p, c, t, 3)])
    registry.register("earthen_ring_farseer", lambda s, p, c, t, r: [
        HealEffect(t.player_id, 3, t.kind.value, t.entity_id, source_player_id=p, source_id=c.instance_id)])
    registry.register("injured_blademaster", lambda s, p, c, t, r: [
        DamageEffect(p, 4, target_kind="minion", target_id=c.instance_id,
                     source_player_id=p, source_id=c.instance_id)])
    for card_id in ("abusive_sergeant", "dark_iron_dwarf"):
        registry.register(card_id, lambda s, p, c, t, r: [
            BuffEffect(t.player_id, "minion", t.entity_id, attack=2, temporary=True)])
    registry.register("azure_drake", lambda s, p, c, t, r: [DrawEffect(p)])
    registry.register("felstalker", lambda s, p, c, t, r: [DiscardRandomEffect(p, r)])
    registry.register("doomguard", lambda s, p, c, t, r: [DiscardRandomEffect(p, r), DiscardRandomEffect(p, r)])
    registry.register("pit_lord", lambda s, p, c, t, r: [
        DamageEffect(p, 5, target_kind="hero", source_player_id=p, source_id=c.instance_id)])
    registry.register("flame_imp", lambda s, p, c, t, r: [
        DamageEffect(p, 3, target_kind="hero", source_player_id=p, source_id=c.instance_id)])
    registry.register("argent_protector", lambda s, p, c, t, r: [
        BuffEffect(t.player_id, "minion", t.entity_id, status="divine_shield")])
    registry.register("aldor_peacekeeper", lambda s, p, c, t, r: [SetAttackEffect(t.player_id, t.entity_id, 1)])
    registry.register("priestess_of_elune", lambda s, p, c, t, r: [HealEffect(p, 4, "hero", source_player_id=p, source_id=c.instance_id)])
    registry.register("frost_elemental", lambda s, p, c, t, r: [
        FreezeEffect(t.player_id, t.entity_id, t.kind.value)])
    registry.register("windspeaker", lambda s, p, c, t, r: [GrantWindfuryEffect(t.player_id, t.entity_id)])
    registry.register("temple_enforcer", lambda s, p, c, t, r: [
        BuffEffect(t.player_id, "minion", t.entity_id, health=3)])
    registry.register("master_of_disguise", lambda s, p, c, t, r: [
        BuffEffect(t.player_id, "minion", t.entity_id, status="stealth")])
