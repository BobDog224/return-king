# -*- coding: utf-8 -*-
"""Round 175 文档更新：H7 排行榜个人势力值榜实机（506→507+936 简报；单机自身 1 条；其余榜空榜；220→222 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 175（2026-12-29）**：**H7 排行榜个人势力值榜实机 ✅——主城「排行榜」→ Menu_Rank；实抓 506 `08341000`（rankId=52, province=0）→ 507 `{rankId, selfRankInfo, rankInfoArray, selfProvinceRank}` + 936→937 玩家简报 → “个人势力值排行榜 / 我的势力值 848915 / 全榜排名 1 / 洲排名 1 / 本地领主 九野 848915”；个人战功(57)/首占(59+resourceLv)/联盟榜(11/58/5) 空榜不伪造数据（220→222 测试）**——"
    "协议：`LordRankDetail_C2S {1:rankId, 2:province, 3:extraQueryInfo, 4:seasonFaction}` → `LordRankDetail_S2C {1:rankId, 2:selfRankInfo DetailRankInfo, 3:repeated rankInfoArray, 4:selfProvinceRank}`；`DetailRankInfo {1:rankValue, 2:rankNo, 3:profileType, 4:uid, 8:modifyTime}`；实机 936 `SubscribeEntity uids=[self]` → 937 简报（名称“本地领主”）；`LordRankOverview 504→505` 已实现+单测（实机流程未调用）。"
    "服务端 `game_logic.py` 新增 504/506 分支：仅个人势力值类 rankId 1/52/54 返回本角色 1 条（rankValue=totalPower=p.power+发展方略加成、rankNo=1、selfProvinceRank=1、profileType=2），联盟榜(5/7/9/11/58…)/个人战功(57)/首占(59) 仅回 `{1:rankId}` 空榜；日志 `LordRankDetail rankId=… -> self …/empty`。"
    "实机：修复前 22:00:48 506→generic-empty 507 → “我的势力值 0/未上榜/暂无数据”（r2800 对照）；初版全榜自报曾把联盟榜渲染出假联盟行（r2804）、首占渲染占位行（r2808）、战功列填势力值（r2803）→ 修正后 r2812 个人势力值正常；r2813 首占“未上榜/尚无人占领该等级资源点”；r2816 个人战功“我的战功 0/暂无数据”（全榜排名显示 1 为客户端默认）；r2817 联盟“您还未加入联盟…/暂无数据”；单测 `Round175LeaderboardTests` +2 → 220→222 OK。"
    "D16 本轮仅勘查未实现 ⚠️：雕纹入口 `PopupBox_EquipageCarveExchange`→3649 StartCurve 实抓 `0801`→`Menu_EquipageCarve` 报 currentCurve nil（需 3650 mapId+552 curveInfo，多层系统）；符文石 `Menu_EquipageCameoMess`（3 槽+镶嵌）可开、3678–3687 未实现；3607 ForgeArms 已加载脚本无 UI 调用方。"
    "边界 ⚠️：单机沙盒无其他真实玩家 → 榜单仅本角色 1 条（无 NPC 假榜）；仅个人势力值类(1/52/54)有数据，官方各榜统计口径/奖励/周榜总榜切换/洲筛选未还原；战功/首占/联盟需对应系统未实现故空榜；排行榜本轮在干净存档下实机（装备注入仅用于 D16 勘查）。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”（穿戴/卸下/碎片分解/碎片来源/精炼/拓印实机 ✅）。"
    "**下一批：D16 雕纹 Curve（取 Menu_EquipageCarve/地图脚本 + 552 curveInfo）或符文石 → D15 判定源（如需运行时打点）→ H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 146. Round 175（2026-12-29）：H7 排行榜实机——主城「排行榜」→ Menu_Rank；506 LordRankDetail → 507 + 936 简报；个人势力值榜自身上榜（220→222 项测试）

- **目标**：主城展开菜单「排行榜」入口可见但此前无服务端数据（“我的势力值 0 / 未上榜 / 暂无数据”）。本轮实现 `LordRankDetail 506→507` 与 `LordRankOverview 504→505`，并实机验收个人势力值榜真实渲染。
- **协议/配置**：`LordRankDetail_C2S {1: rankId enum RankIdEnum, 2: province int32, 3: extraQueryInfo QueryRankExtraInfo, 4: seasonFaction}` → `LordRankDetail_S2C {1: rankId, 2: selfRankInfo DetailRankInfo, 3: repeated rankInfoArray DetailRankInfo, 4: selfProvinceRank}`；`DetailRankInfo {1: rankValue int64, 2: rankNo int32, 3: profileType(PIT_PERSONAL=2/PIT_ALLIANCE=3), 4: uid int64, 6: allianceId, 7: extraInfo, 8: modifyTime}`；`LordRankOverview_C2S`（空）→ `LordRankOverview_S2C {1: repeated PersonalSimpleRankInfo{1:rankId,2:rankNo}}`；`RankRuleData.pbin` 110 行、RankIdEnum 已解码。实机页签 rankId：个人-势力值=52、个人-战功=57、个人-首占=59（`extraQueryInfo.queryOccupyResource.resourceLv` 5/6/8/9 级）、联盟-势力值=11、联盟-战功=58、联盟-战力=5。
- **服务端改动**：`server/game_logic.py` 新增 504 分支（505：rankIds [1,52,54] 各 rankNo=1）与 506 分支（507）：`SUPPORTED={1:"lord-power", 52:"territory-power", 54:"building-power"}`；仅这些 rankId 返回 selfRankInfo + rankInfoArray[自身] + selfProvinceRank=1，`rankValue = p.power + lord_skill_power_bonus(p)`（实机 848915）、`rankNo=1`、`profileType=2`、`uid=self`、`modifyTime=now`；其余 rankId（联盟 5/7/9/11/58…、个人战功 57、首占 59 等）仅回 `{1: rankId}` 空榜；日志 `LordRankDetail rankId=… -> self …/empty`。936→937 玩家简报沿用既有 `player_data.build_subscribe_entity_reply`（仅本角色 uid 有简报）。
- **实机（22:00–22:10，图 853–862；排行榜在干净存档下验证，装备/材料注入仅用于 D16 勘查）**：
  - **修复前**：22:00:48 `506 seq=53 body=4 08341000` → generic-empty 507 → 我的势力值 0 / 全榜排名 未上榜 / 洲排名 未上榜 / 暂无数据（r2800）。
  - **个人-势力值（52）**：`506 body=4 08341000` → `LordRankDetail rankId=52 province=0 -> self rankNo=1 rankValue=848915 uid=7116277387 entries=1` → `507 (69B)`；客户端紧接 `936 body=11 12000a058b8da7c11a1800`（uids=[自身]）→ `937 (67B)` “本地领主”简报 → 界面：标题“个人势力值排行榜”、我所属洲：九野、我的势力值：848915、全榜排名 1、洲排名 1；榜单行 本地领主/九野/--/--/848915（r2802 初版、r2812 修正版）。
  - **个人-战功（57）**：`08391000` → 空榜 → 我的战功：0、洲排名 未上榜、暂无数据（r2816；“全榜排名 1”为客户端默认显示 ⚠️）。
  - **个人-首占（59）**：`083b10001a040a020805`（5级）、`…0806`、`…0809`（9级）→ 空榜 → 全服/我的占领最高等级 0 级、全榜排名 未上榜、洲排名 未上榜、“尚无人占领该等级资源点”（r2813；修正前曾因自报渲染占位行“01-22 03:35:53/安德里_t/100000/5”r2808/r2811）。
  - **联盟榜**：势力值 11（`080b1000`）、战功 58（`083a1000`）、战力 5（`08051000`）→ 空榜 → “您还未加入联盟，点击前往可快速加入联盟…/暂无数据”（r2817；修正前曾渲染假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”r2804）。
- **单测**：新增 `Round175LeaderboardTests` 2 项：① 实抓 `08341000`→507（rankId=52、selfRankInfo/rankInfoArray 各 1 条 rankValue=totalPower/rankNo=1/profileType=2/uid=self、selfProvinceRank=1）、936→937 “本地领主”简报、504→505 `[(1,1),(52,1),(54,1)]`；② 联盟 11/58/5、战功 57、首占 59（resourceLv=5）→ 507 仅 rankId 空榜 → **220→222 OK**。
- **D16 剩余项本轮仅勘查（未实现 ⚠️）**：雕纹入口可达：装备详情「雕纹」→ `PopupBox_EquipageCarveExchange`（r2797，说明/当前雕纹次数 0/消耗 熔火石 100+乌金陨铁 20/「进入雕纹」）→ **实抓 3649 StartCurve `body=2 0801`** → 3650 generic-empty → `Menu_EquipageCarve` 报 `currentCurve nil`（缺 3650 mapId + 552 curveInfo；地图/节点/属性组/青石刻刀/里程碑为多层系统，未实现）；符文石：点详情槽位 → `Menu_EquipageCameoMess`（r2801，3 槽+镶嵌）可开，3678–3687 未实现；3607 ForgeArms 在已加载脚本中仅通用映射、无 UI 调用方（实机锻造走 492）。
- **边界 ⚠️**：① 单机沙盒无其他真实玩家 → 榜单仅本角色 1 条（自建；未生成 NPC 假榜；全榜/洲排名=1 仅因只有 1 人）；② 仅个人势力值类 rankId 1/52/54 有数据（rankValue=totalPower 自建口径）；个人战功(57)/首占(59)/联盟榜(5/7/9/11/58…) 空榜（战功/领地占领/联盟系统未实现）；官方各榜统计口径、奖励、周榜/总榜切换、洲筛选未还原；③ `504→505` 已实现+单测但实机流程仅见 506/936；④ 空榜战功页“全榜排名 1”为客户端默认；⑤ 收尾恢复 `_save_before_r173.json` 干净存档 → 默认重启（22:10:05 重连）→ 主城 r2819；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035/25036。
- **证据/文档**：`analysis/r175_leaderboard_evidence.md`、`r175_leaderboard_live_log.txt`（76 行）、图 853–862；清单 H7/§CS Round 175、README §146、update-record §171。
- **下一批**：D16 雕纹 Curve（需内存转储取 `Menu_EquipageCarve`/地图脚本 + 552 curveInfo）或符文石 3678–3687 → D15 判定源 → H7 其余榜（依赖对应系统）→ D10 剩余。
"""

