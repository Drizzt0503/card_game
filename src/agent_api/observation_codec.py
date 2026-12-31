"""Fixed-shape, player-relative integer observations for RL model inputs.

Categorical ID columns are intended for embeddings, not ordinal arithmetic.
No game-engine object, time, RNG, or opponent private zone is accepted.
"""
from dataclasses import dataclass
from collections import Counter
from collections.abc import Sequence

from .observation import PlayerObservation
from .action_codec import ACTION_SPACE_SIZE
from .vocabulary_v1 import VOCABULARY_REVISION,CARD_IDS,POWER_IDS,STATUS_TAGS,AURA_TAGS,TRIGGER_TAGS,ATTACK_TRIGGER_TAGS
from ..heroes.hero_powers import hero_power_for


OBSERVATION_VERSION=1
INT32_MIN=-(2**31)
INT32_MAX=2**31-1


def _int32_row(row):
    # Core math uses arbitrary-precision integers. The documented fixed int32
    # adapter must not wrap or reject extreme repeated enchantments.
    if min(row, default=0) >= INT32_MIN and max(row, default=0) <= INT32_MAX:
        return row
    return tuple(max(INT32_MIN, min(INT32_MAX, value)) for value in row)
CARD_INDEX={value:i for i,value in enumerate(CARD_IDS)}
POWER_INDEX={value:i for i,value in enumerate(POWER_IDS)}
CLASS_IDS=("NEUTRAL","DRUID","HUNTER","MAGE","PALADIN","PRIEST","ROGUE","SHAMAN","WARLOCK","WARRIOR")
CARD_TYPE_IDS=("MINION","SPELL","WEAPON")
PHASE_IDS=("MULLIGAN","ACTION","CHOICE","GAME_OVER")
CARD_FIELDS=("card_id","present","card_type","cost","cost_delta","printed_attack","printed_health","durability","overload","spell_power","choice_count")
MINION_FIELDS=CARD_FIELDS+("attack","hp","max_hp","can_attack","attacks_remaining","attacks_made","summoning_sick","charge_from_aura",
    "temporary_attack","base_attack","base_max_hp","buff_attack","buff_health","aura_attack","aura_health","effective_spell_power",
    "corrupted_by_self","corrupted_by_opponent","entered_this_turn","relative_summon_rank",
    *("status:"+k for k in STATUS_TAGS),*("aura:"+k for k in AURA_TAGS),*("trigger:"+k for k in TRIGGER_TAGS),
    *("attack_trigger:"+k for k in ATTACK_TRIGGER_TAGS))
PLAYER_FIELDS=("class_id","hero_card_id","hero_power_id","hp","max_hp","armor","attack","temporary_attack","hero_power_used",
    "attacks_made","attacks_remaining","weapon_id","weapon_attack","weapon_base_attack","weapon_aura_attack","weapon_durability",
    "weapon_heal_on_attack","weapon_windfury","weapon_attack_loss_on_minion","weapon_immune_while_attacking",
    "mana","max_mana","fatigue","hand_count","deck_count","secret_count","overload_pending","overload_locked","cards_played",
    "minions_played","next_spell_discount","next_secret_free","spells_free","damage_floor","pending_spell_return_count",
    *("hero_status:"+k for k in STATUS_TAGS))
GLOBAL_FIELDS=("turn_number","phase","self_is_acting","game_over","self_won","opponent_won","turn_time_limit_seconds","private_choice_count")
SHAPES={"global_features":(len(GLOBAL_FIELDS),),"players":(2,len(PLAYER_FIELDS)),"board":(2,7,len(MINION_FIELDS)),
        "hand":(10,len(CARD_FIELDS)),"secrets":(5,len(CARD_FIELDS)),"choices":(3,len(CARD_FIELDS)),
        "action_mask":(ACTION_SPACE_SIZE,)}


@dataclass(frozen=True)
class EncodedObservation:
    global_features: tuple[int,...]
    players: tuple[tuple[int,...],...]
    board: tuple[tuple[tuple[int,...],...],...]
    hand: tuple[tuple[int,...],...]
    secrets: tuple[tuple[int,...],...]
    choices: tuple[tuple[int,...],...]
    action_mask: tuple[bool,...]


def _id(vocab,key):
    return 0 if key is None else vocab.get(key,1)


def _category(values,value):
    return values.index(value)+1 if value in values else 0


def _relative_tag(tag,player_id):
    for prefix in ("conceal_until_","nightmare_until_","shadow_madness_from_","wisdom_draw_"):
        if tag in (prefix+"0",prefix+"1"):
            return prefix+("self" if int(tag[-1])==player_id else "opponent")
    return tag


