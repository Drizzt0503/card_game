"""Exercise every collectible and generated card in a representative legal scenario.

Checks executability, not complete equivalence to all official interactions.
Uses the trusted engine in synthetic fixtures; never exposes private state to an RL policy.
"""
import argparse
from collections import Counter
from copy import deepcopy
import json
import random

from src.actions.action import ChoiceAction,PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver


def check_invariants(state):
    ids=[]
    orders=[]
    for p in state.players:
        if not 0<=p.mana<=10 or not 0<=p.max_mana<=10:
            raise AssertionError("Mana outside bounds")
        if len(p.board)>7 or len(p.hand)>10 or len(p.secrets)>5:
            raise AssertionError("Zone capacity exceeded")
        if not 0<=p.hero.hp<=p.hero.max_hp or p.hero.armor<0:
            raise AssertionError("Invalid hero health or armor")
        if p.hero.weapon is not None and p.hero.weapon.durability<=0:
            raise AssertionError("Destroyed weapon remains equipped")
        for m in p.board:
            if not 0<m.hp<=m.max_hp or m.attacks_remaining<0:
                raise AssertionError(f"Invalid live minion {m.card_id}")
            orders.append(m.summon_order)
        for zone in (p.hand.cards,p.deck.cards,p.board,p.secrets,p.pending_spell_returns):
            ids.extend(c.instance_id for c in zone)
    if state.pending_choice is not None:
        ids.extend(c.instance_id for c in state.pending_choice.options)
        if state.phase!="CHOICE" or state.pending_choice.player_id!=state.current_player_id:
            raise AssertionError("Pending choice owner/phase mismatch")
    if len(ids)!=len(set(ids)) or len(orders)!=len(set(orders)):
        raise AssertionError("Duplicate live entity ID or summon order")


def fixture(definition):
    def card(name,i):
        return CardInstance(i,CARD_REGISTRY[name])
    own=PlayerState(0,"A",Hero(hp=8,armor=5,weapon=Weapon("fixture","Fixture",3,2)),
                    Deck([card("wisp",60),card("fireball",61),card("blood_imp",62),card("wisp",63)]),
                    definition.card_class if definition.card_class!="NEUTRAL" else "MAGE",mana=10,max_mana=10)
    enemy=PlayerState(1,"B",Hero(hp=15,weapon=Weapon("fixture_enemy","Fixture",2,2)),
                      Deck([card("wisp",70),card("fireball",71),card("wisp",72)]),"MAGE")
    own.hand.add(CardInstance(1,definition))
    own.hand.cards.extend(card("wisp",i) for i in range(2,7))
    enemy.hand.cards.extend(card("wisp",i) for i in range(8,14))
    own.cards_played_this_turn=1
    state=GameState([own,enemy])
    resolver=EffectResolver()
    for owner,names in ((0,("bloodfen_raptor","chillwind_yeti","wisp")),(1,("core_hound","murloc_tidehunter","voidwalker","chillwind_yeti"))):
        for i,name in enumerate(names):
            resolver.resolve(state,[SummonEffect(owner,card(name,20+owner*10+i))])
    own.board[1].hp=2
    enemy.board[-1].hp=2
    return state


def audit_playability(seed=7, all_actions=False, edge_boards=False):
    cards=(*CARD_REGISTRY.values(),*TOKEN_DEFINITIONS.values())
    counts=Counter()
    failures=[]
    for definition in cards:
        card_id=definition.card_id
        scenarios=("standard","empty","full") if edge_boards else ("standard",)
        for scenario in scenarios:
            s=fixture(definition)
            if scenario=="empty":
                for p in s.players:
                    p.board.clear()
            elif scenario=="full":
                resolver=EffectResolver()
                for p in s.players:
                    while len(p.board)<7:
                        resolver.resolve(s,[SummonEffect(p.player_id,CardInstance(s.allocate_entity_id(),CARD_REGISTRY["wisp"]))])
            actions=[a for a in LegalActionGenerator().get_legal_actions(s,0) if isinstance(a,PlayCardAction) and a.hand_index==0]
            modes=set(range(len(definition.choice_modes))) if definition.choice_modes else {None}
            try:
                if scenario=="standard" and {a.choice_index for a in actions}!=modes:
                    raise AssertionError("No legal representative action for each mode")
                if all_actions:
                    selected=actions
                else:
                    selected=[]
                    for mode in modes:
                        candidates=[a for a in actions if a.choice_index==mode]
                        if candidates:
                            selected.append(max(candidates,key=lambda a:(a.target is not None,a.position==1)))
                for action in selected:
                    match=deepcopy(s)
                    engine=GameEngine(random.Random(seed))
                    engine.apply_action(match,action)
                    if match.phase=="CHOICE":
                        engine.apply_action(match,ChoiceAction(0))
                    check_invariants(match)
                    counts["actions"]+=1
                counts["scenarios"]+=1
                if scenario=="standard":
                    counts["cards"]+=1
            except Exception as exc:
                failures.append({"card_id":card_id,"card_type":definition.card_type,"collectible":definition.collectible,
                                 "scenario":scenario,"error":f"{type(exc).__name__}: {exc}"})
    return {"definitions":len(cards),"passed":counts["cards"],"scenarios":counts["scenarios"],
            "actions":counts["actions"],"failures":failures}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int,default=7)
    parser.add_argument("--all-actions",action="store_true",help="Exercise every legal target and placement")
    parser.add_argument("--edge-boards",action="store_true",help="Also test empty and full boards")
    args=parser.parse_args()
    result=audit_playability(args.seed,args.all_actions,args.edge_boards)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(bool(result["failures"]))