PLAN_SEC = """
## 171. Round 175（2026-12-29）：H7 排行榜个人势力值榜实机——506→507+936 简报、单机自身 1 条、其余榜空榜（222 项测试）

- 协议/配置：`506 LordRankDetail {1:rankId,2:province,3:extraQueryInfo,4:seasonFaction}` → `507 {1:rankId,2:selfRankInfo,3:rankInfoArray,4:selfProvinceRank}`；`DetailRankInfo {1:rankValue,2:rankNo,3:profileType,4:uid,8:modifyTime}`；`504→505` overview；RankRuleData 110 行、RankIdEnum。实机页签 rankId：个人-势力值=52、战功=57、首占=59(+resourceLv)、联盟-势力值=11、战功=58、战力=5。
- 服务端：`game_logic.py` +504/506 分支：仅 rankId 1/52/54 返回本角色（rankValue=totalPower、rankNo=1、selfProvinceRank=1、profileType=2），其余仅 `{1:rankId}` 空榜；936→937 沿用既有简报。
- 单测：`Round175LeaderboardTests` +2（507 字段/936 简报/505；联盟/战功/首占空榜）→ **220→222 OK**。
- 实机（22:00–22:10）：修复前 506→generic-empty（r2800 我的势力值 0/未上榜/暂无数据）；实现后 `506 seq=26 08341000` → `LordRankDetail rankId=52 -> self rankNo=1 rankValue=848915` → 507(69B) + 936(uids=[self]) → 937(67B) → “个人势力值排行榜/我的势力值 848915/全榜排名 1/洲排名 1/本地领主 九野 848915”（r2802/r2812）；初版全榜自报导致联盟榜假行（r2804）、首占占位行（r2808）、战功列填势力值（r2803）→ 修正为空榜：首占 r2813（未上榜/尚无人占领该等级资源点）、个人战功 r2816（我的战功 0/暂无数据）、联盟 r2817（未加入联盟/暂无数据）。
- D16 勘查（未实现）：雕纹 `PopupBox_EquipageCarveExchange`（r2797）→ 3649 StartCurve `0801` 实抓 → `Menu_EquipageCarve` currentCurve nil（缺 3650 mapId+552 curveInfo）；符文石 `Menu_EquipageCameoMess`（r2801）；3607 ForgeArms 无 UI 调用方。
- 边界：单机仅自身 1 条（无 NPC 假榜）；仅个人势力值类有数据；官方统计口径/奖励/周榜总榜/洲筛选未还原；504 实机未调用。
- 干净存档恢复，默认重启主城 r2819；证据 `analysis/r175_leaderboard_evidence.md`、`r175_leaderboard_live_log.txt`（76 行）、图 853–862；文档 清单 H7/§CS Round 175、README §146、本 §171。
- 下一批：D16 雕纹 Curve / 符文石 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 175（2026-12-29）：H7 排行榜个人势力值榜实机——506→507+936 简报、单机自身 1 条、其余榜空榜（222 项测试）

- **结论**：主城「排行榜」→ `Menu_Rank`；实抓 `506 LordRankDetail seq=53/26 body=4 08341000`（rankId=52, province=0）→ 507 `{rankId, selfRankInfo, rankInfoArray, selfProvinceRank}` + `936 SubscribeEntity uids=[self]` → 937 简报 → “个人势力值排行榜 / 我的势力值 848915 / 全榜排名 1 / 洲排名 1 / 本地领主 九野 848915”（r2802/r2812）；修复前 generic-empty 507 → 我的势力值 0/未上榜/暂无数据（r2800 对照）。
- **协议/页签 rankId**：`506 {1:rankId,2:province,3:extraQueryInfo,4:seasonFaction}` → `507 {1:rankId,2:selfRankInfo,3:rankInfoArray,4:selfProvinceRank}`；DetailRankInfo {1:rankValue,2:rankNo,3:profileType,4:uid,8:modifyTime}；`504→505` overview。实机：个人-势力值 52、个人-战功 57、个人-首占 59（+`queryOccupyResource.resourceLv` 5/6/8/9 级：`083b10001a040a020805/06/09`）、联盟-势力值 11、联盟-战功 58、联盟-战力 5。
- **服务端**：`game_logic.py` +504/506：仅 rankId 1/52/54 返回本角色（rankValue=totalPower=p.power+发展方略加成、rankNo=1、selfProvinceRank=1、profileType=2、uid=self）；联盟榜/个人战功/首占仅 `{1:rankId}` 空榜；日志 `LordRankDetail rankId=… -> self …/empty`。
- **实机（22:00–22:10，图 853–862）**：个人-势力值 52 → 自身第 1 行（r2812）；初版全榜自报导致联盟榜假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”（r2804）、首占占位行“01-22 03:35:53/安德里_t/100000/5”（r2808/r2811）、战功列填 848915（r2803）→ 修正空榜：首占 r2813 “全服/我的占领最高等级 0 级/未上榜/尚无人占领该等级资源点”；个人战功 r2816 “我的战功 0/洲排名 未上榜/暂无数据”（全榜排名 1 为客户端默认）；联盟 r2817 “您还未加入联盟…/暂无数据”。
- **单测**：`Round175LeaderboardTests` +2（实抓 08341000→507 字段/self/entries/selfProvinceRank/504→505/936→937 本地领主；联盟 11/58/5、战功 57、首占 59 extra → 空榜）→ **220→222 OK**。
- **D16 勘查（未实现 ⚠️）**：雕纹 `PopupBox_EquipageCarveExchange`（r2797，消耗 熔火石100+乌金陨铁20/当前雕纹次数 0/进入雕纹）→ 实抓 `3649 StartCurve body=2 0801` → 3650 generic-empty → `Menu_EquipageCarve.lua:306 currentCurve nil`（缺 3650 mapId+552 curveInfo；地图/节点/属性组/青石刻刀/里程碑多层，未实现）；符文石点槽位 → `Menu_EquipageCameoMess`（r2801，3 槽+镶嵌）可开、3678–3687 未实现；3607 ForgeArms 无 UI 调用方（实机锻造走 492）。
- **边界 ⚠️**：① 单机无其他真实玩家 → 仅本角色 1 条（无 NPC 假榜，全榜/洲排名=1 因仅 1 人）；② 仅个人势力值类 1/52/54 有数据（rankValue=totalPower 自建）；战功/首占/联盟榜空榜（对应系统未实现）；官方统计口径/奖励/周榜总榜/洲筛选未还原；③ 504 已实现+单测但实机流程只发 506/936；④ 空榜战功页“全榜排名 1”为客户端默认；⑤ 本轮排行榜在干净存档实机，装备/材料注入仅用于 D16 勘查；收尾恢复 `_save_before_r173.json` → 默认重启（22:10:05 重连）→ 主城 r2819；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035/25036。**222 OK**。
- **证据/文档**：`analysis/r175_leaderboard_evidence.md`、`r175_leaderboard_live_log.txt`（76 行）、图 853–862；清单 H7/本 §CS Round 175、README §146、update-record §171。
- **下一批**：D16 雕纹 Curve（需内存转储取 Menu_EquipageCarve/地图脚本 + 552 curveInfo）或符文石 → D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 146. Round 175" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 171. Round 175" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| H7 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    if "R175" not in cells[2]:
        cells[2] = (
            "⚠️ 部分实机 ✅ / 其余榜未实现 ⚠️（**R175 个人-势力值榜实机 ✅**：主城「排行榜」→`Menu_Rank`；"
            "506 `LordRankDetail 08341000`(rankId=52)→507+936 简报→“我的势力值 848915/全榜排名 1/洲排名 1/本地领主 九野 848915”（r2802/r2812）；"
            "单机沙盒仅本角色 1 条（无 NPC 假榜）；个人战功(57)/首占(59)/联盟榜(11/58/5) 空榜不伪造数据（r2813/r2816/r2817）；222 测试）"
        )
    if "Round 175" not in cells[3]:
        cells[3] = (
            "**Round 175（H7 排行榜个人势力值榜实机）**：`LordRankDetail_C2S(506) {1:rankId,2:province,3:extraQueryInfo,4:seasonFaction}` → "
            "`LordRankDetail_S2C(507) {1:rankId,2:selfRankInfo,3:rankInfoArray,4:selfProvinceRank}`；DetailRankInfo {1:rankValue,2:rankNo,3:profileType,4:uid,8:modifyTime}；"
            "`LordRankOverview(504)→505`；实机页签 rankId：个人-势力值 52、个人-战功 57、个人-首占 59(+resourceLv 5/6/8/9)、联盟-势力值 11、联盟-战功 58、联盟-战力 5；"
            "`game_logic.py` 新增 504/506：仅 1/52/54 返回本角色（rankValue=totalPower=p.power+发展方略加成、rankNo=1、selfProvinceRank=1、profileType=2、uid=self），其余仅 `{1:rankId}` 空榜；936→937“本地领主”简报沿用既有；"
            "实机 22:00:48 修复前 506→generic-empty→“我的势力值 0/未上榜/暂无数据”（r2800 对照）；22:05:22 `506 seq=26 body=4 08341000` → `LordRankDetail rankId=52 province=0 -> self rankNo=1 rankValue=848915 uid=7116277387 entries=1` → 507(69B)；`936 uids=[7116277387]`→937(67B) → 界面“个人势力值排行榜/我所属洲 九野/我的势力值 848915/全榜排名 1/洲排名 1/本地领主 九野 -- -- 848915”（r2802/r2812）；"
            "初版全榜自报导致联盟榜假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”（r2804）、首占占位行（r2808/r2811）、战功列填 848915（r2803）→ 修正空榜：首占 r2813“全服/我的占领最高等级 0 级/未上榜/尚无人占领该等级资源点”、个人战功 r2816“我的战功 0/暂无数据”（全榜排名 1 为客户端默认）、联盟 r2817“您还未加入联盟…/暂无数据”；单测 `Round175LeaderboardTests` +2 → 220→222 OK。"
            "未完成 ⚠️：单机无其他真实玩家→仅自身 1 条（无 NPC 假榜）；仅个人势力值类 1/52/54 有数据（rankValue=totalPower 自建口径）；战功/首占/联盟榜空榜（对应系统未实现）；官方统计口径/奖励/周榜总榜/洲筛选未还原；504 已实现+单测但实机流程只发 506/936；"
            "D16 本轮仅勘查未实现：雕纹 `PopupBox_EquipageCarveExchange`（r2797）→ 实抓 `3649 StartCurve 0801` → `Menu_EquipageCarve.currentCurve nil`（缺 3650 mapId+552 curveInfo）；符文石 `Menu_EquipageCameoMess`（r2801）可开、3678–3687 未实现；3607 ForgeArms 无 UI 调用方；详见 §CS Round 175"
        )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 175（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