def _tags(values,vocabulary,player_id):
    counts=Counter(_relative_tag(value,player_id) for value in values)
    return tuple(counts[k] for k in vocabulary)


def _card(card):
    return _int32_row((_id(CARD_INDEX,card.card_id),1,_category(CARD_TYPE_IDS,card.card_type),card.cost,card.cost_delta,
            card.attack,card.health,card.durability,card.overload,card.spell_power,len(card.choice_modes)))


def _pad(rows,size,width):
    rows=tuple(rows)
    if len(rows)>size:
        raise ValueError("Observation exceeds the schema slot limit")
    return rows+((0,)*width,)*(size-len(rows))


def _minion(m,obs,rank):
    p=obs.player_id
    return _int32_row(_card(m.card)+(m.attack,m.hp,m.max_hp,int(m.can_attack),m.attacks_remaining,m.attacks_made,int(m.summoning_sick),
        int(m.charge_from_aura),m.temporary_attack,m.base_attack,m.base_max_hp,m.buff_attack,m.buff_health,m.aura_attack,
        m.aura_health,m.spell_power,int(p in m.corrupted_by),int(1-p in m.corrupted_by),int(m.entered_turn==obs.turn_number),rank,
        *_tags(m.statuses,STATUS_TAGS,p),*_tags(m.aura_ids,AURA_TAGS,p),*_tags(m.trigger_ids,TRIGGER_TAGS,p),
        *_tags(m.attack_trigger_ids,ATTACK_TRIGGER_TAGS,p)))


def _player(player,obs):
    h=player.hero
    w=h.weapon
    weapon=(_id(CARD_INDEX,w.weapon_id),w.attack,w.attack if w.base_attack is None else w.base_attack,w.aura_attack,
            w.durability,w.heal_on_attack,int(w.windfury),int(w.attack_loss_on_minion),int(w.immune_while_attacking)) if w else (0,)*9
    power=hero_power_for(player.player_class,h.hero_power_id).power_id
    return _int32_row((_category(CLASS_IDS,player.player_class),_id(CARD_INDEX,h.hero_id),_id(POWER_INDEX,power),h.hp,h.max_hp,h.armor,
        h.attack,h.temporary_attack,int(h.hero_power_used),h.attacks_made,h.attacks_remaining,*weapon,
        player.mana,player.max_mana,player.fatigue,player.hand_count,player.deck_count,player.secret_count,player.overload_pending,
        player.overload_locked,player.cards_played_this_turn,player.minions_played_this_turn,player.next_spell_discount,
        int(player.next_secret_free),int(player.spells_free_turn==obs.turn_number),int(player.damage_floor_turn==obs.turn_number),
        len(player.pending_spell_returns),*_tags(h.statuses,STATUS_TAGS,obs.player_id)))


class ObservationCodec:
    """Encode only an authorized player view and that player's legal mask."""
    def encode(self,obs: PlayerObservation, action_mask: Sequence[bool]) -> EncodedObservation:
        if len(action_mask)!=ACTION_SPACE_SIZE or any(type(v) is not bool for v in action_mask):
            raise ValueError("Expected fixed v4 Boolean action mask")
        if (obs.game_over or obs.current_player_id!=obs.player_id) and any(action_mask):
            raise ValueError("Non-acting player cannot have legal actions")
        players=(obs.self_player,obs.opponent)
        # Relative order remains useful for simultaneous death/trigger order
        # without exposing raw entity IDs or history-dependent counters.
        ordered=sorted((m for p in players for m in p.board),key=lambda m:m.summon_order)
        ranks={m.instance_id:i+1 for i,m in enumerate(ordered)}
        global_features=(obs.turn_number,_category(PHASE_IDS,obs.phase),int(obs.current_player_id==obs.player_id),int(obs.game_over),
                         int(obs.game_over and obs.winner_id==obs.player_id),int(obs.game_over and obs.winner_id==1-obs.player_id),
                         obs.turn_time_limit_seconds or 0,len(obs.choice_options))
        return EncodedObservation(_int32_row(global_features),tuple(_player(p,obs) for p in players),
            tuple(_pad((_minion(m,obs,ranks[m.instance_id]) for m in p.board),7,len(MINION_FIELDS)) for p in players),
            _pad(map(_card,obs.hand),10,len(CARD_FIELDS)),_pad(map(_card,obs.secrets),5,len(CARD_FIELDS)),
            _pad(map(_card,obs.choice_options),3,len(CARD_FIELDS)),tuple(action_mask))
