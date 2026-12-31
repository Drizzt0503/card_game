"""Simple masked policies operating only on a player's authorized observation."""
from ..actions.action import AttackAction,ChoiceAction,EndTurnAction,MulliganAction,PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..ai_agent.card_knowledge import DAMAGE_BY_CARD,AREA_CLEAR_CARDS,HERO_POWER_DAMAGE
from ..cards.card_registry import CARD_REGISTRY
from ..cards.tokens import TOKEN_DEFINITIONS
from ..heroes.hero_powers import hero_power_for
from ..targeting.target import TargetKind
from .action_codec import ActionCodec


HEAL_CARDS={"healing_touch","holy_light","voodoo_doctor","earthen_ring_farseer","lay_on_hands","ancestral_healing"}
BUFF_CARDS={"power_word_shield","blessing_of_might","hand_of_protection","mark_of_the_wild","divine_spirit","blessing_of_kings",
            "windfury","abusive_sergeant","dark_iron_dwarf","inner_fire","cold_blood","rampage","blessed_champion","charge",
            "power_overwhelming","mark_of_nature","ancestral_spirit","bananas","nightmare","bestial_wrath"}
REMOVAL_CARDS={"execute","shadow_word_pain","shadow_word_death","big_game_hunter","the_black_knight","hex","polymorph",
               "assassinate","sap","mind_control","shadow_madness","deadly_shot","siphon_soul","naturalize","silence"}
SYMMETRIC_AOE={"hellfire","brawl","twisting_nether","whirlwind","equality","ysera_awakens"}


def random_policy(obs,legal_ids,rng):
    return rng.choice(legal_ids)


def _target(obs,target):
    if target is None:
        return None
    p=obs.self_player if target.player_id==obs.player_id else obs.opponent
    return p.hero if target.kind==TargetKind.HERO else next(m for m in p.board if m.instance_id==target.entity_id)


def _face_score(obs,amount):
    hero=obs.opponent.hero
    if amount>=hero.hp+hero.armor and "immune" not in hero.statuses:
        return 1000+amount
    return 10+amount


def _attack_score(obs,action):
    hero=isinstance(action,HeroAttackAction)
    source=obs.self_player.hero if hero else obs.self_player.board[action.attacker_index]
    amount=source.attack
    if action.target=="hero":
        return _face_score(obs,amount)
    target=obs.opponent.board[int(action.target.split(":")[1])]
    shield="divine_shield" in target.statuses
    poison=not hero and "poison_on_damage" in source.trigger_ids
    killed=not shield and (amount>=target.hp or (amount>0 and poison))
    threat=target.attack+target.hp*0.3
    if hero:
        risk=max(0,target.attack-source.armor)
        if risk>=source.hp:
            return -1000
        penalty=risk*1.5
    else:
        loss=target.attack>=source.hp and "divine_shield" not in source.statuses and "immune" not in source.statuses
        penalty=(12+source.attack+source.hp*0.3) if loss else target.attack*0.5
    return (30+threat if killed else 10+min(amount,target.hp)+int(shield)*3)-penalty


