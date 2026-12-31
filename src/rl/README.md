# RL 訓練

這個資料夾專責訓練環境、資料收集與訓練演算法。實際 AI 推論放在 `src/ai_agent/`，共享玩家介面、編碼及 headless 對戰放在 `src/agent_api/`；原 import 仍可使用。

目前已提供 PlayerGameEnv、固定 Observation v1、ActionCodec v4 及 PettingZoo/Gymnasium adapter。先使用無需訓練的 baseline 驗證規則，模型訓練另外進行。

## 舊版全知介面（僅可信測試／相容性）

舊版直接使用完整的 `GameState`，不適合交給真正的對戰 Agent；正式玩家視角請使用下方 PlayerGameEnv：

```text
GameState
  -> Agent 選擇現有的 Action
  -> CardGameEnv.step(action)
  -> GameEngine.apply_action(action)
  -> 回傳更新後的 GameState、reward、done、info
```

目前環境位於 `environment.py`：

```python
from src.rl import CardGameEnv
from src.actions.action import EndTurnAction

env = CardGameEnv(seed=7, reward_player_id=0)
state = env.reset()
result = env.step(EndTurnAction())
```

`CardGameEnv` 目前提供：

- `reset()`：建立新牌局並回傳完整 `GameState`。
- `reset(state=..., engine=...)`：使用外部建立的遊戲狀態。
- `step(action)`：接收現有的 `Action` 並交給 `GameEngine` 執行。
- `result.state`：更新後的完整遊戲狀態。
- `result.reward`：指定玩家勝利 +1、失敗 -1、平局與未結束 0。平局時 `done=True`、`info["winner_id"]=None`。
- `CardGameEnv(seed=7, deck_lists=(deck_a, deck_b))`：指定兩副合法的 30 張 card ID 列表；相同 seed、職業與牌組可重現開局。不指定時仍使用隨機牌組。
- `result.done`：遊戲是否結束。
- `result.info["logs"]`：這次 Action 產生的公開 Log。

## 開局換牌

```python
from src.actions.action import MulliganAction

state = env.reset(seed=7, defer_mulligan=True)
while state.phase == "MULLIGAN":
    # current_player_id identifies the player choosing now.
    result = env.step(MulliganAction(()))  # keep all; (0, 2) replaces two cards
    state = result.state
```

開局階段只能執行 MulliganAction，兩位玩家各選一次。先後手手牌分別是 3/4 張，雙方確認後才發幸運幣並開始第一回合。預設 reset 不停在換牌階段，仍會自動保留全部起手牌。

## 合法行動

```python
actions = env.get_legal_actions()
result = env.step(actions[0])
```

`get_legal_actions(player_id=None)` 根據目前玩家與遊戲階段回傳固定順序的合法 Action 列表，包含換牌、出牌、各種攻擊、英雄技能及結束回合。明確指定非當前玩家、或牌局已結束時回傳空列表。每次執行 Action 後應重新取得列表。候選產生與規則驗證分離，沿用 Engine 的共用驗證，不消耗 RNG，也不修改 State；固定長度 Action ID / mask 仍是後續功能。

## 玩家視角（已實作）

```python
from src.core import GameCore, GameConfig
from src.agent_api.observation import ObservationBuilder

core = GameCore()
state = core.reset(GameConfig(seed=7))
observation = ObservationBuilder.build(state, state.current_player_id)
```

`PlayerObservation` 只含自己的手牌、雙方公開 Hero/場面/Mana/疲勞及手牌/牌庫數量；任何玩家都不會得到牌庫順序。它不保存 CoreState 或 Engine 參照。事件需先呼叫 `ObservationBuilder.events_for_player(result.events, player_id)` 才能交給 Agent；另一方的抽牌、生成/複製、燒牌與棄牌的卡牌 ID 被遮罩，未定義可見性的事件不轉發。既有 CardGameEnv 仍是完整資訊的舊介面，請勿直接拿其完整 GameState 訓練玩家視角 Agent；新的 PlayerGameEnv 是以玩家視角設計的介面，建議新 RL Agent 使用。

