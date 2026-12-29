# -*- coding: utf-8 -*-
"""Round 150 文档更新：D16 锻造工艺（锻造五次 x5 / 快速锻造 / 自动分解稀有碎片）实机+服务端；结果卡片/穿戴入口遗留。"""
from __future__ import annotations

import re

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 150（2026-12-29）**：**D16 锻造工艺实机（锻造五次 x5 / 快速锻造 / 自动分解稀有碎片）**——"
    "装备锻造「锻造工艺」三项实机可勾选：勾选「锻造五次」材料需求 **0/10→0/50**、快速填充 25+25=50/50、按钮「锻造五次」；"
    "实抓 492 `{1:10001,2:2(recruitType=锻造五次),3:20,8:4,13:1(快速锻造),11:1(自动分解稀有碎片),12:[{25032:25},{25031:25}]}`；"
    "服务端 `equip_forge` 支持 x5（count=5；x10 预留）/材料×5/逐件随机/进度累加：14:56:01 与 14:58:09 两次 x5 共 10 件入包（徐氏残虹×2/凌天凤冠/太阿剑×2/百里剑×2/丈八蛇矛辟岳/…），"
    "材料 60→35→10，`heroArmsInfo(190)` 13 件、`totalWeaponRecruitCnt=10`，冷启动后「装备列表」六件全已拥有（r2405）。"
    "**遗留 ⚠️**：x5+快速锻造打开的「锻造结果」`Menu_EquipageMakeResult` 卡片区模糊空白（尝试 493 items=confId 致 `WeaponSceneCtrl.PlayWeaponBuildDoneAnimation itemConf nil` 已回退）；"
    "装备穿戴入口未定位（装备详情/英雄页/部队编辑均无装备槽；APK 有 `menu_selectheroequip_ugui` 但触发未知）→ 2966/2968 未实机未实现；自动分解无蓝装可分解；锻造工艺等级校验未做；礼盒 0/20、限时池、精炼/符文石/重置/分解/神兵等未实现。"
    "D16 现状：R148 入口/资源/数据链路、R149 装备锻造+装备列表实机闭环、R150 锻造工艺 x5 实机；**D16 仍 ⚠️ 部分闭环**。单测 **184→186 OK**。"
    "**下一批：D16 续（结果卡片/穿戴入口 2966/2968/精炼/符文石/重置/分解/礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。**"
)

