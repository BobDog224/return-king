# E4b 招募自动分解（492 field4/5 → 493 autoCost/decomposeNum/newDecomposeItems）实现与实机证据（Round 107）

> 结论：**E4b 功能实机 ✅**（铜币自动分解 / 帝国币自动分解 / 关闭自动分解入包 / 重登保持）；
> **官方对照 ⚠️**（官方 `SacredObjectTransferSkillPointConfData` 为 AOEPBIN 不可读，技能点沿用 R104
> UI 还原值 `5*2^(q-1)` 与帝国币 ×2，属自建规则）。E4：E4a（R104 1211/1212 实机 ✅）+ E4b（R107 实机 ✅）；
> `DecomposeHeroSkill 1022/1023` 手动分解、自动进阶（`isBlue/PurpleAutoStageUp`）仍未做。

## 1. 协议与客户端读取规则（mem21，base 0x25462000000）

### 1.1 492 请求（RecruitHero_C2S）

- 抓包（19:14:09 池 600 单抽，自动分解默认开启）body 29 字节：
  `08d804 4001 2001 2a0408021002 2a0408031002 1001 4800 1804 5000 3800`
  → field1=600；**field4 ifAutomaticDecomposition=1**；**field5 repeated
  `RecruitHeroAutomaticDecomposition{1: quality, 2: coinType}` = [{2,2},{3,2}]**（二星/三星，CT_Copper=2）；
  field2=1（单抽）、field3=4、field7=0、field8=1、field9=0、field10=0。
- 关闭自动分解后（19:21:18）body 17 字节：`2000 5000 3800 1804 1001 08d804 4001 4800`
  → **field4=0、无 field5**。
- 设置改为“二星帝国币、三星铜币”后（19:20:31）body 29 字节：
  `2001 5000 2a040802100f 2a0408031002 3800 1804 1001 08d804 4001 4800`
  → **field5 = [{1:2, 2:15(CT_Silver)}, {1:3, 2:2(CT_Copper)}]**。

### 1.2 493 响应（RecruitHero_S2C）被客户端如何读取

- `PopupBox_HeroLotteryShowReward.lua` `RefreshUI`（0x254689c5600 L726-858）：
  - `m_LabNumSkill:SetTextContent(tostring(math.floor(netInfo.gainedSkillPoint or 0)))`
    → 左上「获得技能点」直接读 **field3 gainedSkillPoint**（本实现为 **卡池固定技能点 + 自动分解技能点** 总量）；
  - 遍历 `netInfo.autoCost` pairs：`CT_Copper` → 计入 `m_LabNumCoin`（铜币）；`CT_Silver` → 计入
    `m_LabNumCoin2`（帝国币）；两个标签 `tostring(sum)` → 即「分解消耗」行（field4 `RecruitHeroAutoDisCost{1:coinType,2:costNumber}`）；
  - `m_PanCoin1/m_PanCoin2` 显隐由 `GetHeroLotterDecompositionSetting()`（客户端领主设置）决定，
    不由 `autoCost` 决定；两项都不勾选时 `m_LabHintGroup` 显示 → 结果页显示 **“未设置自动分解”**（图 360）。
- `ListItem_HeroLotteryShowRewardCell.lua` `InitSkill`（0x254689c9a00 L92-178）：
  - 遍历 `netInfo.newDecomposeItems`（field13 `DecomposeItemInfo{1:index,2:itemId}`）：
    若 `itemId == skillId` 且 `index == 单元格序号-1`（0 基）→ `m_PicResolve:SetVisible(true)`，
    卡片中央显示 **“已分解”** 印章；卡片本身仍来自 `items`（因此被分解卡仍应保留在 493 field1）。
  - 实机单抽 `newDecomposeItems=[{1:0,2:20054}]` → 已分解印章正确落在一星/第一张卡上（图 356/357/359）。

### 1.3 自动分解设置（领主设置）链路

