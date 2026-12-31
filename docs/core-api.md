# Core API 契約

## 目的

本文件定義卡牌遊戲 Core 對外提供的 API。Core 負責完整牌局狀態、Action 驗證與執行、結構化 Event，以及牌局結束判斷。

RL、CLI 與其他外部使用者不應依賴 `GameEngine`、`EffectResolver` 或其他 Core 內部模組；它們應透過本文件定義的 `GameCore` 介面使用遊戲。

目前已實作 `src.core.GameCore`，以及 PlayerGameEnv、ActionCodec v4、Observation v1 與可選 PettingZoo/Gymnasium adapter。公開視角及固定特徵由 `src/agent_api/` 提供；精細交互規則仍持續回歸驗證。

## 設計方向

Core 採用 Imperative Game API：一次呼叫只執行一個完整 Action。

```text
外部使用者
  -> GameCore.apply_action(action)
  -> Core 驗證 Action
  -> Core 執行規則、Effect 與 Trigger
  -> 回傳新的 State snapshot 與 Events
```

Core 內部可以繼續使用 mutable `GameState` 與 `GameEngine`，但對外必須提供穩定、獨立的 snapshot 與資料結構。

Action 的產生與執行分離：`GameEngine` 不負責列舉目前所有可能的 Action；它只負責驗證與執行外部送入的 Action。合法 Action 的產生由獨立的 `LegalActionGenerator` 負責。

## 對外介面

```python
class GameCore:
    def reset(self, config: GameConfig | None = None) -> CoreState:
        ...

    def get_state(self) -> CoreState:
        ...

    def get_legal_actions(self, player_id: int) -> tuple[CoreAction, ...]:
        ...

    def validate_action(self, action: CoreAction) -> ActionValidation:
        ...

    def apply_action(self, action: CoreAction) -> ActionResult:
        ...

    def is_terminal(self) -> bool:
        ...

    def get_winner(self) -> int | None:
        ...
```

### 使用方式

```python
from src.core import GameCore, GameConfig, EndTurnAction

core = GameCore()
state = core.reset(GameConfig(seed=7, defer_mulligan=False))
actions = core.get_legal_actions(state.current_player_id)
assert core.validate_action(EndTurnAction()).is_legal
result = core.apply_action(EndTurnAction())
assert result.accepted
```

預設 GameCore 會停在 MULLIGAN，雙方需各執行一次 MulliganAction；設定 defer_mulligan=False 則保留起手牌並直接開始第一回合。完整 CoreState 是可信呼叫端的資訊，包含雙方牌庫順序，**不得直接交給 RL 玩家**。場上手下的原始卡面資訊由 CoreMinion.card 提供，動態攻擊與血量、狀態由 CoreMinion 自身提供。

### reset

`reset` 建立新遊戲並回傳初始 State。

```python
state = core.reset(
    GameConfig(
        seed=7,
        player_classes=("MAGE", "WARRIOR"),
    )
)
```

`seed` 必須控制洗牌、先後手、隨機目標、隨機卡牌或 Token，以及其他隨機 Effect。

同一個設定、相同的初始狀態與相同的 Action 序列，必須產生相同的 State 與 Event 序列。

### get_state

回傳目前完整的 canonical State snapshot。

Core API 回傳完整狀態，不負責玩家視角遮罩。手牌隱藏、玩家可見資訊與 RL observation 由外部 adapter 處理。

State 至少包含：

```text
CoreState
├── turn_number
├── current_player_id
├── phase
├── players
├── winner_id
└── game_over
```

回傳的 snapshot 必須是 immutable 或 detached copy。外部修改 snapshot 不得影響 Core 內部狀態。

### 卡牌與場上手下資訊

第一版採用簡單的資訊格式：手牌與場上手下都直接提供卡面基本資訊與卡面文字。

```text
CardInfo
├── card_id
├── name
├── card_type
├── cost
├── attack
├── health
└── description
```

手牌中的卡牌至少提供：

```text
instance_id
card_id
name
card_type
cost
attack
health
description
```

場上手下提供相同的卡面資訊，並額外提供目前戰場狀態：

```text
attack
hp
max_hp
can_attack
attacks_remaining
statuses
```

`statuses` 是公開狀態 ID 的集合，例如 `taunt`、`frozen`、`divine_shield` 與 `windfury`。

第一版不要求外部依賴 `effect_id`、`aura_ids`、`trigger_ids` 或其他 Core 內部實作欄位。外部透過 `description` 取得卡面文字。

### get_legal_actions

回傳指定玩家在目前狀態下可以執行的完整 Action：

```python
actions = core.get_legal_actions(player_id=0)
```