## PlayerGameEnv：玩家對戰介面

```python
import random
from src.core import GameConfig
from src.agent_api import PlayerGameEnv

env = PlayerGameEnv(GameConfig(seed=7), max_steps=500)
rng = random.Random(7)
obs = env.reset()

while True:
    action = rng.choice(env.get_legal_actions(obs.player_id))
    result = env.step(obs.player_id, action)
    if result.done:
        print(result.rewards, result.terminated, result.truncated)
        break
    obs = env.observe(result.next_player_id)
```

- reset 回傳目前行動玩家的 PlayerObservation；step 只回傳**原行動玩家**的 Observation 與遮罩後事件，不會把下一個玩家的手牌交給原 Agent。
- 雙方 reward 固定依 player ID 0/1 排列，勝 +1、敗 -1、平局/非終局/截斷 0。
- terminated 表示勝負已決；truncated 表示到達 max_steps，兩者分開。
- 非法行動與非當前玩家操作會拋 InvalidPlayerAction，帶 CoreError，不扣步數、不改 State。
- 由可信的 match runner 呼叫 observe(player_id) / last_events_for_player(player_id)，只把相應玩家資料傳給該玩家。這是 API 資訊隔離，不是 Python process 安全隔離；不可信 Agent 不應拿到整個 env 或 core 物件。

## 固定 Action ID / Mask（v4）

`ACTION_SPACE_VERSION = 4`、`ACTION_SPACE_SIZE = 3671`，Action 空間長度不受牌局變化影響。

| ID | 行動 |
| --- | --- |
| 0 | 結束回合 |
| 1–16 | 開局換牌：4-bit 子集加 1 |
| 17–186 | 出牌：10 手牌槽 × 17 目標槽 |
| 187–242 | 手下攻擊：7 我方手下槽 × 8 敵方目標槽 |
| 243–250 | 英雄攻擊：8 敵方目標槽 |
| 251–267 | 英雄技能：17 目標槽 |
| 268–270 | 選牌：3 個選項槽 |
| 271–1290 | 非最右站位：10 手牌槽 × 17 目標槽 × 6 站位槽 |
| 1291–3670 | 抉擇出牌：10 手牌槽 × 17 目標槽 × 7 站位槽 × 2 模式 |

v4 保留 v3 的 0–1290 ID 意義。手下原本的 PlayCardAction ID 仍表示最右側；新增的 ID = 271 + (hand_slot × 17 + target_slot) × 6 + position。站位從 0（最左）開始，只有 0 到目前友方手下數量減 1 的位置使用新 ID。最右位置沿用舊 ID。因此每個合法站位只有一個 canonical ID。抉擇 ID = 1291 + ((hand_slot × 17 + target_slot) × 7 + position_slot) × 2 + choice_index，position_slot 0 代表預設最右或法術，1–6 是非最右站位索引加 1。舊模型的輸出長度需擴充至 3671，不能直接使用舊的 mask shape。

17 個指定目標槽依序為不指定、自己英雄、對方英雄、自己手下 0–6、對方手下 0–6；攻擊的 8 個槽依序為敵方英雄、敵方手下 0–6。不存在的槽位或不合法的動作由 mask 標記 False。ID 的語意是相對於當前玩家的槽位，不是永久的卡牌 entity ID；每個 step 後重新取得 mask。

```python
obs = env.reset(seed=7)
mask = env.get_action_mask(obs.player_id)  # tuple[bool, ...], length 3671
ids = env.get_legal_action_ids(obs.player_id)
result = env.step_id(obs.player_id, ids[0])
```

`ActionCodec.encode(action, observation)` 與 `decode(action_id, observation)` 使用公開 observation 轉換目標實體。decode 僅解碼，不代表行動合法；step_id 仍由 GameCore 重新驗證。固定長度 observation v1 已提供；特定 RL 框架 adapter 可基於此介面實作。

