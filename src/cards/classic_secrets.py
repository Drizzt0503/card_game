"""Classic secret cards use the hidden-zone subsystem."""
from ..domain.card import CardDefinition
from ..secrets.engine import can_set_secret, SetSecretEffect


CLASSIC_SECRET_CARDS = [
    # VAN_EX1_289
    CardDefinition("ice_barrier", "寒冰護體", 3, 0, 0, card_class="MAGE", rarity="COMMON",
                   card_type="SPELL", effect_id="ice_barrier",
                   description_zh="秘密：英雄遭到攻擊時，先獲得 8 點護甲。",
                   description_en="Secret: Gain 8 Armor before an attack hits your hero."),
]


def _play_secret(state, player_id, card, target, rng):
    if not can_set_secret(state, player_id, card.card_id):
        raise ValueError("秘密已存在或已達上限")
    return [SetSecretEffect(player_id, card)]


def register_classic_secrets(registry):
    for card in CLASSIC_SECRET_CARDS:
        registry.register(card.card_id, _play_secret)
