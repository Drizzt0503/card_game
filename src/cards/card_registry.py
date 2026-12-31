from ..domain.card import CardDefinition
from .classic_keywords import CLASSIC_KEYWORD_CARDS
from .classic_battlecries import CLASSIC_BATTLECRY_CARDS
from .classic_deathrattles import CLASSIC_DEATHRATTLE_CARDS
from .classic_silence import CLASSIC_SILENCE_CARDS
from .classic_damage_spells import CLASSIC_DAMAGE_SPELLS
from .classic_destroy_spells import CLASSIC_DESTROY_SPELLS
from .classic_freeze_spells import CLASSIC_FREEZE_SPELLS
from .classic_heal_spells import CLASSIC_HEAL_SPELLS
from .classic_adjacent_spells import CLASSIC_ADJACENT_SPELLS
from .classic_secrets import CLASSIC_SECRET_CARDS
from .classic_cost_spells import CLASSIC_COST_SPELLS
from .classic_weapons import CLASSIC_WEAPON_CARDS
from .classic_choose_one import CLASSIC_CHOOSE_ONE_CARDS
from .classic_stat_spells import CLASSIC_STAT_SPELLS
from .classic_reactive_minions import CLASSIC_REACTIVE_MINIONS
from .classic_death_listeners import CLASSIC_DEATH_LISTENERS
from .classic_play_listeners import CLASSIC_PLAY_LISTENERS
from .classic_turn_minions import CLASSIC_TURN_MINIONS
from .classic_aura_minions import CLASSIC_AURA_MINIONS
from .classic_cost_auras import CLASSIC_COST_AURAS
from .classic_timed_costs import CLASSIC_TIMED_COSTS
from .classic_adjacent_battlecries import CLASSIC_ADJACENT_BATTLECRIES
from .classic_summon_listeners import CLASSIC_SUMMON_LISTENERS
from .classic_removal_battlecries import CLASSIC_REMOVAL_BATTLECRIES
from .classic_dynamic_minions import CLASSIC_DYNAMIC_MINIONS
from .classic_conditional_costs import CLASSIC_CONDITIONAL_COSTS
from .classic_resource_battlecries import CLASSIC_RESOURCE_BATTLECRIES
from .classic_weapon_battlecries import CLASSIC_WEAPON_MINIONS
from .classic_conditional_damage import CLASSIC_CONDITIONAL_DAMAGE
from .classic_random_spells import CLASSIC_RANDOM_SPELLS
from .classic_sacrifice_spells import CLASSIC_SACRIFICE_SPELLS
from .classic_deck_resources import CLASSIC_DECK_RESOURCES
from .classic_summon_cards import CLASSIC_SUMMON_CARDS
from .classic_special_battlecries import CLASSIC_SPECIAL_BATTLECRIES
from .classic_combo_minions import CLASSIC_COMBO_MINIONS
from .classic_poison import CLASSIC_POISON_CARDS
from .classic_death_enchantments import CLASSIC_DEATH_ENCHANTMENTS
from .classic_timed_spells import CLASSIC_TIMED_SPELLS
from .classic_misc_spells import CLASSIC_MISC_SPELLS
from .classic_transform_cards import CLASSIC_TRANSFORM_CARDS
from .classic_extra_listeners import CLASSIC_EXTRA_LISTENERS
from .classic_combat_auras import CLASSIC_COMBAT_AURAS
from .classic_healing_auras import CLASSIC_HEALING_AURAS
from .classic_hero_replacements import CLASSIC_HERO_REPLACEMENTS
from .classic_random_battlecries import CLASSIC_RANDOM_BATTLECRIES
from .classic_dream_cards import CLASSIC_DREAM_CARDS
from .classic_promo_spells import CLASSIC_PROMO_SPELLS
from .classic_inventions import CLASSIC_INVENTIONS


