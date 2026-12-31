# Card Game：2014 Classic Terminal / RL

以 Python 實作的回合制卡牌對戰環境。可由兩位玩家或 AI 在 Terminal 對戰，也可將同一套規則交給強化學習 Agent，不需要圖形介面，Core 不依賴 GPU 或第三方套件。

## 快速執行

建議 Python 3.10 以上。

```sh
python -m src.cli.main
```

- 兩位真人或真人對 AI，可以選擇九個職業、起手換牌、出牌、站位、攻擊、英雄技能及結束回合。
- `python -m src.cli.main --preset-decks --seed 7` 使用九職業固定測試牌組；可指定 Seed 重現牌局及 AI 的隨機選擇。
- 使用非 RL 戰術 AI v2 作為玩家 2：

```sh
python -m src.cli.main --preset-decks --ai-policy ai_v2 --seed 7
```

  AI v2 只依玩家可見資訊進行有界斬殺與回合搜尋，不變更卡牌或遊戲規則。預設 heuristic 仍保留。詳見 [AI v2](docs/ai-v2.md)。
- 單場自動對戰：

```sh
python -m src.agent_api.self_play --seed 7 --classes MAGE WARRIOR --policies heuristic random --verify-codec --json
python -m src.agent_api.self_play --preset-decks --seed 7 --classes MAGE WARRIOR --policies ai_v2 heuristic --verify-codec --json
```

## 共用玩家 API / RL 訓練

### 核心（不需額外套件）

```python
from src.core import GameConfig
from src.agent_api import PlayerGameEnv

env = PlayerGameEnv(GameConfig(seed=7, player_classes=("MAGE", "WARRIOR")), max_steps=500)
obs = env.reset()
while True:
    player_id = obs.player_id
    action_id = env.get_legal_action_ids(player_id)[0]  # 換成自己的 policy
    result = env.step_id(player_id, action_id)
    if result.done:
        print(result.rewards)
        break
    obs = env.observe(result.next_player_id)
```

- 固定 ActionCodec v4：3,671 個動作，支援抉擇、站位與選牌。
- Observation v1：固定特徵形狀及合法 Action Mask。只提供正在觀察的玩家自己的手牌、秘密及雙方公開場面。
- 支援指定牌組、隨機 Seed、Replay，分開 terminated / truncated。
- 可信 match runner 持有完整環境；不要把完整 Python 環境物件交給不可信的 Agent。

### 標準 RL 框架（可選）

```sh
python -m pip install -r requirements-rl.txt
```

| 介面 | 用途 |
|---|---|
| `src.rl.pettingzoo_env.env()` | PettingZoo AEC，兩個 Agent 自我對戰 |
| `src.rl.gymnasium_env.HearthstoneGymEnv()` | Gymnasium，單一 learner 對自訂／規則型／隨機對手 |
| `src.agent_api.PlayerGameEnv` | 自己寫演算法、無套件依賴 |

兩種標準 adapter 使用 int32[2238] Observation 與 int8[3671] Action Mask。Gymnasium 提供 `action_masks()`，不接受不合法的動作。官方 PettingZoo API test 已通過。

詳見 [RL API 與使用範例](src/rl/README.md) 和 [Core API](docs/core-api.md)。

## 測試

```sh
python -m unittest discover -s tests -v
python -B -m tools.audit_dependencies --static-only
# 安裝所有可選依賴後，逐檔以獨立 Python 程序驗證 import
python -B -m tools.audit_dependencies
python -B -m tools.audit_playability --all-actions --edge-boards
python -B -m tools.smoke_classic --games 81 --seed 7 --max-steps 500
```

可選依賴未安裝時，標準 RL adapter 測試自動跳過。完整相依性與打包稽核結果見 [相依性稽核](docs/dependency-audit.md)。

```sh
python -B -m tools.replay_match record match.json --seed 18 --classes PRIEST WARLOCK
python -B -m tools.replay_match verify match.json
```

## 程式架構

```text
src/domain/       遊戲資料模型
src/engine/       驗證 Action、推進回合與勝負
src/effects/      遊戲效果
src/events/       結算結果
src/triggers/     事件監聽、後續效果
src/auras/        持續光環與衍生數值
src/cards/        卡牌資料、卡牌效果組裝與 Token
src/targeting/    共用的合法目標規則
src/core/         統一對外 Core API、不可變快照
src/agent_api/    共用玩家視角、Action／Observation、headless、Replay
src/ai_agent/     AI 共同入口及策略註冊
  rule_based/    非學習策略（heuristic、ai_v2）
  rl_based/      RL 模型推論（須提供權重；不執行訓練）
src/rl/           訓練環境、框架 adapters、資料集、trajectory、training/
src/cli/          Terminal UI 與輸入、計時
```

詳細分層與相容路徑見 [AI 架構](docs/ai.md)。舊 `src.agents` 與被移動的 `src.rl` 路徑僅保留轉接，不保存重複實作。

## 規則範圍

Runtime 以 Blizzard 2021 Classic 模式所使用的 2014 年 6 月版本為比對基準。382 筆 VANILLA 參考可收集卡與 57 種 Token 的可比對靜態數值皆符合資料；遊戲效果均有可執行實作。這不是官方客戶端的位元級重刻，精細觸發順序仍需要逐一驗證。

- [卡牌資料與可重現的稽核](docs/classic-catalog-audit.md)
- [目前規則覆蓋及限制](docs/rule-coverage.md)
- [卡牌與效果](docs/cards-and-effects.md)
- [原始 2014 年 3 月概念規則](rules_2014/README.md)
