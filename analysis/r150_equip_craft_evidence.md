# Round 150（2026-12-29）：D16 锻造工艺实机——锻造五次（x5）/快速锻造/自动分解稀有碎片（492 recruitType=2、field13、field11；材料 50；5 件装备入包）

## 0. 结论

- **「锻造工艺」三项在装备锻造 UI 实机确认可勾选**（r2359/r2383）：`快速锻造`、`自动分解稀有碎片`（打开/结果界面文案为「自动分解蓝色精粹」`自动分解蓝色精粹`）、`锻造五次`。
- **实抓 492 工艺编码**（r2388/r2389、14:53:33、14:56:01、14:58:09 均 33 字节）：
  `08914e18144004680158013800100262100a06101908c8c3010a06101908c7c301`
  = `{1:10001(池), 3:20(poolType), 8:4(payMode), 13:1(快速锻造 isFastWeaponRecruit), 11:1(自动分解稀有碎片 ifAutomaticDecompositionByWeaponPoolBlueCard), 7:0(isFree), 2:2(recruitType=锻造五次), 12:weaponCostInfo=[{25032 白云母:25},{25031 秘银:25}]}`。
  - 对比单次锻造 492（R149）：`{2:1, 12:[{25032:5},{25031:5}], 13:0, 11:0}`；即 **`field2 recruitType=2` = 锻造五次、`field13=1` = 快速锻造、`field11=1` = 自动分解稀有碎片**，材料总数 10→50（5×10）。
  - UI 联动：勾选「锻造五次」→ 材料需求 **0/10 → 0/50**（r2386）；「快速填充」自动 **25+25=50/50**（r2388）；中间按钮变 **「锻造五次」**；顶部材料 60/60 → 35/35 → 10/10。
- **服务端 R150 实现**（`server/equip_forge.py`）：x5 时 `recruitType=2→count 5`（`3→10` 预留；其余 1）；总材料 = 池 f76.total(10)×count、单种上限 ×count；一次 492 扣一次 `weaponCostInfo` 总和、逐件独立从官方 f78 六件随机生成 count 个装备实例（uniqueId 连续递增）；`weaponRecruit.recruitCnt/totalWeaponRecruitCnt/weaponRecruitGiftCount` 按 count 累加；`isFastWeaponRecruit`/`ifAutomaticDecompositionByWeaponPoolBlueCard` 解析并记入日志。
- **实机验证（x5，快速+自动分解全开）**：
  1. 修复前：14:53:33 492 → `EquipForge rejected ... MATERIAL_TOTAL_MISMATCH`，客户端弹 `protoId: 492 errorCode: 1`「确定」弹窗（r2389；通用确认坐标 (958,790)）。
  2. 修复后 14:56:01：`EquipForge pool=10001(善工利器) x5 fast=True autoDecomp=True spent={25032:25,25031:25} -> arms=[4:200055,5:200055,6:200052,7:200051,8:200051] names=['徐氏残虹','徐氏残虹','凌天凤冠','太阿剑','太阿剑'] totalWeaponRecruitCnt=5 giftCount=5`；材料 60→35。
  3. 14:58:09 第二次 x5：`arms=[9:200050,10:200050,11:200056,12:200052,13:200051] names=['百里剑','百里剑','丈八蛇矛辟岳','凌天凤冠','太阿剑'] totalWeaponRecruitCnt=10`；材料 35→10。
  4. 存档核对：`hero_arms` 13 件（1–3 为测试注入；4–13 为两次 x5 实机锻造），`weaponRecruit={'10001':{'recruitCnt':10}}`、`totalWeaponRecruitCnt=10`、`weaponRecruitGiftCount=10`、材料 10/10。
  5. 冷启动（15:00:11 登录）后进入铁匠铺「装备列表」：**六件装备（百里剑/太阿剑/凌天凤冠/六韬讲义/徐氏残虹/丈八蛇矛辟岳）全部显示已拥有**（r2405），x5 锻造的 5+5 件入包并持久化。
