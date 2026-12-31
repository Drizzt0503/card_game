# 卡牌與效果

## 卡牌資料來源

主要來源是：

- `src/cards/card_registry.py`：可收集卡牌與幸運幣。
- `src/cards/tokens.py`：不可放入牌組的 Token。
- `src/domain/card.py`：`CardDefinition` 與 `CardInstance`。

`CardDefinition` 保存卡牌的靜態資料；`CardInstance` 代表牌局中一張有獨立 instance id 的卡。

## 目前數量

目前 registry 共有 383 個定義：

| 分類 | 數量 |
|---|---:|
| 可放入牌組 | 382 |
| 不可收集幸運幣 | 1 |
| 中立卡定義（含幸運幣） | 158 |
| 職業卡 | 依職業 25 張 |
| 手下 | 219 |
| 法術 | 152 |
| 武器 | 12 |
| 有 `effect_id` 的卡 | 249 |

九個職業為：Druid、Hunter、Mage、Paladin、Priest、Rogue、Shaman、Warlock、Warrior。牌組從「中立卡 + 自己職業卡」中隨機產生 30 張。

目前有 Beast 與 Murloc 種族；Token 另外包含 Mech 等種族資料。

## 卡牌欄位

卡牌可以描述：

- 基本資料：id、名稱、費用、攻擊力、生命值、卡牌類型。
- 分類資料：職業、稀有度、是否可收集、種族。
- 顯示文字：中文與英文描述。
- 目標規則：`TargetRule`。
- 初始狀態：Charge、Taunt 等。
- 關聯行為：`effect_id`、`aura_ids`、`trigger_ids`、`attack_trigger_ids`。
- Spell Power。

CLI 只顯示 `description_zh`；英文描述保留給未來資料檢查、API 或其他 UI 使用。

## 目前實作的效果類型

`src/effects/effect.py` 已有以下可組合效果：

- 召喚、傷害、抽牌、治療、獲得護甲。
- 臨時攻擊力、裝備武器、修改武器、摧毀武器。
- 全體角色/手下傷害與治療。
- 賦予 Charge、設定攻擊力、設定生命值、生命值倍率。
- 偷取手下、複製手牌、回手、全體回手、變形。
- 棄牌、隨機敵人傷害、隨機選擇、凍結。
- 修改 Mana、摧毀目標、死亡後抽牌。

效果由 `EffectResolver` 依序解析，不直接由 CLI 修改遊戲狀態。

## 戰吼、Aura、Trigger

手下出牌會先建立 `SummonEffect`，再組合該卡的 battlecry effect。這讓「打出手下」與「召喚 Token」可以共用同一個召喚流程。

Aura 位於 `src/auras/aura.py`，目前支援：

- 其他手下攻擊力或生命值加成。
- 其他 Beast/Murloc 的攻擊力加成。
- 相鄰手下攻擊力加成。
- 給 Beast 或小型手下 Charge。

Trigger 位於 `src/triggers/trigger.py`，目前支援：

- 友方 Beast 被召喚時抽牌。
- 友方手下被治療時抽牌。

## 職業技能與 Token

九個英雄技能都在 `src/heroes/hero_powers.py`：

| 職業 | 技能 | 效果 |
|---|---|---|
| Druid | Shapeshift | +1 攻擊力、+1 護甲 |
| Hunter | Steady Shot | 固定對敵方 Hero 造成 2 傷害，不需目標 |
| Mage | Fireblast | 對任意角色造成 1 傷害 |
| Paladin | Reinforce | 召喚 1/1 Silver Hand Recruit |
| Priest | Lesser Heal | 恢復任意角色 2 生命 |
| Rogue | Dagger Mastery | 裝備 1/2 匕首 |
| Shaman | Totemic Call | 隨機召喚未在場的基礎圖騰；四種均在場時不可使用 |
| Warlock | Life Tap | 抽牌並讓自己 Hero 受到 2 傷害 |
| Warrior | Armor Up! | 獲得 2 護甲 |

Token 定義在 `src/cards/tokens.py`，包括圖騰、Silver Hand Recruit、Mirror Image、Boar、Animal Companion 與 Sheep 等。

## 新增卡牌的流程

1. 在 `card_registry.py` 加入 `CardDefinition`。
2. 需要目標時設定 `target_rule`。
3. 需要行為時設定 `effect_id`。
4. 將可組合邏輯放入 Effect；必要時在 `card_effects.py` 建立 builder。
5. 需要反應事件時新增 `trigger_ids` 與 Trigger。
6. 需要持續衍生數值時新增 `aura_ids` 與 Aura 規則。
7. 補中文/英文描述與測試。

## 目前可收集卡牌清單

完整數值與效果以 `src/cards/card_registry.py` 為準；以下是目前 registry 的名稱與 id 索引。

### 原始子集 NEUTRAL（43 張；後續新增見下方）

