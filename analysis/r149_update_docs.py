# -*- coding: utf-8 -*-
"""Round 149 文档更新：D16 装备锻造实机闭环（492 武器池 → 扣秘银/白云母 → 官方装备集 → heroArmsInfo(190) → 装备列表已拥有）。"""
from __future__ import annotations

import re

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 149（2026-12-29）**：**D16 装备锻造实机闭环（常驻池 10001/10002）**——"
    "`Menu_EquipageMakeLottery` 打开并稳定停留（材料堆/「锻造方案 善工利器」/「打铁学徒1」/「材料需求 0/10 快速填充 锻造工艺」/右上礼盒 0/20）；"
    "顶栏 **秘银 25031 / 白云母 25032** 500/500→快速填充 10/10→点「锻造」→ 客户端 **492**（pool=10001, type20, weaponCostInfo=[{25032:5},{25031:5}]）→打铁过场→`Menu_EquipageMakeSucc`（锻造台）→顶栏 **495→490**；"
    "服务端新 `equip_forge.py` 扣材料并从官方 `HeroRecruitGeneralPool` f78 六件等概率随机（200050 百里剑/200051 太阿剑/200052 凌天凤冠/200053 六韬讲义/200055 徐氏残虹/200056 丈八蛇矛辟岳）→写入 `p.hero_arms` → 552 `userAttr.heroArmsInfo(190)` → 铁匠铺「装备列表」`Menu_Equipage` 显示 **凌天凤冠/百里剑 已拥有**（冷启动重登保留）。"
    "关键根因：1379 热更表需冷启动；1288 `WeaponRookiePoolInfo` field9/10 的 openTime(3)/duration(4) 须为**秒/小时**；552 需 `heroArmsInfo(190)`+`heroWeaponInfo(152)`；**field1 不可混入武器池**（会污染英雄招募页，已回退 46 条）。"
    "规则缺口 ⚠️：逐件概率/保底/命定/幸运值（AOEPBIN）→ 自建等概率；限时池 10003–10019 装备集未还原→拒绝不扣；锻造工艺/礼盒/装备穿戴/精炼/符文石/重置/分解/神兵未实现。单测 **180→184 OK**。"
    "D15 天赋激活、D10 心愿/招募保持。**下一批：D16 续（装备穿戴/精炼/符文石/锻造工艺/礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口。**"
)