## AI v2（非 RL）

透過 `src.ai_agent.policies.POLICIES["ai_v2"]` 取得既有 masked policy 介面；只使用 PlayerObservation、合法 Action ID 和獨立 RNG，不依賴訓練。CLI、headless self-play、Gymnasium 的 opponent_policy 都可以指定 ai_v2。詳見 [AI v2](../../docs/ai-v2.md)。

## Terminal 自我對戰

不需要額外套件、圖形介面或模型：

```sh
python -m src.agent_api.self_play --seed 7 --classes MAGE WARRIOR --max-steps 500
python -m src.agent_api.self_play --seed 7 --json
python -m src.agent_api.self_play --seed 7 --verbose
python -m unittest discover -s tests -v
```

Random baseline 僅從目前玩家的合法 Action ID 中取樣，雙方 policy 使用獨立且可重現的 RNG。每局輸出步數、回合、終止/截斷、勝者及 reward；`--json` 只輸出一筆 JSON 結果，方便測試或外部訓練工具讀取。舊的人類互動 Terminal 仍可用 `python -m src.cli.main`。

## Observation 規劃

第一版的目標是讓 Agent 根據目前場面和手上資源做決策，不先加入歷史行動紀錄。

預計的資訊分類如下：

```text
Observation
├── 牌局基本資訊
│   ├── turn_number
│   ├── current_player
│   ├── phase
│   └── game_over / winner
│
├── 英雄資訊
│   ├── 我方英雄
│   └── 對手英雄
│
├── 場面資訊
│   ├── 我方場面
│   └── 對手場面
│
├── 手牌資訊
│   ├── 我方手牌內容
│   └── 對手手牌數量
│
└── 資源資訊
    ├── 我方 Mana / max Mana
    ├── 對手 Mana / max Mana
    ├── 我方牌庫數量
    └── 對手牌庫數量
```

Observation 應遵守玩家視角：

- 我方手牌可以看到完整內容。
- 對手手牌只能看到數量，不能看到卡牌內容。
- 雙方場上的手下是公開資訊。
- 不放入 RNG、Engine 內部 queue 或其他玩家不可見的資訊。

## 卡牌資訊與效果語意

卡牌遊戲不能只依賴攻擊力、生命值和費用。卡面描述包含效果語意，例如：

```text
造成 6 點傷害。
```

因此卡牌資訊需要同時保留：

- 卡牌基本資料：`card_id`、類型、費用、攻擊力、生命值、種族。
- 動態狀態：目前生命、攻擊力、可否攻擊、凍結、嘲諷等。
- 卡牌效果：`effect_id`、`target_rule`、Aura、Trigger 與效果順序。
- 卡面描述：中文或英文原始描述。

未來可以加入 `CardSemanticsExtractor`，把卡面文字轉成：

```text
原始文字
  -> 正規化文字
  -> 效果語意 embedding
  -> 結構化參數
```

例如：

```text
原始文字：造成 6 點傷害。
正規化文字：造成 [DAMAGE_AMOUNT] 點傷害。
結構化資料：
{
    "effect_type": "damage",
    "damage_amount": 6,
    "target_type": "enemy_character"
}
```

正規化文字可以交給 BERT 或其他 Language Model 取得固定維度的語意向量；精確數值、目標類型與效果參數則保留為結構化資料。

```text
文字 embedding：理解「這是一個傷害效果」
結構化數值：理解「傷害是 3 還是 6」
```

目前不把 one-hot 效果欄位視為唯一的長期方案，因為未來希望持續加入新卡牌與新效果，而不需要每次都修改 observation 維度。固定範圍的狀態欄位仍可以使用 binary 或 categorical representation。

## 尚未實作的進階訓練功能

