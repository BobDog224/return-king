# -*- coding: utf-8 -*-
"""Round 147 文档更新：D15 英雄天赋（1213/552 实机）+ D16 勘查。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 147（2026-12-29）**：**D15 英雄天赋从 ❌ → 部分实机 ✅（官方对照 ⚠️）**——"
    "找到入口（英雄页「尚无天赋」→`Menu_HeroTalentMain` 8 节点 + `PopupBox_HeroTalentActive` 信物背包/一键放入/激活）；实机抓包 **`1213 ActivateHeroTalent`**"
    "（`talentId=1..8` 对应节点 I–VIII；客户端自动携带 `traitId`：III=304002、曹操 V/VI/VII/VIII=305008/306003/307001/308001），"
    "服务端 `hero_talent.py` 校验等级/前置/信物颜色数量/拥有→扣「任意紫/橙信物」（官方 ItemConfData type 77/78）→552 `proto_Hero.talent(18)`（含 specialTalentTrait）；"
    "**曹操 18 节点 I–VIII 8/8、腓力四世 16 节点 I–IV 4/8 实机激活**；III 谋略+20、VII 谋略/守备+13（腓力 252.90→272.90；曹操 313.50→326.50/256.50→289.50、战力 9975→10435）；"
    "重登保持（552 10994B）、干净档恢复（曹操 30 级尚无天赋 210/231/189/105）。节点 II 解锁第二装配槽需固有技能 Lv10（弹窗三项条件实机；注入 Lv10 后客户端仍显示未达成→口径未明，第二槽实机未闭环；服务端三条件+单测）；"
    "天赋核心 841/843、重置 839、觉醒 5294+ 未做。**D16 装备/武器仅勘查未实现**（武器/装备表可读 + 协议已列；英雄页无入口）。单测 177→179（`Round147HeroTalentTests`），图 629–662。"
    "R146 心愿（保底强制/539 三槽/330/跨赛季/7003）与 R145 D13 属性点保持。**D9 官方阈值仍 ⚠️（AOEPBIN）；下一批 D16 武器/装备 → 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。**"
)

README_SEC = """
## 118. Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（179 项测试）

