# 牌局與牌組管理

## 新建牌局

入口是 `src/session/game_session.py` 的 `new_game()`。

流程：

1. 建立隨機數產生器。
2. 依兩位玩家的職業建立牌組。
3. 建立兩個 `PlayerState` 與 Hero。
4. 建立 `GameState` 與 `GameEngine`。
5. 隨機決定先手。
6. Engine 發起手牌，依序讓雙方選擇換牌。
7. 兩位玩家確認換牌後，後手取得幸運幣，先手開始第一回合。

預設 `new_game()` 會自動保留雙方全部起手牌，維持原 API 行為；指定 `defer_mulligan=True` 可進入 `MULLIGAN` 階段，以 `MulliganAction((0, 2))` 替換第 1、3 張起手牌。空 tuple 表示保留全部。被換掉的卡在抽到替換牌後才洗回牌庫，幸運幣不可換。

## GameState

`GameState` 保存：

- 兩位玩家。
- 目前玩家 id。
- 回合數與 phase。
- 勝利者。
- 全域 Trigger。

`state.current_player` 與 `state.opponent` 是 Engine、AI、CLI 取得目前視角的主要入口。

## PlayerState

每位玩家保存：

- Hero。
- Deck。
- Hand。
- 場上手下。
- 職業。
- 當前 Mana 與最大 Mana。

## 牌組

`Deck` 目前提供：

- 保存 `CardInstance`。
- 使用指定 RNG 洗牌。
- 從牌庫頂端抽牌。

`build_random_deck()` 只選擇：

```text
definition.collectible == True
and definition.card_class in ("NEUTRAL", player_class)
```

非傳說卡最多兩張；傳說卡最多一張。牌組產生器會一直抽到 30 張，並使用同一個 RNG 讓測試可以透過 seed 重現。

### 指定牌組

`build_fixed_deck(player_id, player_class, card_ids, rng)` 接受 30 張 card ID，驗證可收集、職業限制與同名卡數量後，建立新的 CardInstance 並洗牌。相同牌組與 seed 可重現開局，原本隨機牌組功能亦保留。

`new_game(seed=7, deck_lists=(deck_a, deck_b))` 或 `CardGameEnv(seed=7, deck_lists=(deck_a, deck_b))` 可指定對戰雙方牌組。重設牌局會重新建立卡牌，不沿用上一局手牌或牌庫。

## 手牌

`Hand` 目前是 `CardInstance` 的列表，支援加入、依索引移除與取得數量。CLI 使用手牌索引建立 `PlayCardAction`。

手牌最多 10 張，抽牌溢出時燒牌；牌庫空了則累計疲勞傷害。

## 先後手與幸運幣

- 先手起手 3 張。
- 後手起手 4 張。
- 後手額外拿到不可收集的 `the_coin`。
- 幸運幣是法術，打出後本回合獲得 1 Mana，不會進入隨機牌組池。

## 目前尚未分離的責任

目前 `session` 同時負責建構遊戲與開局規則。未來若支援牌組編輯、重播、配對或 RL episode，建議拆出：

- `DeckBuilder`：驗證與建立牌組。
- `GameFactory`：建立乾淨的 GameState。
- `MatchSession`：管理一場遊戲的流程與參與者。

## Entity ID

每局初始牌組的卡牌 ID 固定且互不重複。新生成的幸運幣、Token、複製卡與 Excess Mana 由 GameState 在效果執行時單調分配新的 instance_id，掃描所有現存區域以兼容自訂測試狀態，不把已離場的生成 ID 拿來重用。合法性預覽不分配 ID；原卡抽牌、出牌、回手或變形時沿用自身的 ID。新的牌局重新初始化配置器，以便相同 seed 重現。
