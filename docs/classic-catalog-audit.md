# 2014 Classic 卡池稽核

Blizzard 的 Classic 模式以 2014 年 6 月 1.0.0.5832 為基準（[官方說明](https://hearthstone.blizzard.com/en-us/news/23620129/introducing-the-core-set-and-classic-format)）。因此採用 2021 年推出該模式的 build 77662 的 `VANILLA` 實際卡牌資料，而不是今天的 Legacy/Core 數值。

## 可重現的離線稽核

資料來源是 [HearthstoneJSON](https://hearthstonejson.com/)，由遊戲資料轉換。下載至工作區外，腳本不需要網路，不將卡圖、原始卡牌文字或整份資料集放入 repository。

```sh
curl -fL https://api.hearthstonejson.com/v1/77662/enUS/cards.collectible.json -o /tmp/classic-77662.json
python -m tools.audit_classic_catalog /tmp/classic-77662.json
```

本次來源檔 SHA-256：`6928f151922ff8110fb5762c502a8bd8e531ca7f7c93bd4c682e8d288af09b0b`。

以 `set=VANILLA`、collectible=true、類型 Minion/Spell/Weapon 過濾，再使用標準化英文名稱比對本專案的 card_id。這個資料集有 382 筆符合條件的記錄，與官方宣傳所稱的 240 張原始卡不是相同統計口徑；此處只報告實際資料集的記錄數。

## 2026-12-24 基準結果（功能 44 後）

| 項目 | 數量 |
|---|---:|
| 可收集卡池 | 133 |
| 該版 VANILLA 參考記錄 | 382 |
| 可對應本專案卡牌 | 133 |
| 參考卡牌尚未收錄 | 249 |
| 靜態欄位不符 | 19 |
| 稀有度不符 | 10 |
| 種族不符 | 7 |
| Mana 不符 | 1 |
| 生命值不符 | 1 |

這不是完整遊戲規則驗證。腳本只檢查可直接比對的 cost、class、type、tribe、spell power、rarity、基本 keywords 及手下攻擊/生命。武器 stats 存於 runtime Weapon，卡牌能力、時間順序、目標與觸發規則需要獨立遊戲測試。尚未實作的卡牌不會被加入可玩的牌組；優先完成現有卡牌與必要共用機制，再分批擴充卡池。

下一步：修正種族、稀有度及 Mana/生命差異，檢查其對技能與牌組的影響。

功能 46 完成：全部 7 筆種族與 10 筆稀有度差異依參考資料校正。新增 runtime registry 與 data/cards.json 一致性測試，剩餘 2 筆靜態差異為 Soulfire 和 Warsong Commander。

功能 47 完成：Soulfire (VAN_EX1_308) 0 Mana，可指定任一角色；傷害 4，然後隨機棄掉剩餘手牌一張。剩餘 1 筆靜態差異。

功能 48 完成：Warsong Commander (VAN_EX1_084) 3 Mana 2/3；以召喚事件給予符合攻擊力條件的手下真正的 Charge，永久保留、不因指揮官離場消失。已查核的 133 張靜態欄位差異為 0；仍需逐張驗證行為及擴充未收錄卡牌。

功能 63：新增 18 張只使用已實作內建關鍵字的手下（幽光、克洛許王、銀白指揮官等）；卡池增加到 151 張可收集卡，全部通過相同靜態稽核。沒有新建無效果的占位卡。

功能 64：新增 17 張有完整共用戰吼機制的手下，168 張可收集卡均匹配，靜態欄位差異 0，剩 214 筆參考卡尚未加入。

功能 65：新增死亡之聲共用處理與 4 張初代卡牌，172 張可收集卡全部靜態匹配，剩 210 筆參考卡尚未加入。

功能 66：新增 6 張召喚、裝備和控制型死亡之聲卡，178 張可收集卡全部靜態匹配，剩 204 筆參考卡。

功能 67：新增沉默共用效果及 5 張初代卡，183 張可收集卡皆匹配，剩 199 筆參考卡。

功能 68：新增 3 張直接傷害法術，186 張可收集卡皆匹配，剩 196 筆參考卡。

功能 69：新增 3 張摧毀法術，189 張可收集卡皆匹配，剩 193 筆參考卡。

功能 70：新增 2 張凍結法術，191 張可收集卡皆匹配，剩 191 筆參考卡。
