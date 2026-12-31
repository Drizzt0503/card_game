"""Non-learning, player-view-only turn search.

The simulator is reconstructed from the authorized observation, not copied
from the actual game. Unseen cards are inert stand-ins; enemy secrets are
unknown, and random outcomes are estimates. Re-plan after every real action.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
import random

from ...actions.action import AttackAction, ChoiceAction, EndTurnAction, MulliganAction, PlayCardAction
from ...actions.hero_attack import HeroAttackAction
from ...actions.hero_power import HeroPowerAction
from ...cards.card_registry import CARD_REGISTRY
from ...cards.tokens import TOKEN_DEFINITIONS
from ...domain.card import CardDefinition, CardInstance
from ...domain.deck import Deck
from ...domain.game_state import GameState
from ...domain.hand import Hand
from ...domain.hero import Hero
from ...domain.minion import Minion
from ...domain.player_state import PlayerState
from ...domain.weapon import Weapon
from ...engine.game_engine import GameEngine, InvalidAction
from ...engine.legal_actions import LegalActionGenerator
from ...core.snapshot import state_snapshot
from ...targeting.target import TargetKind
from ...agent_api.action_codec import ActionCodec
from ...agent_api.observation import ObservationBuilder
from .heuristic import action_score

CATALOG = {**CARD_REGISTRY, **TOKEN_DEFINITIONS}
UNKNOWN = CardDefinition("tactical_unknown", "Unknown card", 99, 2, 2, collectible=False)
CODEC = ActionCodec()
GEN = LegalActionGenerator()
# Prevent repeated copying of immutable definitions during hypothetical search.
MEMO = {id(d): d for d in (*CATALOG.values(), UNKNOWN)}
ENGINE_CARDS = {
    "gadgetzan_auctioneer": 2.2, "starving_buzzard": 1.5, "knife_juggler": 1.6,
    "northshire_cleric": 1.1, "mana_tide_totem": 1.7, "flametongue_totem": 1.0,
    "archmage_antonidas": 2.0, "ragnaros_the_firelord": 2.8, "ysera": 3.0,
    "sylvanas_windrunner": 2.0, "lightwell": .8, "doomsayer": .5,
    "armorsmith": .6, "acolyte_of_pain": 1.1, "sorcerers_apprentice": 1.0,
    "summoning_portal": 1.4, "wild_pyromancer": .8,
}
RAMP = {"the_coin", "innervate", "preparation"}
POSITIONAL = {"dire_wolf_alpha","flametongue_totem","defender_of_argus","sunfury_protector","cone_of_cold","betrayal"}
BURN = {"fireball":6,"frostbolt":3,"pyroblast":10,"kill_command":3,"arcane_shot":2,
        "soulfire":4,"eviscerate":2,"holy_fire":5,"lightning_bolt":3,"lava_burst":5,
        "mind_blast":5,"holy_smite":2,"moonfire":1}
COMBOS = (("force_of_nature","savage_roar"),("starving_buzzard","unleash_the_hounds"),
          ("gadgetzan_auctioneer","preparation"),("gadgetzan_auctioneer","conceal"),
          ("leeroy_jenkins","shadowstep"),("frost_nova","doomsayer"),
          ("equality","consecration"),("equality","wild_pyromancer"),
          ("auchenai_soulpriest","circle_of_healing"),("frostbolt","ice_lance"))
FAST_CLASSES = {"HUNTER", "WARLOCK"}
BURST = {"MAGE":5,"HUNTER":5,"ROGUE":4,"DRUID":4,"SHAMAN":4,"WARLOCK":3,
         "WARRIOR":3,"PALADIN":2,"PRIEST":2}


def _card(c):
    definition = CATALOG.get(c.card_id, UNKNOWN)
    return CardInstance(c.instance_id, definition, c.cost_delta)


def _minion(m):
    statuses=set(m.statuses)-{"enraged"}
    # Snapshot includes derived enrage windfury; remove the derived flag.
    if "enraged" in m.statuses and "enrage_windfury_attack_1" in m.aura_ids:
        statuses.discard("windfury")
    x = Minion(m.instance_id, m.card_id, m.card.name, m.attack, m.hp, m.max_hp,
               m.can_attack, statuses, m.buff_attack, m.buff_health,
               m.aura_attack, m.aura_health, m.card.tribe, m.spell_power,
               m.aura_ids, m.trigger_ids, m.attack_trigger_ids, m.attacks_remaining,
               m.temporary_attack, set(m.corrupted_by), m.attacks_made,
               m.summoning_sick, m.charge_from_aura, m.summon_order, m.entered_turn)
    x._base_attack, x._base_max_hp = m.base_attack, m.base_max_hp
    x._printed_attack, x._printed_max_hp = m.card.attack, m.card.health
    # __post_init__ may clear summoning-sickness for aura-granted charge.
    x.summoning_sick, x.can_attack = m.summoning_sick, m.can_attack
    return x


def _hero(h):
    w = h.weapon
    weapon = None if w is None else Weapon(w.weapon_id,w.name,
        w.base_attack if w.base_attack is not None else w.attack-w.aura_attack,
        w.durability,w.heal_on_attack,w.windfury,w.attack_loss_on_minion,w.immune_while_attacking,w.aura_attack)
    return Hero(h.hp,h.max_hp,h.armor,h.temporary_attack,weapon,h.hero_power_used,
                h.hero_attack_used,set(h.statuses),h.attacks_made,hero_id=h.hero_id,hero_power_id=h.hero_power_id)


def public_hypothesis(obs):
    """Never accesses the real GameCore, deck order, hand, secrets or RNG."""
    high = max([10000]+[c.instance_id for c in (*obs.hand,*obs.secrets)]
               +[m.instance_id for p in (obs.self_player,obs.opponent) for m in p.board]
               +[c.instance_id for p in (obs.self_player,obs.opponent) for c in p.pending_spell_returns])
    def unknowns(n):
        nonlocal high
        out = []
        for _ in range(n):
            high += 1
            out.append(CardInstance(high,UNKNOWN))
        return out
    players = [None,None]
    for p in (obs.self_player,obs.opponent):
        own = p.player_id==obs.player_id
        players[p.player_id] = PlayerState(
            p.player_id,p.name,_hero(p.hero),Deck(unknowns(p.deck_count)),p.player_class,
            Hand([_card(c) for c in obs.hand] if own else unknowns(p.hand_count)),
            [_minion(m) for m in p.board],p.mana,p.max_mana,p.fatigue,p.overload_pending,
            p.overload_locked,p.cards_played_this_turn,[_card(c) for c in obs.secrets] if own else [],
            p.next_spell_discount,p.next_secret_free,p.spells_free_turn,p.minions_played_this_turn,
            p.damage_floor_turn,[_card(c) for c in p.pending_spell_returns])
    return GameState(players,obs.current_player_id,obs.turn_number,obs.phase)


def _card_value(c):
    if c.definition is UNKNOWN:
        return 1.85
    d=c.definition
    if d.card_id=="the_coin": return 0.6
    if d.card_id in RAMP: return 0.8
    return 1.4 + .07*min(d.cost,9) + (.3 if d.card_id in ENGINE_CARDS else 0)


def _board_value(p):
    score=0.
    for m in p.board:
        if not m.alive: continue
        attack=max(0,m.attack-m.temporary_attack)
        if "cannot_attack" in m.statuses: attack*=.12
        v=.8+1.05*attack+.78*m.hp
        if "windfury" in m.statuses or m.has_windfury:v+=.55*attack
        if "divine_shield" in m.statuses:v+=1.6+min(attack,5)*.18
        if "taunt" in m.statuses:v+=.55+min(m.hp,8)*.14
        if "stealth" in m.statuses:v+=.55
        if "frozen" in m.statuses:v-=min(2,attack*.45)
        if "destroy_at_turn_end" in m.statuses:v*=.15
        if any(x.startswith("shadow_madness_from_") for x in m.statuses):v*=.05
        if m.trigger_ids:v+=min(1.6,.55*len(m.trigger_ids))
        v+=ENGINE_CARDS.get(m.card_id,0)+.8*m.spell_power
        score+=v
    return score


def _life(p):
    return p.hero.hp+p.hero.armor


def _life_value(h):
    # Diminishing value for surplus life; steep penalty close to lethal.
    return .23*min(h,30)+.08*max(0,h-30)+.42*min(h,15)+.67*min(h,8)


def _pressure(p):
    dmg=sum(max(0,m.attack)*(2 if m.has_windfury else 1) for m in p.board
            if m.alive and not ({"frozen","cannot_attack","destroy_at_turn_end"} & m.statuses))
    if p.hero.weapon and "frozen" not in p.hero.statuses:
        dmg+=p.hero.weapon.effective_attack*(2 if p.hero.weapon.windfury else 1)
    return dmg


def evaluate(state,pid,*,ended=False):
    if state.game_over:
        return 10000. if state.winner_id==pid else -10000. if state.winner_id is not None else 0.
    p,q=state.player(pid),state.player(1-pid)
    fast=p.player_class in FAST_CLASSES
    score=_board_value(p)-1.12*_board_value(q)
    score+=_life_value(_life(p))-(.90 if not fast else 1.22)*_life_value(_life(q))
    score+=sum(_card_value(c) for c in p.hand.cards)-1.85*len(q.hand.cards)
    score+=.3*(min(len(p.deck),12)-min(len(q.deck),12))
    for owner,sign in ((p,1),(q,-1)):
        w=owner.hero.weapon
        if w:score+=sign*(.9*w.effective_attack+.65*w.durability+.24*w.effective_attack*w.durability)
        score+=sign*(1.45*len(owner.secrets)+.65*len(owner.pending_spell_returns))
        score+=sign*(1.7*owner.max_mana-.6*owner.overload_pending)
    # Preserve combo pairs and reward keeping enough cheap spells with Auctioneer.
    ids=Counter(c.card_id for c in p.hand.cards)
    board_ids={m.card_id for m in p.board}
    for a,b in COMBOS:
        if ids[a] and ids[b]:score+=.65
        if a in board_ids and ids[b]:score+=.35
    if "gadgetzan_auctioneer" in board_ids:
        score+=.2*sum(c.definition.card_type=="SPELL" and c.cost<=2 for c in p.hand.cards)
    # Anticipate visible counterattack and a coarse hand/class burst margin.
    taunt=sum(m.hp+(2 if "divine_shield" in m.statuses else 0) for m in p.board if "taunt" in m.statuses)
    risk=max(0,_pressure(q)-taunt)
    buffer=_life(p)-risk
    margin=min(BURST.get(q.player_class,3),len(q.hand.cards)*2)
    if buffer<=0:score-=25+2*abs(buffer)
    elif buffer<=margin:score-=1.75*(margin-buffer+1)
    # Face pressure matters more for aggro or when a public board/burn clock exists.
    burn=sum(BURN.get(c.card_id,0) for c in p.hand.cards)
    own_clock=_pressure(p)+burn
    if _life(q)<=max(8,own_clock) and _life(p)>risk:
        score+=.65*max(0,20-_life(q))
    if not ended:
        score+=.17*p.mana
        score+=.12*sum(m.attack*m.attacks_remaining for m in p.board if m.can_attack)
        score+=.15*p.next_spell_discount
    return score


def _mulligan(obs,legal_ids):
    hand=obs.hand
    # Real opening keeps: curve, efficient answers, and archetype enablers.
    always={"innervate","wild_growth","fiery_war_axe","backstab","northshire_cleric",
            "flame_imp","voidwalker","arcane_shot","frostbolt","deadly_poison","wrath",
            "argent_squire","leper_gnome","earth_shock","lightning_bolt"}
    keep={i for i,c in enumerate(hand) if c.card_id in always}
    cheap=[i for i,c in enumerate(hand) if c.card_type=="MINION" and c.cost<=2]
    keep.update(cheap[:3])
    if cheap or len(hand)==4:
        threes=[i for i,c in enumerate(hand) if c.cost==3 and c.card_type=="MINION"]
        keep.update(threes[:1])
    # A Handlock keep requires explicit evidence in the visible hand.
    if any(c.card_id in {"mountain_giant","twilight_drake"} for c in hand):
        keep.update(i for i,c in enumerate(hand) if c.card_id in {"mountain_giant","twilight_drake","sunfury_protector","ancient_watcher"})
    desired=set(range(len(hand)))-keep
    return max(legal_ids,key=lambda i:(-len(desired.symmetric_difference(CODEC.decode(i,obs).hand_indices)),-i))


def _candidate_rank(obs,a):
    """Cheap shortlist only; actual choice uses simulated outcomes."""
    s=action_score(obs,a)
    if isinstance(a,PlayCardAction):
        c=obs.hand[a.hand_index]
        ids={z.card_id for z in obs.hand}
        if c.card_id in RAMP:s+=30 if any(z.cost>obs.self_player.mana and z.cost<=obs.self_player.mana+2 for z in obs.hand) else 0
        if any(c.card_id==x and y in ids for x,y in COMBOS):s+=12
        if any(c.card_id==y and x in ids for x,y in COMBOS):s+=5
        if c.card_id=="wild_growth" and obs.self_player.max_mana<10:s+=40
        if c.card_id in ENGINE_CARDS:s+=7
        if c.card_id=="savage_roar":s+=15
        if c.card_id=="shadowstep":s+=12
    return s


def _shortlist(obs,actions,limit):
    # Keep an attack, play, hero power and end-turn route even if their cheap
    # ordering scores differ. Remove redundant placements when no adjacency.
    unique=[]
    adjacent=any(m.card_id in POSITIONAL or "buff_adjacent_attack" in m.aura_ids
                 for p in (obs.self_player,obs.opponent) for m in p.board)
    for a in actions:
        if isinstance(a,EndTurnAction):continue
        if isinstance(a,PlayCardAction) and a.position is not None:
            c=obs.hand[a.hand_index]
            if not adjacent and c.card_id not in POSITIONAL and a.position!=len(obs.self_player.board)//2:continue
        unique.append(a)
    ranked=sorted(unique,key=lambda a:_candidate_rank(obs,a),reverse=True)
    chosen=ranked[:limit]
    buckets={}
    for a in ranked:
        key=("attack" if isinstance(a,(AttackAction,HeroAttackAction)) else
             "power" if isinstance(a,HeroPowerAction) else
             ("play",a.hand_index) if isinstance(a,PlayCardAction) else "choice")
        if key not in buckets:buckets[key]=a
    for a in buckets.values():
        if a not in chosen and len(chosen)<limit+5:chosen.append(a)
    return chosen


@dataclass
class Node:
    state: GameState
    first: int
    score: float
    path: tuple[int,...]


def _simulate(state,action,seed):
    clone=deepcopy(state,MEMO.copy())
    try:
        GameEngine(random.Random(seed)).apply_action_with_events(clone,action)
    except (InvalidAction, ValueError, KeyError, IndexError, StopIteration):
        # A reconstructed hypothesis may differ from actual hidden state.
        # It is a rejected hypothetical branch, never a real engine action.
        return None
    return clone


def _ready(p):
    return sum(max(0,m.attack)*m.attacks_remaining for m in p.board if m.can_attack and "frozen" not in m.statuses)+(
        max(0,p.hero.attack)*p.hero.attacks_remaining if "frozen" not in p.hero.statuses else 0)


def _burst_potential(p):
    """Optimistic upper estimate, only gates the bounded lethal search."""
    ids=Counter(c.card_id for c in p.hand.cards)
    powr=sum(m.spell_power for m in p.board)
    damage=_ready(p)+sum((BURN[c.card_id]+powr) for c in p.hand.cards if c.card_id in BURN)
    charge=sum(c.definition.attack for c in p.hand.cards if "charge" in c.definition.initial_statuses)
    charge+=6*ids["force_of_nature"]+7*ids["unleash_the_hounds"]
    ready_count=sum(m.can_attack for m in p.board)+3*ids["force_of_nature"]+7*ids["unleash_the_hounds"]
    charge+=max([m.attack for m in p.board if "charge" in m.statuses]+[c.definition.attack for c in p.hand.cards if "charge" in c.definition.initial_statuses]+[0])*ids["shadowstep"]
    damage+=charge+ids["savage_roar"]*2*(ready_count+1)+4*ids["cold_blood"]+4*ids["power_overwhelming"]
    damage+=2*ids["rockbiter_weapon"]+5*ids["bloodlust"]+4*ids["ice_lance"]
    damage+=4*ids["bite"]+2*ids["heroic_strike"]+3*ids["deadly_poison"]
    if p.player_class in {"HUNTER","MAGE","DRUID"} and not p.hero.hero_power_used:damage+=2
    return damage


def _lethal_rank(s,pid,initial_life):
    p,q=s.player(pid),s.player(1-pid)
    taunt=sum(m.hp+("divine_shield" in m.statuses)*2 for m in q.board if "taunt" in m.statuses and "stealth" not in m.statuses)
    done=initial_life-_life(q)
    ready=_ready(p)
    return 2.2*(done+ready)-taunt*1.8+.15*_burst_potential(p)+.25*done+.05*p.mana


def _confirm_hypothetical_lethal(root, path, pid, seed):
    # Avoid selecting a lethal sequence that succeeds only with one favorable
    # simulated RNG roll. This does not resolve actual unknown enemy secrets.
    for offset in (104729,130363):
        state=root
        for level,ai in enumerate(path):
            if state.game_over:break
            view=ObservationBuilder.build(state_snapshot(state),pid)
            try:a=CODEC.decode(ai,view)
            except ValueError:return False
            state=_simulate(state,a,seed+offset+level*7919)
            if state is None:return False
        if not state.game_over or state.winner_id!=pid:return False
    return True


def _lethal_search(root,obs,actions,seed):
    pid=obs.player_id
    own,enemy=root.player(pid),root.player(1-pid)
    initial=_life(enemy)
    if initial>_burst_potential(own) or initial>30 or enemy.hero.immune:return None
    # Search separately from long-term evaluation: a temporary buff may
    # be bad as a permanent asset, but wins if used before attacks.
    frontier=[Node(root,-1,0.,())]
    for level in range(10):
        children=[]
        for n in frontier:
            view=obs if level==0 else ObservationBuilder.build(state_snapshot(n.state),pid)
            moves=actions if level==0 else GEN.get_legal_actions(n.state,pid)
            for a in _shortlist(view,moves,16):
                ai=CODEC.encode(a,view)
                child=_simulate(n.state,a,seed+level*7919)
                if child is None:continue
                first=ai if level==0 else n.first
                if child.game_over:
                    if child.winner_id==pid and _confirm_hypothetical_lethal(root,n.path+(ai,),pid,seed):return first
                    continue
                if child.current_player_id!=pid:continue
                children.append(Node(child,first,_lethal_rank(child,pid,initial),n.path+(ai,)))
        if not children:return None
        children.sort(key=lambda n:n.score,reverse=True)
        frontier=[]; seen=set()
        for n in children:
            p,q=n.state.player(pid),n.state.player(1-pid)
            key=(tuple((m.card_id,m.hp,m.attack,m.attacks_remaining,m.can_attack) for m in p.board),
                 tuple((m.card_id,m.hp,m.attack,m.attacks_remaining) for m in q.board),
                 tuple((c.card_id,c.cost_delta) for c in p.hand.cards),p.mana,_life(q),_life(p),
                 p.hero.attack,p.hero.attacks_remaining,p.hero.hero_power_used,p.cards_played_this_turn,p.next_spell_discount,n.state.phase)
            if key in seen:continue
            seen.add(key);frontier.append(n)
            if len(frontier)>=6:break
    return None


def ai_v2(obs,legal_ids,rng,*,width=3,depth=7,branch=7):
    """Bounded beam search over legal intra-turn sequences, no RL.

    The true game only supplies obs and legal_ids. Hypothetical RNG comes
    from the policy's independent RNG, and no unknown drawn card is playable.
    """
    if not legal_ids:raise ValueError("No legal action")
    if len(legal_ids)==1:return legal_ids[0]
    if obs.phase=="MULLIGAN":return _mulligan(obs,legal_ids)
    if obs.phase=="CHOICE":return max(legal_ids,key=lambda i:action_score(obs,CODEC.decode(i,obs)))
    root=public_hypothesis(obs)
    root_actions=[CODEC.decode(i,obs) for i in legal_ids]
    # Native Python policies and Gymnasium's NumPy Generator supply different RNG APIs.
    # Preserve the existing Python Random sequence for seeded replays.
    seed = rng.randrange(2**31) if hasattr(rng, "randrange") else int(rng.integers(2**31))
    pid=obs.player_id
    lethal=_lethal_search(root,obs,root_actions,seed)
    if lethal is not None and lethal in legal_ids:return lethal
    end_id=next((i for i,a in zip(legal_ids,root_actions) if isinstance(a,EndTurnAction)),None)
    # Evaluate actual end-of-turn triggers and opponent's start triggers.
    best_id=end_id if end_id is not None else legal_ids[0]
    end=_simulate(root,EndTurnAction(),seed)
    best=evaluate(end,pid,ended=True) if end is not None else evaluate(root,pid,ended=True)
    frontier=[Node(root,-1,evaluate(root,pid),())]
    for level in range(depth):
        children=[]
        for node in frontier:
            state=node.state
            view=obs if level==0 else ObservationBuilder.build(state_snapshot(state),pid)
            actions=root_actions if level==0 else GEN.get_legal_actions(state,pid)
            for a in _shortlist(view,actions,branch):
                ai=CODEC.encode(a,view)
                child=_simulate(state,a,seed+level*7919)
                if child is None:continue
                first=ai if level==0 else node.first
                # Unknown enemy secrets make lethal only a hypothesis.
                penalty=0.
                if level==0 and obs.opponent.secret_count:
                    if isinstance(a,(AttackAction,HeroAttackAction)) and a.target=="hero":
                        atk=obs.self_player.hero.attack if isinstance(a,HeroAttackAction) else obs.self_player.board[a.attacker_index].attack
                        penalty=.08*atk
                    if isinstance(a,PlayCardAction) and obs.hand[a.hand_index].card_type=="SPELL":penalty=.12*obs.hand[a.hand_index].cost
                v=evaluate(child,pid)-penalty
                if child.game_over:
                    if v>best:best,best_id=v,first
                    continue
                if child.current_player_id!=pid:continue
                path=node.path+(ai,)
                children.append(Node(child,first,v,path))
        if not children or best>=9990:break
        children.sort(key=lambda n:n.score,reverse=True)
        # Retain distinct first moves/board states where possible.
        frontier=[]; seen=set()
        for n in children:
            key=(n.first,tuple((m.card_id,m.hp,m.attack,m.can_attack) for m in n.state.player(pid).board),
                  tuple((m.card_id,m.hp,m.attack) for m in n.state.player(1-pid).board),
                  n.state.player(pid).mana,tuple(c.card_id for c in n.state.player(pid).hand.cards),_life(n.state.player(1-pid)))
            if key in seen:continue
            seen.add(key);frontier.append(n)
            if len(frontier)>=width:break
        for n in frontier:
            if n.state.phase!="ACTION":continue
            out=_simulate(n.state,EndTurnAction(),seed+level*7919+101)
            if out is not None:
                val=evaluate(out,pid,ended=True)-.025*len(n.path)
                if val>best:best,best_id=val,n.first
    return best_id if best_id in legal_ids else legal_ids[0]
