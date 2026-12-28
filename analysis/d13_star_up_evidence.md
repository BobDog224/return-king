# D13 一键升星 / 升红 / 进阶面板证据 — Round 86（2026-12-28）

## 1. 实机：腓力四世 3★→4★ 进阶（246/247）

- 15:16:36 打开 `Menu_HeroListN`（英雄面板），选腓力四世（hero 16，星 3：★★★☆☆，r971）；点星级行右侧金色“+”（1821,270）。
- 15:16:53 `Open stack UI, UIName: Menu_HeroUpStarN`（图 279/r972）：
  - 标题“进阶”；一阶/二阶/三阶 金星，**四阶** 选中（金环），五阶 白星；
  - “进阶效果：腓力四世属性点 **+20**”；
  - “进阶需求：腓力四世信物 **2/2**”（背包 `items['19016']=2`）；
  - 底部“进阶”按钮（1434,978）。
- 15:17:04 点“进阶”：
  - 客户端 `CSHeader type=246(cmd246) seq=104 body=4 08101004`（`{1: heroId=16, 2: aimStar=4}`）；
  - 服务端 `HeroStarUp hero=16 star=3->4 item=19016 cost=2 left=0`；
  - 回复 `S2C 247 (21 bytes) note=hero-star-up` + `S2C 552 (6777 bytes) note=RootAttrNtf`；
  - 客户端 `Open stack UI, UIName: PopupBox_HeroStageUpSuccess_UGUI`：“**进阶成功**”（图 280/r973）：腓力四世属性点 **+0**；“至高王权所造成的谋略伤害，伤害率提升70%。”；战力 **7070**。
- 存档写回：`heroes[id=16].star_level=4`（原 3）；`items['19016']` 2→0；`attr_point` 保持 30（未变）；`power` 未改。
- 15:20:03 点屏继续（`Close stack UI, PopupBox_HeroStageUpSuccess_UGUI`）→ 回到 `Menu_HeroUpStarN`：五阶被选中，进阶效果“腓力四世属性点 +0”，底部提示“请先进阶到四阶。”（图 281/r974；面板选中/提示未随 552 刷新，属客户端展示行为）。

## 2. “属性点 +0 / +20” 差异来源（mem13，base 0x20f16000000，成功弹窗打开时 dump）

- 成功弹窗 `PopupBox_HeroStageUpSuccess_UGUI`（6 protos）：
  - `InitUIWithParam`（0x20f1f8f3b00 L24-32）：`_starClassLvOld = oldLv`、`_starClassLvNew = newLv`，再 `RefreshUI()`。
  - `RefreshUI`（0x20f1f8f3b80 L35-73）：`newCfg = GetStarCfgDataByKey(_starClassLvNew, showHeroData.id)`；`oldCfg = GetStarCfgDataByKey(_starClassLvOld, showHeroData.id)`；显示 `giveAttrPoint` 时取的是 **oldCfg.giveAttrPoint**（instr 35：`GETFIELD A=5 B=4 K[18]='giveAttrPoint'`，R4 为 oldCfg）；战力取 `showHeroData.data.power`。
- 调用方 `Menu_HeroUpStarN`（0x20f17dce200 L635-657）：`RequestHeroUpStar(heroId, ...)` 成功后 `ShowStackUI(PopupBox_HeroStageUpSuccess_UGUI, {showHeroData=showHeroData, newLv=selectIndex, oldLv=starLevel})`；`starLevel = CalcStarByClassLevel(showHeroData.data.starLevel)`（当前阶=3）。
- 进阶预览（`Menu_HeroUpStarN` 0x20f17dc9480 L228-494）：显示 `GetStarCfgDataByKey(selectIndex, heroId).giveAttrPoint`（目标阶=4 → **+20**）。
- 结论：**成功弹窗读旧阶（3）配置的 giveAttrPoint（=0），预览读目标阶（4）配置（=20）** → 同一进阶显示 +0 与 +20；`+0` 不是服务端字段缺失，而是客户端按旧阶配置取值。服务端 246 不修改 `attr_point`。D3（4★→5★ 曹操成功弹窗 +20）是旧阶=4 的配置值 20，与此一致。
- 待核对（后续）：官方是否在升星时向 `attrPoint` 发放属性点（预览称“属性点 +20”）；`giveAttrPoint` 属未解密的 HeroStar 配置，暂不改服务端数值，避免臆造。

## 3. D13 其余入口（一键升星 490 / 升红 1031 / 合成 244）

- 客户端协议层存在 `HeroOneKeyStarUp_C2S/S2C`（490/491）与 `Req_HeroOneKeyStarUp_A2S`；已加载 UI 脚本（`Menu_HeroListN`、`Menu_HeroUpStarN`、`PopupBox_HeroStageUpSuccess_UGUI`、`HeroNet`）中未见 `OneKeyStarUp` 调用；`Menu_HeroListN` 的 `m_BtnStar`/`m_BtnStarTips` → `OnClickStarBtn` 打开的是 `Menu_HeroUpStarN`（进阶面板），该面板按钮为 `m_BtnReturn`/`m_BtnUpgrade`(进阶)/`m_BtnDetails`/`m_BtnGoto`/`m_BtnChipFrom` 等，无“一键升星/升红”按钮。→ **490 实机入口未定位，仍仅单测**。
- 升红 1031：`HeroNet.Req_HeroSurmount_A2S`（L221-228）存在；本次已加载界面未出现升红入口。→ **1031 未实机（仅单测）**。
- 合成 244：未实机（仅单测）。
- 结论：D13 仍 ⚠️（升星面板/单步进阶 246 已实机；一键升星/升红/合成 UI 未通）。

## 4. 截图

- 279 `r972`：进阶面板（腓力四世 3→4，属性点 +20，信物 2/2）。
- 280 `r973`：进阶成功弹窗（属性点 +0、战力 7070）。
- 281 `r974`：继续后进阶面板（五阶选中，提示“请先进阶到四阶”）。
