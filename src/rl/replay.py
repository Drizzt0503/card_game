"""Portable deterministic replay for trusted offline debugging.

The seed and action sequence can reconstruct private zones; never expose a
recording to competitors during the match.
"""
from dataclasses import asdict,dataclass
import hashlib
import json
import random

from ..cards.card_registry import CARD_REGISTRY
from ..cards.tokens import TOKEN_DEFINITIONS
from ..core import GameConfig
from .action_codec import ACTION_SPACE_VERSION
from .observation_codec import OBSERVATION_VERSION,VOCABULARY_REVISION
from .player_environment import PlayerGameEnv


REPLAY_VERSION=1


def digest(value):
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def catalog_fingerprint():
    return digest({"collectible":{k:asdict(v) for k,v in CARD_REGISTRY.items()},
                   "tokens":{k:asdict(v) for k,v in TOKEN_DEFINITIONS.items()}})


@dataclass(frozen=True)
class ReplayStep:
    player_id:int
    action_id:int
    before:str
    after:tuple[str,str]
    events:str
    rewards:tuple[float,float]
    terminated:bool
    truncated:bool


@dataclass(frozen=True)
class ReplayRecord:
    replay_version:int
    action_space_version:int
    observation_version:int
    vocabulary_revision:int
    catalog_fingerprint:str
    config:GameConfig
    max_steps:int
    steps:tuple[ReplayStep,...]


class ReplayMismatch(ValueError):
    pass


def _step(env,actor,action_id):
    before=digest(asdict(env.observe(actor)))
    result=env.step_id(actor,action_id)
    after=tuple(digest(asdict(env.observe(p))) for p in (0,1))
    events=digest([asdict(e) for e in result.events])
    return ReplayStep(actor,action_id,before,after,events,result.rewards,result.terminated,result.truncated),result


def record_random_match(config,max_steps=500):
    if type(config.seed) is not int:
        raise ValueError("Replay requires an explicit integer seed")
    env=PlayerGameEnv(config,max_steps=max_steps)
    obs=env.reset()
    rngs=[random.Random(config.seed*2+i) for i in (0,1)]
    steps=[]
    while not env.done:
        actor=obs.player_id
        ids=env.get_legal_action_ids(actor)
        action=rngs[actor].choice(ids)
        step,result=_step(env,actor,action)
        steps.append(step)
        if not result.done:
            obs=env.observe(result.next_player_id)
    return ReplayRecord(REPLAY_VERSION,ACTION_SPACE_VERSION,OBSERVATION_VERSION,VOCABULARY_REVISION,
                        catalog_fingerprint(),config,max_steps,tuple(steps))


def record_to_json(record):
    return json.dumps(asdict(record),ensure_ascii=False,indent=2)


def record_from_json(text):
    data=json.loads(text)
    cfg=data["config"]
    decks=cfg.get("deck_lists")
    config=GameConfig(seed=cfg["seed"],player_classes=tuple(cfg["player_classes"]),
                      deck_lists=tuple(tuple(d) for d in decks) if decks is not None else None,
                      defer_mulligan=cfg["defer_mulligan"])
    steps=tuple(ReplayStep(s["player_id"],s["action_id"],s["before"],tuple(s["after"]),s["events"],
                           tuple(s["rewards"]),s["terminated"],s["truncated"]) for s in data["steps"])
    return ReplayRecord(data["replay_version"],data["action_space_version"],data["observation_version"],
                        data["vocabulary_revision"],data["catalog_fingerprint"],config,data["max_steps"],steps)


def verify_replay(record):
    identity=(REPLAY_VERSION,ACTION_SPACE_VERSION,OBSERVATION_VERSION,VOCABULARY_REVISION,catalog_fingerprint())
    saved=(record.replay_version,record.action_space_version,record.observation_version,
           record.vocabulary_revision,record.catalog_fingerprint)
    if identity!=saved:
        raise ReplayMismatch("Replay schema or catalog differs from this checkout")
    if type(record.config.seed) is not int:
        raise ReplayMismatch("Replay seed is required")
    env=PlayerGameEnv(record.config,max_steps=record.max_steps)
    obs=env.reset()
    result=None
    for index,expected in enumerate(record.steps,1):
        if env.done or obs.player_id!=expected.player_id:
            raise ReplayMismatch(f"Step {index}: acting player or episode boundary differs")
        if expected.action_id not in env.get_legal_action_ids(obs.player_id):
            raise ReplayMismatch(f"Step {index}: action is not legal")
        actual,result=_step(env,obs.player_id,expected.action_id)
        if actual!=expected:
            mismatches=[name for name in actual.__dataclass_fields__ if getattr(actual,name)!=getattr(expected,name)]
            raise ReplayMismatch(f"Step {index}: mismatch in {', '.join(mismatches)}")
        if not result.done:
            obs=env.observe(result.next_player_id)
    if result is None or not result.done:
        raise ReplayMismatch("Replay ended before the episode completed")
    return result
