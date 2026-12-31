# AI 分層後的全專案相依性稽核（2026-12-31）

基準：main 8271c99（PR #7），比對重構前的 42b6907。僅修正架構、入口及相依性，不更改卡牌、戰鬥規則、平衡數值或 AI v2 搜尋策略。

## 發現與修正

- 離線資料集仍從舊 RL NumPy 模組匯入數值轉換，造成僅安裝 NumPy 也被迫載入 Gymnasium。轉換改走 agent_api，框架 observation space 獨立至 rl/spaces.py；舊匯入保留延遲轉接。
- 既有 Gymnasium 的自訂對手接受二參數數值向量，而新共用推論模型是三參數 PlayerObservation policy。新增明確、互斥的 public_opponent_policy 入口，保留命名策略及舊 callable。
- 訓練 smoke CLI 的對手選項未與策略註冊同步，改用共用 POLICIES；審計工具及一般測試改用正式 import，舊路徑只在相容性測試中驗證。
- Windows 打包 workflow 增加 heuristic / ai_v2 的完整可執行檔煙霧測試，不安裝 RL 依賴。首次真實 Windows 執行檔測試發現 PyInstaller 的隔離環境仍以 cp1252 輸出，中文造成 UnicodeEncodeError；CLI 啟動時明確設定 Windows 文字串流為 UTF-8，另加回歸測試。
- 新增全 repo 靜態匯入及 fresh-process 驗證工具，找出缺少的模組或符號、未宣告第三方依賴、反向層間依賴。對全部內部 Python import 做解析，包括函式內的 import。

## 本地驗證

| 項目 | 結果 |
| --- | --- |
| Python 檔案 | 324 檔，173 個 src 模組；全部編譯與獨立 Python 程序載入成功 |
| import | 3,073 筆引用，2,656 筆專案內部引用；599 條 src 模組間顯式 import 邊；0 錯誤 |
| 依賴 | NumPy、Gymnasium、PettingZoo 皆有宣告；規則型 AI、CLI 與共用玩家 API 不匯入 RL 訓練層 |
| 靜態循環 | 重構前 AI v2 與 policy 註冊的延遲循環已消除；既有 47 個卡牌/效果/秘密模組的一組延遲 import 循環不變，fresh-process 載入均成功 |
| 單元測試 | 579/579（含選配 RL adapters） |
| 逐卡可玩性 | 440/440 卡、1,320 場景、3,905 個合法動作全通過 |
| 交互作用 | 1,760 個卡牌場景、15,042 個動作，0 失敗；14 個場景因條件不具合法出牌故跳過 |
| Core/adapter 交叉驗證 | 30 場、1,917 動作，27 正常終局、3 刻意截斷；另 3 場 ai_v2 adapter 對照、251 動作全部一致 |
| Headless | 81 場一般 smoke / 8,177 動作；9 場 ai_v2 vs heuristic 完賽 / 647 動作；18 場交換座位對照完賽 |
| 資料集、Replay、訓練入口 | 2 場 ai_v2 資料集、198 transitions；77 動作 replay 驗證；ai_v2 對手的 1 場 CPU training smoke 終局；NumPy-only 資料集測試通過 |
| PyInstaller | Linux 乾淨 venv 僅安裝 PyInstaller，onefile 成功；heuristic 與 ai_v2 均由 CLI 實際完整對戰。Windows onefile 也已由 GitHub Actions 成功建置、heuristic 與 ai_v2 實際完賽，並上傳執行檔（[Run 52885766404](https://github.com/Drizzt0503/card_game/actions/runs/52885766404)，驗證程式 commit dae490e）。 |

以上是相依性、規則回歸與介面檢查，不表示所有歷史遊戲交互作用皆與原版完全等價。未重新下載歷史卡牌來源；目錄稽核工具的 CLI 和既有測試已驗證。

## 重現

```sh
python -m pip install -r requirements-rl.txt
python -B -m tools.audit_dependencies --static-only
python -B -m tools.audit_dependencies
python -B -m unittest discover -s tests
python -B -m tools.audit_playability --all-actions --edge-boards
python -B -m tools.audit_interactions --seed 7 --sample 0
python -B -m tools.audit_rl_adapters --seed 37 --pairs 9
python -B -m tools.audit_episodes --games 9 --seed 101 --preset-decks --policies ai_v2 heuristic
python -B -m tools.evaluate_policies --pairs 9 --policy-a ai_v2 --policy-b heuristic --verify-codec
python -B -m tools.smoke_classic --games 81 --seed 7
python -B -m tools.export_rl_rollouts audit.npz --episodes 2 --preset-decks --policies ai_v2 heuristic --seed 71
python -B -m tools.replay_match record audit.json --seed 18 --classes PRIEST WARLOCK
python -B -m tools.replay_match verify audit.json
python -B -m src.rl.training.masked_reinforce --episodes 1 --opponent ai_v2 --seed 71
```

打包測試使用未安裝 RL 套件的獨立 Python 環境：

```sh
python -m pip install pyinstaller
python -m PyInstaller --clean --noconfirm --onefile --name card_game run_game.py
python -m tools.smoke_packaged_cli dist/card_game
# Windows: python -m tools.smoke_packaged_cli dist/card_game.exe
```