酸性沼澤軟泥怪 (`acidic_swamp_ooze`)、大法師 (`archmage`)、血沼迅猛龍 (`bloodfen_raptor`)、藍鰓戰士 (`bluegill_warrior`)、石拳巨魔 (`boulderfist_ogre`)、冰風雪人 (`chillwind_yeti`)、熔核犬 (`core_hound`)、達拉然法師 (`dalaran_mage`)、暗鱗治療者 (`darkscale_healer`)、機械幼龍技師 (`dragonling_mechanic`)、精靈弓箭手 (`elven_archer`)、藏寶海灣保鏢 (`booty_bay_bodyguard`)、霜狼步兵 (`frostwolf_grunt`)、霜狼督軍 (`frostwolf_warlord`)、侏儒發明家 (`gnomish_inventor`)、閃金鎮步兵 (`goldshire_footman`)、魚人招潮者 (`grimscale_oracle`)、古拉巴什狂暴者 (`gurubashi_berserker`)、鐵爐堡火槍手 (`ironforge_rifleman`)、鐵皮灰熊 (`ironfur_grizzly`)、狗頭人地卜師 (`kobold_geomancer`)、競技場之王 (`lord_of_the_arena`)、熔岩暴怒者 (`magma_rager`)、魚人斥候 (`murloc_raider`)、魚人海潮術士 (`murloc_tidehunter`)、夜刃刺客 (`nightblade`)、見習工程師 (`novice_engineer`)、綠洲鉗嘴龜 (`oasis_snapjaw`)、食人魔法師 (`ogre_magi`)、團隊隊長 (`raid_leader`)、剃刀沼澤獵人 (`razorfen_hunter`)、魯莽火箭手 (`reckless_rocketeer`)、闊步鱷魚 (`river_crocolisk`)、森金御盾大師 (`senjin_shieldmasta`)、破碎之日教士 (`shattered_sun_cleric`)、銀背族長 (`silverback_patriarch`)、石牙野豬 (`stonetusk_boar`)、霜狼步兵隊長 (`stormpike_commando`)、暴風城勇士 (`stormwind_champion`)、暴風城騎士 (`stormwind_knight`)、巫醫 (`voodoo_doctor`)、戰爭魔像 (`war_golem`)、狼騎兵 (`wolfrider`)

### 原始子集職業卡（各 10 張；後續新增見下方）

- **DRUID**：啟動 (`innervate`)、野性成長 (`wild_growth`)、治療之觸 (`healing_touch`)、爪擊 (`claw`)、月火術 (`moonfire`)、野性印記 (`mark_of_the_wild`)、野蠻咆哮 (`savage_roar`)、揮擊 (`swipe`)、星火術 (`starfire`)、鐵木樹皮守護者 (`ironbark_protector`)
- **HUNTER**：秘法射擊 (`arcane_shot`)、獵人印記 (`hunters_mark`)、追蹤 (`tracking`)、動物夥伴 (`animal_companion`)、森林狼 (`timber_wolf`)、餓狼 (`starving_buzzard`)、多重射擊 (`multi_shot`)、馴犬者 (`houndmaster`)、苔原犀牛 (`tundra_rhino`)、殺戮命令 (`kill_command`)
- **MAGE**：秘法智力 (`arcane_intellect`)、火球術 (`fireball`)、冰霜箭 (`frostbolt`)、鏡像 (`mirror_image`)、秘法飛彈 (`arcane_missiles`)、秘法爆炸 (`arcane_explosion`)、冰霜新星 (`frost_nova`)、變形術 (`polymorph`)、烈焰風暴 (`flamestrike`)、水元素 (`water_elemental`)
- **PALADIN**：力量祝福 (`blessing_of_might`)、聖光術 (`holy_light`)、奉獻 (`consecration`)、憤怒之錘 (`hammer_of_wrath`)、保護之手 (`hand_of_protection`)、王者祝福 (`blessing_of_kings`)、謙恭 (`humility`)、守護者之王 (`guardian_of_kings`)、光之正義 (`lights_justice`)、真銀勇士 (`truesilver_champion`)
- **PRIEST**：神聖懲擊 (`holy_smite`)、真言術：盾 (`power_word_shield`)、暗言術：痛 (`shadow_word_pain`)、神聖新星 (`holy_nova`)、神聖之靈 (`divine_spirit`)、暗言術：死 (`shadow_word_death`)、神聖之火 (`holy_fire`)、心靈控制 (`mind_control`)、心靈視界 (`mind_vision`)、北郡教士 (`northshire_cleric`)
- **ROGUE**：致命毒藥 (`deadly_poison`)、剔骨 (`eviscerate`)、背刺 (`backstab`)、邪惡攻擊 (`sinister_strike`)、悶棍 (`sap`)、剃骨刀 (`shiv`)、刀扇 (`fan_of_knives`)、刺殺 (`assassinate`)、疾跑 (`sprint`)、消失 (`vanish`)
- **SHAMAN**：閃電箭 (`lightning_bolt`)、石化武器 (`rockbiter_weapon`)、冰霜震擊 (`frost_shock`)、嗜血 (`bloodlust`)、野性之魂 (`feral_spirit`)、先祖治療 (`ancestral_healing`)、妖術 (`hex`)、圖騰之力 (`totemic_might`)、風怒 (`windfury`)、火舌圖騰 (`flametongue_totem`)
- **WARLOCK**：死亡纏繞 (`mortal_coil`)、暗影箭 (`shadow_bolt`)、生命吸取 (`drain_life`)、地獄烈焰 (`hellfire`)、靈魂之火 (`soulfire`)、腐蝕術 (`corruption`)、虛無行者 (`voidwalker`)、血之小鬼 (`blood_imp`)、惡魔守衛 (`felguard`)、恐懼地獄火 (`dread_infernal`)
- **WARRIOR**：熾炎戰斧 (`fiery_war_axe`)、奧金斧 (`arcanite_reaper`)、斬殺 (`execute`)、盾牌格擋 (`shield_block`)、衝鋒 (`charge`)、英勇打擊 (`heroic_strike`)、旋風斬 (`whirlwind`)、順劈斬 (`cleave`)、戰鬥怒火 (`battle_rage`)、戰歌指揮官 (`warsong_commander`)

