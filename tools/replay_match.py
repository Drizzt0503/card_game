"""Record or verify a seeded match, without training or changing game rules."""
import argparse
import json
from pathlib import Path

from src.cards.starter_decks import CLASSES
from src.core import GameConfig
from src.agent_api.replay import record_random_match,record_to_json,record_from_json,verify_replay,ReplayMismatch


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="mode",required=True)
    record=sub.add_parser("record")
    record.add_argument("path",type=Path)
    record.add_argument("--seed",type=int,default=7)
    record.add_argument("--classes",nargs=2,choices=CLASSES,default=("MAGE","WARRIOR"))
    record.add_argument("--max-steps",type=int,default=500)
    verify=sub.add_parser("verify")
    verify.add_argument("path",type=Path)
    args=parser.parse_args()
    if args.mode=="record":
        recording=record_random_match(GameConfig(seed=args.seed,player_classes=tuple(args.classes)),args.max_steps)
        with args.path.open("x",encoding="utf-8") as f:
            f.write(record_to_json(recording)+"\n")
        print(json.dumps({"steps":len(recording.steps),"path":str(args.path)}))
        return 0
    try:
        recording=record_from_json(args.path.read_text(encoding="utf-8"))
        result=verify_replay(recording)
    except (ReplayMismatch,ValueError,KeyError,TypeError) as error:
        print(json.dumps({"verified":False,"error":str(error)}))
        return 1
    print(json.dumps({"verified":True,"steps":len(recording.steps),"reward":result.rewards,
                      "terminated":result.terminated,"truncated":result.truncated}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