- 公開行動歷史與對手行為推測。
- 依卡面文字建立語意 embedding（目前使用固定類別 ID、數值與機制計數）。
- BERT 或其他 Language Model 的實際串接。
- 完整自然語言卡牌解析器。
- 特定 RL 演算法與訓練流程。

GameCore、PlayerGameEnv 與固定 observation/action 介面已可使用。語意模型與訓練演算法尚未實作。


## 私有選牌（Tracking）

打出 Tracking 後進入 `CHOICE`，只有當前玩家的 `observation.choice_options` 包含牌庫頂端至多三張卡；對手僅看見選牌階段與事件數量。透過 `ChoiceAction(option_index)` 或 action ID 268–270 選出一張，其餘移除，不算手牌棄牌。選牌後回到同一玩家的 ACTION phase；無牌可選不觸發疲勞。RL 事件不揭露對手選擇的卡 ID。

### 秘密資訊

PlayerObservation.secrets 只包含當前觀察玩家自己的未揭露秘密。self_player.secret_count 和 opponent.secret_count 均公開。secret_played 事件對他方隱藏卡 ID、instance ID；secret_revealed 才公開。秘密使用現有法術出牌 action ID，不擴充 Action 空間。

### 跨職業快速回歸（無訓練）

```bash
python -B -m tools.smoke_classic --games 36 --seed 1 --max-steps 500
```

每場以不同 seed、輪替職業執行合法 Action ID，預設逐步核對 legal list、bool mask 與 decode round-trip。輸出 JSON 各別統計完賽、步數截斷及異常；有截斷或異常時 exit code 為 1。重現單場可使用 `python -B -m src.agent_api.self_play --seed N --classes CLASS1 CLASS2 --verify-codec --verbose`。這是快速規則/API regression，不是學習品質或勝率評估。

## 固定形狀 Observation（v1）

```python
from dataclasses import asdict
from src.core import GameConfig
from src.agent_api import PlayerGameEnv, OBSERVATION_VERSION, SHAPES

env = PlayerGameEnv(GameConfig(seed=7), max_steps=500)
obs = env.reset()
encoded = env.encode_observation(obs.player_id)
print(OBSERVATION_VERSION, SHAPES)
# 若搭配 NumPy，可使用 np.asarray(value, dtype=np.int32)
# action_mask 使用 bool dtype；真正訓練的模型自行決定數值正規化。
batch_item = asdict(encoded)
```

| 欄位 | Shape | 說明 |
|---|---|---|
| global_features | (8,) | 回合、phase、是否行動中、勝負、計時規則與私有選牌數 |
| players | (2, 57) | 我方、敵方英雄與武器、技能、Mana、手牌/牌庫/秘密數量、限時效果 |
| board | (2, 7, 137) | 雙方固定七個站位；卡種、攻血、附魔、光環、觸發次數 |
| hand | (10, 11) | 僅我方手牌 |
| secrets | (5, 11) | 僅我方已設置的秘密 |
| choices | (3, 11) | 僅我方可見的選牌 |
| action_mask | (3671,) | ActionCodec v4 合法動作 |

所有資料為 immutable tuple，空槽全零；卡牌／武器 ID 取自固定 `vocabulary_v1.py`（0 padding、1 unknown），是類別索引，應用於 embedding 而非當作有大小的實數。每一欄名稱由 `CARD_FIELDS`、`MINION_FIELDS`、`PLAYER_FIELDS`、`GLOBAL_FIELDS` 提供；保持欄位順序與 ID 不變。玩家相關附魔標籤轉成 self/opponent，手下召喚順序則是場上相對排名。無需額外套件，無對手私有手牌、牌庫和秘密 ID，亦無 Engine 或 RNG 狀態。這是玩家視角 POMDP 編碼而非完整全知狀態。未知／未收錄的效果欄位需透過新版 schema 擴充，不應默認為已驗證的規則。

## PettingZoo AEC adapter（可選安裝）

```sh
python -m pip install -r requirements-rl.txt
python -m unittest discover -s tests -p test_pettingzoo_env.py -v
```

