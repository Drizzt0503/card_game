import argparse
import random
import sys

from ..actions.action import AttackAction, ChoiceAction, EndTurnAction, MulliganAction, PlayCardAction
from ..core.snapshot import state_snapshot
from ..engine.legal_actions import LegalActionGenerator
from ..agent_api.observation import ObservationBuilder
from ..agent_api.action_codec import ActionCodec
from ..ai_agent.policies import POLICIES
from ..cards.starter_decks import CLASSES
from ..cards.classic_presets import PRESET_NAMES, preset_decks
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from .game_mode import read_player2_control
from .input_handler import read_action, read_class, read_mulligan
from .renderer import clear_screen, render
from .turn_clock import TurnClock,TurnTimeout
from ..engine.game_engine import InvalidAction
from ..session.game_session import new_game


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Classic Terminal Card Game")
    parser.add_argument("--seed", type=int, help="Reproducible game and AI random seed")
    parser.add_argument("--preset-decks", action="store_true", help="Use fixed Classic deck for each chosen class")
    parser.add_argument("--ai-policy", choices=POLICIES, default="heuristic", help="Policy for player 2")
    return parser.parse_args(argv)


def new_cli_match(player_classes, *, seed=None, use_presets=False):
    return new_game(seed=seed, player_classes=player_classes,
                    deck_lists=preset_decks(player_classes) if use_presets else None,
                    defer_mulligan=True)


def configure_cli_stdio():
    # PyInstaller's isolated Python can ignore PYTHONIOENCODING/UTF8.
    # On Windows redirected streams may default to cp1252/cp950, which
    # cannot represent all Chinese game text. Make the CLI stream contract
    # UTF-8; Windows's native Unicode console already uses it.
    if sys.platform != "win32":
        return
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if stream is None or not callable(getattr(stream, "reconfigure", None)):
            continue
        encoding = (getattr(stream, "encoding", "") or "").lower().replace("_", "-")
        if encoding not in ("utf-8", "utf8"):
            stream.reconfigure(encoding="utf-8")


def main(argv=None) -> None:
    configure_cli_stdio()
    args = parse_args(argv)
    selection_rng = random.Random(args.seed)
    clear_screen()
    player1_class = read_class("Player 1")
    player2_is_ai = read_player2_control()
    if player2_is_ai:
        player2_class = selection_rng.choice(CLASSES)
        print(f"AI 職業已隨機選定：{player2_class}")
    else:
        player2_class = read_class("Player 2")
    player_classes = (player1_class, player2_class)
    if args.preset_decks:
        print("固定牌組：" + " vs ".join(PRESET_NAMES[c] for c in player_classes))
    input("職業選擇完成。按 Enter 開始遊戲...")
    state, engine = new_cli_match(player_classes, seed=args.seed, use_presets=args.preset_decks)
    policy_rng = random.Random(args.seed)
    while state.phase == "MULLIGAN":
        player = state.current_player
        clear_screen()
        if player2_is_ai and player.player_id == 1 and args.ai_policy == "heuristic":
            action = MulliganAction()
        elif player2_is_ai and player.player_id == 1:
            observation = ObservationBuilder.build(state_snapshot(state), player.player_id)
            codec = ActionCodec()
            legal = LegalActionGenerator(engine.validate_action).get_legal_actions(state,player.player_id)
            action = codec.decode(POLICIES[args.ai_policy](observation,codec.legal_ids(legal,observation),policy_rng),observation)
        else:
            input(f"請將畫面交給 {player.name}，按 Enter 查看起手牌...")
            action = read_mulligan(player)
        engine.apply_action(state, action)
    clear_screen()
    input("換牌完成，請將畫面交給先手。按 Enter 開始...")
    turn_clock = TurnClock()
    first_player = state.player(state.current_player_id)
    second_player = state.player(1 - state.current_player_id)
    pending_logs = [
        f"遊戲開始！{first_player.name} 先手。",
        f"{second_player.name} 為後手，獲得一張幸運幣。",
    ]
    while not state.game_over:
        if player2_is_ai and state.current_player_id == 1:
            ai_logs = ["AI 回合開始。"]
            while not state.game_over and state.current_player_id == 1:
                observation=ObservationBuilder.build(state_snapshot(state),state.current_player_id)
                codec=ActionCodec()
                legal=LegalActionGenerator(engine.validate_action).get_legal_actions(state,state.current_player_id)
                action=codec.decode(POLICIES[args.ai_policy](observation,codec.legal_ids(legal,observation),policy_rng),observation)
                target_text = describe_ai_target(state, action)
                try:
                    action_logs = engine.apply_action(state, action)
                    if target_text and action_logs:
                        action_logs[-1] += f"，目標：{target_text}"
                    ai_logs.extend(action_logs)
                except InvalidAction as error:
                    ai_logs.append(f"AI 行動失敗：{error}")
                    action = EndTurnAction()
                    ai_logs.extend(engine.apply_action(state,action))
                if isinstance(action, EndTurnAction):
                    break
            pending_logs.extend(ai_logs)
            continue

        clear_screen()
        print(render(state))
        print("\n".join(pending_logs))
        pending_logs = []
        turn_clock.sync(state.turn_number,state.turn_time_limit_seconds)
        try:
            action = read_action(state,read=turn_clock.read)
            pending_logs.extend(engine.apply_action(state, action))
        except TurnTimeout:
            pending_logs.append("諾茲多姆：時間到！")
            if state.phase == "CHOICE":
                # A timed-out pending selection must finish before end turn.
                pending_logs.extend(engine.apply_action(state,ChoiceAction(0)))
            action=EndTurnAction()
            if not state.game_over:
                pending_logs.extend(engine.apply_action(state,action))
        except InvalidAction as error:
            pending_logs = [f"無法執行：{error}"]
            if turn_clock.remaining() is None:
                input("按 Enter 繼續...")
            continue
        if state.game_over:
            break
        if isinstance(action, EndTurnAction) and not player2_is_ai:
            clear_screen()
            print(f"請把畫面交給 {state.current_player.name}。")
            input("確認後按 Enter...")

    clear_screen()
    print(render(state))
    print("\n".join(pending_logs))
    if state.winner_id is None:
        print("\n遊戲結束！平局")
    else:
        print(f"\n遊戲結束！勝利者：{state.player(state.winner_id).name}")


def describe_ai_target(state, action) -> str | None:
    if isinstance(action, PlayCardAction):
        if action.target is None:
            return None
        return describe_target_ref(state, action.target)
    if isinstance(action, HeroPowerAction):
        return describe_target_ref(state, action.target) if action.target else None
    if isinstance(action, (AttackAction, HeroAttackAction)):
        if action.target == "hero":
            return f"{state.opponent.name} Hero"
        try:
            index = int(action.target.split(":", 1)[1])
            return f"{state.opponent.name} {state.opponent.board[index].name}"
        except (ValueError, IndexError):
            return "未知目標"
    return None


def describe_target_ref(state, target) -> str:
    player = state.player(target.player_id)
    if target.kind.value == "hero":
        return f"{player.name} Hero"
    minion = next((m for m in player.board if m.instance_id == target.entity_id), None)
    return f"{player.name} {minion.name}" if minion else "未知目標"


if __name__ == "__main__":
    main()
