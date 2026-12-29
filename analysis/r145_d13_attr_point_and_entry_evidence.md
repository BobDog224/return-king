# Round 145（2026-12-29）：D13 悬项——升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果）

## 0. 结论

- **属性点 +0/+20 悬项：已解决（实机 ✅ / 官方对照 ⚠️）**。官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读，但由客户端运行时读数可闭合：`StarConfig.giveAttrPoint` **仅 4★ = 20，其余 0**（目标 4★ 预览“属性点 +20”r2169；目标 5★ 预览“+0”r2173/R87；成功弹窗在 R88 修复 `[552,247]` 顺序后读当前新阶：3★→4★ 显示 **+20**（r2170）、4★→5★ 显示 **+0**（r2174））。服务端 R145 起在升到 4★ 时向英雄 `attr_point`（自由属性点）+20，覆盖 246 / 490 / 4739 / 1031 全部路径；2★→3★、4★→5★ 不发。
- **实机**：艳后 3★（属性点 10，图 588）→ 进阶 4★（`246 body=4 08041004`，日志 `attrPointGain=20 attrPoint=30`，弹窗“艳后属性点 +20”、战力 3570→3710，图 590）→ 加点面板 **剩余可分配点数 30**（图 592）→ 4★→5★（`246 body=4 08041005`，`attrPointGain=0 attrPoint=30`，弹窗“+0”、战力 3850，图 594）→ 加点仍 **30**（图 595）→ 重登（552 11,088B；hero4 field22 `attrPoint=30`）后加点 30 保持（图 596）→ 恢复干净档（艳后 3★ 属性点 10；图 597）。
- **1031/244 入口复核：仍为负结果（更新证据）**。当前客户端可见 UI 无 1031（HeroSurmount/升红）与 244（ComposeHero/英雄卡合成）入口；HeroNet 仅定义包装方法、无已加载调用方；无 Surmount 配置表、无“升红”文案。1031/244/490 继续仅单测（服务端保留），**D13 仍 ⚠️**。
- 单测 **175 → 176 项 OK**：新增 `Round145StarAttrPointTests.test_star_up_attr_point_round145`；旧断言/属性测试全部保持通过。

## 1. “属性点 +0/+20” 成因链（最终版）

| 时点 | 现象 | 原因 |
|---|---|---|
| R86（2026-12-28） | 腓力四世 3★→4★：预览“属性点 +20”，成功弹窗“属性点 +0” | 当时 246 回包顺序 `[247,552]`：247 回调时 552 未落地，客户端 `PopupBox_HeroStageUpSuccess_UGUI.RefreshUI` 的 `_starClassLvOld` 仍为旧阶 3 → `giveAttrPoint[3]=0`；预览取目标阶 4 → 20 |
| R87 | 满星曹操（5★）面板“曹操属性点 +0”；曹操 4★→5★ 弹窗曾“+20” | 目标阶 5 → `giveAttrPoint[5]=0`；弹窗取旧阶 4 → 20 |
| R88 修复 | 246 成功回包改为 `[552,247]`（先推 RootAttrNtf 再回 247） | 弹窗读取时英雄已是新阶：3★→4★ 旧阶参数=4 → **+20**；4★→5★ =5 → **+0** |
| R145 实机 | 3★→4★ 弹窗 **+20**（r2170）；4★→5★ 弹窗 **+0**（r2174）；预览 4★=+20（r2169）、5★=+0（r2173） | 与 `giveAttrPoint` 完全一致；**+0/+20 不是服务端字段缺失**，但服务端此前从未发放 `giveAttrPoint` 属性点 → 本轮补齐 |

**结论**：`giveAttrPoint` = {4★: 20, 其它: 0}（目标阶口径；2★/3★ 未观察到 +值 → 0，5★=0）。R88 后客户端弹窗/预览均显示新阶值，`+0` 差异已消失；R145 服务端按此在升到 4★ 时发放 +20 自由属性点。

> 官方 `HeroStarConfigData.pbin`（APK `assets/res/main/protobuf/cfg/pbin/HeroStarConfigData.pbin` / `analysis/base1004/HeroStarConfigData.pbin`）为 **AOEPBIN** 加密，`pbin_rows` 解码 0 行；无法静态直读 `giveAttrPoint`。以上数值由客户端运行时 UI 读数（star panel / 成功弹窗，图 584–595）还原，**官方对照 ⚠️**（无官方升星抓包可对照）。

## 2. 服务端改动

- `server/player_data.py`：
  - 新增 `HERO_STAR_ATTR_POINTS: dict[int,int] = {4: 20}`（注释含证据链）；
  - 新增 `_grant_star_attr_points(hero, aim_star)`：`gain=HERO_STAR_ATTR_POINTS[aim]`；`hero["attr_point"] += gain`、`hero["attr_point_from_star"] += gain`（R145 新增存档字段，仅记录来源）；
  - `star_up_hero`（246 入口）在 `star_level=aim` 后调用，`info` 追加 `attrPointGain`、`attrPoint`；
  - `surmount_hero`（1031 入口）在 `star_level=cur+1` 后调用，`info` 同样追加；
  - `one_key_star_up`（490）与 `one_click_level_up`（4739）逐级复用 `star_up_hero` → 自动生效（R145 测试覆盖）。