- **新界面（部分）**：x5 + 快速锻造时客户端打开 **`Menu_EquipageMakeResult`（锻造结果）**（14:56:07 日志；r2394/r2395/r2396），但结果卡片区为**模糊空白**、无任何装备卡片。尝试把装备 `confId` 放进 493 `field1 items` 后，客户端报 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation: attempt to index a nil value (local 'itemConf')`（200050+ 不在 `ItemConfData`）→ 已回退 493 为最小形状（仅 field10 payMode=4）；**结果卡片载荷口径未还原 ⚠️**，装备本体仍以 552 `heroArmsInfo(190)` 入包（装备列表可验证）。

## 1. 装备穿戴入口勘查（未打通，如实）

- `Menu_EquipageDetails`（装备列表→详情，r2373）：左侧「精炼 / 符文石」，右下「雕纹」，左下 重置/拓印/图鉴/兵种适配 + 「属性总览」，右上「专属效果 >」；**无装备/穿戴按钮**。
- 英雄页（r2375，`Menu_HeroListN`，曹操 30 级）：右上两枚菱形为兵种专精（剑士/弓兵，点开为兵种专精说明），底部为技能槽（第 4 个锁图标点开 `PopupBox_ItemGetWay`）；**无装备槽/装备按钮**。
- 部队编辑（r2378，`Menu_ArmyMarch`）：顶部 荣耀播报/属性详情/技能设置；英雄卡仅兵种/移除；**无装备槽**。
- APK 资源存在 `menu_selectheroequip_ugui.prefab.k`（节点 `m_Equip`、`m_PicHeroHead`、`ListBox`、`PanTogC`）+ `listitem_selectheroequip*`，说明有「选择英雄装备」弹窗，但其触发入口未定位 → **2966 `HeroEquipEquipmemt` / 2968 `HeroUnloadEquipmemt` 未实机抓包、未实现**（相关 schema：2966/2968 `{1:heroId,2:equipmemtId}`；`proto_HeroEquipment{1:uniqueId,2:confId,3:level,4:lvUpfailTimes,5:equipHero,6:property}`；`proto_Hero` 55 `equipmentId` / 57 `equipmentDetail`）。

## 2. 服务端与单测

- `server/equip_forge.py`：
  - `recruit_type = field2` → count（5/10/1）；`is_fast = field13`；`auto_decompose = field11`。
  - 校验：材料只允许池 f76 材料；`total == pool.total*count`；`maxPerMat*count`；库存足够；错误不扣材料、不改存档。
  - 生成 count 个 `{"uniqueId","confId","equippedHeroId":0,"createdAt"}`；一次返回 `arms`/`new_arm`/`arm_names`/`count`/`is_fast`/`auto_decompose`。
  - 493 = 最小形状（field10 payMode）；R150 尝试 items/debugInfo 驱动结果卡片失败已回退（见 §0）。
  - `自动分解稀有碎片/蓝色精粹`：当前常态池 f78 六件全为 q4（非稀有蓝），无分解返还 ⚠️。
- `server/game_logic.py`：`EquipForge pool=... x5 fast=True autoDecomp=True spent={...} -> arms=[uid:confId,...] names=[...] totalWeaponRecruitCnt=... giftCount=...` 日志；493 note 带 xN 与 confs。
- `server/tests/test_protocol.py`：新增 `Round150EquipForgeCraftTests` 2 项：
  1. `test_forge_five_times_with_craft_flags_round150`：items 60/60、492(rt=2, fast=1, autoDecomp=1, cost 25+25) → [493,552]；剩 35/35；5 件 uniqueId 1..5、confId∈六件；552 190 五条、44=5、45=5、48=5；存盘重读 5 件。
  2. `test_forge_five_times_rejects_and_single_still_works_round150`：x5 总数 30→MATERIAL_TOTAL_MISMATCH 不扣；x5 总数 50 但库存不足→ITEM_NOT_ENOUGH 不扣；单次 10002 10 材料仍正常；rt=3 → 10 件/100 材料预留。
- 全量：**Ran 186 tests … OK**（184→186）；`run-tests.cmd` All tests passed。

## 3. 边界 / 未完成（如实）

- 锻造结果卡片空白（`Menu_EquipageMakeResult`），载荷口径未还原；快速锻造勾选后不走 12s 打铁过场，直接进结果界面；未勾选快速锻造的 x5 未单独实机（时间盒）。
- 自动分解蓝色精粹：未产生精粹/碎片返还（当前池无蓝装）。
- 锻造工艺解锁条件（WeaponRecruitRewardData：打铁学徒 II=5 次解锁五次锻造、III=10 次解锁快速锻造）未做等级校验——客户端进度 0 也能勾选，服务端按可用来者不拒（自建放宽 ⚠️）。
- 打铁学徒礼盒 0/20 界面仍未观察到变化（552 44/45/48 已发并持久化；gift=total%20）。
- 限时池 10003–10019 仍拒绝（f78 空/AOEPBIN）；装备穿戴 2966/2968、精炼、符文石合成、重置、分解、拓印、雕纹、装备碎片、神兵、坐骑、皮肤、觉醒、将印未实现。
- 客户端在 493 itemConf nil 报错后卡在打铁动画场景（`WeaponSceneCtrl`），冷启动恢复；回退 493 后不再触发。
- 测试注入：`hero_arms` 1–3 + `25031/25032=60`；收尾已恢复 `analysis/_save_before_r150_equip.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36、无 25031/25032；`wish_season.json=10087`）。注：恢复后重连时已打开的装备列表仍显示旧缓存（r2406），冷启动/重开才刷新；r2408 为主城干净态（金币 1,000,013,746）。
- logcat 环形缓冲被 1879/性能日志冲刷，R150 客户端关键行仅保留 15:02 之后 7 行（`r150_equip_craft_live_logcat.txt`），其余以服务端日志（23 行）+ 截图 + 当时观察为准。