```python
from src.rl.pettingzoo_env import env
from src.core import GameConfig

game = env(config=GameConfig(seed=7, player_classes=("MAGE", "WARRIOR")), max_steps=500)
game.reset(seed=7)

for agent in game.agent_iter():
    observation, reward, terminated, truncated, info = game.last()
    # sample(mask) 是隨機合法策略，可換成自己的 RL policy
    action = None if terminated or truncated else game.action_space(agent).sample(observation["action_mask"])
    game.step(action)

game.close()
```

依照 [PettingZoo AEC API](https://pettingzoo.farama.org/api/aec/) 與 [Action Masking](https://pettingzoo.farama.org/tutorials/custom_environment/3-action-masking/)；固定 Discrete(3671) Action Space。Observation 是 `{"observation": int32[2238], "action_mask": int8[3671]}`，flatten 順序及切片取自 `FLAT_FIELDS`、`FLAT_OFFSETS`。同一玩家可連續行動，結束回合才切換 agent；終止時各玩家仍取得最後 reward 並使用 `step(None)` 完成 AEC 清理。沒有引入訓練演算法、GPU 或網路依賴；不安裝額外套件仍可直接使用 Core、CLI 或 PlayerGameEnv。

## Gymnasium 單智能體介面（可選）

```python
from src.rl.gymnasium_env import HearthstoneGymEnv
from src.core import GameConfig

game = HearthstoneGymEnv(GameConfig(seed=7), player_id=0, max_steps=500)
obs, info = game.reset(seed=7)
while True:
    action = game.action_space.sample(obs["action_mask"])
    obs, reward, terminated, truncated, info = game.step(action)
    if terminated or truncated:
        break
```

符合 [Gymnasium Env API](https://gymnasium.farama.org/api/env/)。對手預設只從玩家自己的合法 Action Mask 隨機取樣，可傳入 `opponent_policy(observation, rng) -> int`，其中 observation 僅包括對手自己的向量與 Mask，無全知狀態。若要接入共用的公開視角 Agent（包括載入權重的 RL 模型），使用 `public_opponent_policy=policy`，其介面為 `(PlayerObservation, legal_action_ids, rng) -> action_id`；不得同時設定舊的 `opponent_policy`。命名規則型 AI 仍用 `opponent_policy="ai_v2"`，舊數值向量 callable 仍相容。每次 learner step 後，若輪到對手則自動行動，直到輪回 learner 或終局。Reward 以 learner 視角計算；其步數或全局引擎步數達上限時回傳 truncated。提供 `action_masks()` 給 MaskablePPO 類的演算法；此環境要求合法動作，無視 Mask 的隨機 sampling/check_env 不適用，非法動作將拒絕且不改狀態。

## 數值範圍

核心仍使用 Python 精確整數。極端連續加倍（例如重複生成神聖之靈）可能超過
int32；Observation 的數字欄位只在超出 int32 可表現範圍時飽和至其上下限，
避免 NumPy 轉換溢位或發生負數環繞。正常卡牌數值不變，Action Mask 與 ID 不變。
Core snapshot 仍保留未截斷的真實值。

## Adapter 交叉驗證

```sh
python -B -m tools.audit_rl_adapters --seed 37 --pairs 9
```

以相同 Seed、固定牌組和策略，把 PlayerGameEnv 與 PettingZoo AEC、Gymnasium
（兩種 learner 座位）逐步對照。每步比對 Observation、Mask、reward、acting player、
terminal/truncated 和動作計數；另外獨立驗證引擎步數與 learner 步數兩種截斷。
Seed 37 共 30 場（27 正常終局、3 刻意截斷）、1,917 個引擎動作，無差異。

## 每一步的快取與效能

GameCore 的公開 State snapshot、合法行動，以及 PlayerGameEnv 的玩家視角、Action ID/Mask、固定 Observation 均在同一 accepted action 之間重用 immutable 結果；成功執行動作或 reset 時清除。非法行動不修改狀態，也不使快取失效。

同一雲端環境的單輪 A/B：18 場同 seed（31–48）、1,903 個 Action、逐步檢查合法列表／Mask／codec，10.665 秒 → 2.995 秒（約 3.56 倍吞吐，單次測量）。全部完賽，三組同 seed 的逐步 action/event trace 完全一致。測量包含驗證及 Python 介面開銷，未執行模型訓練。

Vocabulary revision 2 在原 ID 表尾端新增 `mirror_image_token` 與 `murloc_scout`，解決早期可收集牌和 Token 共用 ID 的問題；原有 ID 全部不移動。Observation shape 和 Action Space 不變。使用類別 embedding 時記錄 `VOCABULARY_REVISION` 並確認 vocabulary 長度。

## Seeded Replay

```sh
python -B -m tools.replay_match record match.json --seed 18 --classes PRIEST WARLOCK
python -B -m tools.replay_match verify match.json
```

保存 seed、職業、可選牌組設定、schema 與卡池 SHA-256、每個行動 ID、行動前後玩家視角與事件摘要 Hash、reward 和終止旗標。verify 僅依記錄的 Action ID 推進同一 Core；發生差異時報出第一個有問題的 step 與欄位。record 不覆蓋現有檔案，驗證不一致時 exit code 1。

Replay 用於離線問題重現；即使不儲存原始隱藏手牌，seed 和完整行動紀錄仍可能還原它們，所以不要把進行中的 replay 發給對手 Agent。

## 公開視角規則型對手

```sh
python -m src.agent_api.self_play --seed 7 --policies heuristic random --verify-codec
```

Policy 介面為 `policy(PlayerObservation, legal_action_ids, rng) -> action_id`，提供 random、heuristic、ai_v2（tactical 相容別名）。規則型對手只根據公開場面、自己的牌和合法動作挑選攻擊、解場、出牌或結束回合；不依賴 Engine 私有狀態。Gymnasium 可設定 `opponent_policy="heuristic"`。真人 CLI 的 AI 同樣由公開視角 policy 選擇動作。

小規模基準（seed 101–118，兩側交換策略，36 場）：heuristic 對 random 勝 36 場，無截斷、2,017 個動作；這只是對隨機策略的 sanity check，不代表對真人或訓練模型的實力。

### 九職業固定測試牌組

```sh
python -m src.agent_api.self_play --classes DRUID ROGUE --policies heuristic heuristic --preset-decks --verify-codec
```

```python
from src.cards.classic_presets import preset_decks
from src.core import GameConfig
classes = ("DRUID", "ROGUE")
config = GameConfig(seed=4, player_classes=classes, deck_lists=preset_decks(classes))
```

以 2014 Classic 常見 archetype 為靈感、自行組成九副 30 張的固定回歸牌組（參考 [Classic meta report](https://www.vicioussyndicate.com/classic-vs-data-reaper-report-1/)），不是保證最強或特定賽事原始牌表。九職業兩兩有序配對 81 場，雙方使用 heuristic、各場逐步核對 Action Mask/codec：81 場正常結束，7,134 個動作，零截斷。

## 配對策略評估

```sh
python -B -m tools.evaluate_policies --policy-a heuristic --policy-b random --pairs 81 --seed 7 > evaluation.json
```

每個 seed 與職業配對執行兩場，第二場交換 A、B 策略所在座位（牌組及隨機 Seed 不變），減少座位與職業分配造成的偏差。預設採固定牌組，可用 `--random-decks`。JSON 保留逐場 seed、職業、策略 A 座位、動作／回合數及結果，提供總計與策略 A 各職業的 wins、losses、draws、truncations；完成場勝率分母為包含平局的正常終局場數，不將截斷視為失敗或平局。沒有模型訓練與 GPU 依賴。

固定牌組、seed 7–87、有序職業組合及交換座位的 sanity check：162 場、10,362 個動作，heuristic 勝 155 場、random 勝 7 場，零截斷。此結果只代表兩個 baseline 的測試，不代表真人勝率。

## 收集 Offline RL / Self-play 軌跡

```python
from src.core import GameConfig
from src.rl.trajectory import collect_episode
from src.ai_agent.policies import heuristic_policy, random_policy

p0, p1 = collect_episode(GameConfig(seed=7, player_classes=("MAGE", "WARRIOR")),
                         policies=(heuristic_policy, random_policy), max_steps=500)
for transition in p0:
    # transition.observation: EncodedObservation
    # transition.action_id, transition.reward, transition.next_observation
    # transition.terminated, transition.truncated, transition.engine_steps
    pass
```

每筆 transition 以同一玩家的決策點為單位，包含自己所見的向量與 Mask。若對手在中間有行動，`engine_steps` 記錄跨越的引擎步數；終局時將勝負 reward 歸給各玩家最近一次行動（即使最後一動是對手）。截斷與正常終局分開，兩者最後 Mask 都為零。兩份序列供可信離線訓練端使用：不應向對手曝光另一方的觀測或提前提供終局資料。此 API 本身不執行訓練。

### 匯出可直接訓練的離線資料

```sh
python -B -m tools.export_rl_rollouts rollouts.npz --episodes 9 --seed 311 --classes DRUID ROGUE --policies heuristic random --preset-decks
```

```python
from src.rl.dataset import load_dataset
batch = load_dataset("rollouts.npz")  # 先驗證 schema、卡池 fingerprint、動作及軌跡
x = batch.arrays["observations"]    # int32[N, 2238]
mask = batch.arrays["action_masks"] # int8[N, 3671]
a = batch.arrays["actions"]         # int32[N]
r = batch.arrays["rewards"]         # float32[N]
x_next = batch.arrays["next_observations"]
mask_next = batch.arrays["next_action_masks"]
terminated = batch.arrays["terminated"]
truncated = batch.arrays["truncated"]
```

NPZ 內一併保留 episode、player、step_index、engine_steps、Seed／職業／牌組、
Observation 與 Action schema 版本。每筆均以相同玩家的決策為起點及終點；
對手的隱藏資訊不在該筆 Observation。兩方完整軌跡只供離線訓練，不能把整份
資料交給正在對戰的 Agent。驗證器會拒絕非法動作、不同 schema 或中斷的軌跡。
資料集匯出、載入及數值向量轉換只需要 NumPy，不會載入 Gymnasium/PettingZoo。檔案不覆蓋既有路徑，使用 NumPy `allow_pickle=False`。
大量資料建議以小批次分檔收集，避免一次占用過多記憶體。

範例驗證：seed 311–319、固定 DRUID / ROGUE 牌組，9 場完整對局，
465 筆 decision transition，兩方共 18 筆正常終局標記，0 截斷。
檔案重新載入後驗證一致，未訓練模型。

### CPU 訓練連通性驗證（不是正式模型）

```sh
python -B -m src.rl.training.masked_reinforce --episodes 20 --seed 501 --classes DRUID ROGUE --opponent random
```

範例僅用 NumPy 線性策略與 REINFORCE 進行小量 CPU 測試，經標準
Gymnasium 介面取得 Observation / Mask、採樣合法動作、收回 reward、更新權重。
只選用公開數值特徵，不把卡牌 ID 當成連續數值或讀取對手私有資料；
對截斷牌局不套用虛假的終局報酬，也不新增 Core 依賴或 GPU 需求。
此 smoke trainer 限制 100 場，正式訓練可改由使用者的框架實作。

Seed 501–520，固定 DRUID/ROGUE 牌組、random 對手：20 場正常終局，
663 次 learner decision、1,406 個引擎動作，零非法動作與截斷；
權重 L2 由 0 變成非零（0.033978）。這證明訓練輸入、reward 及
參數更新流程可執行，不證明策略強度或學習成效；未儲存任何模型。
