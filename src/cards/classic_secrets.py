"""Classic secret cards use the hidden-zone subsystem."""
from ..domain.card import CardDefinition
from ..secrets.engine import can_set_secret, SetSecretEffect


CLASSIC_SECRET_CARDS = [
    # VAN_EX1_289
    CardDefinition("ice_barrier", "寒冰護體", 3, 0, 0, card_class="MAGE", rarity="COMMON",
                   card_type="SPELL", effect_id="ice_barrier",
                   description_zh="秘密：英雄遭到攻擊時，先獲得 8 點護甲。",
                   description_en="Secret: Gain 8 Armor before an attack hits your hero."),
    # VAN_EX1_594
    CardDefinition("vaporize", "氣化", 3, 0, 0, card_class="MAGE", rarity="RARE",
                   card_type="SPELL", effect_id="vaporize",
                   description_zh="秘密：摧毀攻擊你的英雄的敵方手下。",
                   description_en="Secret: Destroy a minion that attacks your hero."),
    # VAN_EX1_610
    CardDefinition("explosive_trap", "爆炸陷阱", 2, 0, 0, card_class="HUNTER", rarity="COMMON",
                   card_type="SPELL", effect_id="explosive_trap",
                   description_zh="秘密：英雄被攻擊時對所有敵人造成 2 點傷害。",
                   description_en="Secret: Deal 2 damage to enemies when your hero is attacked."),
    # VAN_EX1_609
    CardDefinition("snipe", "狙擊", 2, 0, 0, card_class="HUNTER", rarity="COMMON",
                   card_type="SPELL", effect_id="snipe",
                   description_zh="秘密：對手打出手下後，對其造成 4 點傷害。",
                   description_en="Secret: Deal 4 damage to a minion after the opponent plays it."),
    # VAN_EX1_379
    CardDefinition("repentance", "懺悔", 1, 0, 0, card_class="PALADIN", rarity="COMMON",
                   card_type="SPELL", effect_id="repentance",
                   description_zh="秘密：對手打出手下後，使其生命變為 1。",
                   description_en="Secret: Set a minion's Health to 1 after the opponent plays it."),
    # VAN_EX1_611
    CardDefinition("freezing_trap", "冰凍陷阱", 2, 0, 0, card_class="HUNTER", rarity="COMMON",
                   card_type="SPELL", effect_id="freezing_trap",
                   description_zh="秘密：將進攻的敵方手下退回手牌，使其費用增加 2。",
                   description_en="Secret: Return an attacking enemy minion to hand; it costs 2 more."),
    # VAN_EX1_130
    CardDefinition("noble_sacrifice", "光榮犧牲", 1, 0, 0, card_class="PALADIN", rarity="COMMON",
                   card_type="SPELL", effect_id="noble_sacrifice",
                   description_zh="秘密：敵方進攻時召喚 2/1 防衛者接下攻擊。",
                   description_en="Secret: Summon a 2/1 Defender to intercept an attack."),
    # VAN_EX1_554
    CardDefinition("snake_trap", "放蛇陷阱", 2, 0, 0, card_class="HUNTER", rarity="EPIC",
                   card_type="SPELL", effect_id="snake_trap",
                   description_zh="秘密：你的手下受到攻擊時，召喚三條 1/1 蛇。",
                   description_en="Secret: Summon three 1/1 Snakes when a friendly minion is attacked."),
    # VAN_EX1_287
    CardDefinition("counterspell", "法術反制", 3, 0, 0, card_class="MAGE", rarity="RARE",
                   card_type="SPELL", effect_id="counterspell",
                   description_zh="秘密：反制對手施放的法術。",
                   description_en="Secret: Counter a spell cast by your opponent."),
    # VAN_EX1_294
    CardDefinition("mirror_entity", "鏡像體", 3, 0, 0, card_class="MAGE", rarity="COMMON",
                   card_type="SPELL", effect_id="mirror_entity",
                   description_zh="秘密：對手打出手下時，召喚其分身。",
                   description_en="Secret: Summon a copy of a minion played by your opponent."),
    # VAN_EX1_136
    CardDefinition("redemption", "救贖", 1, 0, 0, card_class="PALADIN", rarity="COMMON",
                   card_type="SPELL", effect_id="redemption",
                   description_zh="秘密：友方手下死亡時，將其以 1 生命復活。",
                   description_en="Secret: Return a friendly minion to life with 1 Health."),
    # VAN_EX1_132
    CardDefinition("eye_for_an_eye", "以眼還眼", 1, 0, 0, card_class="PALADIN", rarity="COMMON",
                   card_type="SPELL", effect_id="eye_for_an_eye",
                   description_zh="秘密：英雄受到傷害時，對敵方英雄造成等量傷害。",
                   description_en="Secret: Deal equal damage to the enemy hero when yours is damaged."),
    # VAN_EX1_295
    CardDefinition("ice_block", "寒冰屏障", 3, 0, 0, card_class="MAGE", rarity="EPIC",
                   card_type="SPELL", effect_id="ice_block",
                   description_zh="秘密：擋下英雄的致死傷害，本回合免疫。",
                   description_en="Secret: Prevent fatal damage to your hero and grant immunity this turn."),
    # VAN_EX1_533
    CardDefinition("misdirection", "誤導", 2, 0, 0, card_class="HUNTER", rarity="RARE",
                   card_type="SPELL", effect_id="misdirection",
                   description_zh="秘密：敵方攻擊英雄時，改為攻擊另一個隨機角色。",
                   description_en="Secret: Redirect an attack on your hero to another random character."),
    # VAN_tt_010
    CardDefinition("spellbender", "法術扭曲者", 3, 0, 0, card_class="MAGE", rarity="EPIC",
                   card_type="SPELL", effect_id="spellbender",
                   description_zh="秘密：對手以手下為法術目標時，召喚 1/3 手下接下法術。",
                   description_en="Secret: Summon a 1/3 minion as the new target of an enemy spell targeting a minion."),
]


def _play_secret(state, player_id, card, target, rng):
    if not can_set_secret(state, player_id, card.card_id):
        raise ValueError("秘密已存在或已達上限")
    return [SetSecretEffect(player_id, card)]


def register_classic_secrets(registry):
    for card in CLASSIC_SECRET_CARDS:
        registry.register(card.card_id, _play_secret)