- **目标**：按监督批次勘查 D15/D16——`HeroTalentConfData`（98KB AOEPBIN 不可读）/`HeroTalentTraitConfData`（可读 25 行）可读性与入口；把可做项做成真实客户端闭环，不伪造。
- **入口与 UI 数据（实机）**：英雄页「尚无天赋」横幅 → `Menu_HeroTalentMain` 8 节点 I–VIII（锁）；点节点显示名/描述/激活需求；「激活」→ `Menu_HeroTalentActive`（信物背包、「一键放入」、激活）；成功后 `PopupBox_HeroTalentActiveSuccess`。8 节点（talentId 1..8）：I 统兵之才(Lv15/紫×2) → II 技能修行(Lv20/前置I/橙×2) → III 谋略专精(Lv25/前置II/紫×5) → IV 合众之力(Lv30/前置III/紫×10) → V 统军战策(Lv35/前置IV/紫×10) → VI 兵法秘要(Lv40/前置V/紫×10) → VII 谋守双绝(Lv43/前置VI/紫×10) → VIII 铁壁防线(Lv45/前置VII/橙×4)。描述随英雄不同（腓力四世 V=“固有主动技能发动概率提升2.5%”，曹操 V=“每隔9秒随机获得减伤…”），`hero_talent.json` 支持 per-hero overrides。
- **服务端**：`server/hero_talent.py` + `hero_talent.json`（UI 原文 8 节点/overrides）+ `talent_tokens.json`（官方 ItemConfData type 77 英雄信物 158/78 通用信物 3→161 个，品质 field17：紫4/橙5）+ `talent_traits.json`（官方 HeroTalentTraitConfData 25 个）；`game_logic` `1213` 解析 `{1:heroId,2:talentId,3:items,4:traitId}` → 校验（英雄/天赋/已激活/等级/前置/trait/信物非空/颜色/数量/拥有，全通过才扣）→ 写 `hero["talents"]`（含 `specialTalentTrait`）+ `talent_cost` → 保存 → **552 → 1214**；失败 `1214 error_code=1`。`837 HeroTalentUp` 显式 `838 TALENT_UP_NOT_SUPPORTED`（当前树无升级）。`player_data`：`_hero_entry` 发 `talent(18)`（空则 `4018`）；`hero_property_values` 加 III 谋略+20、VII 谋略/守备+13（面板/战力自动生效）；`equip_skill_slots`（槽1 等级≥5；槽2 等级≥20+天赋 II+固有技能 Lv≥10）接入 1018 与 552 heroSkillSlot。
- **单测（177→179 OK）**：`Round147HeroTalentTests` 2 项：8 节点链式激活（含 trait 304002 存储/回传、混合紫信物、552 值、谋略/守备/战力、1018 slot=1 三条件门控、837 拒绝、他英雄独立、重登保持）与全部拒绝路径不部分写入（12+ 错误码）。
- **实机（13:29–13:42；图 629–662；`analysis/r147_hero_talent_live_log.txt` 315 行）**：注入态腓力四世/曹操 45 级 + 信物 23001=60/19201=30/23002=12。腓力 I–IV（trait III=304002）→ 谋略 **252.90→272.90**、横幅「IV 英雄天赋」、已装配避芒击惰 200065（1018 slot=0）；曹操 I–VIII 全激活（traits 304002/305008/306003/307001/308001；VII 一键放入自动 19201×4+23001×6）→ 守备 **313.50→326.50**、谋略 **256.50→289.50**、战力 **9975→10435**、横幅「VIII 英雄天赋」、树 8 节点全金「已激活」；重登（552 10994B）保持；信物扣减 23001 60→0、19201 30→26、23002 12→4，将印 27052 未动；恢复干净档（曹操 30 级尚无天赋 210/231/189/105）。
- **技能槽位（天赋 II 的实机边界）**：第 4 技能圈点击 → `PopupBox_ItemGetWay`「解锁技能槽位」：等级 20（已达成）/ 固有技能 Lv10（未达成）/ **激活天赋II阶（已达成）**；注入固有技能 200060 level=10（552 已核对）后客户端仍显示未达成 → 口径未明，**第二装配槽实机装配未闭环（⚠️）**；服务端按三条件实现（单测）。
- **D16 勘查（未实现）**：`HeroWeapon*`/`WeaponRecruit*`/`HeroWeaponFetterConf` 等 13 张表可读（未消费）；协议已列（武器 2545/2595/2603/2605/2628/2630/2660–2669；武器招募 3663–3701/3901/4017；装备 2964–2971；坐骑 1382/1383/1398/1399；皮肤 2816/2817；觉醒 5294–5297/5377/5378；神兵 5951–5953）；英雄页右上双剑=兵种专精 tooltip（非装备），未找到武器/装备入口。
- **边界（如实）**：官方对照 ⚠️（HeroTalentConfData AOEPBIN；节点数据=实机 UI 原文；trait 选择逻辑/1215 未实现；I/IV/V/VI/VIII 为兵种专精/全属性加成%/战斗效果，本服仅存状态）；实机覆盖曹操 8/8 + 腓力四世 4/8，其它英雄未逐一点击；第二装配槽 1018 slot=1 仅单测；天赋核心/重置/觉醒未实现；注入态已恢复干净档（`_save_before_r147_talent.json`）。
- **证据**：`analysis/r147_hero_talent_evidence.md`、`r147_hero_talent_live_log.txt`、`_save_before_r147_talent.json`、`_save_after_r147_talent_live.json`、图 629–662。
- **下一批**：D16 武器/装备（2628/2630 + 552 武器字段或 2964–2971，先定位入口）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余；D15 后续：天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径。
"""

PLAN_SEC = """
## 143. Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（179 项测试）

- 目标：D15/D16 勘查与可做项落地；HERO 天赋表 HeroTalentConfData 为 AOEPBIN（不可读），HeroTalentTraitConfData 可读 25 行；武器/装备系列表可读。
- 入口/协议：英雄页「尚无天赋」→ `Menu_HeroTalentMain`（8 节点）→「激活」`Menu_HeroTalentActive`（信物背包/一键放入）→ `1213 ActivateHeroTalent {1:heroId,2:talentId,3:items,4:traitId}`（1214 空包 + 552）；talentId=1..8=节点 I..VIII；traitId 自动携带（曹操 III/V/VI/VII/VIII=304002/305008/306003/307001/308001）；837 未由 UI 发出（服务端显式拒绝）。
- 服务端：`hero_talent.py`/`hero_talent.json`/`talent_tokens.json`（官方 type77/78→161 信物）/`talent_traits.json`（官方 25 trait）；game_logic 1213/837；player_data talent(18)+属性（III 谋略+20、VII 谋略/守备+13）与 equip_skill_slots（槽2 三条件）；147 新测试 2 项 → 179 OK。
- 实机（13:29–13:42；图 629–662；日志 315 行）：腓力四世 I–IV（谋略 252.90→272.90；已装配 200065；1018 slot=0）；曹操 I–VIII 全部激活（守备 313.50→326.50、谋略 256.50→289.50、战力 9975→10435、树全金「已激活」）；重登保持（552 10994B）；信物扣减 23001 60→0/19201 30→26/23002 12→4；恢复干净档。
- 技能槽位：`PopupBox_ItemGetWay`「解锁技能槽位」三条件（等级20/固有技能Lv10/天赋II）实机；天赋 II 已达成；注入固有 Lv10 后客户端仍显示未达成 → 第二装配槽实机未闭环，仅单测。
- D16 勘查（未实现）：HeroWeapon 等 13 表可读、协议 20+ 已列；英雄页双剑=兵种专精 tooltip，未找到武器/装备入口。
- 边界：官方对照 ⚠️；描述随英雄不同（腓力 V 覆盖）；天赋效果仅 III/VII 面板生效；天赋核心/重置/觉醒未做；注入态已恢复（`_save_before_r147_talent.json`）。
- 证据/文档：`analysis/r147_hero_talent_evidence.md`、`r147_hero_talent_live_log.txt`、`_save_after_r147_talent_live.json`、图 629–662；清单 D15/D16/§CS Round 147、README §118、本 §143。
- 下一批：D16 武器/装备（先定位入口；2628/2630 + 552 字段或 2964–2971）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（179 项测试）