Core 必須處理 Mana、手牌、出牌目標、手下攻擊、攻擊目標、嘲諷、Hero 攻擊、Hero Power、目前玩家與牌局結束等合法性規則。

`get_legal_actions` 不等於列出所有可能的非法 Action；Core 不需要提供 `get_all_actions()`。

對外的 `GameCore.get_legal_actions()` 由內部的 `LegalActionGenerator` 提供結果。Generator 從 State 產生各類 Action 的候選，再交給 `GameEngine.validate_action()` 驗證；合法性規則只由 Engine 維護一份。

目前已實作 `GameCore.get_legal_actions(player_id)`、`LegalActionGenerator.get_legal_actions(state, player_id)` 及 `CardGameEnv.get_legal_actions(player_id=None)`。

### validate_action

對外部提供的單一 Action 進行合法性檢查：

```python
validation = core.validate_action(action)

if validation.is_legal:
    ...
```

`validate_action` 不得修改牌局狀態，也不應消耗或改變隨機數狀態。

```python
@dataclass(frozen=True)
class ActionValidation:
    is_legal: bool
    error: CoreError | None = None
```

### apply_action

一次只執行一個完整 Action：

```python
result = core.apply_action(action)
```

Core 必須在執行時再次驗證 Action。外部先呼叫 `validate_action` 不代表之後可以跳過驗證。

目前 Engine 已提供 `engine.validate_action(state, action) -> ActionValidation`（`is_legal`、`error` 字串）。執行與檢查共用同一套準備規則，不修改 State、不使用牌局 RNG；出牌與英雄技能的 Effect 僅在執行階段結算。Core 封裝會將帶穩定代碼的錯誤轉換為結構化 CoreError。此介面驗證的是目前已實作的規則，不代表所有 2014 卡牌效果均已驗證。

Core 不提供一次送入多個 Action 的 batch API。外部若要執行多步，必須逐次呼叫：

```python
for action in actions:
    result = core.apply_action(action)
```

## ActionResult

```python
@dataclass(frozen=True)
class ActionResult:
    accepted: bool
    state: CoreState
    events: tuple[CoreEvent, ...]
    error: CoreError | None = None
```

合法 Action 的結果：

```text
accepted == True
error is None
state == 執行後的完整 State snapshot
events == 本次 Action 產生的有序 Events
```

非法 Action 的結果：

```text
accepted == False
events == ()
state == 執行前狀態的 detached snapshot
error != None
```

非法 Action 不得造成部分執行或部分狀態修改。

`CoreError` 應包含穩定錯誤代碼，文字只作為輔助資訊：

```python
@dataclass(frozen=True)
class CoreError:
    code: str
    message: str
```

例如：`INVALID_TARGET`、`INSUFFICIENT_MANA`、`NOT_CURRENT_PLAYER`、`MINION_CANNOT_ATTACK`、`GAME_ALREADY_OVER`、`UNSUPPORTED_ACTION`。

## CoreEvent

Core 已經採用 Effect、Event 與 Trigger 的內部架構，因此對外回傳結果應使用結構化 Event，而不是 CLI 文字 Log。

```python
@dataclass(frozen=True)
class CoreEvent:
    event_type: str
    source_id: int | None
    target_id: int | None
    data: Mapping[str, object]
```

Event 必須依實際發生順序排列，內容可以包括卡牌打出、召喚、傷害、治療、抽牌、Trigger、死亡、回合開始/結束、Hero 死亡與牌局結束。

範例：

```python
CoreEvent(
    event_type="damage_dealt",
    source_id=12,
    target_id=25,
    data={"amount": 6, "target_kind": "hero"},
)
```

Event 是機器可讀的遊戲事實，不負責 UI 顯示、RL reward、RL observation 或 Action encoding。

目前 Engine 新增 `apply_action_with_events(state, action) -> EngineActionResult`，一次執行並回傳 `logs`、有序 `events`。既有 `apply_action()` 仍回傳 CLI 文字列表。事件直接由 Effect/Resolver 與遊戲行為產生，非解析 Log；包含出牌、攻擊、技能、換牌、回合、傷害、疲勞及勝負等已實作事件。事件資料與內部可變物件分離。此為完整資訊的內部事件流，Core 封裝將 Event 轉換為 detached CoreEvent；玩家可見事件遮罩尚待實作。

## 內部責任分工

### GameEngine

`GameEngine` 是 Core 的規則執行器，不負責列舉 possible actions。

```python
class GameEngine:
    def validate_action(
        self,
        state: GameState,
        action: CoreAction,
    ) -> ActionValidation:
        ...

    def apply_action(
        self,
        state: GameState,
        action: CoreAction,
    ) -> ActionResult:
        ...
```

