# H11 发展方略门槛缺陷收口（Round 124，2026-12-28）：story-1004 合并表来源 + 服务端修正 + 19500 点实机

## 1. 根因（监督项 ①）
- 客户端跑 **story 1004**，配置加载器（`Mgr/CfgMgr.lua` `merge cfg:` / `tmerge cfg:`）会把 `pbin_story/data_story_1004/` 下的覆盖表合并进基础表：
  - `LordSkillBaseConfigData_merge.pbin`（20424B，59 行；`_merge` 表）→ **覆盖 24 个节点（两棵树 tier5–10）的 `field16 = unlockPoints`**。
  - 合并后 `unlockPoints`（两棵树一致）：**1000 / 3000 / 6000 / 10000 / 13000 / 16000 / 19000 / 22000 / 25000 / 28000**。
  - 与实机树上标签逐项一致：tier1–4 = 1000/3000/6000/10000；tier5 = **13000**、tier6 = **16000**、tier7 = **19000**、tier8 = **22000**、tier9 = **25000**、tier10 = **28000**（图 456/r1781、457/r1778、466/r1771，3× 放大核对数字）。
- 基础表 `pbin/LordSkillBaseConfigData.pbin` 的 field16 为 **15000/20000/25000/30000/40000/50000**（未合并旧值）；R116–R123 服务端只读了基础表（`analysis/decrypted_pbin/` 副本），导致 **服务端门槛高于客户端**：19500 点时 tier6（旧 20000）与 tier7（旧 25000）被服务端误拒 `POINTS_NOT_ENOUGH`（R122 实机 50701 被拒即此缺陷）。
- 合并表只改 field16/文本（field7/8/4 文案等，非节点效果）；节点效果 field2（attr/value/power）**未变**（已逐行 diff base vs merge：仅 24 个节点 field16 + 文本变化）。

## 2. 修正（服务端）
- `server/lord_skill_data.py`：
  - `LORD_SKILL_TIERS` → `(1000, 3000, 6000, 10000, 13000, 16000, 19000, 22000, 25000, 28000)`（供 `_lord_skill_tree_level` 推导 techLevel/cultureLevel）。
  - 40 个节点 `threshold` 同步为合并值（tier5–10：13000/16000/19000/22000/25000/28000；tier1–4 不变）；docstring 注明数据源 = 基础表 + story-1004 `_merge` 表，旧值不采用。
- `learn_lord_skill`（260 校验）与 `_lord_skill_tree_level` 自动使用新门槛；`_lord_skill_info` 的 techLevel/cultureLevel 随之修正（19500 点 → 层 7）。
- 测试：更新旧断言（`test_lord_skill_260_learn_tree_exclusivity_and_lord_skill_info`：19500 点 cultureLevel 5→**7**）；新增 `test_lord_skill_thresholds_story_merge_tiers_and_boundaries`（断言 `LORD_SKILL_TIERS` 与 40 节点门槛=合并值；树层边界 999…28000；19500 点两树 tier1–7 可学、tier8 被拒；260 帧实学 60601 / 50701 成功、50801 `POINTS_NOT_ENOUGH`）。**149 项全绿**。

## 3. 实机收口（23:19–23:27；冷启动客户端 pid 14009；服务端 23:19 重启载入 R124；点数 19500/19500）
- 发展方略 → 文化发展：左拖后树标签 **6000/10000/13000/16000**（图 466/r1771），再左拖 **19000/22000/25000…**（r1770，文化侧同序列）。
- 学 **60501 深水捕捞**（tier5=13000）：`260 08d5d8031000` → `SetSkillGroup skill=60501 learned (total=10)`（23:21:53.708；图 458/r1772：捕鱼积分 +25%、战力 +1000）。
- 学 **60601 独立作战**（tier6=16000）：`260 08b9d9031000` → `SetSkillGroup skill=60601 learned (total=11)`（23:22:49.361；图 459/r1776：单人出战时攻击 +10%、战力 +1000）。
- 技术改良：标签 **6000/10000/13000/16000**（图 457/r1778）→ 左拖 **19000/22000/25000/28000**（图 456/r1781）。
  - 学 **50601 采集术**（tier6=16000）：`260 08a98b031000` → learned (total=12)（23:23:30.215；图 460/r1779：资源点采集速度 +100%）。
  - 学 **50701 灌溉术**（tier7=19000）：`260 088d8c031000` → **learned (total=13)**（23:24:09.525；图 461/r1782：19000 高亮、大地图食物产量 +10%）——**同 19500 点在 R122 被旧门槛 25000 误拒 `POINTS_NOT_ENOUGH`（图 438/r1729），修正后被接受**。