CARD_DEFINITIONS = [
    CardDefinition("the_coin", "幸運幣", 0, 0, 0, card_type="SPELL", collectible=False,
                   effect_id="the_coin", description_zh="本回合獲得 1 點 Mana。", description_en="Gain 1 Mana this turn."),
    CardDefinition("acidic_swamp_ooze", "酸性沼澤軟泥怪", 2, 3, 2, effect_id="acidic_swamp_ooze", description_zh="戰吼：摧毀敵方武器。", description_en="Battlecry: Destroy your opponent's weapon."),
    CardDefinition("archmage", "大法師", 6, 4, 7, spell_power=1),
    CardDefinition("bloodfen_raptor", "血沼迅猛龍", 2, 3, 2, tribe="BEAST"),
    CardDefinition("bluegill_warrior", "藍鰓戰士", 2, 2, 1, tribe="MURLOC", description_zh="衝鋒。", description_en="Charge.", initial_statuses=("charge",)),
    CardDefinition("boulderfist_ogre", "石拳巨魔", 6, 6, 7),
    CardDefinition("chillwind_yeti", "冰風雪人", 4, 4, 5),
    CardDefinition("core_hound", "熔核犬", 7, 9, 5, tribe="BEAST"),
    CardDefinition("dalaran_mage", "達拉然法師", 3, 1, 4, spell_power=1),
    CardDefinition("darkscale_healer", "暗鱗治療者", 5, 4, 5, effect_id="darkscale_healer", description_zh="戰吼：恢復所有友方角色 2 點生命。", description_en="Battlecry: Restore 2 Health to all friendly characters."),
    CardDefinition("dragonling_mechanic", "機械幼龍技師", 4, 2, 4, effect_id="dragonling_mechanic", description_zh="戰吼：召喚一個 2/1 機械幼龍。", description_en="Battlecry: Summon a 2/1 Mechanical Dragonling."),
    CardDefinition("elven_archer", "精靈弓箭手", 1, 1, 1, effect_id="elven_archer", target_rule="any_character", description_zh="戰吼：造成 1 點傷害。", description_en="Battlecry: Deal 1 damage."),
    CardDefinition("booty_bay_bodyguard", "藏寶海灣保鏢", 5, 5, 4, initial_statuses=("taunt",)),
    CardDefinition("frostwolf_grunt", "霜狼步兵", 2, 2, 2, initial_statuses=("taunt",)),
    CardDefinition("frostwolf_warlord", "霜狼督軍", 5, 4, 4, effect_id="frostwolf_warlord", description_zh="戰吼：你的每個其他友方手下使其獲得 +1/+1。", description_en="Battlecry: Gain +1/+1 for each other friendly minion."),
    CardDefinition("gnomish_inventor", "侏儒發明家", 4, 2, 4, effect_id="gnomish_inventor", description_zh="戰吼：抽一張牌。", description_en="Battlecry: Draw a card."),
    CardDefinition("goldshire_footman", "閃金鎮步兵", 1, 1, 2, initial_statuses=("taunt",)),
    CardDefinition("grimscale_oracle", "厲鱗神諭者", 1, 1, 1, tribe="MURLOC", aura_ids=("buff_other_murlocs_attack",),
                   description_zh="所有其他魚人獲得 +1 攻擊力。", description_en="ALL other Murlocs have +1 Attack."),
    CardDefinition("gurubashi_berserker", "古拉巴什狂暴者", 5, 2, 7,
                   trigger_ids=("gain_3_attack_on_damage",), description_zh="每當此手下受到傷害，獲得 +3 攻擊力。",
                   description_en="Whenever this minion takes damage, gain +3 Attack."),
    CardDefinition("ironforge_rifleman", "鐵爐堡火槍手", 3, 2, 2, effect_id="ironforge_rifleman", target_rule="any_character", description_zh="戰吼：造成 1 點傷害。", description_en="Battlecry: Deal 1 damage."),
    CardDefinition("ironfur_grizzly", "鐵皮灰熊", 3, 3, 3, tribe="BEAST", initial_statuses=("taunt",)),
    CardDefinition("kobold_geomancer", "狗頭人地卜師", 2, 2, 2, spell_power=1),
    CardDefinition("lord_of_the_arena", "競技場之王", 6, 6, 5, initial_statuses=("taunt",)),
    CardDefinition("magma_rager", "熔岩暴怒者", 3, 5, 1),
    CardDefinition("murloc_raider", "魚人劫掠者", 1, 2, 1, tribe="MURLOC"),
    CardDefinition("murloc_tidehunter", "魚人海潮術士", 2, 2, 1, tribe="MURLOC", effect_id="murloc_tidehunter", description_zh="戰吼：召喚一個 1/1 魚人斥候。", description_en="Battlecry: Summon a 1/1 Murloc Scout."),
    CardDefinition("nightblade", "夜刃刺客", 5, 4, 4, effect_id="nightblade", description_zh="戰吼：對敵方英雄造成 3 點傷害。", description_en="Battlecry: Deal 3 damage to the enemy hero."),
    CardDefinition("novice_engineer", "見習工程師", 2, 1, 1, effect_id="novice_engineer", description_zh="戰吼：抽一張牌。", description_en="Battlecry: Draw a card."),
    CardDefinition("oasis_snapjaw", "綠洲鉗嘴龜", 4, 2, 7, tribe="BEAST"),
    CardDefinition("ogre_magi", "食人魔法師", 4, 4, 4, spell_power=1),
    CardDefinition("raid_leader", "團隊隊長", 3, 2, 2, aura_ids=("buff_other_minions_attack",)),
    CardDefinition("razorfen_hunter", "剃刀沼澤獵人", 3, 2, 3, effect_id="razorfen_hunter", description_zh="戰吼：召喚一個 1/1 野豬。", description_en="Battlecry: Summon a 1/1 Boar."),
    CardDefinition("reckless_rocketeer", "魯莽火箭手", 6, 5, 2, description_zh="衝鋒。", description_en="Charge.", initial_statuses=("charge",)),
    CardDefinition("river_crocolisk", "闊步鱷魚", 2, 2, 3, tribe="BEAST"),
    CardDefinition("senjin_shieldmasta", "森金御盾大師", 4, 3, 5, initial_statuses=("taunt",)),
    CardDefinition("shattered_sun_cleric", "破碎之日教士", 3, 3, 2, effect_id="shattered_sun_cleric", target_rule="friendly_minion", description_zh="戰吼：使一個友方手下獲得 +1/+1。", description_en="Battlecry: Give a friendly minion +1/+1."),
    CardDefinition("silverback_patriarch", "銀背族長", 3, 1, 4, tribe="BEAST", initial_statuses=("taunt",)),
    CardDefinition("stonetusk_boar", "石牙野豬", 1, 1, 1, tribe="BEAST", description_zh="衝鋒。", description_en="Charge.", initial_statuses=("charge",)),
    CardDefinition("stormpike_commando", "霜狼步兵隊長", 5, 4, 2, effect_id="stormpike_commando", target_rule="any_character", description_zh="戰吼：造成 2 點傷害。", description_en="Battlecry: Deal 2 damage."),
    CardDefinition("stormwind_champion", "暴風城勇士", 7, 6, 6, aura_ids=("buff_other_minions_attack_health",)),
    CardDefinition("stormwind_knight", "暴風城騎士", 4, 2, 5, description_zh="衝鋒。", description_en="Charge.", initial_statuses=("charge",)),
    CardDefinition("voodoo_doctor", "巫醫", 1, 2, 1, effect_id="voodoo_doctor", target_rule="any_character", description_zh="戰吼：恢復 2 點生命。", description_en="Battlecry: Restore 2 Health."),
    CardDefinition("war_golem", "戰爭魔像", 7, 7, 7),
    CardDefinition("wolfrider", "狼騎兵", 3, 3, 1, description_zh="衝鋒。", description_en="Charge.", initial_statuses=("charge",)),
    CardDefinition(
        "arcane_intellect", "秘法智力", 3, 0, 0,
        card_class="MAGE", card_type="SPELL", effect_id="arcane_intellect",
        description_zh="抽兩張牌。", description_en="Draw 2 cards.",
    ),
    CardDefinition(
        "fireball", "火球術", 4, 0, 0,
        card_class="MAGE", card_type="SPELL", effect_id="fireball",
        target_rule="any_character",
        description_zh="造成 6 點傷害。", description_en="Deal 6 damage.",
    ),
    CardDefinition(
        "frostbolt", "冰霜箭", 2, 0, 0,
        card_class="MAGE", card_type="SPELL", effect_id="frostbolt",
        target_rule="any_character",
        description_zh="造成 3 點傷害，並使其凍結。", description_en="Deal 3 damage and Freeze it.",
    ),
    CardDefinition(
        "mirror_image", "鏡像", 1, 0, 0,
        card_class="MAGE", card_type="SPELL", effect_id="mirror_image",
        description_zh="召喚兩個 0/2 並具有嘲諷的幻象。", description_en="Summon two 0/2 minions with Taunt.",
    ),
    CardDefinition("innervate", "啟動", 0, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="innervate", description_zh="本回合獲得 2 點 Mana。", description_en="Gain 2 Mana this turn."),
    CardDefinition("wild_growth", "野性成長", 2, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="wild_growth", description_zh="獲得一個空的 Mana 水晶。", description_en="Gain an empty Mana Crystal."),
    CardDefinition("healing_touch", "治療之觸", 3, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="healing_touch", target_rule="any_character",
                   description_zh="恢復 8 點生命。", description_en="Restore 8 Health."),
    CardDefinition("claw", "爪擊", 1, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="claw", description_zh="本回合獲得 +2 攻擊力，並獲得 2 點護甲。", description_en="Gain +2 Attack this turn and 2 Armor."),
    CardDefinition("fiery_war_axe", "熾炎戰斧", 2, 3, 0, durability=2, card_class="WARRIOR", card_type="WEAPON",
                   effect_id="fiery_war_axe", description_zh="裝備一把 3/2 的武器。", description_en="Equip a 3/2 weapon."),
    CardDefinition("arcanite_reaper", "奧金斧", 5, 5, 0, durability=2, card_class="WARRIOR", card_type="WEAPON",
                   effect_id="arcanite_reaper", description_zh="裝備一把 5/2 的武器。", description_en="Equip a 5/2 weapon."),
    CardDefinition("execute", "斬殺", 1, 0, 0, card_class="WARRIOR", card_type="SPELL",
                   effect_id="execute", target_rule="damaged_enemy_minion",
                   description_zh="摧毀一個受傷的敵方手下。", description_en="Destroy a damaged enemy minion."),
    CardDefinition("shield_block", "盾牌格擋", 3, 0, 0, card_class="WARRIOR", card_type="SPELL",
                   effect_id="shield_block", description_zh="獲得 5 點護甲。抽一張牌。", description_en="Gain 5 Armor. Draw a card."),
    CardDefinition("arcane_shot", "秘法射擊", 1, 0, 0, card_class="HUNTER", card_type="SPELL",
                   effect_id="arcane_shot", target_rule="any_character",
                   description_zh="造成 2 點傷害。", description_en="Deal 2 damage."),
    CardDefinition("hunters_mark", "獵人印記", 0, 0, 0, card_class="HUNTER", card_type="SPELL",
                   effect_id="hunters_mark", target_rule="any_minion",
                   description_zh="使一個手下的生命值變為 1。", description_en="Set a minion's Health to 1."),
    CardDefinition("tracking", "追蹤", 1, 0, 0, card_class="HUNTER", card_type="SPELL",
                   effect_id="tracking", description_zh="查看牌庫頂端三張牌，選一張加入手牌，其餘移除。", description_en="Look at the top three cards of your deck. Draw one and discard the others."),
    CardDefinition("holy_smite", "神聖懲擊", 1, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="holy_smite", target_rule="any_character",
                   description_zh="造成 2 點傷害。", description_en="Deal 2 damage."),
    CardDefinition("power_word_shield", "真言術：盾", 1, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="power_word_shield", target_rule="any_minion",
                   description_zh="使一個手下獲得 +2 生命值。抽一張牌。", description_en="Give a minion +2 Health. Draw a card."),
    CardDefinition("shadow_word_pain", "暗言術：痛", 2, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="shadow_word_pain", target_rule="any_minion_attack_le_3",
                   description_zh="摧毀一個攻擊力小於或等於 3 的手下。", description_en="Destroy a minion with 3 or less Attack."),
    CardDefinition("holy_nova", "神聖新星", 5, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="holy_nova", description_zh="對所有敵方角色造成 2 點傷害，並恢復友方角色 2 點生命。", description_en="Deal 2 damage to all enemies and restore 2 Health to friendly characters."),
    CardDefinition("blessing_of_might", "力量祝福", 1, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="blessing_of_might", target_rule="any_minion",
                   description_zh="使一個手下獲得 +3 攻擊力。", description_en="Give a minion +3 Attack."),
    CardDefinition("holy_light", "聖光術", 2, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="holy_light", target_rule="any_character",
                   description_zh="恢復 6 點生命。", description_en="Restore 6 Health."),
    CardDefinition("consecration", "奉獻", 4, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="consecration", description_zh="對敵方角色造成 2 點傷害。", description_en="Deal 2 damage to enemy characters."),
    CardDefinition("hammer_of_wrath", "憤怒之錘", 4, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="hammer_of_wrath", target_rule="any_character",
                   description_zh="造成 3 點傷害。抽一張牌。", description_en="Deal 3 damage. Draw a card."),
    CardDefinition("hand_of_protection", "保護之手", 1, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="hand_of_protection", target_rule="any_minion",
                   description_zh="賦予一個手下聖盾。", description_en="Give a minion Divine Shield."),
    CardDefinition("deadly_poison", "致命毒藥", 1, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="deadly_poison", description_zh="使你的武器獲得 +2 攻擊力。", description_en="Give your weapon +2 Attack."),
    CardDefinition("eviscerate", "剔骨", 2, 0, 0, rarity="COMMON", card_class="ROGUE", card_type="SPELL",
                   effect_id="eviscerate", target_rule="any_character",
                   description_zh="造成 2 點傷害。連擊：改為造成 4 點傷害。", description_en="Deal 2 damage. Combo: Deal 4 damage instead."),
    CardDefinition("backstab", "背刺", 0, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="backstab", target_rule="undamaged_minion",
                   description_zh="對一個未受傷的手下造成 2 點傷害。", description_en="Deal 2 damage to an undamaged minion."),
    CardDefinition("sinister_strike", "邪惡攻擊", 1, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="sinister_strike", description_zh="對敵方英雄造成 3 點傷害。", description_en="Deal 3 damage to the enemy hero."),
    CardDefinition("lightning_bolt", "閃電箭", 1, 0, 0, rarity="COMMON", card_class="SHAMAN", card_type="SPELL",
                   effect_id="lightning_bolt", target_rule="any_character",
                   description_zh="造成 3 點傷害。超載：(1)。", description_en="Deal 3 damage. Overload: (1).", overload=1),
    CardDefinition("rockbiter_weapon", "石化武器", 1, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="rockbiter_weapon", target_rule="friendly_character", description_zh="本回合使一個友方角色獲得 +3 攻擊力。", description_en="Give a friendly character +3 Attack this turn."),
    CardDefinition("frost_shock", "冰霜震擊", 1, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="frost_shock", target_rule="enemy_character",
                   description_zh="造成 1 點傷害，並使其凍結。", description_en="Deal 1 damage and Freeze it."),
    CardDefinition("bloodlust", "嗜血", 5, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="bloodlust", description_zh="本回合使你的手下獲得 +3 攻擊力。", description_en="Give your minions +3 Attack this turn."),
    CardDefinition("feral_spirit", "野性之魂", 3, 0, 0, rarity="RARE", card_class="SHAMAN", card_type="SPELL",
                   effect_id="feral_spirit", description_zh="召喚兩個 2/3 並具有嘲諷的幽靈狼。超載：(2)。", description_en="Summon two 2/3 Spirit Wolves with Taunt. Overload: (2).", overload=2),
    CardDefinition("mortal_coil", "死亡纏繞", 1, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="mortal_coil", target_rule="any_minion",
                   description_zh="對一個手下造成 1 點傷害。若因此死亡，抽一張牌。", description_en="Deal 1 damage to a minion. If it dies, draw a card."),
    CardDefinition("shadow_bolt", "暗影箭", 3, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="shadow_bolt", target_rule="any_minion",
                   description_zh="對一個手下造成 4 點傷害。", description_en="Deal 4 damage to a minion."),
    CardDefinition("drain_life", "生命吸取", 3, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="drain_life", target_rule="any_character",
                   description_zh="造成 2 點傷害，並恢復你的英雄 2 點生命。", description_en="Deal 2 damage and restore 2 Health to your hero."),
    CardDefinition("hellfire", "地獄烈焰", 4, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="hellfire", description_zh="對所有角色造成 3 點傷害。", description_en="Deal 3 damage to ALL characters."),
    CardDefinition("soulfire", "靈魂之火", 0, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="soulfire", target_rule="any_character",
                   description_zh="造成 4 點傷害。隨機棄一張牌。", description_en="Deal 4 damage. Discard a random card."),
    CardDefinition("arcane_missiles", "秘法飛彈", 1, 0, 0, card_class="MAGE", card_type="SPELL",
                   effect_id="arcane_missiles", description_zh="對敵方角色隨機造成 3 點傷害。", description_en="Deal 3 damage randomly split among enemy characters."),
    CardDefinition("arcane_explosion", "秘法爆炸", 2, 0, 0, card_class="MAGE", card_type="SPELL",
                   effect_id="arcane_explosion", description_zh="對所有敵方手下造成 1 點傷害。", description_en="Deal 1 damage to all enemy minions."),
    CardDefinition("frost_nova", "冰霜新星", 3, 0, 0, card_class="MAGE", card_type="SPELL",
                   effect_id="frost_nova", description_zh="使所有敵方手下凍結。", description_en="Freeze all enemy minions."),
    CardDefinition("polymorph", "變形術", 4, 0, 0, card_class="MAGE", card_type="SPELL",
                   effect_id="polymorph", target_rule="any_minion",
                   description_zh="將一個手下變形為 1/1 綿羊。", description_en="Transform a minion into a 1/1 Sheep."),
    CardDefinition("flamestrike", "烈焰風暴", 7, 0, 0, card_class="MAGE", card_type="SPELL",
                   effect_id="flamestrike", description_zh="對所有敵方手下造成 4 點傷害。", description_en="Deal 4 damage to all enemy minions."),
    CardDefinition("animal_companion", "動物夥伴", 3, 0, 0, card_class="HUNTER", card_type="SPELL",
                   effect_id="animal_companion",
                   description_zh="隨機召喚一個動物夥伴。", description_en="Summon a random Animal Companion."),
    CardDefinition("timber_wolf", "森林狼", 1, 1, 1, card_class="HUNTER", tribe="BEAST", aura_ids=("buff_other_beasts_attack",),
                   description_zh="你的其他野獸獲得 +1 攻擊力。", description_en="Your other Beasts have +1 Attack."),
    CardDefinition("starving_buzzard", "飢餓的禿鷲", 2, 2, 1, card_class="HUNTER", tribe="BEAST", trigger_ids=("draw_on_friendly_beast_summoned",)),
    CardDefinition("multi_shot", "多重射擊", 4, 0, 0, card_class="HUNTER", card_type="SPELL",
                   effect_id="multi_shot", description_zh="隨機對兩個敵方手下造成 3 點傷害。", description_en="Deal 3 damage to two random enemy minions."),
    CardDefinition("houndmaster", "馴犬者", 4, 4, 3, card_class="HUNTER", effect_id="houndmaster", target_rule="friendly_beast",
                   description_zh="戰吼：使一個友方野獸獲得 +2/+2 和嘲諷。", description_en="Battlecry: Give a friendly Beast +2/+2 and Taunt."),
    CardDefinition("tundra_rhino", "苔原犀牛", 5, 2, 5, tribe="BEAST", card_class="HUNTER", aura_ids=("grant_beast_charge",),
                   description_zh="你的野獸具有衝鋒。", description_en="Your Beasts have Charge."),
    CardDefinition("kill_command", "殺戮命令", 3, 0, 0, card_class="HUNTER", card_type="SPELL",
                   effect_id="kill_command", target_rule="any_character",
                   description_zh="造成 3 點傷害。若你控制野獸，改為造成 5 點傷害。", description_en="Deal 3 damage. If you control a Beast, deal 5 damage instead."),
    CardDefinition("moonfire", "月火術", 0, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="moonfire", target_rule="any_character", description_zh="造成 1 點傷害。", description_en="Deal 1 damage."),
    CardDefinition("mark_of_the_wild", "野性印記", 2, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="mark_of_the_wild", target_rule="any_minion", description_zh="使一個手下獲得 +2/+2 和嘲諷。", description_en="Give a minion +2/+2 and Taunt."),
    CardDefinition("savage_roar", "野蠻咆哮", 3, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="savage_roar", description_zh="使你的英雄和手下獲得 +2 攻擊力，本回合有效。", description_en="Give your hero and minions +2 Attack this turn."),
    CardDefinition("swipe", "揮擊", 4, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="swipe", target_rule="enemy_character", description_zh="對一個敵方角色造成 4 點傷害，並對其他敵方角色造成 1 點傷害。", description_en="Deal 4 damage to an enemy character and 1 damage to all other enemy characters."),
    CardDefinition("starfire", "星火術", 6, 0, 0, card_class="DRUID", card_type="SPELL",
                   effect_id="starfire", target_rule="any_character", description_zh="造成 5 點傷害。抽一張牌。", description_en="Deal 5 damage. Draw a card."),
    CardDefinition("charge", "衝鋒", 3, 0, 0, card_class="WARRIOR", card_type="SPELL",
                   effect_id="charge", target_rule="friendly_minion", description_zh="使一個手下獲得 +2 攻擊力和衝鋒。", description_en="Give a minion +2 Attack and Charge."),
    CardDefinition("heroic_strike", "英勇打擊", 2, 0, 0, card_class="WARRIOR", card_type="SPELL",
                   effect_id="heroic_strike", description_zh="本回合使你的英雄獲得 +4 攻擊力。", description_en="Give your hero +4 Attack this turn."),
    CardDefinition("whirlwind", "旋風斬", 1, 0, 0, card_class="WARRIOR", card_type="SPELL",
                   effect_id="whirlwind", description_zh="對所有手下造成 1 點傷害。", description_en="Deal 1 damage to ALL minions."),
    CardDefinition("cleave", "順劈斬", 2, 0, 0, card_class="WARRIOR", card_type="SPELL",
                   effect_id="cleave", description_zh="隨機對兩個敵方手下造成 2 點傷害。", description_en="Deal 2 damage to two random enemy minions."),
    CardDefinition("battle_rage", "戰鬥怒火", 2, 0, 0, rarity="COMMON", card_class="WARRIOR", card_type="SPELL",
                   effect_id="battle_rage", description_zh="每個受傷的友方角色抽一張牌。", description_en="Draw a card for each damaged friendly character."),
    CardDefinition("divine_spirit", "神聖之靈", 2, 0, 0, rarity="COMMON", card_class="PRIEST", card_type="SPELL",
                   effect_id="divine_spirit", target_rule="any_minion", description_zh="使一個手下的生命值加倍。", description_en="Double a minion's Health."),
    CardDefinition("shadow_word_death", "暗言術：死", 3, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="shadow_word_death", target_rule="any_minion_attack_ge_5", description_zh="摧毀一個攻擊力 5 點以上的手下。", description_en="Destroy a minion with 5 or more Attack."),
    CardDefinition("holy_fire", "神聖之火", 6, 0, 0, rarity="RARE", card_class="PRIEST", card_type="SPELL",
                   effect_id="holy_fire", target_rule="any_character", description_zh="造成 5 點傷害。恢復你的英雄 5 點生命。", description_en="Deal 5 damage. Restore 5 Health to your hero."),
    CardDefinition("mind_control", "心靈控制", 10, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="mind_control", target_rule="enemy_minion", description_zh="取得一個敵方手下的控制權。", description_en="Take control of an enemy minion."),
    CardDefinition("mind_vision", "心靈視界", 1, 0, 0, card_class="PRIEST", card_type="SPELL",
                   effect_id="mind_vision", description_zh="隨機複製一張對手手牌到你的手牌。", description_en="Copy a random card from your opponent's hand."),
    CardDefinition("blessing_of_kings", "王者祝福", 4, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="blessing_of_kings", target_rule="any_minion", description_zh="使一個手下獲得 +4/+4。", description_en="Give a minion +4/+4."),
    CardDefinition("humility", "謙恭", 1, 0, 0, card_class="PALADIN", card_type="SPELL",
                   effect_id="humility", target_rule="any_minion", description_zh="使一個手下的攻擊力變為 1。", description_en="Change a minion's Attack to 1."),
    CardDefinition("guardian_of_kings", "守護者之王", 7, 5, 6, card_class="PALADIN",
                   effect_id="guardian_of_kings", description_zh="戰吼：恢復你的英雄 6 點生命。", description_en="Battlecry: Restore 6 Health to your hero."),
    CardDefinition("lights_justice", "光之正義", 1, 1, 0, durability=4, card_class="PALADIN", card_type="WEAPON",
                   effect_id="lights_justice", description_zh="裝備一把 1/4 的武器。", description_en="Equip a 1/4 weapon."),
    CardDefinition("truesilver_champion", "真銀勇士", 4, 4, 0, durability=2, card_class="PALADIN", card_type="WEAPON",
                   effect_id="truesilver_champion", description_zh="裝備一把 4/2 武器。每當英雄攻擊時，先恢復 2 點生命。", description_en="Equip a 4/2 weapon. Whenever your hero attacks, restore 2 Health to it."),
    CardDefinition("sap", "悶棍", 2, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="sap", target_rule="enemy_minion", description_zh="將一個敵方手下移回其擁有者的手牌。", description_en="Return an enemy minion to its owner's hand."),
    CardDefinition("shiv", "剃骨刀", 2, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="shiv", target_rule="any_character", description_zh="造成 1 點傷害。抽一張牌。", description_en="Deal 1 damage. Draw a card."),
    CardDefinition("fan_of_knives", "刀扇", 3, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="fan_of_knives", description_zh="對所有敵方手下造成 1 點傷害。抽一張牌。", description_en="Deal 1 damage to all enemy minions. Draw a card."),
    CardDefinition("assassinate", "刺殺", 5, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="assassinate", target_rule="enemy_minion", description_zh="摧毀一個敵方手下。", description_en="Destroy an enemy minion."),
    CardDefinition("sprint", "疾跑", 7, 0, 0, card_class="ROGUE", card_type="SPELL",
                   effect_id="sprint", description_zh="抽四張牌。", description_en="Draw 4 cards."),
    CardDefinition("ancestral_healing", "先祖治療", 0, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="ancestral_healing", target_rule="any_minion", description_zh="使一個手下恢復全部生命並獲得嘲諷。", description_en="Restore a minion to full Health and give it Taunt."),
    CardDefinition("hex", "妖術", 3, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="hex", target_rule="any_minion", description_zh="將一個手下變形為 具有嘲諷的 0/1 青蛙。", description_en="Transform a minion into a 0/1 Frog with Taunt."),
    CardDefinition("totemic_might", "圖騰之力", 0, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="totemic_might", description_zh="使你的圖騰獲得 +2 生命值。", description_en="Give your Totems +2 Health."),
    CardDefinition("windfury", "風怒", 2, 0, 0, card_class="SHAMAN", card_type="SPELL",
                   effect_id="windfury", target_rule="any_minion", description_zh="使一個手下獲得風怒。", description_en="Give a minion Windfury."),
    CardDefinition("flametongue_totem", "火舌圖騰", 2, 0, 3, tribe="TOTEM", card_class="SHAMAN", aura_ids=("buff_adjacent_attack",), description_zh="相鄰手下獲得 +2 攻擊力。", description_en="Adjacent minions have +2 Attack."),
    CardDefinition("corruption", "腐蝕術", 1, 0, 0, card_class="WARLOCK", card_type="SPELL",
                   effect_id="corruption",
                   target_rule="enemy_minion", description_zh="在你的下一個回合開始時摧毀一個敵方手下。", description_en="At the start of your next turn, destroy an enemy minion."),
    CardDefinition("voidwalker", "虛無行者", 1, 1, 3, tribe="DEMON", card_class="WARLOCK", initial_statuses=("taunt",)),
    CardDefinition("blood_imp", "血之小鬼", 1, 0, 1, rarity="COMMON", tribe="DEMON", card_class="WARLOCK",
                   initial_statuses=("stealth",), trigger_ids=("end_turn_buff_random_other_health",),
                   description_zh="潛行。你的回合結束時，使另一個隨機友方手下獲得 +1 生命。",
                   description_en="Stealth. At the end of your turn, give another random friendly minion +1 Health."),
    CardDefinition("felguard", "惡魔守衛", 3, 3, 5, rarity="RARE", tribe="DEMON", card_class="WARLOCK",
                   initial_statuses=("taunt",), effect_id="felguard",
                   description_zh="嘲諷。戰吼：摧毀你的一個法力水晶。",
                   description_en="Taunt. Battlecry: Destroy one of your Mana Crystals."),
    CardDefinition("dread_infernal", "恐懼地獄火", 6, 6, 6, tribe="DEMON", card_class="WARLOCK", effect_id="dread_infernal", description_zh="戰吼：對所有其他角色造成 1 點傷害。", description_en="Battlecry: Deal 1 damage to ALL other characters."),
    CardDefinition("water_elemental", "水元素", 4, 3, 6, card_class="MAGE", attack_trigger_ids=("freeze_attack_target",), description_zh="水元素攻擊的角色會被凍結。", description_en="Characters damaged by this are Frozen."),
    CardDefinition("ironbark_protector", "鐵木樹皮守護者", 8, 8, 8, card_class="DRUID", initial_statuses=("taunt",)),
    CardDefinition("warsong_commander", "戰歌指揮官", 3, 2, 3, card_class="WARRIOR",
                   trigger_ids=("grant_charge_on_small_summon",),
                   description_zh="每當你召喚攻擊力 3 或以下的手下，使其獲得衝鋒。",
                   description_en="Whenever you summon a minion with 3 or less Attack, give it Charge."),
    CardDefinition("northshire_cleric", "北郡教士", 1, 1, 3, rarity="COMMON", card_class="PRIEST", trigger_ids=("draw_on_minion_healed",), description_zh="每當一個手下被治療時，抽一張牌。", description_en="Whenever a minion is healed, draw a card."),
    CardDefinition("vanish", "消失", 6, 0, 0, rarity="COMMON", card_class="ROGUE", card_type="SPELL", effect_id="vanish", description_zh="將所有手下移回其擁有者的手牌。", description_en="Return all minions to their owners' hands."),
]