- `HeroLotteryMgr.SetHeroLotterDecompositionSetting`（0x25464dfe880 L1175-1202）：
  - `LST_LotteryDecomposition1`（二星技能）与 `LST_LotteryDecomposition2`（三星技能）：
    **1 = CT_Copper、2 = CT_Silver、0 = 未设置**；`LST_LotteryAutoLvStage3/4`（128/129）为 0/1 开关。
  - 通过 `502 LordSettingInfoSet_C2S {1:key,2:value}` 下发；读取路径 `GetSettingValue` → `userAttr.settingInfo(45).settings`。
  - 实机 502：`084e1002`（78=2 二星帝国币）、`084f1001`（79=1 三星铜币）、`0880011000`（128=0）、`0881011000`（129=0）。
- `HeroLotteryNet` `Req_RecruitHero`（0x25464dfed80 L7-73）用
  `GetHeroLotterDecompositionSettingByType(poolType)` 生成 492 field5，`ifAutomaticDecomposition` 为是否有勾选。
- **R107 发现并修复的服务器缺口**：此前 `502` 走 generic-empty `503`（空 body、不入档、552 无 settingInfo），
  导致勾选只停留在下拉视觉层，492 仍发送默认铜币。补 `502→503 echo + 552 userAttr.settingInfo(45)` 后，
  勾选即时生效且跨重登保持（r1432/r1438）。

## 2. 数值来源

- **每张货币消耗（官方配置）**：`MiscConf.pbin` 行 1 field11 = `heroConf`（`ResMisc.pb` 中 `HeroConf` 的
  field10 `heroRecruitAutoCopperCost` / field11 `heroRecruitAutoSilverCost`）→ **50 铜币 / 5 帝国币**。
- 实机 UI 印证（图 355/r1412）：下拉「二星技能 / 三星技能：每张消耗 铜币 x50 / 帝国币 x5（双倍获取）」；
  勾选二星帝国币时确认弹窗（图 358/r1423）：“本次招募将自动分解2星技能卡，每张技能卡的自动分解将消耗
  [帝国币图标] x5 是否继续”。
- **技能点收益（自建还原）**：官方 `SacredObjectTransferSkillPointConfData.pbin` 为 AOEPBIN 不可读；
  沿用 R104 由 UI 读数还原的公式 `5*2^(q-1)`：q2=10、q3=20、q4=40、q5=80；**帝国币分解 ×2**（q2=20、q3=40）。
  与 `sacred_skill_point_value` 共用同一函数（`player_data.sacred_skill_point_value`）。
- 技能卡品质：`ItemConfData` type=70（IT_HeroSkillItem），id=20000+(skillId-200000)，field17=品质；
  共 **85** 张：q2×6（20054-20059）、q3×6（20048-20053）、q4×25、q5×48 →
  `hero_collect_data.SKILL_ITEM_QUALITY`（新增，Round 107）。

## 3. 服务端实现

- `server/hero_collect_data.py`：新增 `SKILL_ITEM_QUALITY`（85 条，ItemConfData type70→field17）。
- `server/hero_recruit.py`：
  - `AUTO_DECOMPOSE_COPPER_COST`=50、`AUTO_DECOMPOSE_SILVER_COST`=5、
    `AUTO_DECOMPOSE_SKILL_POINTS`={1:5,2:10,3:20,4:40,5:80}；
  - `parse_auto_decompose(fields)`：field4 为真才解析 field5 → `{quality: coinType}`；
  - `apply_auto_decompose(p, pulls, auto_map)`：
    - 英雄卡（1000+heroId）不重复入包（已由 `_apply_hero_card` 入英雄/转信物）；
    - 其它抽到的信物（19000+/22000+）与未分解技能卡（2000n）**`add_item` 入包**；
    - 技能卡品质在 auto_map 且货币足够 → 每张扣 50 铜币（`player_data._spend_copper`，同步资源 #7）
      或 5 帝国币（`p.coins['15']`），技能点 += `sacred_skill_point_value(q, coinType)`，卡片不入包；
    - **货币不足（自建行为）**：该张不分解、按普通技能卡入包（不扣费、不给分解点）；
  - `recruit_hero`：在招募扣费后结算 `apply_auto_decompose`；`gainedSkillPoint` = 卡池固定技能点 + `gain`；
  - 493 新字段：`field4 autoCost`（按币种汇总）、`field5 decomposeNum`、`field13 newDecomposeItems`
    （0 基序号 + itemId，用于“已分解”印章）；`field1 items` 仍保留被分解卡用于展示。
  - 返回/日志新增 `autoDecompose / autoCost / decomposeNum / autoSkillPoint`。
