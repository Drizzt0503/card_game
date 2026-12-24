# 2014 Classic 規則覆蓋與限制

## 實作版本

此 Runtime 的卡池以 HearthstoneJSON build 77662 的 VANILLA 為參考（Blizzard Classic 模式的 2014/06/1.0.0.5832 基準）。舊的 `rules_2014/` 文件描述 2014 年 3 月的上市概念規則，不是所有 Runtime 細節的最終來源。兩者差異以版本化參考資料和具體可重現的案例決定，不回退至現行標準版卡牌數值。

- 可收集卡：382/382，武器 12、秘密 15。
- 非收集：幸運幣及 57 種生成 Token，靜態資料另行核對。
- 共 440 個 runtime 定義，含手下、法術、武器和 Token。
- 不包含 Naxxramas、Goblins vs Gnomes 的擴充卡，也不要求支援現行新卡牌機制。遊戲抽取資料中部分原有機械手下使用 MECHANICAL 標籤；不導入後續擴充的 Mech 專屬規則。

## 已實作的行為

開局換牌、九職業英雄技能、Mana、手牌/牌庫/場地上限、疲勞、回合、英雄攻擊與武器、站位及相鄰、法術與直接傷害、秘密、死亡之聲、絕大多數 2014 的常見關鍵字與效果、隨機召喚/生成、抉擇與連擊、控制/變形、持續光環、英雄技能替換，以及 Terminal 的諾茲多姆計時。

RL 將全知 CoreState 轉成玩家視角 POMDP observation，以固定 Action ID 及合法 Mask 互動。RL 不依真實時間、不自動訓練或使用 GPU。所有 RNG 由牌局 Seed 與策略 Seed 控制。

秘密直接造成的傷害會套用揭露當下的法術傷害與費倫倍率；例如以眼還眼（[2014 玩家對局紀錄](https://www.hearthpwn.com/forums/class-discussion/paladin/5852-fun-with-eye-for-an-eye)）。

賈拉克瑟斯領主的 2014 版秘密互動：戰吼替換英雄後，狙擊會對新英雄造成傷害，懺悔會將其生命上限設成 1；2017/10/17 的 [Blizzard 官方更新](https://hearthstone.blizzard.com/en-us/news/21098848/hearthstone-update-october-17-happy-hallow-s-end) 才移除這些觸發。2013 年 [實際對局驗證](https://blizzpro.com/2013/09/29/lord-jaraxxus-vs-sacrificial-pact/) 同時記錄了懺悔使新英雄只剩 1 生命的結果。

## 尚未完全驗證的行為

1. **觸發時序**：服務端歷史版本存在繁複的 phase、death creation step、同時召喚/死亡的先後與 bug；此引擎使用可測試的 Effect/Event/Trigger 分層模型，而非逐位元重現官方服務端。個別 Battlecry、死亡之聲、秘密、武器和光環的罕見交互可能存在差異。
2. **英雄替換**：賈拉克瑟斯、暗影形態的主要狀態和技能已支援；賈拉克瑟斯的 Snipe、Repentance、Mirror Entity 已補案例；其他英雄替換／死亡鏈的所有歷史時序仍未逐一驗證。
3. **時間規則**：諾茲多姆公開 15 秒限制；Terminal 針對真人輸入倒數，RL 以決策步為主。未模擬官方伺服器動畫耗時、一般回合 rope、連線延遲或 AFK 特殊計時。
4. **資料稽核的界線**：可比對的成本、職業、攻血、耐久、種族、稀有度、基礎關鍵字、超載與法術傷害在參考資料中一致；不表示所有自然語言效果、目標規則、隨機分佈和稀有連鎖皆已完美復刻。Token 非 VANILLA fallback ID 已明確記錄在稽核程式。
5. **AI**：目前有合法隨機策略及不偷看對手手牌的規則型 baseline；未訓練神經網路模型，對抗隨機的勝率不是對真人實力證明。

## 驗證方式

- `python -m unittest discover -s tests -v`：針對卡牌與機制、Core、RL 隱藏資訊、合法 action、Replay 與框架 adapter。
- `tools.audit_classic_catalog`、`tools.audit_classic_tokens`：可重現靜態資料比較。
- `tools.audit_playability --all-actions --edge-boards`：常態、空場、滿場合成狀態的合法出牌、抉擇、站位與區域上限測試。
- `python -B -m tools.audit_interactions --seed 29 --sample 4`：四種觸發密集的合成場面（死亡鏈、法術監聽、秘密與武器、傷害下限）。440 個定義 × 4 = 1,760 個情境，逐一檢查合法動作、Action ID 雙向轉換及行動後狀態；同時測試普通／英雄攻擊、英雄技能、結束回合。這是規則壓力測試，不是官方錄影。seed 29 測得 6,894 個動作零失敗。
- `python -m unittest discover -s tests -p test_classic_combos.py -v`：9 職業的 11 個經典 Combo 腳本，以實際合法 Action ID 逐步驗證。包含 14 / 22 傷害的自然之力雙咆哮、26 傷害的火車王暗影閃現、末日錘雙石化武器、獵人放狗抽牌、戰士戰歌與狂戰士等。自然之力與咆哮的舊版組合由 [2016 Blizzard 改版公告](https://hearthstone.blizzard.com/en-us/news/20097355) 確認，Classic 版本基準依 [2021 官方 Classic 公告](https://news.blizzard.com/en-us/article/23620129/introducing-the-core-set-and-classic-format)。
- `tools.smoke_classic`：完整跨職業對戰，逐步檢查 Action Mask／解碼，統計終止、截斷、失敗。
- `tools.audit_episodes`：完整對局逐步檢查狀態、Entity ID、區域上限、玩家視角、Observation/Mask。
  - `python -B -m tools.audit_episodes --games 81 --seed 7`：隨機牌組、隨機策略。
  - `python -B -m tools.audit_episodes --games 81 --seed 19 --preset-decks --policies heuristic random`：固定牌組、雙策略。
  - 兩批共 162 場正常終局、13,335 個動作、13,497 個狀態，零截斷或失敗；失敗時輸出 seed、職業和行動序列。
- `tools.replay_match`：保存 Seed、Action ID、事件及狀態摘要，定位首個重播差異。

新規則或 bug 修正應先建立可重現的最小案例，再修改負責的模組、執行回歸並獨立提交。
