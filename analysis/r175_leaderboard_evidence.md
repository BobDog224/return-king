# Round 175（2026-12-29）：H7 排行榜实机——主城「排行榜」→ Menu_Rank；506 LordRankDetail → 507 + 936 简报；个人势力值榜自身上榜（222 测试）

## 0. 结论

- **H7 排行榜（个人势力值）实机 ✅**：主城展开菜单「排行榜」→ `Menu_Rank`（左侧 个人[势力值/首占/战功] + 联盟[势力值/战功/战力]）→ 客户端发 **`506 LordRankDetail`**（实抓 `body=4 08341000` = `{1: rankId=52(RIE_RESOURCE_PERSONAL_TERRITORY_POWER), 2: province=0}`）→ 服务端 **507** `{1: rankId, 2: selfRankInfo, 3: rankInfoArray, 4: selfProvinceRank}` → 客户端再发 **`936 SubscribeEntity`**（`uids=[7116277387]`，实抓 `12000a058b8da7c11a1800`）→ **937** 带本角色简报 → 界面渲染：“个人势力值排行榜 / 我所属洲：九野 / 我的势力值：848915 / 全榜排名 1 / 洲排名 1”，榜单行 **本地领主（头像）/ 九野 / -- / -- / 848915**（r2802/r2812）。
- **协议/配置**：`LordRankDetail_C2S {1: rankId enum RankIdEnum, 2: province int32, 3: extraQueryInfo QueryRankExtraInfo, 4: seasonFaction}` → `LordRankDetail_S2C {1: rankId, 2: selfRankInfo DetailRankInfo, 3: repeated rankInfoArray DetailRankInfo, 4: selfProvinceRank}`；`DetailRankInfo {1: rankValue int64, 2: rankNo int32, 3: profileType(PIT_PERSONAL=2/PIT_ALLIANCE=3), 4: uid int64, 6: allianceId, 7: extraInfo, 8: modifyTime}`；`LordRankOverview_C2S`（空）→ `LordRankOverview_S2C {1: repeated PersonalSimpleRankInfo{1: rankId, 2: rankNo}}`。RankRuleData.pbin 110 行（rankId 1..99 配置）；RankIdEnum 已解码。
- **实机页签 rankId（22:00–22:09 抓包）**：
  | 页签 | 实抓 506 body | rankId | 结果（修正后） |
  | --- | --- | --- | --- |
  | 个人-势力值 | `08341000` | 52 `RIE_RESOURCE_PERSONAL_TERRITORY_POWER` | ✅ 本角色上榜（rankValue=848915、rankNo=1、selfProvinceRank=1）→ r2812 |
  | 个人-战功（周榜/总榜） | `08391000` | 57 `RIE_MILITARY_EXPLOIT` | 空榜 → “我的战功：0 / 暂无数据”（r2816；全榜排名显示 1 为客户端默认 ⚠️） |
  | 个人-首占（本服/跨服；5/6/8/9 级） | `083b10001a040a020805`（5级）、`…0806`、`…0809` | 59 `RIE_OCCUPY_RESOURCE_TIME` + `extraQueryInfo.queryOccupyResource.resourceLv` | 空榜 → “全服/我的占领最高等级 0 级 / 全榜排名 未上榜 / 洲排名 未上榜 / 尚无人占领该等级资源点”（r2813） |
  | 联盟-势力值 | `080b1000` | 11 `RIE_ALLIANCE_TERRITORY_POWER` | 空榜 → “您还未加入联盟… / 暂无数据”（r2817） |
  | 联盟-战功 | `083a1000` | 58 `RIE_ALLIANCE_MILITARY_EXPLOIT` | 空榜 |
  | 联盟-战力 | `08051000` | 5 `RIE_ALLIANCE_POWER` | 空榜 |
- **修复前对照**：22:00:48 `506 seq=53 body=4 08341000` → generic-empty `507 (21B)` → 界面“我的势力值：0 / 全榜排名 未上榜 / 洲排名 未上榜 / 暂无数据”（r2800）。
- **第一版全榜自报导致占位假数据（已修正）**：初版对所有 rankId 返回“本角色 1 条 rankValue=848915”；实机发现：① 联盟榜（11/58/5）被客户端按联盟榜解析，渲染出假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”（r2804 对照）；② 个人首占（59）渲染出占位行“01-22 03:35:53 / 安德里_t / 100000 / 5”（r2808/r2811 对照）；③ 个人战功（57）把势力值 848915 填进战功列（r2803 对照）。→ 改为仅 `{1, 52, 54}` 返回本角色；联盟榜/战功/首占返回空榜（仅 rankId），不再伪造数据。
- **单测**：**220→222 OK**（新增 `Round175LeaderboardTests` 2 项：① 实抓 `08341000`→507：rankId=52、selfRankInfo/rankInfoArray 各 1 条（rankValue=totalPower、rankNo=1、profileType=2、uid=self）、selfProvinceRank=1、936→937 “本地领主”简报、504→505 `[(1,1),(52,1),(54,1)]`；② 联盟 11/58/5、战功 57、首占 59（resourceLv=5）→ 507 仅 rankId，空榜）。

## 1. 服务端改动