- **目标**：按监督批次勘查 D15/D16（`HeroTalentConfData` 可读性/入口）并落地可做项；不伪造。
- **入口与 UI 数据（实机）**：英雄页「尚无天赋」→ `Menu_HeroTalentMain` 8 节点 I–VIII（锁）+ `PopupBox_HeroTalentDetail`；「激活」→ `Menu_HeroTalentActive`（信物背包/一键放入/激活）→ `PopupBox_HeroTalentActiveSuccess`。8 节点（talentId 1..8）：I 统兵之才(Lv15/紫×2)/II 技能修行(Lv20/前置I/橙×2)/III 谋略专精(Lv25/前置II/紫×5)/IV 合众之力(Lv30/前置III/紫×10)/V 统军战策(Lv35/前置IV/紫×10)/VI 兵法秘要(Lv40/前置V/紫×10)/VII 谋守双绝(Lv43/前置VI/紫×10)/VIII 铁壁防线(Lv45/前置VII/橙×4)（图 633–640）。描述随英雄不同：腓力四世 V=“固有主动技能发动概率提升2.5%”（r2266），曹操 V=“每隔9秒随机获得减伤…”；`hero_talent.json` 以 overrides 支持。信物候选=官方 ItemConfData type 77/78（紫=品质4、橙=品质5；将印 27052 不在列表，r2252a）。
- **协议/抓包**：`1213 ActivateHeroTalent_C2S {1:heroId, 2:talentId, 3:repeated ItemInfo, 4:traitId}` → 1214 空包 + 552；实机：腓力 I `100108101a0608d9b3011002`、II `100208101a0608dab3011002`、III `2082c712100308101a0608d9b3011005`（traitId=304002）、IV `100408101a0608d9b301100a`；曹操 I–VIII 全激活（trait：III=304002、V=305008、VI=306003、VII=307001、VIII=308001；VII items=[[19201,4],[23001,6]]）；552 `proto_Hero.talent(18)`。`837 HeroTalentUp` 无 UI 入口；服务端显式 `838 TALENT_UP_NOT_SUPPORTED`。
- **服务端**：`hero_talent.py`/`hero_talent.json`/`talent_tokens.json`（161 信物）/`talent_traits.json`（25 trait）；`game_logic` 1213（12 类错误码）/837；`player_data` talent(18)/4018、属性（III 谋略+20、VII 谋略/守备+13）、`equip_skill_slots`（槽1 等级≥5；槽2 等级≥20+天赋 II+固有技能 Lv≥10）。
- **单测（177→179 OK）**：`Round147HeroTalentTests` 2 项（8 节点链式激活/混合信物/trait/552/属性/战力/1018 三条件门控/837 拒绝/他英雄独立/重登；全部拒绝路径不部分写入）。
- **实机（13:29–13:42；图 629–662；`analysis/r147_hero_talent_live_log.txt` 315 行）**：注入态腓力/曹操 45 级+紫橙信物。腓力 I–IV → 谋略 252.90→272.90、横幅「IV 英雄天赋」、装配避芒击惰 200065（1018 slot=0）；曹操 I–VIII → 守备 313.50→326.50、谋略 256.50→289.50、战力 9975→10435（r2283 弹窗 10435）、横幅「VIII 英雄天赋」、树 8 节点全金「已激活」；重登保持（552 10994B；r2289/r2290）；信物 23001 60→0/19201 30→26/23002 12→4，将印未动；恢复干净档（r2292/r2294）。
- **技能槽位**：`PopupBox_ItemGetWay`「解锁技能槽位」三条件——等级 20（已达成）/固有技能 Lv10（未达成→前往）/激活天赋II阶（已达成，r2271）；注入固有技能 200060 Lv10（552 skill7/skill13 已核对）后客户端仍显示未达成 → 口径未明，**第二装配槽实机装配未闭环**；服务端按三条件实现+单测。
- **D16 勘查（未实现，❌ 保持）**：HeroWeaponConf 8559B 等 13 表可读；协议已列（2545/2595/2603/2605/2628/2630/2660–2669、3663–3701/3901/4017、2964–2971、1382/1383/1398/1399、2816/2817、5294–5297/5377/5378、5951–5953）；英雄页右上双剑=兵种专精 tooltip（r2293），未找到武器/装备入口。
- **边界（如实）**：官方对照 ⚠️（AOEPBIN；节点数据=UI 原文；trait 选择/1215 未实现；I/IV/V/VI/VIII 无战斗/加成模型仅存状态）；实机覆盖曹操 8/8、腓力 4/8，其它英雄未逐一点击；第二装配槽 1018 slot=1 仅单测；天赋核心/重置/觉醒未实现；注入态已恢复。干净档重登后曾残留 Menu_HeroTalentMain 栈（r2291，客户端缓存显示），返回即正常。
- **证据/文档**：`analysis/r147_hero_talent_evidence.md`、`analysis/r147_hero_talent_live_log.txt`、`_save_before_r147_talent.json`、`_save_after_r147_talent_live.json`、图 629–662；清单 D15/D16/本 §CS Round 147、README §118、update-record §143。
- **下一批**：D16 武器/装备（先定位入口；2628/2630 + 552 字段或 2964–2971）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余；D15 后续：天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径。
"""

D15_OLD = "| D15 | 英雄天赋 837/1213/841-844、天赋核心、觉醒 | ❌ | 界面可见“尚天赋/30级解锁/25级解锁” | 未实现（AOEPBIN 天赋表未解密，条件 185/187/191 里程碑有关） |"
D15_NEW = (
    "| D15 | 英雄天赋 837/1213/841-844、天赋核心、觉醒 | "
    "**⚠️ 部分实机 ✅（1213 天赋激活 8 节点：曹操 8/8、腓力四世 I–IV 4/8 实机；属性/战力/重登/干净档；天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机未做；官方对照 ⚠️）** | "
    "**Round 147 实机**：入口=英雄页「尚无天赋」横幅→`Menu_HeroTalentMain` 8 节点；`1213 ActivateHeroTalent`（talentId 1..8=节点 I..VIII；客户端自动携带 traitId 304002/305008/306003/307001/308001 → 552 `talent(18)`）；消耗任意紫/橙信物（type 77/78；一键放入自动凑 4+6）；III 谋略+20、VII 谋略/守备+13（腓力 272.90；曹操 326.50/289.50，战力 9975→10435）；重登保持；节点 II 解锁第二装配槽需固有技能 Lv10（弹窗口径未明，第二槽实机未闭环，服务端三条件+单测）；天赋核心 `+` 无请求。 | "
    "**Round 147 证据**：`analysis/r147_hero_talent_evidence.md`、`r147_hero_talent_live_log.txt`、图 629–662；单测 177→179（`Round147HeroTalentTests`）；`HeroTalentConfData` AOEPBIN 不可读（节点数据=实机 UI 原文 8 节点/腓力 V 覆盖） |"
)
D16_OLD = "| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ❌ | 将印 item 270xx(IT_HeroGoldenSeal) 已识别 | 未实现 |"
D16_NEW = (
    "| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ❌ | **R147 仅勘查（未实现）**：武器/装备系列表可读（HeroWeaponConf 8559B、HeroWeaponFetterConf 6530B、HeroWeaponPropConf 3443B、HeroWeaponRefineLevelConf 366B、HeroWeaponTalentConf 1973B、WeaponRecruitRewardData 4541B 等 13 张）；协议已列（2545/2595/2603/2605/2628/2630/2660–2669、3663–3701/3901/4017、2964–2971、1382/1383/1398/1399、2816/2817、5294–5297/5377/5378、5951–5953）；英雄页右上双剑=兵种专精 tooltip（非装备），未找到武器/装备入口；将印 270xx(IT_HeroGoldenSeal) 已识别 | "
    "**Round 147 勘查**：见 `analysis/r147_hero_talent_evidence.md` §6；下一批优先武器（2628/2630 + 552 武器字段）或装备（2964–2971），先定位入口 |"
)


def main() -> None:
    # README
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    assert "## 118. Round 147" not in s
    s = s.rstrip("\n") + "\n" + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")
    # plan
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    assert "## 143. Round 147" not in s
    s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")
    # checklist
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    s = "\n".join(L)
    assert D15_OLD in s and D16_OLD in s
    s = s.replace(D15_OLD, D15_NEW, 1).replace(D16_OLD, D16_NEW, 1)
    assert "## CS. Round 147（2026-12-29）" not in s
    s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")


if __name__ == "__main__":
    main()