`validate_action()` 必須是 read-only，不修改 State，也不消耗 RNG。`apply_action()` 執行前必須再次驗證 Action。

### LegalActionGenerator

`LegalActionGenerator` 從 State 產生 Action 候選，並使用 `GameEngine.validate_action()` 過濾出合法 Action：

```python
class LegalActionGenerator:
    def get_actions(
        self,
        state: GameState,
        player_id: int,
    ) -> tuple[CoreAction, ...]:
        ...
```

Generator 可以依 Action 類型分拆內部 provider：

```text
LegalActionGenerator
├── PlayCardActionProvider
├── MinionAttackActionProvider
├── HeroAttackActionProvider
├── HeroPowerActionProvider
└── EndTurnActionProvider
```

Generator 不修改 State、不執行 Action，也不應自行維護另一套合法性規則。

### GameCore

`GameCore` 是對外 facade，負責管理目前 State，並將查詢與執行委派給對應元件：

```text
GameCore
├── get_legal_actions()
│   └── LegalActionGenerator
├── validate_action()
│   └── GameEngine.validate_action()
└── apply_action()
    └── GameEngine.apply_action()
```

## 遊戲結束

遊戲結束資訊必須存在於 State snapshot：

```python
state.game_over
state.winner_id
state.phase
```

並提供：

```python
core.is_terminal()
core.get_winner()
```

Hero 死亡後，該次 `ActionResult` 必須包含更新後 State、`game_over=True`、正確的 `winner_id`，以及對應的死亡與結束 Events。雙方同次結算死亡時，`winner_id=None`，但 `game_over=True`。

## 責任邊界

### Core 負責

- 完整遊戲狀態與 State snapshot。
- Action schema、合法 Action 查詢與合法性驗證。
- Action 執行、Effect、Trigger 與結構化 Events。
- 隨機 seed 與可重現性。
- 遊戲結束與勝利者。

### Core 不負責

- RL observation 與玩家視角遮罩。
- Action encoding、Tensor 或 action mask 格式。
- Reward、Gym/PettingZoo wrapper。
- CLI 顯示文字。
- AI 決策。
- 一次執行多個 Action 的 batch API。

## 驗收條件

1. `reset()` 能回傳完整初始 State。
2. 合法出牌後，結果包含更新後的手牌、Mana、場面與 Events。
3. 非法 Action 回傳結構化 error，且 State 完全不變。
4. `get_legal_actions()` 回傳的每個 Action 都通過 `validate_action()`。
5. `validate_action()` 不修改 State，也不改變 RNG 狀態。
6. `apply_action()` 對非法 Action 不產生任何 Event。
7. 死亡、Trigger、抽牌與回合事件順序穩定。
8. Hero 死亡後正確回傳 `game_over` 與 `winner_id`。
9. 相同 seed 與相同 Action 序列產生相同 State 與 Events。
10. 外部只依賴 `ActionResult.state` 就能連續執行遊戲，不需要存取 `GameEngine` 或 `EffectResolver`。

## 與目前程式的關係

目前的 `GameEngine.apply_action(state, action)` 是 Core 內部規則執行器，不直接等同於本文件的對外 API。

目前由 `GameCore` facade 包住：

```text
GameState
GameEngine
LegalActionGenerator
EffectResolver
TriggerEngine
```

直接將 Engine 結構化 Event 轉換為對外的 `CoreEvent`，而非解析 Log。既有 CLI 可以繼續將 `CoreEvent` 格式化成中文顯示，RL 則透過 adapter 將 `CoreState` 轉成 observation。


### ChoiceAction / Tracking

```python
from src.core import ChoiceAction
# state.phase == "CHOICE" 時，只有當前玩家可送出 ChoiceAction(index)。
# state.pending_choice (CoreChoice) 是可信端完整資訊。
# RL PlayerObservation.choice_options 只提供選牌玩家自己的選項。
result = core.apply_action(ChoiceAction(0))
```

ChoiceAction 使用零起算索引；空牌庫的 Tracking 不開選擇、不觸發疲勞。RL v4 固定 3671 action IDs，0–1290 意義保持不變，其中 268–270 是選項槽。


### 手下站位（ActionCodec v3）

`PlayCardAction(hand_index, target=None, position=None)`：position 是召喚前己方手下之間的零起算插入索引；None（或指定現有手下數量）表示最右。法術及武器不接受 position；滿場不能增加手下。指定目標仍使用原本 entity id，不受插入後的索引位移影響。

