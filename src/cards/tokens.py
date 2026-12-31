from ..domain.card import CardDefinition, CardInstance


TOKEN_DEFINITIONS = {
    "excess_mana": CardDefinition(
        "excess_mana", "Excess Mana", 0, 0, 0,
        card_class="DRUID", rarity="TOKEN", card_type="SPELL", collectible=False,
        effect_id="excess_mana", description_zh="抽一張牌。", description_en="Draw a card.",
    ),
    "healing_totem": CardDefinition(
        "healing_totem", "Healing Totem", 1, 0, 2,
        tribe="TOTEM", card_class="SHAMAN", rarity="TOKEN", collectible=False,
        trigger_ids=("end_turn_heal_friendly_minions",),
        description_zh="你的回合結束時，恢復所有友方手下 1 點生命。",
        description_en="At the end of your turn, restore 1 Health to all friendly minions.",
    ),
    "stoneclaw_totem": CardDefinition(
        "stoneclaw_totem", "Stoneclaw Totem", 1, 0, 2,
        tribe="TOTEM", card_class="SHAMAN", rarity="TOKEN", collectible=False,
        description_zh="嘲諷。", description_en="Taunt.", initial_statuses=("taunt",),
    ),
    "searing_totem": CardDefinition(
        "searing_totem", "Searing Totem", 1, 1, 1,
        tribe="TOTEM", card_class="SHAMAN", rarity="TOKEN", collectible=False,
    ),
    "wrath_of_air_totem": CardDefinition(
        "wrath_of_air_totem", "Wrath of Air Totem", 1, 0, 2,
        tribe="TOTEM", card_class="SHAMAN", rarity="TOKEN", collectible=False, spell_power=1,
    ),
    "silver_hand_recruit": CardDefinition(
        "silver_hand_recruit", "Silver Hand Recruit", 1, 1, 1,
        card_class="PALADIN", rarity="TOKEN", collectible=False,
    ),
    "mirror_image_token": CardDefinition(
        "mirror_image_token", "Mirror Image", 0, 0, 2,
        card_class="MAGE", rarity="TOKEN", collectible=False,
        description_zh="嘲諷。", description_en="Taunt.", initial_statuses=("taunt",),
    ),
    "boar": CardDefinition(
        "boar", "野豬", 1, 1, 1, tribe="BEAST", rarity="TOKEN", collectible=False,
    ),
    "mechanical_dragonling": CardDefinition(
        "mechanical_dragonling", "機械幼龍", 1, 2, 1,
        tribe="MECHANICAL", rarity="TOKEN", collectible=False,
    ),
    "murloc_scout": CardDefinition(
        "murloc_scout", "魚人斥候", 0, 1, 1,
        tribe="MURLOC", card_class="NEUTRAL", rarity="TOKEN", collectible=False,
    ),
    "spirit_wolf": CardDefinition(
        "spirit_wolf", "幽靈狼", 2, 2, 3, card_class="SHAMAN",
        rarity="TOKEN", collectible=False, description_zh="嘲諷。",
        description_en="Taunt.", initial_statuses=("taunt",),
    ),
    "sheep": CardDefinition(
        "sheep", "綿羊", 0, 1, 1, tribe="BEAST", rarity="TOKEN", collectible=False,
    ),
    "huffer": CardDefinition("huffer", "呼呼", 3, 4, 2, tribe="BEAST", card_class="HUNTER", rarity="TOKEN", collectible=False,
                             description_zh="衝鋒。", description_en="Charge.", initial_statuses=("charge",)),
    "misha": CardDefinition("misha", "米莎", 3, 4, 4, tribe="BEAST", card_class="HUNTER", rarity="TOKEN", collectible=False,
                            description_zh="嘲諷。", description_en="Taunt.", initial_statuses=("taunt",)),
    "leokk": CardDefinition("leokk", "雷歐克", 3, 2, 4, tribe="BEAST", card_class="HUNTER", rarity="TOKEN", collectible=False,
                            aura_ids=("buff_other_minions_attack",),
                            description_zh="你的其他手下獲得 +1 攻擊力。", description_en="Your other minions have +1 Attack."),
    "frog": CardDefinition(
        "frog", "青蛙", 0, 0, 1, tribe="BEAST",
        rarity="TOKEN", collectible=False, initial_statuses=("taunt",),
        description_zh="嘲諷。", description_en="Taunt.",
    ),
    "baine_bloodhoof": CardDefinition("baine_bloodhoof", "貝恩‧血蹄", 4, 4, 5, rarity="TOKEN", collectible=False),
    "hyena": CardDefinition("hyena", "土狼", 2, 2, 2, tribe="BEAST", card_class="HUNTER", rarity="TOKEN", collectible=False),
    "damaged_golem": CardDefinition("damaged_golem", "損壞的魔像", 1, 2, 1, tribe="MECHANICAL", rarity="TOKEN", collectible=False),
    "finkle_einhorn": CardDefinition("finkle_einhorn", "芬克‧恩霍爾", 3, 3, 3, rarity="TOKEN", collectible=False),
    "defender": CardDefinition("defender", "防衛者", 1, 2, 1, card_class="PALADIN", rarity="TOKEN", collectible=False),
    "snake": CardDefinition("snake", "蛇", 0, 1, 1, tribe="BEAST", card_class="HUNTER", rarity="TOKEN", collectible=False),
    "panther": CardDefinition("panther", "獵豹", 2, 3, 2, tribe="BEAST", card_class="DRUID", rarity="TOKEN", collectible=False),
    "violet_apprentice": CardDefinition("violet_apprentice", "紫羅蘭學徒", 0, 1, 1, rarity="TOKEN", collectible=False),
    "gnoll": CardDefinition("gnoll", "豺狼人", 2, 2, 2, rarity="TOKEN", collectible=False, initial_statuses=("taunt",)),
    "imp": CardDefinition("imp", "小鬼", 1, 1, 1, tribe="DEMON", rarity="TOKEN", collectible=False),
    "spellbender_token": CardDefinition("spellbender_token", "法術扭曲者", 0, 1, 3, card_class="MAGE", rarity="TOKEN", collectible=False),
    "worthless_imp": CardDefinition("worthless_imp", "無用的小鬼", 1, 1, 1, tribe="DEMON", card_class="WARLOCK", rarity="TOKEN", collectible=False),
    "shadow_of_nothing": CardDefinition("shadow_of_nothing", "虛無之影", 0, 0, 1, card_class="PRIEST", rarity="TOKEN", collectible=False, initial_statuses=("destroy_at_turn_end",)),

    "squire": CardDefinition("squire", "侍從", 1, 2, 2, rarity="TOKEN", collectible=False),
    "whelp": CardDefinition("whelp", "幼龍", 1, 1, 1, tribe="DRAGON", rarity="TOKEN", collectible=False),
    "hound": CardDefinition("hound", "獵犬", 1, 1, 1, tribe="BEAST", card_class="HUNTER", rarity="TOKEN",
                           collectible=False, initial_statuses=("charge",)),
    "taunt_treant": CardDefinition("taunt_treant", "樹人", 2, 2, 2, card_class="DRUID", rarity="TOKEN",
                                   collectible=False, initial_statuses=("taunt",)),

    "defias_bandit": CardDefinition("defias_bandit", "迪菲亞強盜", 1, 2, 1, card_class="ROGUE", rarity="TOKEN", collectible=False),

    "forest_treant": CardDefinition("forest_treant", "樹人", 1, 2, 2, card_class="DRUID", rarity="TOKEN", collectible=False),

    "charge_treant": CardDefinition("charge_treant", "樹人", 1, 2, 2, card_class="DRUID", rarity="TOKEN", collectible=False,
                                    initial_statuses=("charge", "destroy_at_turn_end")),

    "druid_claw_cat": CardDefinition("druid_claw_cat","利爪德魯伊（獵豹）",5,4,4,card_class="DRUID",rarity="TOKEN",collectible=False,
                                    initial_statuses=("charge",)),
    "druid_claw_bear": CardDefinition("druid_claw_bear","利爪德魯伊（巨熊）",5,4,6,card_class="DRUID",rarity="TOKEN",collectible=False,
                                     initial_statuses=("taunt",)),
    "devilsaur": CardDefinition("devilsaur","魔暴龍",5,5,5,tribe="BEAST",rarity="TOKEN",collectible=False),
    "squirrel": CardDefinition("squirrel","松鼠",1,1,1,tribe="BEAST",rarity="TOKEN",collectible=False),

    "flame_of_azzinoth": CardDefinition("flame_of_azzinoth","埃辛諾斯之焰",1,2,1,rarity="TOKEN",collectible=False),

    "infernal": CardDefinition("infernal","煉獄火",6,6,6,tribe="DEMON",card_class="WARLOCK",rarity="TOKEN",collectible=False),

    "bananas": CardDefinition("bananas","香蕉",1,0,0,rarity="TOKEN",collectible=False,card_type="SPELL",
                              effect_id="bananas",target_rule="any_minion",description_zh="一個手下 +1/+1。",
                              description_en="Give a minion +1/+1."),

    "laughing_sister": CardDefinition("laughing_sister","歡笑姊妹",3,3,5,card_class="DREAM",rarity="TOKEN",collectible=False,
                                     initial_statuses=("cant_be_targeted_by_spells","cant_be_targeted_by_hero_powers")),
    "ysera_awakens": CardDefinition("ysera_awakens","伊瑟拉甦醒",2,0,0,card_class="DREAM",rarity="TOKEN",collectible=False,card_type="SPELL",
                                    effect_id="ysera_awakens",description_zh="除伊瑟拉外所有角色受到 5 傷害。",
                                    description_en="Deal 5 damage to all characters except Ysera."),
    "emerald_drake": CardDefinition("emerald_drake","翡翠幼龍",4,7,6,tribe="DRAGON",card_class="DREAM",rarity="TOKEN",collectible=False),
    "dream": CardDefinition("dream","夢境",0,0,0,card_class="DREAM",rarity="TOKEN",collectible=False,card_type="SPELL",effect_id="dream",
                            target_rule="any_minion",description_zh="將手下返回手牌。",description_en="Return a minion to hand."),
    "nightmare": CardDefinition("nightmare","夢魘",0,0,0,card_class="DREAM",rarity="TOKEN",collectible=False,card_type="SPELL",effect_id="nightmare",
                                target_rule="any_minion",description_zh="手下 +5/+5，於你的下回合開始時死亡。",
                                description_en="Give a minion +5/+5; destroy it at the start of your next turn."),

    "i_am_murloc": CardDefinition("i_am_murloc","我是魚人",4,0,0,rarity="TOKEN",collectible=False,card_type="SPELL",
                                  effect_id="i_am_murloc",description_zh="召喚三至五個 1/1 魚人。",description_en="Summon 3, 4 or 5 1/1 Murlocs."),
    "rogues_do_it": CardDefinition("rogues_do_it","盜賊從背後來",4,0,0,rarity="TOKEN",collectible=False,card_type="SPELL",
                                  effect_id="rogues_do_it",target_rule="any_character",description_zh="造成 4 傷害，抽一張牌。",description_en="Deal 4 damage and draw a card."),
    "power_of_the_horde": CardDefinition("power_of_the_horde","部落的力量",4,0,0,rarity="TOKEN",collectible=False,card_type="SPELL",
                                        effect_id="power_of_the_horde",description_zh="召喚隨機部落戰士。",description_en="Summon a random Horde Warrior."),
    "power_chord_murloc": CardDefinition("power_chord_murloc","魚人",0,1,1,tribe="MURLOC",rarity="TOKEN",collectible=False),

    "homing_chicken": CardDefinition("homing_chicken","導航小雞",1,0,1,rarity="TOKEN",collectible=False,tribe="MECHANICAL",
                                     trigger_ids=("start_turn_homing_chicken",),description_zh="回合開始時摧毀自身並抽三張牌。"),
    "repair_bot": CardDefinition("repair_bot","修理機器人",1,0,3,rarity="TOKEN",collectible=False,tribe="MECHANICAL",
                                  trigger_ids=("end_turn_repair_bot",),description_zh="回合結束時隨機治療受傷角色 6 點生命。"),
    "emboldener_3000": CardDefinition("emboldener_3000","強化機器人3000",1,0,4,rarity="TOKEN",collectible=False,tribe="MECHANICAL",
                                      trigger_ids=("end_turn_embolden",),description_zh="回合結束時隨機手下 +1/+1。"),
    "poultryizer": CardDefinition("poultryizer","變雞器",1,0,3,rarity="TOKEN",collectible=False,tribe="MECHANICAL",
                                   trigger_ids=("start_turn_poultryize",),description_zh="回合開始時將隨機手下變為 1/1 小雞。"),
    "invention_chicken": CardDefinition("invention_chicken","小雞",0,1,1,rarity="TOKEN",collectible=False,tribe="BEAST"),

}


def make_token(card_id: str, instance_id: int) -> CardInstance:
    try:
        definition = TOKEN_DEFINITIONS[card_id]
    except KeyError:
        raise ValueError(f"Unknown token: {card_id}") from None
    return CardInstance(instance_id, definition)