README_SEC = """
## 120. Round 149（2026-12-29）：D16 装备锻造实机闭环——装备锻造 UI 打开 + 492 武器池锻造（秘银/白云母 → 官方装备集 → heroArmsInfo(190) → 装备列表已拥有，184 项测试）

- **目标**：续 R148 的 D16；把「装备锻造」从开页报“拉取奖池数据为空”推进到实机可锻造、可入包、可查看、可持久化。
- **根因链（R148 未闭环 → R149 闭环）**：
  1. 1379 热更表（`server/hotfix/HeroRecruitGeneralPool_replace.pbin` 138 行含 10001–10019）**需客户端冷启动才生效**（R148 只重连）；冷启动后设备覆盖文件 md5 `60c5bf5c17b83a855ea52f4192de77af` = 本地表（14:16 落盘，r2328 铁匠铺完整 3D 场景+三入口）。
  2. `1288` 武器池元信息 `WeaponRookiePoolInfo`（field9 常驻 10001/10002、field10 限时 10003–10019）的 `openTimeSpePoint(3)`/`durationTime(4)` 必须与 `TimeLimitRecruitInfo` 同口径：**秒 / 小时**。R148 的 field10 毫秒/30 天秒数、field9 缺时间 → 客户端判全部未开放 → 仍报“数据为空”自关；改为 `open=now-3600`、`duration=720`（field9 也补 3/4）后 `Menu_EquipageMakeLottery` 打开不再关闭（r2334）。
  3. 552 补 `userAttr.heroArmsInfo(190)` 与 `heroWeaponInfo(152)` 合法结构（R148 缺）。
  4. **回归**：field1 混入 10001–10019（46→65）会把英雄招募页污染成「坐钓龙泉」页签+副标题错乱+背景空白（r2363/r2364）；已回退 field1=46，招募页恢复（r2365），装备锻造仍正常（r2368）。
- **材料定位**：`CT_WeaponRecruitCoin=35`/`CT_WeaponRecruitCommonCoin=36`（武器打造币/通用打造币）不是锻造材料；`ItemConfData` 原始行 **25031 秘银 / 25032 白云母**（type 198，描述“锻造装备的材料之一”）；`HeroArmsMiscConf` f43“使用秘银和白云母…总材料数达到 10 个时开启一次锻造”。注入 `items[25031]=items[25032]=500` → 装备锻造顶栏秘银/白云母 500/500（r2337）。
- **协议（实抓）**：点「锻造」发 492，33 字节 `100158004004181462100a06100508c8c3010a06100508c7c30108914e68003800` = `{1:10001, 2:1, 3:20, 7:0, 8:4, 11:0, 12:[{1:25032,2:5},{1:25031,2:5}], 13:0}`（field12 weaponCostInfo）；流程：装备锻造 → 锻造 → 打铁过场（~12s）→ `Menu_EquipageMakeSucc` 锻造台（可再次锻造；back 回装备锻造）→ 顶栏材料实时扣减（500→495→490）。
- **官方奖池数据**（`analysis/r149_build_equip_pools.py` → `server/equip_forge_pools.json`）：10001 善工利器/10002 大匠用材（type20，f76 材料 25031/25032 总 10 单种 ≤50，f78 装备集 6 件 q4：200050 百里剑、200051 太阿剑、200052 凌天凤冠、200053 六韬讲义、200055 徐氏残虹、200056 丈八蛇矛辟岳）；10003–10019 type21 限时池 f78 为空（装备集在 AOEPBIN）。f8 `{1:15,3:198,4:928}` 为官方货币成本原字段，实机锻造不扣银币。
- **服务端实现**：`server/equip_forge.py`（新增，`forge(p, fields)`：解析 weaponCostInfo → 校验池/材料/库存 → 扣材料 → 官方 6 件等概率随机（自建 ⚠️，官方逐件概率 AOEPBIN）→ 写入 `p.hero_arms`（uniqueId/confId/equippedHeroId=0）→ 更新 `hero_recruit.weaponRecruit/totalWeaponRecruitCnt/weaponRecruitGiftCount` → 493(payMode=4)+新装备信息；错误 7 种均不扣材料）；`server/player_data.py` 新增 Player 字段 `hero_arms`/`arms_next_uid` 与 `_hero_arms_info(190)`（`arms_is_cleared` + 装备实例）；`server/game_logic.py` 492 先路由武器池（`10001–10019` 或 `field12`）到 `equip_forge.forge`，成功存盘回 `493+552`、失败回 493 error 不存；`server/hero_recruit.py` 修正 field9/10 秒/小时、field1 保持 46。
- **实机证据（图 668–680）**：r2334 装备锻造 UI 打开；r2337 材料 500/500；r2339 快速填充 10/10；r2340 打铁过场；r2341 锻造台 MakeSucc；r2346 锻造后 495/495；r2360 锤击帧 490/490；r2357 装备列表「凌天凤冠」已拥有；r2362 装备列表「百里剑+凌天凤冠」已拥有；r2365 招募页恢复；r2368 field1=46 装备锻造仍可开；r2369/r2370 干净态。服务端日志：`EquipForge pool=10001(善工利器) spent={25032:5,25031:5} -> arm uniqueId=1 confId=200052(凌天凤冠) totalWeaponRecruitCnt=1`（14:30:07）、第二次 `uniqueId=2 confId=200050(百里剑)`（14:35:52）；冷启动重登后装备保留（r2357）。
- **单测（180→184 OK）**：更新 `Round148WeaponEquipPoolTests`（field9/10 秒/小时断言 + field1=46 教训）；新增 `Round149EquipForgeTests` 4 项（池配置；锻造成功扣材料+装备+552 190/152/44/45/48+存盘重登；第二件+配比 10+0/10002；7 种拒绝不扣材料）。`run-tests.cmd` All tests passed。
- **未完成（如实）**：逐件概率/保底/命定/幸运值（AOEPBIN 自建等概率 ⚠️）；限时池 10003–10019 装备集未还原→`LIMITED_POOL_NOT_RESTORED` 不扣材料；打铁学徒进度/礼盒 0/20 界面变化未验证到（552 44/45/48 已发并持久化；`giftCount=total%20` 自建）；锻造工艺（快速锻造/自动分解稀有碎片/锻造五次，r2359 弹窗）未实现；装备穿戴/精炼/符文石/重置/分解/拓印/雕纹/装备碎片/神兵（`heroWeaponInfo`）/坐骑/皮肤/觉醒/将印未实现；`Menu_EquipageMakeSucc` 仅打铁动画+再次锻造，未观察到独立“获得装备”卡片（结果以 552 190 + 装备列表体现）。D16 仍 ⚠️（部分闭环）。
- **边界**：测试期注入 `25031/25032=500`（及 R148 遗留 25012/25015/25034–25037=100、coins 35/36=1000 等），测试后恢复 `analysis/_save_before_r149_equip.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins 35/36、`wish_season.json=10087`（r2369/r2370）。桌面全部后台 adb，未触碰官方包 `com.tencent.tmaoe`；Puffer 资源变更仅模拟器 IFS。logcat 缓冲被 1879/性能日志冲刷，14:12–14:38 关键客户端行未全量落盘（以截图+服务端日志+当时观察为准）。
- **证据/文档**：`analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`（174 行）、`r149_equip_forge_live_logcat.txt`（6 行）、`r149_build_equip_pools.py`、`r149_update_docs.py`、图 668–680；清单 D16/§CS Round 149、README §120、update-record §145。
- **下一批**：D16 续（装备穿戴/卸下 2966/2968、精炼、符文石合成、重置/分解、锻造工艺、打铁学徒礼盒；限时池装备集若能还原）→ 奖池推荐/复刻日历 → D17 剩余（1948/2936/1219/1905/1346/5999）→ D13 1031/244/490 入口 → D15 后续。
"""