README_SEC = """
## 121. Round 150（2026-12-29）：D16 锻造工艺实机——锻造五次（x5）/快速锻造/自动分解稀有碎片（492 recruitType=2、field13、field11；材料 50；5 件装备入包，186 项测试）

- **目标**：续 R149 装备锻造闭环，落地「锻造工艺」弹窗三项（r2359/r2383 已见：快速锻造 / 自动分解稀有碎片 / 锻造五次）；并尝试推进装备穿戴入口。
- **工艺实机与 492 抓包**：
  - 勾选「锻造五次」→ 材料需求 **0/10 → 0/50**（r2386）；「快速填充」→ 25+25=**50/50**（r2388）；按钮变「锻造五次」；顶部材料 60/60→35/35→10/10。
  - 实抓 492（14:53:33、14:56:01、14:58:09，33 字节）`08914e18144004680158013800100262100a06101908c8c3010a06101908c7c301` = `{1:10001, 3:20, 8:4, 13:1(快速锻造), 11:1(自动分解稀有碎片), 7:0, 2:2(recruitType=锻造五次), 12:[{25032:25},{25031:25}]}`；单次锻造为 `{2:1,13:0,11:0,12:[25x? 5+5]}`。→ 三项工艺编码：`field2=2`（五次）/`field13=1`（快速）/`field11=1`（自动分解）。
- **服务端（`server/equip_forge.py`）**：`recruitType` 2→count 5（3→10 预留，其余 1）；总材料 = 池 f76.total(10)×count、单种上限 ×count；一次扣 `weaponCostInfo` 总和，逐件独立从官方 f78 六件等概率随机生成 count 个 `{uniqueId,confId,equippedHeroId:0}`；进度 `recruitCnt/totalWeaponRecruitCnt/giftCount` 按 count 累加；解析并记录 `isFastWeaponRecruit`/`ifAutomaticDecompositionByWeaponPoolBlueCard`；错误不扣不存（修复前 x5→`MATERIAL_TOTAL_MISMATCH`，客户端弹 `protoId: 492 errorCode: 1`，r2389）。
- **实机验证**：
  - 14:56:01 x5：`arms=[4:200055,5:200055,6:200052,7:200051,8:200051]` 徐氏残虹×2/凌天凤冠/太阿剑×2，材料 60→35，total=5；14:58:09 x5：`arms=[9:200050,10:200050,11:200056,12:200052,13:200051]` 百里剑×2/丈八蛇矛辟岳/凌天凤冠/太阿剑，材料 35→10，total=10；存档 13 件（1–3 测试注入）、`weaponRecruit={'10001':{'recruitCnt':10}}`、gift=10。
  - 15:00:11 冷启动重登 → 铁匠铺「装备列表」**六件全部已拥有**（r2405），x5 装备入包并持久化。
- **新界面与遗留 ⚠️**：x5+快速锻造时客户端打开 **`Menu_EquipageMakeResult`（锻造结果）**（14:56:07），但卡片区**模糊空白**（r2394/r2395/r2396）；尝试 493 `field1 items` 放装备 confId 触发 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation: attempt to index a nil value (local 'itemConf')`（200050+ 非 ItemConf 道具）→ 回退 493 为最小形状（field10 payMode）；结果卡片载荷口径未还原（装备本体仍走 552 `heroArmsInfo(190)`，装备列表可验证）。自动分解稀有碎片/蓝色精粹：常驻池 f78 全 q4（无稀有蓝装）→ 无分解返还。
- **装备穿戴入口勘查（未打通）**：装备详情 `Menu_EquipageDetails`（精炼/符文石/雕纹/属性总览/专属效果，无穿戴按钮，r2373）；英雄页（兵种专精+技能槽，无装备槽，r2375）；部队编辑 `Menu_ArmyMarch`（无装备槽，r2378）；APK 有 `menu_selectheroequip_ugui.prefab.k`（`m_Equip`/`m_PicHeroHead`/`ListBox`）但触发入口未定位 → **2966 HeroEquipEquipmemt / 2968 HeroUnloadEquipmemt 未实机、未实现**（schema 已记：2966/2968 `{1:heroId,2:equipmemtId}`、`proto_HeroEquipment{1:uniqueId,2:confId,3:level,4:lvUpfailTimes,5:equipHero,6:property}`、`proto_Hero` 55/57）。
- **单测（184→186 OK）**：`Round150EquipForgeCraftTests` 2 项（①x5+fast+autoDecomp 全开：扣 25+25、5 件 uniqueId 1..5、552 190 五条/44=5/45=5/48=5、存盘重读；②x5 总数不足/库存不足拒绝不扣、单次 10002 仍正常、rt=3→10 件预留）。`run-tests.cmd` All tests passed。
- **边界/诚实**：锻造工艺解锁等级（打铁学徒 II=5 次五次锻造、III=10 次快速锻造）未校验（客户端进度 0 可勾、服务端不拒 ⚠️）；礼盒 0/20 界面未变化（552 44/45/48 已发并持久化）；限时池 10003–10019 仍拒绝；精炼/符文石/重置/分解/拓印/雕纹/装备碎片/神兵/坐骑/皮肤/觉醒/将印未实现；客户端在 493 itemConf nil 报错后卡打铁场景，冷启动恢复，回退后不再触发。
- **存档**：测试注入 `hero_arms` 1–3 + 25031/25032=60；收尾恢复 `analysis/_save_before_r150_equip.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；r2408 干净主城（r2406 为恢复后重连时已打开装备列表旧缓存）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r150_equip_craft_evidence.md`、`r150_equip_craft_live_log.txt`（23 行）、`r150_equip_craft_live_logcat.txt`（7 行）、图 681–693；清单 D16/§CS Round 150、README §121、update-record §146。
- **下一批**：D16 续（结果卡片载荷、穿戴入口 Menu_SelectHeroEquip→2966/2968、精炼/符文石/重置/分解、礼盒/等级、限时池）→ 奖池推荐/复刻日历 → D17 剩余（1948/2936/1219/1905/1346/5999）→ D13 1031/244/490 入口 → D15 后续。
"""