## 4. 证据

- 截图：`docs/screenshots/` **681–693**（13 张）：
  681 装备详情 Menu_EquipageDetails（r2373）、682 英雄页无装备槽（r2375）、683 部队编辑无装备槽（r2378）、684 锻造工艺三项弹窗（r2383）、685 自动分解稀有碎片勾选（r2384）、686 三工艺全勾+材料需求 0/50（r2386）、687 材料 60/60+三勾选（r2387）、688 快速填充 25+25=50/50+按钮「锻造五次」（r2388）、689 修复前 x5 错误弹窗（r2389）、690 x5 就绪 50/50（r2393）、691 锻造结果空白卡（r2395）、692 x5 锻造后装备列表六件全已拥有（r2405）、693 干净态主城（r2408）。
- 日志：`analysis/r150_equip_craft_live_log.txt`（23 行：492 请求体、EquipForge x5 成功/拒绝、493、552 等）、`analysis/r150_equip_craft_live_logcat.txt`（7 行：15:02 铁匠铺/装备列表/552/3D 模型回调栈）。
- 数据/脚本：`server/equip_forge.py`、`analysis/r150_update_docs.py`；干净备份 `analysis/_save_before_r150_equip.json`（仅本地）。

## 5. 下一批

D16 续：锻造结果卡片（尝试 493 debugInfo/其他字段或内存常量还原）、装备穿戴入口（Menu_SelectHeroEquip 触发，2966/2968）、精炼/符文石合成/重置/分解、限时池装备集、打铁学徒礼盒/等级校验；→ 奖池推荐/复刻日历 → D17 剩余（1948/2936/1219/1905/1346/5999）→ D13 1031/244/490 入口 → D15 后续。