PLAN_SEC = """
## 145. Round 149（2026-12-29）：D16 装备锻造实机闭环（492 武器池→扣秘银/白云母→官方装备集→heroArmsInfo(190)→装备列表已拥有，184 项测试）

- 根因链：1379 hotfix 需冷启动；1288 WeaponRookiePoolInfo field9/10 的 open/duration 须秒/小时（R148 毫秒/秒致全池“未开放”→拉取奖池为空自关）；552 需 heroArmsInfo(190)+heroWeaponInfo(152)；field1 混入 10001–10019 会污染英雄招募页（已回退 46）。
- 材料：25031 秘银/25032 白云母（ItemConfData type198；HeroArmsMiscConf f43 总 10）；非 CT_WeaponRecruitCoin(35)/CommonCoin(36)。
- 协议：492 `{1:10001,2:1,3:20,7:0,8:4,12:[{25032:5},{25031:5}]}`；流程 装备锻造→锻造→打铁过场→锻造台 Menu_EquipageMakeSucc→装备列表 Menu_Equipage；顶栏材料 500→495→490。
- 官方奖池：10001 善工利器/10002 大匠用材 f78 六件 q4（200050 百里剑/200051 太阿剑/200052 凌天凤冠/200053 六韬讲义/200055 徐氏残虹/200056 丈八蛇矛辟岳）；限时 10003–10019 f78 空（AOEPBIN）。
- 服务端：新增 `server/equip_forge.py` + `server/equip_forge_pools.json`（`analysis/r149_build_equip_pools.py` 生成）；`player_data` Player 新字段 hero_arms/arms_next_uid + `_hero_arms_info(190)`；`game_logic` 492 武器池路由（成功 493+552/失败 493 error 不扣）；`hero_recruit` field9/10 秒/小时、field1=46。
- 实机：r2334 UI 打开、r2337 材料 500/500、r2339 快速填充 10/10、r2341 锻造台、r2346 495/495、r2360 490/490、r2357/r2362 装备列表已拥有（凌天凤冠、百里剑）、冷启动保留、r2365 招募页恢复、r2368 field1=46 仍可开、r2369/r2370 干净态。日志 EquipForge arm uid=1 conf=200052(凌天凤冠)、uid=2 conf=200050(百里剑)。
- 规则缺口 ⚠️：逐件概率/保底/命定/幸运值 AOEPBIN → 自建等概率；限时池拒绝不扣；打铁学徒礼盒界面变化未验证；锻造工艺/装备穿戴/精炼/符文石/重置/分解/神兵未实现（D16 ⚠️ 部分闭环）。
- 单测 180→184 OK（Round149EquipForgeTests 4 项 + Round148 断言更新）；证据 `analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`、`r149_equip_forge_live_logcat.txt`、图 668–680；文档 清单 D16/§CS Round 149、README §120、本 §145。
- 下一批：D16 续（装备穿戴/精炼/符文石/重置/分解/锻造工艺/礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

CHECKLIST_SEC = """
## CS. Round 149（2026-12-29）：D16 装备锻造实机闭环——装备锻造 UI 打开 + 492 武器池锻造（秘银/白云母 → 官方装备集 → heroArmsInfo(190) → 装备列表已拥有，184 项测试）