| 文件 | 改动 |
| --- | --- |
| `server/game_logic.py` | 新增 `if t == 504:`（LordRankOverview → 505：rankIds [1,52,54] 各 rankNo=1）与 `if t == 506:`（LordRankDetail → 507）：`SUPPORTED={1:"lord-power", 52:"territory-power", 54:"building-power"}`；仅这些 rankId 返回 selfRankInfo + rankInfoArray[自身] + selfProvinceRank=1，`rankValue = p.power + lord_skill_power_bonus(p)`（实机 848915）、`profileType=2`、`uid=self`、`modifyTime=now`；其余 rankId（联盟 5/7/9/11/58…、个人战功 57、首占 59 等）仅回 `{1: rankId}` 空榜；日志 `LordRankDetail rankId=… -> self …/empty (…)`。 |
| `server/tests/test_protocol.py` | 新增 `Round175LeaderboardTests` 2 项。 |

说明：936→937 玩家简报、Disable/其他 504 已由既有 `player_data.build_subscribe_entity_reply` 提供（仅本角色 uid 有简报）；本轮未改 player_data。

## 2. 实机细节（如实）

- 入口：主城展开菜单「排行榜」(1410,825) → `Menu_Rank`；左侧页签点击触发 506；请求带 province=0（所有洲）；选洲/所有洲下拉、周榜/总榜切换的额外字段未实机深入（province 仅回显）。
- 客户端渲染链路：507 → RankMgr 存 `detailData` → 对 rankInfoArray 的 uid 调 `GetPlayerShortInfoA2SWithArray`（本服走 936 SubscribeEntity）→ 937 简报 → `RankDetailInfo` 行显示头像/名称/所属洲/国号/阵营/值。缺简报时客户端会显示默认占位（如“联盟名字最多八个字_七水流域_t”“安德里_t”），因此服务端不能对未建模的榜返回伪条目。
- 战功页空榜时“全榜排名 1”仍显示（客户端默认）而“洲排名 未上榜/暂无数据”正确——客户端 UI 细节 ⚠️，非服务端排序。

## 3. 边界 ⚠️（不得夸大）

1. **单机沙盒无其他真实玩家**：榜单仅本角色 1 条（自建 ⚠️），未生成 NPC 假榜单；全榜排名/洲排名=1 仅因只有 1 人；多人排名、分页、刷新频率未实现。
2. **仅个人势力值类（1/52/54）有数据**：rankValue=totalPower（p.power+发展方略加成，自建口径 ⚠️）；个人战功(57)、首占(59)、联盟榜(5/7/9/11/58…) 均为空榜（战功/领地占领/联盟系统未实现）；官方各榜统计口径、奖励、赛季/周榜切换、洲筛选未还原。
3. **LordRankOverview(504→505)** 已实现+单测，但本轮实机流程客户端只发 506/936，未观察到 504 调用。
4. **客户端占位**：空榜时战功页“全榜排名 1”为客户端默认显示；已用空 rankInfoArray 避免伪造行；周榜/总榜按钮（57 页）与首占 5/6/8/9 级等切换未逐一实机（仅确认均发 59 + resourceLv）。
5. **D16 剩余项本轮仅勘查未实现**：① 雕纹：装备详情点「雕纹」→ `PopupBox_EquipageCarveExchange`（说明/当前雕纹次数 0/消耗 熔火石 100+乌金陨铁 20/「进入雕纹」）→ 3649 `StartCurve {armId}` 实抓 `body=2 0801` → 客户端 `Menu_EquipageCarve` 打开但报 `Menu_EquipageCarve.lua:306 currentCurve nil`（缺 3650 mapId + 552 curveInfo），雕纹地图/节点/属性组/青石刻刀/里程碑为多层系统，未在本轮实现（r2797）；② 符文石：装备详情点槽位 → `Menu_EquipageCameoMess`（3 槽位 + 镶嵌按钮，无 C2S 请求），3678–3687 未实现（r2801）；③ 3607 ForgeArms 在已加载脚本中无 UI 调用方（仅通用映射），客户端锻造走 492。
6. 本轮测试前置：为复现装备详情入口注入 6 件装备+6 类碎片各 10+材料 25034=2000/25035=500/25036=50（`_save_before_r175.json`）；排行榜本身在干净存档下实机（无需注入）。收尾已恢复 `_save_before_r173.json` 干净存档 → 默认重启 → 主城 r2819；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035/25036。

## 4. 证据与文档

- 实机日志：`analysis\r175_leaderboard_live_log.txt`（76 行：21:59 雕纹 3649/3650 generic-empty；22:00:48 修复前 506→generic-empty 507；22:05–22:09 506/507/936/937 各页签含 rankId 52/57/59/11/58/5；Login_C2S）。
- 截图（`docs/screenshots/`）：853 雕纹兑换弹窗勘查（r2797）；854 符文石界面勘查（r2801）；855 修复前排行榜空数据（r2800）；856 个人势力值榜自身上榜（r2802）；857 修复前联盟榜占位行对照（r2804）；858 修正版个人势力值（r2812）；859 首占空榜（r2813）；860 个人战功空榜（r2816）；861 联盟势力值空榜（r2817）；862 干净主城（r2819）。
- 文档：清单 H7 行/§CS Round 175、README §146、update-record §171、HEADER（保持 D10 R169 口径与 D16 重置口径原文；D16 无新增实现）。
- 单测：`Round175LeaderboardTests` 2 项 → 全量 **222 OK**。

## 5. 下一批

- **D16**：雕纹 Curve（3649–3654 起步需内存转储取 `Menu_EquipageCarve`/地图脚本 + 552 curveInfo；下一轮优先）或符文石 3678–3687（需符文石道具/属性配置）→ **D15** 判定源（如需运行时打点）→ **H7** 其余榜（战功/首占/联盟需先有对应系统）→ D10 剩余。
