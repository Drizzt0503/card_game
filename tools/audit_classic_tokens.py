"""Compare runtime Token definitions with named 77662 reference records."""
import argparse
import json
from pathlib import Path

from src.cards.tokens import TOKEN_DEFINITIONS
from .audit_classic_catalog import KEYWORDS


# Prefer VANILLA versions. Some generated cards in that build only have
# the original non-VANILLA ID; retain an explicit, reviewed mapping.
REFERENCE_IDS={
    "excess_mana":"CS2_013t",
    "healing_totem":"VAN_NEW1_009","stoneclaw_totem":"VAN_CS2_051",
    "searing_totem":"VAN_CS2_050","wrath_of_air_totem":"VAN_CS2_052",
    "silver_hand_recruit":"VAN_CS2_101t","mirror_image_token":"VAN_CS2_mirror",
    "boar":"VAN_CS2_boar","mechanical_dragonling":"EX1_025t",
    "murloc_scout":"VAN_EX1_506a","spirit_wolf":"VAN_EX1_tk11",
    "sheep":"VAN_CS2_tk1","huffer":"VAN_NEW1_034","misha":"VAN_NEW1_032","leokk":"VAN_NEW1_033",
    "frog":"hexfrog","baine_bloodhoof":"VAN_EX1_110t","hyena":"EX1_534t",
    "damaged_golem":"VAN_skele21","finkle_einhorn":"VAN_EX1_finkle","defender":"VAN_EX1_130a",
    "snake":"VAN_EX1_554t","panther":"EX1_160t","violet_apprentice":"VAN_NEW1_026t",
    "gnoll":"NEW1_040t","imp":"VAN_EX1_598","spellbender_token":"VAN_tt_010a",
    "worthless_imp":"EX1_317t","shadow_of_nothing":"VAN_EX1_345t",
    "squire":"VAN_CS2_152","whelp":"EX1_116t","hound":"EX1_538t","taunt_treant":"EX1_573t",
    "defias_bandit":"EX1_131t","forest_treant":"VAN_EX1_tk9","charge_treant":"VAN_EX1_tk9b",
    "druid_claw_cat":"VAN_EX1_165t1","druid_claw_bear":"VAN_EX1_165t2",
    "devilsaur":"VAN_EX1_tk29","squirrel":"VAN_EX1_tk28","flame_of_azzinoth":"VAN_TU4e_002t",
    "infernal":"VAN_EX1_tk34","bananas":"EX1_014t",
    "laughing_sister":"VAN_DREAM_01","ysera_awakens":"VAN_DREAM_02","emerald_drake":"VAN_DREAM_03",
    "dream":"VAN_DREAM_04","nightmare":"VAN_DREAM_05",
    "i_am_murloc":"PRO_001a","rogues_do_it":"PRO_001b","power_of_the_horde":"PRO_001c","power_chord_murloc":"PRO_001at",
    "homing_chicken":"Mekka1","repair_bot":"Mekka2","emboldener_3000":"Mekka3","poultryizer":"Mekka4","invention_chicken":"Mekka4t",
}


def audit_tokens(reference):
    records={r["id"]:r for r in reference}
    diffs=[]
    for token_id,card in TOKEN_DEFINITIONS.items():
        ref=records.get(REFERENCE_IDS.get(token_id))
        if ref is None:
            diffs.append({"token_id":token_id,"field":"reference_id","actual":None,"expected":REFERENCE_IDS.get(token_id)})
            continue
        fields={
            "cost":(card.cost,ref.get("cost",0)),
            "attack":(card.attack,ref.get("attack",0)),
            "health":(card.health,ref.get("health",0)),
            "card_type":(card.card_type,ref.get("type")),
            "card_class":(card.card_class,ref.get("cardClass","NEUTRAL")),
            "tribe":(card.tribe,ref.get("race")),
            "spell_power":(card.spell_power,ref.get("spellDamage",0)),
            "keywords":(sorted(set(card.initial_statuses)&KEYWORDS),sorted({k.lower() for k in ref.get("mechanics",[])}&KEYWORDS)),
        }
        for field,(actual,expected) in fields.items():
            if actual!=expected:
                diffs.append({"token_id":token_id,"field":field,"actual":actual,"expected":expected})
    return {"tokens":len(TOKEN_DEFINITIONS),"mapped":len(REFERENCE_IDS),"differences":diffs}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    args=parser.parse_args()
    result=audit_tokens(json.loads(args.reference.read_text()))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(bool(result["differences"]))
