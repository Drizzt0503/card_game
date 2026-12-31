"""Classic cards that share the Silence effect."""
from ..domain.card import CardDefinition


CLASSIC_SILENCE_CARDS = [
    # VAN_CS2_203
    CardDefinition("ironbeak_owl", "鐵喙貓頭鷹", 2, 2, 1, tribe="BEAST", rarity="COMMON",
                   effect_id="ironbeak_owl", target_rule="any_minion",
                   description_zh="戰吼：沉默一個手下。", description_en="Battlecry: Silence a minion."),
    # VAN_EX1_048
    CardDefinition("spellbreaker", "破法者", 4, 4, 3, rarity="COMMON",
                   effect_id="spellbreaker", target_rule="any_minion",
                   description_zh="戰吼：沉默一個手下。", description_en="Battlecry: Silence a minion."),
    # VAN_EX1_245
    CardDefinition("earth_shock", "大地震擊", 1, 0, 0, card_class="SHAMAN", rarity="COMMON",
                   card_type="SPELL", effect_id="earth_shock", target_rule="any_minion",
                   description_zh="沉默一個手下，再對其造成 1 點傷害。",
                   description_en="Silence a minion, then deal 1 damage to it."),
    # VAN_EX1_332
    CardDefinition("silence", "沉默", 0, 0, 0, card_class="PRIEST", rarity="COMMON",
                   card_type="SPELL", effect_id="silence", target_rule="any_minion",
                   description_zh="沉默一個手下。", description_en="Silence a minion."),
    # VAN_EX1_626
    CardDefinition("mass_dispel", "群體驅魔", 4, 0, 0, card_class="PRIEST", rarity="RARE",
                   card_type="SPELL", effect_id="mass_dispel",
                   description_zh="沉默所有敵方手下。抽一張牌。",
                   description_en="Silence all enemy minions. Draw a card."),
]


def register_classic_silence(registry):
    from ..effects.effect import DamageEffect, DrawEffect
    from ..effects.silence import SilenceEffect, SilenceAllEnemyMinionsEffect
    for card_id in ("ironbeak_owl", "spellbreaker", "silence"):
        registry.register(card_id, lambda s, p, c, t, r: [SilenceEffect(t.player_id, t.entity_id)])
    registry.register("earth_shock", lambda s, p, c, t, r: [
        SilenceEffect(t.player_id, t.entity_id),
        DamageEffect(t.player_id, 1, target_kind="minion", target_id=t.entity_id,
                     source_player_id=p, source_id=c.instance_id, spell_damage=True)])
    registry.register("mass_dispel", lambda s, p, c, t, r: [
        SilenceAllEnemyMinionsEffect(p), DrawEffect(p)])