- `server/player_data.py`：`Player.lord_settings` 字段；`_setting_info(p)`；`build_user_attr` 在非空时
  追加 `userAttr field45 settingInfo{1: repeated {1:id,2:value}}`。
- `server/game_logic.py`：新增 `t == 502` 处理（存 `lord_settings` → `503` echo `{1:key,2:value}` + `552`）；
  RecruitHero 日志扩展自动分解统计。

## 4. 单测（137 项）

- 新增 `test_recruit_auto_decompose_492_493`：
  - 铜币 q2（20057）：`gainedSkillPoint=20`（10+10）、`autoCost=[(2,50)]`、`decomposeNum=1`、
    `newDecomposeItems=[(0,20057)]`、铜币 -50、资源 #7 同步 -50、技能点 +20、20057 不入包、items 仍含 20057；
  - 铜币 q3（20048）：`gainedSkillPoint=30`（10+20）、铜币 -50、20048 不入包；
  - 帝国币 q2：`autoCost=[(15,5)]`、`gainedSkillPoint=30`（10+20）、帝国币 -5、铜币不动；
  - 设置不匹配（只勾 3 星抽到 2 星）、field4=0：不分解、卡片入包、`gainedSkillPoint=10`；
  - 铜币不足（10）：不分解、卡片入包、不扣费/不给分解点；
  - 抽到信物（19014、22065×2）入包；存档保持。
- 新增 `test_lord_setting_502_503_persists_and_user_attr_setting_info`：502→[503 echo,552]；
  settingInfo(45)={78:2,79:1}；重登 552 仍带；存档/重载保持。
- 调整 `test_hero_recruit_and_growth`：因抽到的信物现在真实入包、5 连随机可能抽到 19016/19004 信物，
  在 490/1031 前把 `p.items["19016"]=2`、`p.items["19004"]=1` 固定为精确值（保留“消耗 2/1 枚”的断言）。
- `python -m unittest discover -s server\tests` → **Ran 137 tests … OK**（连跑 6 次均 OK）。

## 5. 实机验证（2026-12-28）

服务端：19:12:24 重启（E4b 代码），19:18:56 再次重启（含 502 设置持久化）。客户端冷启动：19:13:23（pid 48050）、
19:19:5x（pid 49142）、19:22:27（pid 49818）。

