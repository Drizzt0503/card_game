"""Original representative deck fixtures inspired by June 2014 archetypes.

These are reproducible regression fixtures, not historical tournament lists
or claims about optimal deck construction. Every deck uses the Classic catalog.
"""


def _deck(pairs,singles):
    result=tuple(card for card in pairs.split() for _ in range(2))+tuple(singles.split())
    if len(result)!=30:
        raise ValueError("A preset requires exactly 30 cards")
    return result


CLASSIC_PRESETS={
    "DRUID":_deck("innervate wild_growth wrath swipe savage_roar force_of_nature keeper_of_the_grove "
                  "druid_of_the_claw ancient_of_lore ancient_of_war harvest_golem chillwind_yeti azure_drake argent_commander",
                  "cenarius ragnaros_the_firelord"),
    "HUNTER":_deck("arcane_shot hunters_mark timber_wolf tracking flare explosive_trap freezing_trap eaglehorn_bow "
                   "animal_companion unleash_the_hounds kill_command houndmaster savannah_highmane starving_buzzard",
                   "king_krush leeroy_jenkins"),
    "MAGE":_deck("frostbolt ice_lance arcane_intellect frost_nova doomsayer ice_block ice_barrier fireball blizzard "
                 "flamestrike acolyte_of_pain loot_hoarder novice_engineer",
                 "alexstrasza pyroblast bloodmage_thalnos archmage_antonidas"),
    "PALADIN":_deck("humility holy_light equality wild_pyromancer aldor_peacekeeper truesilver_champion consecration "
                    "hammer_of_wrath guardian_of_kings lay_on_hands harvest_golem senjin_shieldmasta sunwalker defender_of_argus",
                    "tirion_fordring cairne_bloodhoof"),
    "PRIEST":_deck("northshire_cleric power_word_shield holy_smite shadow_word_pain shadow_word_death circle_of_healing "
                   "auchenai_soulpriest injured_blademaster holy_nova cabal_shadow_priest thoughtsteal holy_fire chillwind_yeti azure_drake",
                   "prophet_velen ysera"),
    "ROGUE":_deck("backstab preparation shadowstep cold_blood conceal eviscerate sap shiv si7_agent fan_of_knives "
                  "gadgetzan_auctioneer azure_drake deadly_poison novice_engineer",
                  "edwin_vancleef leeroy_jenkins"),
    "SHAMAN":_deck("earth_shock lightning_bolt rockbiter_weapon forked_lightning feral_spirit hex lightning_storm "
                   "flametongue_totem mana_tide_totem unbound_elemental fire_elemental azure_drake harvest_golem defender_of_argus",
                   "doomhammer bloodmage_thalnos"),
    "WARLOCK":_deck("soulfire flame_imp voidwalker blood_imp power_overwhelming mortal_coil argent_squire abusive_sergeant "
                    "leper_gnome knife_juggler dire_wolf_alpha shieldbearer defender_of_argus doomguard",
                    "leeroy_jenkins young_priestess"),
    "WARRIOR":_deck("execute shield_slam whirlwind fiery_war_axe armorsmith cruel_taskmaster slam shield_block acolyte_of_pain "
                    "brawl senjin_shieldmasta azure_drake",
                    "gorehowl grommash_hellscream alexstrasza ragnaros_the_firelord cairne_bloodhoof sylvanas_windrunner"),
}


PRESET_NAMES={
    "DRUID":"Combo Druid","HUNTER":"Midrange Hunter","MAGE":"Freeze Mage",
    "PALADIN":"Control Paladin","PRIEST":"Control Priest","ROGUE":"Miracle Rogue",
    "SHAMAN":"Midrange Shaman","WARLOCK":"Zoo Warlock","WARRIOR":"Control Warrior",
}


def preset_decks(player_classes):
    """Return two validated fixed-list inputs for GameConfig.deck_lists."""
    return tuple(CLASSIC_PRESETS[hero_class] for hero_class in player_classes)