- `server/game_logic.py`：246 日志追加 `attrPointGain=%d attrPoint=%d`；490/1031/4739 日志打印 info（已含 `attrPointGain/attrPoint`）。
- 未改：初始/旧档 4★+ 英雄不追溯（默认初始孙武5★ attr20、曹操4★ attr20、腓力四世3★ attr10、艳后2★ attr10 保持等级池值；`test_hero_attr_points` 期望 [20,20,10,10] 不变）。`attr_point_from_star` 仅新升 4★ 后出现。

## 3. 单测（175→176）

`Round145StarAttrPointTests.test_star_up_attr_point_round145`：
- A) 246 腓力四世 3★→4★：`[552,247]`；`attr_point` 10→30、`attr_point_from_star=20`、`hero_attr_pool=30`；存档保持；再 4★→5★（注入 19016×2）`attr_point` 仍 30。
- B) 246 艳后 2★→3★：attr 10 不变（无 `attr_point_from_star`）；再 3★→4★（注入 19004×2）→ 30。
- C) 1031 HeroSurmount 3★→4★：`[1032,552]`；attr 30、from_star 20。
- D) 490 HeroOneKeyStarUp 3★→4★（材料不足停在 4★）：`[491,552]`；attr 30。
- E) 4739 OneClickLevelUp 3★→4★：`[552,4740]`；attr 30、from_star 20；失败预校验（艳后 2★→4★ 缺 19004×2）`SACRED_NOT_ENOUGH`、星级/attr/道具均不变。
- F) 直接调用 info：`star_up_hero` 3→4 `attrPointGain=20 attrPoint=30`、4→5 `(0,30)`；`surmount_hero` `(20,30)`；`one_key_star_up` steps[0] `attrPointGain=20`、star=4；初始 5★/4★ 不追溯。
- 全量 `python -m unittest discover -s server\tests` → **Ran 176 tests OK**（旧测试全部通过）。

## 4. 实机（2026-12-29 12:36–12:43；`analysis/r145_attr_point_live_log.txt` 14 行）

前置：干净档 `_save_before_r145_attr.json`（15 英雄/22 道具；艳后 3★ Lv10 attr_point 10；无 19004）→ 注入 `items["19004"]=4`（**注入态**，艳后信物 3★→4★ 需 2、4★→5★ 需 2）→ 12:39:55 重启重登（552 11,086B）。

| 时间 | 操作/抓包 | 结果 |
|---|---|---|
| 12:40:25 | 英雄列表选艳后 | 3★（3 红星+2 金星）、Lv10、战力 3570；武力 102 / 守备 112.2 / 谋略 91.8 / 摧城 51（图 587） |
| 12:40:32 | 点属性“+”→ `Menu_HeroPropertyUp_UGUI` | **剩余可分配点数 10**（图 588） |
| 12:40:45 | 点星级“+”→ `Menu_HeroUpStarN` | 四阶选中；进阶效果“艳后属性点 **+20**”；需求“艳后信物 4/2”（图 589） |
| 12:40:56 | 点「进阶」→ `246 body=4 08041004` | 日志 `HeroStarUp hero=4 star=3->4 item=19004 surmount=0 cost=2 used=[(19004, 2)] left=2 leftSurmount=0 attrPointGain=20 attrPoint=30`；`552`(11,096B) + `247`；弹窗「进阶成功」**艳后属性点 +20**、战力 **3710**（图 590）；回英雄面板 4★（图 591） |
| 12:41:28 | 点属性“+” | **剩余可分配点数 30**（10+20；武力 106 / 守备 116.6 / 谋略 95.4 / 摧城 53；图 592） |
| 12:41:42 | 再点星级“+” | 五阶选中；进阶效果“艳后属性点 **+0**”；需求“艳后信物 2/2”（图 593） |
| 12:41:51 | 点「进阶」→ `246 body=4 08041005` | 日志 `HeroStarUp hero=4 star=4->5 ... left=0 ... attrPointGain=0 attrPoint=30`；`552`(11,088B)+`247`；弹窗「进阶成功」**艳后属性点 +0**、战力 **3850**（图 594） |
| 12:42:10 | 点属性“+” | **剩余可分配点数 30**（未再增加；武力 110 / 守备 121 / 谋略 99 / 摧城 55；图 595） |
| 12:42:35 | 重启（同代码）重登 | 552 11,088B；hero4 `attrPoint(22)=30`；加点面板仍 **30**、战力 3850（图 596）；存档 `star_level=5, attr_point=30, attr_point_from_star=20, cost_sacred={19004:4}` |
| 12:43:15 | 恢复干净档（`_save_before_r145_attr.json`）重登 | 15 英雄/22 道具/无 19004；艳后 3★ attr_point 10、无 attr_point_from_star；加点面板 **剩余可分配点数 10**、战力 3570（图 597） |