- **tier8 边界（客户端自身拦截，与合并值一致）**：点 50801 独行精兵（tier8=22000）→ 弹窗底部 **“还差 2500 点数可以改良该技艺”** + 按钮「前往获取」（图 462/r1784；22000−19500=2500）→ 点击进入 `PopupBox_ItemGetWay`「发展方略技术点数获取」（图 463/r1785：清剿普通/稀有蛮族获得点数）；**未发 260**（客户端不发出必然被拒的请求；服务端对 50801 的 `POINTS_NOT_ENOUGH` 拒绝由单测覆盖）。
- 存档：`lord_skill_learned` 13 节点（tech 50101/50201/50301/50401/50501/50601/50701 + culture 60102/60201/60301/60401/60501/60601）；`lord_skill_points` 仍 19500/19500（不消耗）。

## 4. 60601 实机战力对照（打野 1327/1182）
- 已学攻击节点：50401(+20%) + 60401(+10%) + 60601(+10%) = **×1.4**；base team_power=23379 → 期望 **32731**（round(23379×1.4)=32731）。
- 23:25:41 `1042→1043 (776B)`（4 怪全活）→ 23:25:47.551 `1326` → 23:25:47.552 **`1327 (81B)` hex `…0a1c080c1500b6ff46…` → field2 = 32731.0**（图 464/r1788：`Menu_MarchFloat` 行军 00:00:12、消耗体力 15）。
- 出征 → 确定出征 → 强行出征（图 r1790）→ 舰船提醒 → 坚持出征 → 23:26:30.029 `1182` → **`HeroMarch START(1182) march=9700773870309 target=9100000001 conf=211 heroes=[14, 18, 16] power=32731`**（R123 同队为 30393 → 32731，+10% 来自 60601）。
- 23:26:42.437 `tick: march 9700773870309 arrived target=9100000001 won=True exp=600 items={2020:500,2021:500,7003:30} first=False copper=3000`（图 465/r1792）。
- 存档：items 2020/2021/7003=**2000/2000/120**；`coins['2']=362425`、`coins['15']=1000001644`；heroes 14/18/16 Lv30；kills `{211:5}`、dead `["9100000001"]`、marches `[]`。

## 5. 附带：体力恢复实机旁证（R123 遗留）
- 23:12:40 扣体后存档 `lord_energy=85`、`inc=1798470760766`；23:26:30 实机消耗日志 **`HeroHunt ENERGY spend=15 left=72`** → 消耗前体力 = **87**（85 + 2 点，13 分 50 秒 = 830s ÷ 360s → +2），恢复锚点推进到 `inc=1798471480766`（=原锚点+2×360000）→ **360s/点恢复规则实机对账成立**（R123 当时只有数据层/单测证据）。

## 6. story-1004 覆盖表清单（后续数据源对齐线索，本轮未改）
`pbin_story/data_story_1004/` 含大量 `_replace/_merge/_tmerge` 覆盖表，其中与服务端数据相关且尚未对齐的例如：`CityBuildingBasicConfData_merge`、`CityBuildingLevelUpConfData_merge`、`HeroLvConfigData_merge`、`MonsterUnitConf_merge`、`MilestoneItemConfData_merge`、`CombatHeroSkillConf_*_merge`、`HeroRecommend_1_merge`、`BuildingPowerConf_replace`、`HeroLotteryPreview_replace`、`HeroRecruit*_replace`、`MonsterHurtRewardGroupConfData_merge` 等；`MiscConf_tmerge`（仅 patch outsideConf.48=700）与 `MonsterMiscConf_tmerge` 亦在其中。后续做 H3 里程碑/E3/B 系列数据对齐时须以 story-1004 覆盖后为准（`Mgr/CfgMgr.lua` 合并逻辑）。

## 7. 结论与遗留
- **门槛缺陷已收口**：根因 = 服务端未加载 story-1004 `LordSkillBaseConfigData_merge.pbin`；已改节点表+校验+层等级+单测；19500 点实机：UI 标签（13000/16000/19000/22000/25000/28000）与服务端门槛一致（tier7 实学成功、tier8「还差 2500 点数」被客户端拦截、旧误拒的 50701 现可学）。
- 遗留（如实）：60601 现已实机（1327/1182=32731）；61001 仍不可学（tier10=28000 > 19500，仅单测）；60101 训练速度仅单测；防御/组队/资源点/采集/城墙/寻访/领地类节点未接线；「战力 +1000」展示位未定位；`_merge` 对其它配置表的影响未逐一对齐（见 §6，后续大项时处理）。
- 日志摘录：`analysis/r124_threshold_server_log.txt`（16 行）；图 456–466。
