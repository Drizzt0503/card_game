from ..actions.action import AttackAction, ChoiceAction, EndTurnAction, MulliganAction, PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..cards.starter_decks import CLASSES
from ..cards.play_rules import effective_target_rule
from ..heroes.hero_powers import hero_power_for
from ..targeting.target import TargetKind, TargetRef, TargetRule, TargetingService


def read_class(player_name: str) -> str:
    while True:
        print(f"{player_name} 請選擇職業：")
        for index, player_class in enumerate(CLASSES, start=1):
            print(f"  {index}. {player_class}")
        try:
            choice = int(input("職業編號：").strip())
            if 1 <= choice <= len(CLASSES):
                return CLASSES[choice - 1]
        except ValueError:
            pass
        print("請輸入有效的職業編號。\n")


def read_mulligan(player) -> MulliganAction:
    print(f"{player.name} 的起手牌：")
    for index, card in enumerate(player.hand.cards, start=1):
        print(f"  {index}. {card.name} ({card.cost} Mana)")
    while True:
        raw = input("換牌編號（空格分隔，直接 Enter 保留全部）：").strip()
        try:
            indices = tuple(int(value) - 1 for value in raw.split())
            if len(set(indices)) == len(indices) and all(
                0 <= index < len(player.hand) for index in indices
            ):
                return MulliganAction(indices)
        except ValueError:
            pass
        print("請輸入有效且不重複的手牌編號。")


def read_action(state, read=None):
    read = input if read is None else read
    if state.phase == "CHOICE" and state.pending_choice is not None:
        print("請選擇一張牌：")
        for index, card in enumerate(state.pending_choice.options, 1):
            print(f"  {index}. {card.name} ({card.cost} Mana) {card.definition.description_zh}")
        while True:
            try:
                index = int(read("選牌編號：")) - 1
                if 0 <= index < len(state.pending_choice.options):
                    return ChoiceAction(index)
            except ValueError:
                pass
            print("請輸入有效編號。")
    while True:
        choice = read("請選擇操作（1 出牌、2 手下攻擊、3 Hero 攻擊、4 英雄技能、5 結束回合）：").strip()
        if choice == "1":
            try:
                hand_index = int(read("手牌編號：").strip()) - 1
                if not 0 <= hand_index < len(state.current_player.hand.cards):
                    raise ValueError
                mode = read_card_mode(state, hand_index, read=read)
                modes = state.current_player.hand.cards[hand_index].definition.choice_modes
                rule = modes[mode].target_rule if mode is not None else None
                target = read_card_target(state, hand_index, rule, read=read)
                return PlayCardAction(hand_index, target, read_card_position(state, hand_index, read=read), mode)
            except ValueError:
                print("請輸入有效的手牌編號。")
        elif choice == "2":
            try:
                attacker = int(read("你的手下編號：").strip()) - 1
                target_index = int(read("攻擊目標編號（0=敵方 Hero，1 以上=敵方手下）：").strip())
                target = "hero" if target_index == 0 else f"minion:{target_index - 1}"
                return AttackAction(attacker, target)
            except ValueError:
                print("目標格式錯誤。")
        elif choice == "3":
            try:
                target_index = int(read("Hero 攻擊目標編號（0=敵方 Hero，1 以上=敵方手下）：").strip())
                target = "hero" if target_index == 0 else f"minion:{target_index - 1}"
                return HeroAttackAction(target)
            except ValueError:
                print("目標格式錯誤。")
        elif choice == "4":
            return HeroPowerAction(read_hero_power_target(state, read=read))
        elif choice == "5":
            return EndTurnAction()
        else:
            print("請輸入 1、2、3、4 或 5。")


def read_hero_power_target(state, read=None):
    read = input if read is None else read
    definition = hero_power_for(state.current_player.player_class, state.current_player.hero.hero_power_id)
    if definition.target_rule == TargetRule.NO_TARGET:
        return None

    player = state.current_player
    choices = TargetingService().legal_targets(state, player.player_id, definition.target_rule, "HERO_POWER")
    if not choices:
        return None
    print(f"目標（{definition.name}）：")
    for index, target in enumerate(choices):
        owner = "自己的" if target.player_id == player.player_id else "敵方"
        if target.kind == TargetKind.HERO:
            label = f"{owner} Hero"
        else:
            minion = next(m for m in state.player(target.player_id).board
                          if m.instance_id == target.entity_id)
            label = f"{owner} {minion.name}"
        print(f"  {index}. {label}")
    while True:
        try:
            choice = int(read("目標編號："))
            if 0 <= choice < len(choices):
                return choices[choice]
        except ValueError:
            pass
        print("目標編號無效。")


def read_card_target(state, hand_index, target_rule=None, read=None):
    read = input if read is None else read
    card = state.current_player.hand.cards[hand_index]
    rule = TargetRule(target_rule) if target_rule is not None else effective_target_rule(state, state.current_player_id, card)
    if rule == TargetRule.NO_TARGET:
        return None
    player = state.current_player
    choices = TargetingService().legal_targets(state, player.player_id, rule, card.definition.card_type)
    if not choices:
        return None
    print(f"目標（{card.name}）：")
    for index, target in enumerate(choices):
        owner = "自己的" if target.player_id == player.player_id else "敵方"
        if target.kind == TargetKind.HERO:
            label = f"{owner} Hero"
        else:
            minion = next(m for m in state.player(target.player_id).board
                          if m.instance_id == target.entity_id)
            label = f"{owner} {minion.name}"
        print(f"  {index}. {label}")
    while True:
        try:
            choice = int(read("目標編號："))
            if 0 <= choice < len(choices):
                return choices[choice]
        except ValueError:
            pass
        print("目標編號無效。")


def read_card_position(state, hand_index, read=None):
    read = input if read is None else read
    player = state.current_player
    if player.hand.cards[hand_index].definition.card_type != "MINION" or not player.board:
        return None
    while True:
        raw = read(f"站位（0 最左，{len(player.board)} 最右，Enter 最右）：").strip()
        if not raw:
            return None
        try:
            position = int(raw)
            if 0 <= position <= len(player.board):
                return position if position < len(player.board) else None
        except ValueError:
            pass
        print("站位無效。")


def read_card_mode(state, hand_index, read=None):
    read = input if read is None else read
    modes = state.current_player.hand.cards[hand_index].definition.choice_modes
    if not modes:
        return None
    from ..engine.legal_actions import LegalActionGenerator
    legal = {a.choice_index for a in LegalActionGenerator().get_legal_actions(state, state.current_player_id)
             if isinstance(a, PlayCardAction) and a.hand_index == hand_index}
    if not legal:
        raise ValueError("沒有合法抉擇")
    for index in sorted(legal):
        print(f"{index}. {modes[index].label}")
    while True:
        try:
            mode = int(read("抉擇模式："))
            if mode in legal:
                return mode
        except ValueError:
            pass
        print("抉擇模式無效。")