def _play_score(obs,action):
    c=obs.hand[action.hand_index]
    own=obs.self_player
    target=_target(obs,action.target)
    friendly=action.target is not None and action.target.player_id==obs.player_id
    if c.card_id=="the_coin":
        return 45 if any(x.cost==own.mana+1 for i,x in enumerate(obs.hand) if i!=action.hand_index) and own.mana<10 else -1
    if c.card_id in DAMAGE_BY_CARD and target is not None:
        if friendly:
            return -50
        damage=DAMAGE_BY_CARD[c.card_id]
        if c.card_type=="SPELL":
            damage+=sum(m.spell_power for m in own.board)
            damage*=2**sum("double_spell_hero_power" in m.aura_ids for m in own.board)
        if action.target.kind==TargetKind.HERO:
            return _face_score(obs,damage)+10
        return 42+target.attack if damage>=target.hp and "divine_shield" not in target.statuses else 15+damage
    base=25+c.cost*2+(c.attack+c.health)*0.3 if c.card_type=="MINION" else 8+c.cost
    if c.card_type=="WEAPON":
        return 24+c.attack*2-(15 if own.hero.weapon is not None else 0)
    if c.card_id in HEAL_CARDS and target is not None:
        return base+min(5,target.max_hp-target.hp)*3 if friendly and target.hp<target.max_hp else (base-25)
    if c.card_id in BUFF_CARDS and target is not None:
        return base+8 if friendly else -30
    if c.card_id in REMOVAL_CARDS and target is not None:
        return base+25+target.attack if not friendly else -40
    if c.card_id in AREA_CLEAR_CARDS:
        return base+8*len(obs.opponent.board)-(10*len(own.board) if c.card_id in SYMMETRIC_AOE else 0)
    if c.card_type=="MINION":
        # Keep adjacent buffs on useful board positions where practical.
        return base+int(action.position is not None and 0<action.position<len(own.board))
    if target is not None:
        definition=CARD_REGISTRY.get(c.card_id) or TOKEN_DEFINITIONS.get(c.card_id)
        rule=definition.target_rule if definition else ""
        if rule.startswith("enemy_"):
            return base+8
        if rule.startswith("friendly_"):
            return base+5
        return base if not friendly else base-10
    return base


def _power_score(obs,action):
    own=obs.self_player
    power=hero_power_for(own.player_class,own.hero.hero_power_id).power_id
    target=_target(obs,action.target)
    friendly=action.target is not None and action.target.player_id==obs.player_id
    if power=="lesser_heal":
        if any("healing_deals_damage" in m.aura_ids for m in own.board):
            if friendly:
                return -30
            return 20 if action.target.kind==TargetKind.MINION and target.hp<=2 else 8
        return 8+min(target.max_hp-target.hp,2)*2 if friendly and target.hp<target.max_hp else -1
    if power in HERO_POWER_DAMAGE:
        if friendly:
            return -20
        amount=HERO_POWER_DAMAGE[power]
        return _face_score(obs,amount) if action.target.kind==TargetKind.HERO else 28 if target.hp<=amount and "divine_shield" not in target.statuses else 8
    if power=="steady_shot":
        return _face_score(obs,2)
    if power=="life_tap":
        return 8 if own.hero.hp>4 and own.hand_count<9 and own.deck_count else -1
    if power=="dagger_mastery":
        return 5 if own.hero.weapon is None else -1
    return 8


def action_score(obs,action):
    if isinstance(action,EndTurnAction):
        return 0
    if isinstance(action,MulliganAction):
        desired={i for i,c in enumerate(obs.hand) if c.cost>3}
        return -len(desired.symmetric_difference(action.hand_indices))
    if isinstance(action,ChoiceAction):
        c=obs.choice_options[action.option_index]
        return c.attack+c.health-c.cost*0.5
    if isinstance(action,(AttackAction,HeroAttackAction)):
        return _attack_score(obs,action)
    if isinstance(action,PlayCardAction):
        return _play_score(obs,action)
    if isinstance(action,HeroPowerAction):
        return _power_score(obs,action)
    return -1000


def heuristic_policy(obs,legal_ids,rng):
    """A small non-learning opponent; not intended to be optimal play."""
    codec=ActionCodec()
    scored=[(action_score(obs,codec.decode(i,obs)),i) for i in legal_ids]
    best=max(score for score,_ in scored)
    return rng.choice([i for score,i in scored if score==best])


POLICIES={"random":random_policy,"heuristic":heuristic_policy}


def ai_v2(obs,legal_ids,rng):
    """Bounded, non-learning tactical turn planner."""
    from .ai_v2 import ai_v2 as plan
    return plan(obs,legal_ids,rng)


POLICIES["ai_v2"]=ai_v2
# Compatibility with the original tactical prototype CLI name.
POLICIES["tactical"]=ai_v2