PLAN_SEC = """
## 146. Round 150（2026-12-29）：D16 锻造工艺实机（锻造五次 x5/快速锻造/自动分解稀有碎片；492 recruitType=2、field13、field11；5 件入包，186 项测试）

- 实机：装备锻造「锻造工艺」三项可勾选；勾选锻造五次→材料需求 0/10→0/50、快速填充 25+25=50/50、按钮「锻造五次」；顶部材料 60→35→10。
- 492 抓包：`08914e18144004680158013800100262100a06101908c8c3010a06101908c7c301` = {1:10001,2:2(五次),3:20,8:4,13:1(快速),11:1(自动分解稀有碎片),12:[{25032:25},{25031:25}]}。
- 服务端：`equip_forge` 支持 recruitType 2→5/3→10（预留），总材料/上限 ×count，逐件随机生成 count 个 hero_arms，进度按 count 累加；x5 修复前 MATERIAL_TOTAL_MISMATCH→客户端 `protoId: 492 errorCode: 1` 弹窗（r2389）；修复后两次 x5：14:56:01 arms 4..8（徐氏残虹×2/凌天凤冠/太阿剑×2）、14:58:09 arms 9..13（百里剑×2/丈八蛇矛辟岳/凌天凤冠/太阿剑）；材料 60→35→10；total=10；冷启动后装备列表六件全已拥有（r2405）。
- 遗留 ⚠️：`Menu_EquipageMakeResult` 锻造结果卡片空白；493 items=confId 触发 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation itemConf nil` → 回退 493 最小形状；自动分解无蓝装可分解；锻造工艺等级校验未做；礼盒 0/20 未变化；限时池拒绝；穿戴 2966/2968 入口未定位（装备详情/英雄页/部队编辑均无装备槽；APK `menu_selectheroequip_ugui` 触发未知）；精炼/符文石/重置/分解/神兵等未实现。
- 单测 184→186 OK（Round150EquipForgeCraftTests 2 项）；证据 `analysis/r150_equip_craft_evidence.md`、`r150_equip_craft_live_log.txt`（23 行）、`r150_equip_craft_live_logcat.txt`（7 行）、图 681–693；文档 清单 D16/§CS Round 150、README §121、本 §146。
- 干净态：恢复 `_save_before_r150_equip.json`（15 英雄/22 道具/7003=150/coins15=1000013746/无 hero_arms/无 weaponRecruit），r2408 主城干净。
- 下一批：D16 续（结果卡片/穿戴入口+2966/2968/精炼/符文石/重置/分解/礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

CHECKLIST_SEC = """
## CS. Round 150（2026-12-29）：D16 锻造工艺实机——锻造五次（x5）/快速锻造/自动分解稀有碎片（492 recruitType=2、field13、field11；材料 50；5 件装备入包，186 项测试）

- **目标**：续 R149 装备锻造闭环，落地「锻造工艺」三项（快速锻造/自动分解稀有碎片/锻造五次），并勘查装备穿戴入口。
- **实机（图 681–693）**：装备锻造→「锻造工艺」弹窗三项可勾选（r2383）；勾选自动分解稀有碎片 → ✓（r2384）；三勾选 → 材料需求 **0/50**（r2386）；材料 60/60（r2387）；快速填充 **25+25=50/50**、按钮「锻造五次」（r2388）；修复前 x5 → `MATERIAL_TOTAL_MISMATCH` + 客户端 `protoId: 492 errorCode: 1`（r2389，确定 (958,790)）；修复后 x5 成功、材料 60→35→10（r2393 就绪 / 日志 14:56:01、14:58:09）。
- **492 抓包**：`{1:10001,2:2(锻造五次),3:20,7:0,8:4,11:1(自动分解稀有碎片),13:1(快速锻造),12:[{25032:25},{25031:25}]}`；单次 `{2:1,11:0,13:0,12:[5+5]}`。
- **服务端（R150）**：`equip_forge` 支持 `recruitType` 2→count 5（3→10 预留）、材料 total=10×count、单种上限 50×count、逐件随机、进度按 count 累加；`fast`/`auto_decomp` 记录；错误不扣不存；`game_logic` 日志 `EquipForge pool=10001 x5 fast=True autoDecomp=True spent={25032:25,25031:25} -> arms=[...] names=[...]`。
- **实机结果**：两次 x5 共 10 件入包（4–8：徐氏残虹×2/凌天凤冠/太阿剑×2；9–13：百里剑×2/丈八蛇矛辟岳/凌天凤冠/太阿剑）；材料 60→35→10；存档 13 件 + `recruitCnt=10/total=10/gift=10`；冷启动重登后「装备列表」**六件全已拥有**（r2405）。
- **遗留 ⚠️**：`Menu_EquipageMakeResult`（锻造结果，x5+快速时打开，r2395）卡片区模糊空白；尝试 493 items=confId 触发 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation itemConf nil` → 回退 493 最小形状（仅 field10 payMode），结果载荷口径未还原；自动分解无蓝装可分解（f78 全 q4）；锻造工艺解锁等级未校验（进度 0 可勾）；礼盒 0/20 未变化；限时池 10003–10019 仍拒绝；**装备穿戴入口未定位**（装备详情 r2373 / 英雄页 r2375 / 部队编辑 r2378 均无装备槽；APK 有 `menu_selectheroequip_ugui.prefab.k` 但触发未知）→ 2966/2968 未实机未实现；精炼/符文石/重置/分解/拓印/雕纹/神兵/坐骑/皮肤/觉醒/将印未实现。D16 仍 ⚠️ 部分闭环。
- **单测（184→186 OK）**：`Round150EquipForgeCraftTests` 2 项（x5+fast+autoDecomp 闭环/552/存盘；x5 拒绝不扣 + 单次仍正常 + rt=3 十次预留）；`run-tests.cmd` All tests passed。
- **边界**：测试注入 hero_arms 1–3 + 25031/25032=60；已恢复 `_save_before_r150_equip.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；r2408 主城干净；r2406 重连旧缓存）。后台 adb，未触碰官方包；资源仅模拟器 IFS。logcat 被冲刷，R150 仅保留 15:02 后 7 行。
- **证据/文档**：`analysis/r150_equip_craft_evidence.md`、`r150_equip_craft_live_log.txt`（23 行）、`r150_equip_craft_live_logcat.txt`（7 行）、图 681–693；清单 D16/本 §CS Round 150、README §121、update-record §146。
- **下一批**：D16 续（结果卡片载荷/穿戴入口 Menu_SelectHeroEquip→2966/2968/精炼/符文石/重置/分解/礼盒/等级/限时池）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