- **目标**：续 R148 D16；把装备锻造从“开页报奖池为空自关”推进到实机可锻造/入包/查看/持久化。
- **根因链**：① 1379 热更表（138 行含 10001–10019）需**客户端冷启动**才生效；② 1288 `WeaponRookiePoolInfo` field9/10 的 `openTimeSpePoint(3)/durationTime(4)` 须为**秒/小时**（R148 毫秒/秒 → 客户端判全池未开放 → 拉取奖池为空自关）；③ 552 需 `heroArmsInfo(190)`+`heroWeaponInfo(152)`；④ **field1 不可混入武器池**（46→65 会污染英雄招募页：页签全变坐钓龙泉/副标题错乱/背景空白，r2363→已回退，r2365 恢复、r2368 装备锻造仍可开）。
- **材料**：`CT_WeaponRecruitCoin=35`/`CT_WeaponRecruitCommonCoin=36` 非材料（注入后仍 0/0）；`ItemConfData` **25031 秘银 / 25032 白云母**（type198，“锻造装备的材料之一”）；`HeroArmsMiscConf` f43 总材料 10。注入 500/500 → 顶栏 500/500（r2337）。
- **协议/流程**：点「锻造」发 **492** 33 字节 `100158004004181462100a06100508c8c3010a06100508c7c30108914e68003800` = `{1:10001,2:1,3:20,7:0,8:4,11:0,12:[{1:25032,2:5},{1:25031,2:5}],13:0}`；装备锻造→打铁过场→`Menu_EquipageMakeSucc` 锻造台（可再次锻造）→顶栏 500→495→490；装备列表 `Menu_Equipage` 显示已拥有，跨冷启动重登保留。
- **官方奖池**（`analysis/r149_build_equip_pools.py` → `server/equip_forge_pools.json`）：10001 善工利器/10002 大匠用材 type20，f76 材料 25031/25032 总 10 单种≤50，f78 六件 q4（200050 百里剑/200051 太阿剑/200052 凌天凤冠/200053 六韬讲义/200055 徐氏残虹/200056 丈八蛇矛辟岳）；10003–10019 type21 限时 f78 空（装备集 AOEPBIN）；f8 `{1:15,3:198,4:928}` 实机未扣银币。
- **服务端（R149）**：`server/equip_forge.py`（校验/扣材料/等概率随机/写 `p.hero_arms`/更新 weaponRecruit 状态/493 body；7 种错误不扣）；`player_data` Player 新字段 `hero_arms`/`arms_next_uid` + `_hero_arms_info(190)`（cleared + 装备实例）；`game_logic` 492 路由（成功 493+552、失败 493 error 不存盘）；`hero_recruit` field9/10 秒/小时、field1=46。
- **单测（180→184 OK）**：`Round149EquipForgeTests` 4 项（池配置/成功闭环+552+存盘重登/第二件+配比/7 种拒绝）；`Round148WeaponEquipPoolTests` 更新 field9/10 断言与 field1 教训；`run-tests.cmd` All tests passed。
- **规则缺口/未完成（如实）**：逐件概率/保底/命定/幸运值（AOEPBIN → 自建等概率 ⚠️）；限时池 10003–10019 → `LIMITED_POOL_NOT_RESTORED` 拒绝不扣；打铁学徒礼盒 0/20 界面变化未验证到（552 44/45/48 已发并持久化，gift=total%20 自建）；锻造工艺（快速锻造/自动分解稀有碎片/锻造五次，r2359）未实现；装备穿戴/精炼/符文石/重置/分解/拓印/雕纹/神兵/坐骑/皮肤/觉醒/将印未实现；`Menu_EquipageMakeSucc` 无独立“获得装备”卡片（以 552 190+装备列表体现）。D16 记 ⚠️ 部分闭环。
- **边界**：测试期注入 25031/25032=500 等（含 R148 遗留与误走普通招募的 198×3 银币/22065/22068）；**已恢复** `analysis/_save_before_r149_equip.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins 35/36，wish_season=10087；r2369/r2370）。后台 adb，未触碰官方包；资源仅模拟器 IFS。logcat 被 1879/性能日志冲刷，14:12–14:38 客户端行未全量落盘。
- **证据/文档**：`analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`（174 行）、`r149_equip_forge_live_logcat.txt`（6 行）、`r149_build_equip_pools.py`、`r149_update_docs.py`、图 668–680；清单 D16/本 §CS Round 149、README §120、update-record §145。
- **下一批**：D16 续（装备穿戴/卸下 2966/2968、精炼、符文石合成、重置/分解、锻造工艺、礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

D16_NEW = (
    "| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ⚠️ | "
    "**R149 装备锻造实机闭环（常驻池 10001/10002）；其余未实现**：装备锻造 `Menu_EquipageMakeLottery` 打开（根因：1379 热更需冷启动；1288 field9/10 秒/小时；552 190/152；**field1 须保持 46**，混入武器池会污染招募页已回退）；材料 **25031 秘银/25032 白云母**（非 coins35/36）；点「锻造」发 492（pool 10001、weaponCostInfo 5+5）→ `EquipForge` 扣材料→官方 f78 六件 q4（200050 百里剑/200051 太阿剑/200052 凌天凤冠/200053 六韬讲义/200055 徐氏残虹/200056 丈八蛇矛辟岳）等概率随机→`p.hero_arms`→552 `heroArmsInfo(190)`→装备列表 `Menu_Equipage` 显示已拥有（r2357/r2362，冷启动保留）；单测 180→184 OK。**未完成 ⚠️**：AOEPBIN 逐件概率/保底/命定/幸运值（自建等概率）、限时池 10003–10019（拒绝不扣）、打铁学徒礼盒界面变化、锻造工艺（快速/五次/自动分解）、装备穿戴/精炼/符文石/重置/分解/拓印/雕纹/神兵/坐骑/皮肤/觉醒。 | "
    "**Round 149 证据**：`analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`（174 行）、`r149_equip_forge_live_logcat.txt`（6 行）、`r149_build_equip_pools.py`、图 668–680 |"
)


def main() -> None:
    # README
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    assert "## 120. Round 149" not in s
    s = s.rstrip("\n") + "\n" + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")
    # plan
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    assert "## 145. Round 149" not in s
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
    assert "## CS. Round 149（2026-12-29）" not in s
    s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")


if __name__ == "__main__":
    main()