**存档对账**：干净 → 实机后：艳后 `star_level 3→5`；`attr_point 10→30`（+20 仅 4★ 一次）；`attr_point_from_star=20`；`cost_sacred {19004:4}`；`items[19004] 无→无`（注入 4、消耗 4）；其它英雄/道具/货币不变；战力 3570→3710→3850（400/阶）。

## 5. 1031/244 入口复核（负结果，更新证据）

**协议/服务端**（已有，保留）：`HeroSurmount_C2S{1:heroId, 2:repeated ItemInfo{1:id,2:num}}→1032；ComposeHero_C2S{1:heroId}→245`；服务端 `surmount_hero`/`hero_recruit.compose_hero` 与单测保留。本轮 `surmount_hero` 已补 4★ 属性点 +20。

**本轮复核**（图 584–586 + 内存/配置）：
1. 5★ 曹操（满阶）→ 星级区/“满阶”→ `Menu_HeroUpStarN`（图 584/r2161）：五阶全金、“曹操属性点 **+0**”、底部仅「已进阶」；无升红/突破/一键升星/合成按钮。
2. 背包“全部”选英雄卡 **布狄卡卡 1011**（type=72，图 585/r2163）：右侧仅立绘+说明“获得后，将解锁英雄布狄卡…”，**无「使用」按钮**（未发 178/244）。
3. 背包“信物”页选 **芈月将印 27052**（type=206，图 586/r2165）：说明“芈月的将印，仅能用于英雄进阶。”，**无「使用」/进阶按钮**（仅技能类显示「转换技能点」）。
4. `mem23/arena.bin`（1GB 运行时镜像）扫描：`RequestComposeHero` 仅 1 处（`0x2e34688`，HeroNet 方法名表，邻 `RequestHeroUpStar/RequestOneClickLevelUp/...`）；`RequestHeroSurmount` 仅 1 处（`0x2e34808`，同表）；**无任何已加载脚本调用**。`Menu_HeroSurmountSuccess_UGUI` 仅 UIName/模块路径元数据（`0x540f18`/`0x5acd17`）；`Menu_HeroDetails` 仅 UIName 元数据（`0x526e48`）→ 两 UI 未加载。
5. APK `cfg` 下无 `*Surmount*` 配置表；TextClient 无“升红/超越”类按钮文案（仅 `Menu_HeroUpStarN_Detail`“有将印时优先使用将印…”/`Hero_Max_Star_Tip1` 等升星文案）。
6. 前轮已排除（R128）：背包全部/信物页英雄卡无使用/长按；英雄列表普通+卡片网格；未拥有英雄“+”提示“请先获得英雄”；5★+将印仍只有「已进阶」；长按进阶仍 246；传奇殿堂=PopupBox_AdvancedHeroPalace；筛选无合成/升红项。
7. 490（HeroOneKeyStarUp）：实际入口为 **4739 OneClickLevelUp**（R128 实机）；490 仅后台保留（R145 单测覆盖经 star_up_hero 的属性点）。

**结论**：当前客户端版本可见 UI 不暴露 1031/244/490 入口（协议/服务端/单测保留，不伪造入口）；**D13 仍 ⚠️**（1031/244/490 仅单测；属性点差异已解决；246/4739/1004 实机）。

## 6. 边界（如实）

- `StarConfig.giveAttrPoint` 非官方表直读（AOEPBIN），由客户端 UI 运行时读数还原（4★=20、2/3/5★=0）；无官方升星抓包 → **官方对照 ⚠️**。
- 旧档/默认初始 4★+ 英雄不追溯 +20（初始孙武5★/曹操4★/腓力四世3★/艳后2★ attr_point 保持等级池 [20,20,10,10]）；仅 R145 起的 4★ 升星发放。若未来取得官方初始存档/抓包可再评估迁移。
- `attr_point_from_star` 为本服新增来源记录字段（客户端不读，不影响 552/属性计算）。
- 无官方 1031/244 入口/抓包；服务端规则沿用 R127/R128 自建（将印/信物、英雄卡）仅单测。
- 注入 19004×4 为测试态（已恢复干净档）；4★→5★ 的 +0 与 3★→4★ 的 +20 均由实机弹窗/日志/加点面板/存档/552 对账。

## 7. 截图/日志/文件

- 图 584–586：1031/244 入口复核（5★曹操进阶面板无升红、布狄卡卡无使用、芈月将印无使用）。
- 图 587–597：属性点实机（3★前/加点10/四阶+20/弹窗+20/4★/加点30/五阶+0/弹窗+0/5★加点30/重登30/干净档10）。
- `analysis/r145_attr_point_live_log.txt`（14 行：Login/246×2/HeroStarUp×2/552）。
- `analysis/_save_before_r145_attr.json`（干净档）、`analysis/_save_after_r145_attr_live.json`（实机后）。
- 代码：`server/player_data.py`、`server/game_logic.py`、`server/tests/test_protocol.py`。
- 文档：清单 D13/§CS Round 145、README §116、update-record §141。

## 8. 下一批

D15/D16 天赋/装备（AOEPBIN 多，先勘查可做项：HeroTalentConfData/HeroTalentTraitConfData 是否可读与入口）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续（概率提升曲线/赛季跨赛季规则/330 与 539 实机）。