CARD_DEFINITIONS.extend(CLASSIC_KEYWORD_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_BATTLECRY_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_DEATHRATTLE_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_SILENCE_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_DAMAGE_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_DESTROY_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_FREEZE_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_HEAL_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_ADJACENT_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_SECRET_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_COST_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_WEAPON_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_CHOOSE_ONE_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_STAT_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_REACTIVE_MINIONS)
CARD_DEFINITIONS.extend(CLASSIC_DEATH_LISTENERS)
CARD_DEFINITIONS.extend(CLASSIC_PLAY_LISTENERS)
CARD_DEFINITIONS.extend(CLASSIC_TURN_MINIONS)
CARD_DEFINITIONS.extend(CLASSIC_AURA_MINIONS)
CARD_DEFINITIONS.extend(CLASSIC_COST_AURAS)
CARD_DEFINITIONS.extend(CLASSIC_TIMED_COSTS)
CARD_DEFINITIONS.extend(CLASSIC_ADJACENT_BATTLECRIES)
CARD_DEFINITIONS.extend(CLASSIC_SUMMON_LISTENERS)
CARD_DEFINITIONS.extend(CLASSIC_REMOVAL_BATTLECRIES)
CARD_DEFINITIONS.extend(CLASSIC_DYNAMIC_MINIONS)
CARD_DEFINITIONS.extend(CLASSIC_CONDITIONAL_COSTS)
CARD_DEFINITIONS.extend(CLASSIC_RESOURCE_BATTLECRIES)
CARD_DEFINITIONS.extend(CLASSIC_WEAPON_MINIONS)
CARD_DEFINITIONS.extend(CLASSIC_CONDITIONAL_DAMAGE)
CARD_DEFINITIONS.extend(CLASSIC_RANDOM_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_SACRIFICE_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_DECK_RESOURCES)
CARD_DEFINITIONS.extend(CLASSIC_SUMMON_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_SPECIAL_BATTLECRIES)
CARD_DEFINITIONS.extend(CLASSIC_COMBO_MINIONS)
CARD_DEFINITIONS.extend(CLASSIC_POISON_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_DEATH_ENCHANTMENTS)
CARD_DEFINITIONS.extend(CLASSIC_TIMED_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_MISC_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_TRANSFORM_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_EXTRA_LISTENERS)
CARD_DEFINITIONS.extend(CLASSIC_COMBAT_AURAS)
CARD_DEFINITIONS.extend(CLASSIC_HEALING_AURAS)
CARD_DEFINITIONS.extend(CLASSIC_HERO_REPLACEMENTS)
CARD_DEFINITIONS.extend(CLASSIC_RANDOM_BATTLECRIES)
CARD_DEFINITIONS.extend(CLASSIC_DREAM_CARDS)
CARD_DEFINITIONS.extend(CLASSIC_PROMO_SPELLS)
CARD_DEFINITIONS.extend(CLASSIC_INVENTIONS)

CARD_REGISTRY = {card.card_id: card for card in CARD_DEFINITIONS}

# Keep the data easy to edit while avoiding accidental duplicate IDs.
assert len(CARD_REGISTRY) == len(CARD_DEFINITIONS)