### 不可收集卡

- 幸運幣 (`the_coin`)：0 費，這回合獲得 1 點 Mana。
- Token 另見 `src/cards/tokens.py`，不會進入隨機牌組池。

### 2014 版本校正

- Hex：3 Mana，將任一手下變成 0/1、具嘲諷的野獸青蛙。Fiery War Axe 的現有 2 Mana 已符合初代成本。參考 [2017 平衡更新](https://hearthstone.blizzard.com/en-gb/news/21029448/upcoming-balance-changes-update-91-9-5-2017)、[Hex](https://hearthstone.blizzard.com/en-us/cards/766-hex)、[Frog](https://hearthstone.blizzard.com/en-us/cards/548/)。

- Rockbiter Weapon：初代 1 Mana，可指定友方英雄或手下，本回合攻擊 +3。參考 [2016 平衡更新](https://hearthstone.blizzard.com/en-gb/news/20303030)、[官方卡牌](https://hearthstone.blizzard.com/en-gb/cards/239-rockbiter-weapon/)。

- Totemic Might：0 Mana，僅友方圖騰 +2 生命；基本圖騰及 Flametongue Totem 的種族標記為 TOTEM。參考 [官方卡牌](https://hearthstone.blizzard.com/en-us/cards/830-totemic-might) 與 [官方牌組頁的 0 Mana 資料](https://hearthstone.blizzard.com/en-us/deckbuilder/AAECAaoIAvAH5qUDDvkDgQS%2BBuIGkwmdowPapQP5pQP9pwO1rQO2rQP5rgPbuAOWuQMA/)。

- Frostwolf Warlord：依其他友方手下數量各加 1 攻擊與生命；出牌前場上已有的手下不需再扣掉自己。參考 [官方卡牌](https://hearthstone.blizzard.com/en-gb/cards/496-frostwolf-warlord/)。

- Arcane Missiles：法術傷害增加 1 點飛彈的數量，而非每發傷害；每發重新選擇存活目標。Multi-Shot、Cleave 需至少兩個存活敵方手下，隨機選兩個不同手下各造成傷害；參考 [Multi-Shot](https://hearthstone.blizzard.com/en-us/cards/292)、[Cleave](https://hearthstone.blizzard.com/en-us/cards/940-cleave/)。多次飛彈目前仍在同一 EffectResolver batch 結尾處理死亡。

- Mortal Coil：可指定任一手下，傷害由共用 DamageEffect 結算；套用法術傷害及聖盾，目標因本次效果死亡才抽牌。參考 [官方卡牌](https://hearthstone.blizzard.com/en-us/cards/1092-mortal-coil)。

- 治療：共用 HealEffect 只在存活角色實際恢復生命時發出 healed 事件；群體治療各角色逐一產生事件，保留群體摘要。北郡教士對任一方手下實際受治療觸發抽牌，每位存活教士各抽一張；英雄治療及滿血不觸發。參考 [Northshire Cleric](https://hearthstone.blizzard.com/en-us/cards/1650-northshire-cleric)。

- 神聖新星：初代 5 Mana，傷害涵蓋敵方英雄與手下，治療友方角色；與奉獻共用 DamageAllEnemiesEffect，法傷一次計算、聖盾依目標處理，等範圍傷害完成才移除死亡手下。參考 [Blizzard 17.0 更新的原卡牌規則](https://hearthstone.blizzard.com/en-us/news/23357896/ashes-of-outland-17-0-patch-notes-march-26)。

- 殺戮命令：基礎 3 傷害，只有自己控制存活野獸才提升為 5 點，另套用法術傷害。參考 [Kill Command](https://hearthstone.blizzard.com/en-us/cards/296-kill-command)。

- 腐蝕術：記住施法者，敵方有完整一個回合可使用受腐蝕手下；施法者下一回合開始時才摧毀，並跟隨手下換邊。Core/RL 公開 `CoreMinion.corrupted_by` 為施法者 ID tuple，離場或變形會移除標記。

- 馴犬者：戰吼目標必須是己方存活野獸，無合法目標可直接召喚但不發動戰吼；CLI、Action Generator 與 Engine 共用同一 TargetRule。參考 [Houndmaster](https://hearthstone.blizzard.com/en-gb/cards/1003-houndmaster/)。

- 潛行：對手無法指定為單體法術、戰吼、英雄技能或攻擊目標；潛行嘲諷不阻擋攻擊，範圍與隨機效果仍可命中。攻擊時解除潛行，初代中手下自身能力造成傷害也會解除（[2018 更新](https://hearthstone.blizzard.com/en-us/news/21694420) 才取消後者）。共用目標判定、RL 合法行動、AI 及 CLI 已支援。

- 血之小鬼：初代 1 Mana 0/1 惡魔、潛行；結束自己回合時隨機強化另一個存活友方手下 +1 生命，而非持續 Aura。目標只在效果執行時使用對局 seed RNG 選擇。回合結束事件由 EffectResolver 傳給 TriggerEngine，能組合其他結束回合效果。[官方卡牌](https://hearthstone.blizzard.com/en-us/cards/469-blood-imp/)。

- 治療圖騰：己方回合結束時恢復所有友方手下（包含圖騰自己）1 生命，不治療英雄。沿用群體治療及北郡教士事件；若結束回合觸發抽牌造成致死疲勞，不再啟動下回合。[官方卡牌](https://hearthstone.blizzard.com/en-gb/cards/764-healing-totem/)。

- 風怒：每回合最多兩次攻擊；已攻擊一次可立即增加一次機會，重複賦予不重置已用次數，不解除召喚疲勞或凍結。可指定任一手下，衝鋒也不會重置已用攻擊次數。CoreMinion.attacks_made 公開已用次數。[官方風怒](https://hearthstone.blizzard.com/en-us/cards/51)。

- 凍結：不再在回合開始時移除，而是該角色因凍結錯過可用攻擊機會後，於自身回合結束解凍。已攻擊完才凍結、剛召喚且無衝鋒的手下均會保留至下次可攻擊回合。風怒有剩餘攻擊時可在本回合末解凍；公開 summoning_sick 和 thawed 事件。[官方 Mage 說明](https://hearthstone.blizzard.com/en-gb/heroes/mage?trait=freeze)。

- 戰鬥傷害：CombatDamageEffect 用同一批次處理攻擊及反擊，先擷取雙方攻擊值，再結算聖盾與凍結，最後由 Resolver 處理死亡。水元素在防守時造成的實際傷害也會凍結對方（包含英雄），即使水元素同次戰鬥死亡。

- 武器：裝備新武器前發出舊武器摧毀事件，英雄已使用的攻擊機會不會因換武器或盜賊英雄技能重置；致命毒藥需要已裝備武器，否則不是合法出牌。

- 真銀勇士劍：初代 4 Mana 4/2，英雄每次攻擊前先恢復 2 生命，滿血不保留給隨後受到的傷害。共用 Weapon.heal_on_attack 和 HealEffect，CoreWeapon 公開此能力。2013 [官方更新](https://hearthstone.blizzard.com/en-us/news/11868609) 記錄每次攻擊只觸發一次；2023 [Core 更新資料](https://bnetcmsus-a.akamaihd.net/cms/content_entry_media/6TFP77K62FEJ1679527943503.pdf) 將治療改成 3，並非初代數值。

- 生命光環：新增光環時同步增加當前和上限生命，不算治療事件；重算不會重複加血，光環移除時僅將生命限制在新的上限。以 EffectResolver 為各效果更新邊界，使同一張牌內的後續召喚也拿到正確光環。參考 [Stormwind Champion](https://hearthstone.blizzard.com/en-us/cards/753-stormwind-champion)。

- 戰歌指揮官：初代 3 Mana 2/3，召喚攻擊力不超過 3 的手下時觸發賦予衝鋒，非持續 Aura；指揮官離場不移除已授予的 Charge。參考 [官方卡牌](https://hearthstone.blizzard.com/en-gb/cards/1009-warsong-commander/)。

- 連擊：PlayerState 追蹤當回合成功出的卡牌數，效果計畫使用出牌前的值。幸運幣會啟用 Combo；攻擊、英雄技能不會。剔骨 (VAN_EX1_124) 基礎 2、連擊 4 傷害，法傷另外計算；Core/RL 公開 cards_played_this_turn。

- 古拉巴什狂暴者 (VAN_CS2_226)：每次實際受到傷害，透過 DamageAttackBuffTrigger 永久獲得 +3 攻擊力；治療、聖盾吸收及零傷害不觸發。

- 惡魔守衛 (VAN_EX1_301)：3/3/5 嘲諷，戰吼摧毀自己一個永久水晶。ModifyManaEffect 的最大容量減少時也限制可用永久 Mana，不低於零。

- 攻擊光環：初代魚人招潮者強化雙方所有其他魚人（[2016 才改成僅友方](https://hearthstone.blizzard.com/en-us/news/20328179)）；雷歐克則只強化其他友方手下。離場時共用 Aura 重算取消加成。

- 剃刀沼澤獵人召喚的野豬是普通 1/1 Beast Token，沒有石牙野豬的內建衝鋒；兩張卡的攻擊資格各自驗證。

- 初代單體傷害目標：秘法射擊、神聖懲擊、憤怒之錘、閃電箭、生命吸取、神聖之火、剃骨刀、Stormpike Commando 可指定任一角色；暗影箭可指定任一手下。敵方潛行仍不可指定，冰霜震擊等明確限定敵方的卡維持該限制。依 77662 VANILLA 卡牌資料校正。

- 初代單體治療目標：治療之觸、聖光術、巫醫可指定雙方英雄或手下；先祖治療可指定雙方手下（恢復滿血並給予嘲諷）。RuleBasedAgent 仍優先治療己方傷勢較重者，不因開放目標而主動替對手補血。

- 初代單體強化：真言術盾、力量祝福、保護之手、野性印記、神聖之靈、王者祝福可指定任一非敵方潛行手下；明確限定友方的衝鋒、破碎之日教士等仍維持友方限制。基準 AI 避免主動強化敵方。

- 以數值條件指定手下的卡：背刺需未受傷、暗言術痛需攻擊 ≤3、暗言術死需攻擊 ≥5，初代允許雙方符合條件且可被指定的手下；斬殺維持受傷敵方限制，AI 不會在無敵方合法目標時自殺己方手下。

- 數值設定：謙恭／獵人印記可指定雙方手下，設定值覆蓋此前該數值的永久及臨時加成，但仍受現行光環影響。神聖之靈依當前生命增加相同數量（受傷量保留），非治療事件。

- 苔原犀牛：持續讓己方野獸（包含自己）具有衝鋒；可使先前召喚但仍疲勞的野獸立即攻擊。光環消失時沒有其他衝鋒來源的新手下會再次受召喚疲勞限制，已用攻擊次數不重置。CoreMinion.charge_from_aura 公開此暫時能力。

- 心靈控制：轉移控制權保留手下 ID、Buff 與狀態，重新計算攻擊資格；無衝鋒者本回合不能攻擊。主動施法前需要空場格，若其他觸發效果結算時場已滿則摧毀目標。爐石的回手目標為當前控制者，而非對局開局時的原始持有者。

- 純召喚法術：鏡像、動物夥伴、野性之魂需要至少一個空場格；場滿不可出牌，有一格仍可施放但只召喚放得下的手下。Token JSON 也加入原本已有的 Excess Mana，並用測試確保與 runtime 定義一致。


### 新增卡組：內建關鍵字手下（功能 63）

`src/cards/classic_keywords.py` 新增 18 張：幽光、沼地蠕行者、拉文霍德刺客、小龍鷹、銀白侍從、狼人滲透者、叢林豹、血色十字軍、索爾瑪先知、銀月看守者、荊棘谷猛虎、日行者、風怒鷹身人、銀白指揮官、魔古山看守者、執盾兵、克洛許王、柯爾克隆精英。沿用現有 Charge/Taunt/Stealth/Divine Shield/Windfury 與傳說牌組限制。

### 新增卡組：共用戰吼效果（功能 64）

`src/cards/classic_battlecries.py` 新增 17 張初代手下，獨立註冊 EffectBuilder：火元素、陶土議會先知、受傷的大劍師、嚴厲的士官、黑鐵矮人、蒼藍龍、惡魔潛獵者、末日守衛、深淵領主、烈焰小鬼、銀色黎明保衛者、奧多爾保安官、伊露恩的女祭司、冰霜元素、語風者、神殿執行者、偽裝大師。各卡使用既有傷害、治療、暫時 Buff、抽棄牌、聖盾、數值設定、凍結、風怒、潛行效果，沒有缺失機制的占位牌。


### 新增卡組：死亡之聲（功能 65）

死亡事件由 Resolver 為同一批死亡手下依召喚順序產生，TriggerEngine 使用死亡時的控制者與手下狀態組合效果。回合開始的腐蝕術等死亡也走同一入口。新增血法師薩爾諾斯、麻瘋地精、掠寶囤積者及憎惡體，支援失去手下後抽牌、傷害敵方英雄與全場傷害，不套用法傷。CoreMinion.summon_order 為公開召喚序。


### 新增卡組：死亡之聲擴充（功能 66）

凱恩‧血蹄、長鬃草原獅、麥田魔像、比斯巨獸、提里奧‧弗丁、希瓦娜斯‧風行者。死亡之聲可依控制者／對手召喚 Token、裝備武器或隨機控制敵方手下；隨機選擇在效果執行時使用對局 RNG，並沿用場格與控制權規則。


### 沉默（功能 67）

共用 SilenceEffect 移除手下的牌面能力、狀態及自身附魔（包含腐蝕、凍結、聖盾、死亡之聲、法傷），還原印製數值而保留外部光環；不重置已用攻擊次數。新增鐵喙貓頭鷹、破法者、大地震擊、沉默、群體驅魔。大地震擊先移除能力，再用更新後的法傷造成傷害；群體驅魔也會命中潛行手下。[官方大地震擊](https://hearthstone.blizzard.com/en-us/cards/767-earth-shock/)。

新增心靈震爆、熔岩爆發、炎爆術，分別使用無目標敵方英雄傷害、任意角色傷害與既有超載；三張都沿用法術傷害加成。

新增自然化、靈魂虹吸與扭曲虛空；摧毀不受聖盾阻擋，扭曲虛空一次摧毀原有雙方手下，死亡之聲召出的新手下不受影響。

新增冰霜長矛和暴風雪；冰霜長矛只在原目標已凍結時造成傷害，暴風雪整批傷害和凍結後才結算死亡之聲。

新增聖療術與治療之環，前者指定任意角色治療並抽牌，後者只治療雙方手下；僅實際恢復生命時才觸發北郡教士。

新增冰錐術、爆裂射擊，從目前板面位置取得相鄰手下（含潛行），整批完成後才結算死亡；法術傷害分別加到各目標。

秘密子系統：最多 5 張、同名不可重複，敵方攻擊事件由 SecretEngine 依布置順序處理。寒冰護體在英雄被攻擊前揭露並增加 8 護甲，不因直接法術傷害觸發。

秘密新增氣化、爆炸陷阱；依秘密布置順序逐張觸發，若攻擊者死亡則取消戰鬥與後續攻擊觸發，存活則繼續攻擊。

狙擊與懺悔在對手實際打出手下並完成戰吼後觸發，法術召喚、戰吼所召喚的 Token 不觸發；若前一秘密已摧毀出牌手下，後一秘密保留。

CardInstance.cost_delta 個別記錄費用附魔，最低為 0，不改原始 CardDefinition。視界術折扣抽到的那張牌、暗影閃現退回友方手下並減費、冰凍陷阱退回攻擊者並加費。重新召喚後清除手牌費用附魔；同名 Token 退回手牌保留手下種類。

光榮犧牲召喚防衛者後修改該次攻擊目標，後續秘密依新目標判斷；放蛇陷阱只在手下被攻擊時召喚最多三條蛇。滿場時兩張秘密均不觸發。

武器的牌面攻擊和耐久由 CardDefinition 直接提供，裝備時共用註冊器建立獨立 Weapon；RL 的手牌 CardInfo 可讀 durability。新增刺客之刃與風暴冶煉之斧。

末日錘風怒讓英雄最多攻擊兩次；更換武器不重置已使用攻擊次數。凍結依當前可用攻擊次數判定解凍。

血吼之斧攻擊手下時消耗攻擊力，降到 0 時仍保留武器；攻擊英雄照常消耗耐久。升級增加武器攻擊／耐久，沒有武器時裝備重斧。

正義之劍每次友方召喚消耗 1 耐久並使手下 +1/+1；批次召喚仍不可超用耐久。鷹角弓依 2014 年 6 月英文 Classic 資料，在任一方秘密揭露時增加 1 耐久。

鬥士長弓在英雄攻擊期間免疫傷害（包含攻擊前秘密與反擊），離開攻擊流程立即解除；墮滅之刃的戰吼與連擊傷害不受法術傷害加成。六月 2014 參考之 12 張可收集武器均已納入。

抉擇卡由不可變的 ChoiceMode 資料提供選項與獨立目標規則；出牌時一起選模式、目標、站位。已加入憤怒、自然印記、星殞術。

野性之力在滿場只能選擇群體 Buff 模式；滋補術獲得的新水晶會立即填滿（只補實際新增的水晶，最多 10），或抽 3 張牌。

森林看守者、戰爭古樹、知識古樹可抉擇且指定站位；看守者選沉默模式但場上沒有合法目標時仍可召喚，傷害模式不受法傷影響。

心靈之火使用目前生命、冷血使用先前出牌的連擊狀態、暴怒只指定受傷手下、勇者祝福加倍目前攻擊。

新增苦痛侍僧、護甲鍛造師、白沫狂戰士及護光者，共用真實傷害／治療事件；致死傷害仍觸發侍僧與同批護甲，不將聖盾阻擋當成傷害。

食腐土狼、教派宗師、食肉食屍鬼依死亡批次觸發。只讓活著的事件監聽手下觸發，不把同批已死亡手下繼續當成有效監聽者。

出牌與施法共用事件含卡片種類、超載及秘密資訊；出牌前已在場的監聽者才觸發。新增冒險者、魔法成癮者、保密者、無縛的元素與法力龍鰻。

施法前觸發可抽牌、生成火球、複製法術到對手手中或召喚學徒；群體 Buff 於法術實際結算時計算板面，涵蓋新召喚的學徒。

回合結束事件依手下原始召喚順序處理，新增年輕女牧師、法力之潮圖騰、劍類鍛造大師、戈魯爾及霍格；戈魯爾在雙方回合結束都強化。

回合開始事件在一般抽牌前按召喚順序處理，加入石毀車、光束泉、納特‧帕格、末日預言者；開始回合觸發死亡之聲新召喚者不會立刻獲得正常攻擊資格。

拉格納羅斯普通攻擊上限為 0，沉默後可攻擊；迦頓男爵回合末傷害其他全部角色且不受法傷加成。小鬼召喚師即使自傷致死也會召喚小鬼（有空位）。

法術反制消耗已出牌的法術與 Mana，但阻止法術內容及超載；卡牌被反制時公開 card_countered 事件。施法監聽者採 2014 時期規則（2017 年 10 月官方更新才改為被反制法術也觸發施法類效果：[官方更新](https://hearthstone.blizzard.com/en-us/news/21098848/hearthstone-update-october-17-happy-hallow-s-end6)）。出牌監聽與施法監聽分開。

狂野火占師於法術真正結算後觸發，Tracking 等待選牌完成才算結束；法術反制不觸發，火占師群體傷害不受法傷加成。

鏡像體複製完成戰吼後的手下狀態（外部光環重新計算），不重放戰吼；救贖只在對手回合復活友方死亡手下，以新的 ID 與 1 生命召喚，同批死亡只用掉一張秘密。

寒冰屏障於對手回合擋下致死傷害（包含護甲計算），免疫持續至回合結束；以眼還眼反射已發生的英雄傷害，可能造成雙方同時死亡。

誤導透過牌局 RNG 選擇原攻擊者及原目標以外的存活角色；沒有其他角色時不觸發。手下誤擊自己回合的英雄時遭英雄攻擊力反擊，武器不消耗耐久。

法術扭曲者攔截指定手下的法術（不是英雄目標或群體傷害），召喚 1/3 新目標，不重新限制原法術的敵我條件，連擊仍依原本出牌前狀態。到此參考資料的所有 15 張秘密均已納入。

老瞎眼、恐狼首領、魚人隊長、南海船長新增跨板魚人、友方海盜及相鄰攻擊光環；死亡、沉默及站位變動會重算持續效果。

學徒、法力怨靈、風險投資公司雇傭兵、召喚傳送門使用純費用計算器；先處理漲費及傳送門自身的 1 費下限，再加個別手牌費用附魔。合法行動、實際扣費、CLI 與手牌觀察皆採相同結果，死亡與沉默立即改變費用。

準備使本回合下一張法術減 3 費，祈倫托法師使下一張秘密免費，米歐浩斯使對手下一回合法術免費。費用修正依出牌消耗，時間到期自動清除。

日怒保衛者、阿古斯防衛者、老邁的法師、虛無恐獸均從召喚後實際站位取得兩側手下；虛無恐獸吸收目前攻擊與生命，整批摧毀後結算死亡之聲。CoreMinion.spell_power 公開當前法傷。

飛刀手、魚人招潮者監聽其他召喚，飛刀手只監聽友方且不受法術傷害加成；修正飢餓的禿鷲不計自身召喚。

新增遠古看守者、塵魔、土元素、瑪里苟斯、奧拉基爾，使用共用無法攻擊、超載、法傷與複合關鍵字規則。

新增黑騎士、王牌獵人、卡巴暗影牧師、飢餓的螃蟹、奔竄的科多獸；指定型移除受目標條件與潛行限制，隨機型科多可命中符合條件的潛行手下。

狂怒及生命相依攻擊在生命／光環更新完成後重算，不會因反覆受傷而永久疊加。盛怒狼人受傷才獲得風怒，治療後恢復原攻擊次數上限；聖光之子攻擊等於目前生命，沉默還原原始值。

山嶺巨人、海巨人、熔火巨人、驚懼海盜與迷你召喚師使用目前手牌數、板面、英雄損失生命、武器攻擊及本回合已打出的手下數動態減費。

暮光飛龍依實際剩餘手牌計算生命，兩位釀酒大師可退回友方手下，冷光神諭者讓雙方抽牌，秘法魔像給對手一顆水晶。

阿拉希武器鍛造師、哈里遜瓊斯、血帆劫掠者、綠皮船長、血帆海寇及南海水手使用共用武器規則；南海水手的衝鋒依武器存在即時增減。

猛擊、致死打擊、盾牌猛擊、兇蠻、惡魔火焰、心靈之怒依實際結算時英雄生命／攻擊／護甲及目標種類、存活情況選擇效果；法術傷害走共用處理。

叉狀閃電、閃電風暴、復仇之怒、鬥毆、致命射擊使用牌局 RNG。閃電風暴逐手下獨立抽樣，鬥毆整批摧毀後再處理死亡之聲。

劍刃亂舞使用當前武器攻擊且初代版本包含敵方英雄；暗影之焰犧牲手下的法傷仍計入當次傷害；一視同仁不視為傷害；犧牲契印可指定任一方惡魔手下（賈拉克瑟斯英雄互動待實作）。

感知惡魔、船長的鸚鵡、思想竊取、心理遊戲、神恩術、神聖憤怒：種族抽取、牌庫複製、召喚與費用傷害。對手牌庫複製不移除原牌，抽取缺少指定種族不產生疲勞；思想竊取的複製內容對另一方保持隱藏。

召喚位置：一般戰吼 Token 置於來源右側，奧妮克希亞與塞納留斯交替左右；法術與替敵方召喚置於該方右端。參考 [Blizzard Board Positioning](https://news.blizzard.com/en-us/article/21295165/what-sets-the-pros-apart-board-positioning)。

連擊手下的目標規則由出牌前的 cards_played_this_turn 決定；未啟用連擊時不選目標。

劇毒式傷害與水元素凍結由真正的傷害來源決定；背叛不加成施法者法術傷害，鄰接手下在同一批次受傷。

精靈龍：法術與英雄技能不得直接指定，戰吼、戰鬥、群體傷害仍可作用；可被沉默移除。

先祖之魂與森林之魂可疊加死亡之聲，沉默移除附魔；死亡批次記錄原站位，使替代手下在死亡者原位置召喚。公開快照暴露手下 trigger_ids。

回合期限法術：隱蔽、狂野怒火、壓倒性的力量、自然之力、命令之吼及撕咬。期限依遊戲回合計算，不依真實時間；命令之吼的保護涵蓋後續友方召喚，但不防直接摧毀。

暗影狂亂的控制與衝鋒在回合末或沉默時解除；碎顱連擊保留原卡 ID 並於回合末返回手牌；照明彈摧毀秘密不觸發揭露事件。

利爪德魯伊使用初代兩種獨立形態，回手仍保留形態；無面操縱者保留出牌實例 ID 及選定站位，以複製後型態觸發召喚監聽；技工大師隨機變形其他手下。

伊利丹出牌觸發於戰吼之前，但已出手下先佔據自己的位置；警報機器人從手牌／場上交換，不觸發戰吼；以太秘法師在自己回合結束時檢查秘密。

惡毒鐵匠的狂怒武器攻擊為持續光環；血吼攻擊力降到 0 仍保留武器，只有耐久歸零才摧毀。智慧祝福記住施法者，攻擊未被取消才抽牌。

費倫在法術傷害加成後倍增法術與英雄技能傷害／治療，不影響戰鬥、戰吼與疲勞；奧奇奈將己方治療來源轉成傷害，群體治療在同一批次鎖定修正值。

暗影形態替換並刷新英雄技能，第三次不再刷新；賈拉克瑟斯重設英雄至 15/15、3/8 血怒武器及煉獄火技能，犧牲契印可指定該惡魔英雄。鏡像體召喚普通 3/15 手下，不重播戰吼。

穆克拉給對手可使用的香蕉；瘋狂炸彈客以每場 seed 控制三次隨機傷害，不攻擊自身且不吃法術傷害加成。

伊瑟拉回合末從五張夢境牌等機率取得一張；夢魘依施法者下回合期限摧毀手下，沉默解除，伊瑟拉甦醒排除所有伊瑟拉。

末日災厄使用 2015 年前固定六種惡魔牌池；精英牛頭大佬為雙方各產生隨機重金屬法術，三種法術均可使用。

傑爾賓的四種隨機發明可獨立觸發回合事件：導航小雞、自動治療、隨機強化、隨機變雞。

諾茲多姆的公開回合期限為 15 秒，Terminal adapter 負責真人倒數並逾時結束；RL Core 不讀取牆鐘，外部環境可依策略決定是否套用時間限制。

手下出牌的召喚／戰吼分為 early 與 late：先佔據位置並保留 2014 戰歌指揮官的早期攻擊力判定，再觸發出牌及戰吼、敵方出牌秘密，最後結算正義之劍／飛刀手的後段召喚觸發。鏡像體複製戰吼後、正義之劍加成前的手下。普通 Token 召喚維持既有結算路徑。複雜同時觸發仍需逐例驗證。
