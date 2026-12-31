# AI Agent 架構

## 責任分層

```text
src/
  core/                     遊戲權威狀態與規則執行
  agent_api/                玩家資訊隔離、ActionCodec、ObservationCodec、headless、replay
  ai_agent/                 唯一 AI 實作入口
    policies.py             共用 policy 註冊器
    rule_based/             不訓練的 AI
      heuristic.py          random / heuristic
      ai_v2.py              有界回合搜尋、斬殺搜尋
      rule_based_agent.py   舊版 RuleBasedAgent（完整 State、僅相容）
      card_knowledge.py
    rl_based/               RL 模型推論
      masked_linear.py      既有線性 masked model（須有外部權重）
  rl/                       訓練與資料收集
    gymnasium_env.py
    pettingzoo_env.py
    trajectory.py
    dataset.py
    training/
      masked_reinforce.py   既有 CPU REINFORCE smoke trainer
  cli/                      人類遊玩入口
```

AI 選擇行動，不擁有真實遊戲狀態，不改動遊戲規則。新的 AI 只依賴共用的 `agent_api` 與遊戲模型；`rl` 訓練層依賴共用介面及 AI，而不是 AI 依賴訓練層。規則型 AI 不需要 NumPy、Gymnasium 或 PettingZoo。

## 共用合法動作介面

```python
import random
from src.core import GameConfig
from src.agent_api import PlayerGameEnv
from src.ai_agent.policies import POLICIES

env = PlayerGameEnv(GameConfig(seed=7))
obs = env.reset()
rng = random.Random(7)
action_id = POLICIES["ai_v2"](obs, env.get_legal_action_ids(obs.player_id), rng)
result = env.step_id(obs.player_id, action_id)
```

策略介面為 `(PlayerObservation, legal_action_ids, rng) -> action_id`。可信 match runner 只把對應玩家的 observation 傳給該玩家。ActionCodec v4、Observation v1、合法動作遮罩及 replay 格式均保持不變。引擎會再次驗證/執行選出的動作。

## Rule-based AI

- `random`：隨機選合法動作。
- `heuristic`：原本的規則型評分策略，CLI 預設不變。
- `ai_v2`（相容別名 `tactical`）：實際引擎的獨立假設狀態、有界搜尋及斬殺規劃；不使用私有對手資訊、不做 RL。詳見 [AI v2](ai-v2.md)。
- 舊 `RuleBasedAgent.choose_action(GameState)` 僅供相容與既有測試；它不是正式玩家的公開視角介面。

```sh
python -m src.cli.main --preset-decks --ai-policy ai_v2 --seed 7
python -m src.agent_api.self_play --preset-decks --classes DRUID ROGUE --policies ai_v2 heuristic --seed 27 --verify-codec --json
```

## RL-based AI（推論）

`src.ai_agent.rl_based.masked_linear.MaskedLinearPolicy` 包含既有線性模型的特徵處理、合法動作遮罩及推論；可用 NumPy 載入已訓練的 float32 權重（3671 × 36，feature version 1）。它不是已訓練的競爭型 AI，也沒有預設權重或訓練入口。正式使用時由呼叫端提供權重，與其他 policy 共用合法動作介面：

```python
from src.ai_agent.rl_based.masked_linear import MaskedLinearPolicy

policy = MaskedLinearPolicy.from_weights(weights)  # 外部訓練產生的權重
action_id = policy(obs, legal_action_ids, rng)
```

要將這個已載入權重的推論模型當作 Gymnasium 對手，可設定 `HearthstoneGymEnv(public_opponent_policy=policy)`；舊的二參數數值向量對手使用 `opponent_policy`。

需要 RL 訓練時才進入 `src/rl/`。既有 REINFORCE smoke trainer 在 `src/rl/training/masked_reinforce.py`，使用相同模型並延伸參數更新，不變動原訓練邏輯。訓練並不會在匯入推論模型時發生。

```sh
python -m src.rl.training.masked_reinforce --episodes 2 --seed 71
```

詳見 [RL 訓練環境](../src/rl/README.md) 與 [Core API](core-api.md)。

## 舊程式相容

`src/agents/` 僅轉接至 `src/ai_agent/`；`src.ai_agent.rule_based_agent`、`src.rl.ai_v2`、`src.rl.policies`、舊 `src.rl` 共用編碼與對戰介面的 import 仍有效，但皆轉接至上列唯一來源。原本的 `python -m src.rl.self_play` 與 `python -m tools.smoke_train_masked` 也保留。新程式請使用新的正式路徑。