| 时间 | 操作 | 结果 / 证据 |
| --- | --- | --- |
| 19:13:43 | 池 600 打开自动分解下拉 | 默认 二星/三星 铜币 x50 已勾选、帝国币 x5 未勾选；图 **355/r1412** |
| 19:14:09 | 单抽（默认设置） | 抽到 19003 信物；492 field4=1、field5={2,2},{3,2}；493 `gainedSkillPoint=10`、无 autoCost；结果页 分解消耗 0 / 获得技能点 10（r1414）；**19003 入包**（存档 `19003:1`） |
| 19:14:21 | 单抽 | 20058（q2 技能卡）→ `autoDecompose=[20058] autoCost={2:50} decomposeNum=1 autoSkillPoint+10`；`skillPoint+20` |
| 19:14:30 | 再抽 | 20059（q2 铁壁）→ 同上；493 hex `…1814 220408021032 2801 5001 6a06080010db9c01`；结果页 **分解消耗 铜币 50 / 获得技能点 20**、卡片盖 **已分解**（图 **356/r1415**）；存档 技能点 470、铜币 297662→（两抽各 -50） |
| 19:14:42 | 第 5 抽保底 | 新英雄 半月(52)，`skillPoint+10`；视频/NewHero 跳过流程（r1416–r1418） |
| 19:15:15 | 单抽 | 20048（q3 冲击）→ `autoCost={2:50} decomposeNum=1 autoSkillPoint+20`、`skillPoint+30`；493 hex `…181e 220408021032 2801 5001 6a06080010d09c01`；结果页 **分解消耗 铜币 50 / 获得技能点 30**、**已分解**（图 **357/r1419**）；存档 技能点 510、铜币 297612、20048 未入包 |
| 19:15:43 | 下拉改 二星帝国币（未含 502 支持） | 502 仅得 generic-empty 503 → 设置未持久化；19:16:13 抽卡 492 仍发铜币（`autoCost={2:50}`）→ 定位到 502/552 缺口 |
| 19:18:56→19:19:55 | 重启服务端（含 502 支持）+ 客户端冷启动 | 池 600 下拉默认 铜币（r1430） |
| 19:20:20–21 | 勾选 二星帝国币 → 确定 | 502：78=2、79=1、128=0、129=0；503 echo + 552；日志 `LordSettingInfoSet key=78 value=2 → {'78':2,'79':1,'128':0,'129':0}`；下拉 二星帝国币 已勾、三星铜币 已勾（图 **359 前** r1432）；确认弹窗“2星技能卡 … 帝国币 x5”（图 **358/r1423**） |
| 19:20:31 | 单抽 | 20054（q2 激怒）；492 `field5=[{2,15},{3,2}]`；`autoDecompose=[20054] autoCost={15:5} decomposeNum=1 autoSkillPoint+20`、`skillPoint+30`；493 hex `…181e 2204080f1005 2801 5001 6a06080010d69c01`；结果页 **分解消耗 帝国币 5 + 铜币 0 / 获得技能点 30**、**已分解**（图 **359/r1433**）；顶栏 帝国币 1000002089→**1000002084**；存档 技能点 560、铜币 297562（不变）、20054 未入包 |
| 19:20:53 / 19:21:10 | 取消二星帝国币、取消三星铜币 | 502：78=0、79=0；下拉标题 **自动分解(未设置)**（r1436） |
| 19:21:18 | 单抽（未设置） | 20059（q2 铁壁）；492 `field4=0`、无 field5；`autoDecompose=[] autoCost={} decomposeNum=0`；493 `…180a 5001`；结果页 **分解消耗 未设置自动分解 / 获得技能点 10**、卡片无“已分解”（图 **360/r1437**）；存档 技能点 570、铜币 297562、帝国币 1000002084 不变、**20059:1 入包** |
| 19:22:27 | 客户端冷重启重登 | 招募页顶栏 帝国币 **1000002084**、9997 券、29.7万铜币；池 600 下拉仍 **自动分解(未设置)**、四项全未勾（图 **361/r1438**）→ 设置持久化 |
| 19:23:57 | 误触单抽（pity 保底） | 新英雄 5，`skillPoint+10`；最终存档 技能点 **580** |
| 19:23:41 | 主城→背包 | 背包可见绿色技能卡 **铁壁 ×1**（20059，未分解入包；图 **362/r1443**） |

最终存档（`server/data/players/player-7116277387.json`）：
`skill_points=580`、`coins['2']=297562`、`coins['15']=1000002084`、
`lord_settings={'78':0,'79':0,'128':0,'129':0}`、`items` 含 `20059:1`、`19003:1`；
被分解的 20048 / 20054 / 20056 / 20058 **均不在背包**。

## 6. 自建规则与残留缺口

- 技能点收益 `5*2^(q-1)` 与帝国币 ×2 为自建还原（官方 SacredObjectTransferSkillPointConfData 为 AOEPBIN）；
  q4/q5 的自动分解未实机（下拉只提供 2/3 星），但代码按同公式支持。
- 自动进阶（`isBlueAutoStageUp`/`isPurpleAutoStageUp`，492 field9/10）未实现（本轮实机均为 OFF）。
- `DecomposeHeroSkill 1022/1023` 手动分解未做（E4 行保留说明）。
- 铜币不足时的行为（该张不分解、卡片入包、不扣费/不给分解点）为自建规则，仅单测未实机（铜币 29.7 万）。
- 连续招募（D10 `continueRecruitNum`）的“铜币不足自动停止招募”未实现；当前连续抽按单张结算自动分解。
- 493 `decomposeItems(7)` / `extraItems(11)` 未使用；`newDecomposeItems.index` 仅实机验证单抽 0 基；
  多张卡（10 连）时按被分解卡出现顺序 0 基填写，未实机逐卡核对。
- D10 仍 ⚠️（自动分解已完成，连续招募/心愿/奖池推荐仍缺）；E4 口径：**E4a ✅ + E4b 功能实机 ✅ / 官方对照 ⚠️**。
