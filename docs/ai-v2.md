# AI v2：非強化學習戰術 AI

實作：`src/ai_agent/rule_based/ai_v2.py`。這是 2014 Classic 版本的玩家側 AI，與既有 heuristic/random 策略並存。不更動遊戲規則、卡牌數值、ActionCodec 或 RL 環境協定。

## 使用
```bash
# 真人對戰 AI（保留原本職業選擇與 CLI UI）
python -m src.cli.main --preset-decks --ai-policy ai_v2 --seed 27

# Headless / API
python -m src.agent_api.self_play --preset-decks --classes DRUID ROGUE --policies ai_v2 heuristic --seed 27 --verify-codec --json

# 同一種子及牌組、交換 AI 所在座位的公平評估
PYTHONPATH=. python tools/evaluate_policies.py --policy-a ai_v2 --policy-b heuristic --pairs 81 --verify-codec
```

`src.ai_agent.policies.POLICIES["ai_v2"]` 與其他 policy 使用相同 `(observation, legal_ids, rng) -> action_id` 介面。沒有神經網路、模型權重或訓練。原有 heuristic 仍是 CLI 預設，prototype 名稱 tactical 是 ai_v2 的相容別名。

## 決策
- 起手依曲線、職業、可見的組合技要件換牌。
- 先嘗試有界斬殺搜尋（深度 10、寬度 6）。在兩組額外獨立的假設 RNG 中重驗找到的斬殺序列，避免只依靠一次有利的模擬亂數。
- 若無斬殺，使用 beam search（深度 7、寬度 3，加速候選篩選）比較回合內的出牌、英雄能力、攻擊、交換、排列和順序。使用實際引擎模擬結束回合及回合交接效果。
- 狀態評分考慮場面、手牌資源、武器、英雄生命安全、嘲諷、法力成長、超載、重要引擎手下、組合技與下一回合已知的攻擊威脅。所有權重只影響 AI 決策。
- 每次真實出牌後依新 observation 重新規劃。最終只能回傳引擎當下允許的 action ID。

## 資訊公平性與限制
規劃器只接受 PlayerObservation。根據公開場面和自己手牌重建**獨立**假設 GameState；它無法接觸實際對手手牌、牌庫順序、秘密身份、遊戲 RNG。未知牌使用無法打出的匿名佔位牌，只估計張數和抽牌價值；不用抽牌後才知道的牌來預先決策。未知秘密沒有精確模擬，僅有保守評分。隨機效果、疲勞以外的隱藏資訊、未來對手出牌與多回合攻防是近似，不是完美求解。有限搜尋可能漏掉長連鎖、複雜卡牌交互作用及重要的對手隱藏反制。AI 強度只能由對照實驗和真人實戰進一步量測，不能直接宣稱等於特定天梯段位。

## 檢驗
`tests/test_ai_v2.py` 包括 Force of Nature/Savage Roar 14 點斬殺、Frostbolt/Ice Lance、Leeroy/Shadowstep、清除嘲諷後斬殺、Equality/Consecration 緊急清場、不讀取隱藏手牌/秘密、合法 action、CLI 參數、固定 seed 完整對局可重現。舊測試仍保留。

## 初步對照評估（2026-12-31）

同一個 2014 Classic 基準 commit、固定歷史風格牌組與 seed、交換座位：ai_v2 對 heuristic 134 勝 / 162 場（82.7%），對早期歷史策略 AI 121 勝 / 162 場（74.7%）；另完成 81 場自我對戰。405 場全部合法完成且重播一致。這不是對真人的天梯測量；不同職業或牌組的結果仍受策略品質影響。