D16_NEW = (
    "| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ⚠️ | "
    "**分轮进展（均实机）**：**R148** 铁匠铺入口（主城菜单→`Menu_EquipageIronShop`）+ Puffer-4 等资源→3D 场景；官方表/协议勘查；热更表 10001–10019+1288 武器池+552 44/45/48；**R149** 装备锻造实机闭环：根因（热更需冷启动、1288 field9/10 秒/小时、552 190/152；**field1 保持 46** 免污染招募页）→ `Menu_EquipageMakeLottery` 打开→快捷填充 10/10→492 扣 25031 秘银/25032 白云母→官方 f78 六件 q4 等概率随机→`p.hero_arms`→552 `heroArmsInfo(190)`→装备列表 `Menu_Equipage` 已拥有（冷启动保留）；**R150** 锻造工艺：锻造五次 `recruitType=2`（材料 0/10→0/50、25+25=50/50、按钮「锻造五次」）+快速锻造 `field13=1`+自动分解稀有碎片 `field11=1`；服务端 x5/x10 支持，两次 x5 共 10 件入包（材料 60→35→10，total=10），装备列表六件全已拥有（r2405）；184→186 测试。"
    "**未完成 ⚠️**：`Menu_EquipageMakeResult` 锻造结果卡片空白（载荷口径未还原；493 items=confId 致 `WeaponSceneCtrl...itemConf nil` 已回退）；自动分解无蓝装可分解；工艺等级校验未做；礼盒 0/20 界面未变化；限时池 10003–10019 拒绝不扣；**装备穿戴 2966/2968 入口未定位**（详情/英雄页/部队编辑无装备槽）；精炼/符文石合成/重置/分解/拓印/雕纹/装备碎片/神兵/坐骑/皮肤/觉醒/将印未实现；AOEPBIN 概率/保底/命定仍自建。 | "
    "**Round 148–150 证据**：`analysis/r148_equip_weapon_survey_evidence.md`、`r149_equip_forge_evidence.md`、`r150_equip_craft_evidence.md`、`r14*_live_log*.txt`、图 663–693 |"
)


def main() -> None:
    # README
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    assert "## 121. Round 150" not in s
    s = s.rstrip("\n") + "\n" + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")
    # plan
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    assert "## 146. Round 150" not in s
    s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")
    # checklist
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    idx = next(i for i, l in enumerate(L) if l.startswith("| D16 |"))
    assert len(L[idx].split(" | ")) == 5, L[idx][:80]
    L[idx] = D16_NEW
    s = "\n".join(L)
    assert "## CS. Round 150（2026-12-29）" not in s
    s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")


if __name__ == "__main__":
    main()