`get_legal_actions()` 會枚舉所有合法站位，其中最右以 None 表示，避免重複動作；`ActionCodec` 追加 271–1290 讓 RL 可自行選擇位置。現有左右相鄰光環會立即依新位置重新計算。召喚 token 的位置仍採既有預設最右；這是待校正的獨立規則。

### 秘密區

CorePlayer.secrets 是完整可信狀態。玩家環境只顯示自己秘密的 CardInfo，敵方只公開 secret_count。secret_played 對對手隱藏 card_id、source_id；secret_revealed 對雙方公開卡牌。秘密以法術出牌 ID 進入區域，不能重複放同名秘密，總容量五張。攻擊前由 SecretEngine 依布置順序處理；目前實作寒冰護體、氣化、爆炸陷阱、狙擊、懺悔、冰凍陷阱、光榮犧牲、放蛇陷阱、法術反制、鏡像體、救贖、寒冰屏障、以眼還眼、誤導、法術扭曲者（參考資料中的秘密均納入，交互規則持續驗證）；攻擊者於觸發後死亡則發出 attack_cancelled，不再執行戰鬥。

CardInfo.cost 為牌局中該卡實際費用（包含附魔且最低 0），牌庫/手牌各 instance 獨立。

光榮犧牲觸發 attack_redirected 公開事件，目標 ID 為新召喚的防衛者。

CardInfo.durability 提供武器原始牌面耐久度；CoreWeapon.durability 則提供裝備後的目前耐久度。

CoreHero.attacks_made / attacks_remaining 提供英雄本回合攻擊次數，CoreWeapon.windfury 為武器風怒。hero_attack_used 保留相容性（表示已攻擊過至少一次），不應當作唯一合法性判斷。

CoreWeapon.immune_while_attacking 說明武器的攻擊免疫能力；damage_prevented 是免疫擋下傷害的公開事件，不會假報 damage_dealt。


### 抉擇（Choose One，ActionCodec v4）

`PlayCardAction(hand_index, target=None, position=None, choice_index=None)`：抉擇卡必須指定 mode 的 0 或 1 索引；一般卡不可指定。CardInfo.choice_modes 提供不可變選項資料（label, target_rule），每個模式可擁有自己的目標規則。get_legal_actions 只列合法模式和目標的組合。模式與目標原子結算，不需要額外牌局回合；不同於 Tracking 的 CHOICE phase。card_played 事件公開 choice_index。v4 新增 1291–3670，保留 0–1290 的原本意義。

card_countered 公開被反制的法術，包含遭反制而未成功設置的秘密。

spell_redirected 公開新的法術目標 entity ID；原動作在驗證時合法才可被攔截，後續秘密可將法術導向不同陣營的手下。

手牌 CardInfo.cost 現包含板面費用光環及個別卡費用附魔；不以原始牌面費用判斷合法行動。

PublicPlayer.next_spell_discount / next_secret_free / spells_free_turn 公開剩餘限時費用修正，CLI、合法行動與觀察皆依實際成本。

CardInfo.spell_power 為原始牌面值；CoreMinion.spell_power 為目前值（含戰吼附魔，受沉默影響）。

PublicPlayer.minions_played_this_turn 為本回合實際打出的手下數（不含 Token），第一張手下減費使用此欄位。

手下公開欄位 `trigger_ids` 為目前生效的觸發能力 ID（含可重複的死亡之聲附魔），不含手牌或牌庫資訊。

`damage_floor_turn` 為公開玩家欄位，代表命令之吼保護的遊戲回合；沒有保護時為 None。手下 statuses 包含尚未結束的回合效果。

`pending_spell_returns` 暴露已公開打出的待回手法術；保留原 instance ID，結束回合後回手。被照明彈移除的秘密僅公開數量，不公開卡牌身份。

武器的 `attack` 是目前有效攻擊，`base_attack` 與 `aura_attack` 分別為基礎與持續光環加成。

英雄的 `hero_id`、`hero_power_id` 為公開替換資訊；None 代表原職業英雄或技能。ActionCodec 的英雄技能 ID 不變，合法目標依當前技能判斷。

`turn_time_limit_seconds` 為公開規則值：諾茲多姆存活且未沉默時為 15，否則為 None。Core/RL 不依賴系統時計，Terminal 的真人輸入 adapter 負責倒數，RL 可依需要自行限制時間。

固定形狀的 RL 特徵透過 `PlayerGameEnv.encode_observation(player_id)` 取得，schema v1，ActionCodec v4 不變；詳細欄位與維度見 `src/rl/README.md`。

PettingZoo AEC 可選 adapter 位於 `src/rl/pettingzoo_env.py`；依 `requirements-rl.txt` 安裝後，採用固定 int32[2238] Observation 與 int8[3671] Action Mask。官方 api_test 已通過。
