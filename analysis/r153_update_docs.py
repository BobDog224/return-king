# -*- coding: utf-8 -*-
"""Round 153 文档更新：D17 剩余 1948/2936/1219/1905 服务端实现+单测（UI 入口未定位 ⚠️）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 153（2026-12-29）**：**D17 剩余——1948 兵种重置 / 2936 先天能力重置 / 1219 固有技能重置 / 1905 装配技能重置（服务端+单测；UI 入口未定位 ⚠️）**——"
    "新增 `server/hero_reset_ext.py` + `game_logic` 路由（成功 `552+空S2C`，失败 error 不存盘）+ `proto_Hero` 51 `selectSoldierAndStyleInfo` / 52 `inbornAbilibyInfo` 下发；"
    "自建规则（⚠️官方费用/细则未抓到）：1948 设 soldierType/selectSoldierCnt+1/1h 冷却；2936 used→0、清天赋、resetTimes+1、1 天冷却；1219 固有技能等级→1、返还技能点（第三技能须空或 Lv≤1）；1905 装配技能等级→1、返还技能点、保持装配；coinType 仅记录不扣费。"
    "单测 **188→191 OK**（Round153HeroResetExtTests 3 项：1948/2936/1219+1905 成功与错误分支、552 51/52 解析）。**本轮未改存档**（保持干净）。"
    "D16 状态列（R152 已按监督口径明示）、D10 复刻日历（R152 142 行热更表→PopupBox_LotteryPoster）保持。**下一批：D13 1031/244/490 入口 → D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽）→ D10 剩余 → D17 实机入口（若定位到）→ D16 仅入口线索明确时。**"
)

README_SEC = """
## 124. Round 153（2026-12-29）：D17 剩余——1948/2936/1219/1905 英雄重置扩展协议服务端+单测（UI 入口未定位 ⚠️，191 项测试）

- **目标**：按监督批次推进 D17 剩余（1948 兵种重置、2936 先天能力重置、1219 固有技能重置、1905 装配技能重置）；1346/5999 已在 R110/R132 实现。
- **协议/字段**：`ResetHeroSoldierType {heroId, soldierType}`、`ResetHeroInbornAbility {heroId}`、`ResetInherentHeroSkill {skillId, heroId, coinType}`、`ResetEquipSkill {skillId, heroId, coinType}`；`proto_Hero` 50 `battleType`、51 `selectSoldierAndStyleInfo{1:selectSoldierCnt,2:selectBattleTypeCnt,3:nextSelectSoldierTagSec,4:nextSelectBattleTypSec}`、52 `inbornAbilibyInfo{1:totalInbornAbilibyPoint,2:usedInbornAbilibyPoint,3:inbornAbiliby(proto_HeroTalent),4:resetTimes,5:nextCanResetTimeSec,6:version}`。客户端文案：“3技能是1级默认技能或处于未装配时，才能重置固有技能/装配了3技能时无法重置固有技能”（`Hero_Inherent_Reset_Fail`/`Hero_Skill_Unload_Fail`）；“重置兵种策略…重置后{1}内不可重新重置”（`Text_ResetSoldier`）。
- **服务端（`server/hero_reset_ext.py` 新增 + `game_logic` 路由 + `player_data._hero_entry` 51/52 下发）**：
  - 1948 → 1949+552：`hero.select_soldier={soldierType(0..5), selectSoldierCnt+1, nextSelectSoldierTagSec=now+3600}`；
  - 2936 → 2937+552：`inborn_ability.used→0`、`inbornAbiliby` 清空（返还 used 点）、`resetTimes+1`、`nextCanResetTimeSec=now+86400`（冷却中 `INBORN_RESET_CD`）、`total/version` 保留；
  - 1219 → 1220+552：固有技能（`HERO_SKILLS[heroId][1]`）等级→1，返还 `hero_skill_spent_points(level, quality)` 技能点；要求第三技能为空或 Lv≤1，否则 `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL`；非固有 `SKILL_NOT_INHERENT`；Lv1 `SKILL_AT_MIN_LEVEL`；
  - 1905 → 1906+552：额外装配槽技能等级→1、返还技能点、保持装配；未装配 `SKILL_NOT_EQUIPPED`；Lv1 `SKILL_AT_MIN_LEVEL`；
  - 失败一律 `error_code=1` 不存盘；成功日志 `ResetExt …`。
- **自建规则 ⚠️**：`coinType` 仅记录不扣费（官方语义未还原）；兵种重置冷却 1h、先天能力重置冷却 1 天、inborn 天赋数据结构/取值域为自建；1219/1905 按现有技能点 100% 返还口径。
- **单测（188→191 OK）**：`Round153HeroResetExtTests` 3 项（1948 成功+552 51 解析+非法参数；2936 清空/返还/冷却+552 52 解析；1219 成功/被第三技能阻断/非固有/最低级 + 1905 成功/最低级/未装配；技能点 +1520、+540 断言）。`run-tests.cmd` All tests passed。
- **未完成/边界 ⚠️**：**UI 入口未定位** → 1948/2936/1219/1905 仅服务端+单测（无客户端实机画面/日志/存档证据）；本轮未改存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；D17 仍 ⚠️（1333 四路径/1563/1040/5999 实机；1346/1948/2936/1219/1905 单测）。
- **证据/文档**：`analysis/r153_hero_reset_ext_evidence.md`、`server/hero_reset_ext.py`、`server/tests/test_protocol.py::Round153HeroResetExtTests`；清单 D17/§CS Round 153、README §124、update-record §149。（本轮无新截图/实机日志，如实。）
- **下一批**：D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径）→ D10 剩余（海报内容、复刻选池/抽卡）→ D17 实机入口 → D16 仅入口线索明确时（Menu_SelectHeroEquip→3620 EquipArms）。
"""

PLAN_SEC = """
## 149. Round 153（2026-12-29）：D17 剩余 1948/2936/1219/1905 服务端+单测（UI 入口未定位 ⚠️，191 项测试）

- 协议/字段：ResetHeroSoldierType{heroId,soldierType}、ResetHeroInbornAbility{heroId}、ResetInherentHeroSkill{skillId,heroId,coinType}、ResetEquipSkill{skillId,heroId,coinType}；proto_Hero 51 selectSoldierAndStyleInfo、52 inbornAbilibyInfo。
- 实现：新增 `server/hero_reset_ext.py`（4 函数）；`game_logic` 路由（成功 552+空 S2C、失败 error 不存盘、日志 ResetExt）；`player_data._hero_entry` 下发 51/52。
- 自建 ⚠️：coinType 不扣费仅记录；1948 冷却 1h、2936 冷却 1 天、天赋结构自建；1219 第三技能须空或 Lv≤1、返还技能点；1905 保持装配、返还技能点。
- 单测 188→191 OK（Round153HeroResetExtTests 3 项：成功/错误分支 + 552 51/52 解析 + 技能点 +1520/+540）；run-tests.cmd 全过。
- 未完成 ⚠️：UI 入口未定位 → 仅单测（无实机画面/日志）；本轮未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 hero_arms）；D17 仍 ⚠️（1333/1563/1040/5999 实机；1346/1948/2936/1219/1905 单测）。
- 证据 `analysis/r153_hero_reset_ext_evidence.md`；文档 清单 D17/§CS Round 153、README §124、本 §149。
- 下一批：D13 1031/244/490 入口 → D15 后续（天赋核心/839/觉醒/第二装配槽）→ D10 剩余 → D17 实机入口 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 153（2026-12-29）：D17 剩余——1948/2936/1219/1905 英雄重置扩展协议服务端+单测（UI 入口未定位 ⚠️，191 项测试）

- **目标**：推进 D17 剩余（1948 兵种重置、2936 先天能力重置、1219 固有技能重置、1905 装配技能重置）；1346/5999 已在 R110/R132 实现。
- **协议/字段**：`ResetHeroSoldierType{heroId,soldierType}`、`ResetHeroInbornAbility{heroId}`、`ResetInherentHeroSkill{skillId,heroId,coinType}`、`ResetEquipSkill{skillId,heroId,coinType}`；`proto_Hero` 51 `selectSoldierAndStyleInfo`、52 `inbornAbilibyInfo`。文案：“3技能是1级默认技能或处于未装配时，才能重置固有技能/装配了3技能时无法重置固有技能”；“重置兵种策略…重置后{1}内不可重新重置”。
- **服务端（R153）**：`server/hero_reset_ext.py`（新增 4 函数）+ `game_logic` 路由（成功 `552+1949/2937/1220/1906`；失败 `error_code=1` 不存盘；日志 `ResetExt …`）+ `player_data._hero_entry` 下发 field51/52。
- **自建规则 ⚠️**：1948 `select_soldier{soldierType(0..5),selectSoldierCnt+1,next+3600s}`；2936 `used→0`/清天赋/`resetTimes+1`/`next+86400s`（冷却 `INBORN_RESET_CD`）；1219 固有技能（`HERO_SKILLS[heroId][1]`）等级→1、返还技能点、第三技能须空或 Lv≤1（否则 `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL`）；1905 装配技能等级→1、返还技能点、保持装配；`coinType` 仅记录不扣费。
- **单测（188→191 OK）**：`Round153HeroResetExtTests` 3 项（1948 成功+552 51+非法参数；2936 清空/返还/冷却+552 52；1219 成功/阻断/非固有/最低级 + 1905 成功/最低级/未装配；技能点 +1520/+540）；`run-tests.cmd` All tests passed。
- **未完成 ⚠️**：**UI 入口未定位** → 4 协议仅服务端+单测（无实机画面/日志/存档证据）；本轮未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；D17 仍 ⚠️ 部分完成。
- **证据/文档**：`analysis/r153_hero_reset_ext_evidence.md`、`server/hero_reset_ext.py`、`Round153HeroResetExtTests`；清单 D17/本 §CS Round 153、README §124、update-record §149。（无新截图/实机日志，如实。）
- **下一批**：D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径）→ D10 剩余（海报内容、复刻选池/抽卡）→ D17 实机入口 → D16 仅入口线索明确时。
"""

D17_ROW = (
    "| D17 | 英雄重置/技能重置/无损重置（1333/1334、1346/1347、1563/1564、1040/1041、1948/2936/1219/1905、5999/6000） | "
    "⚠️ 部分实机 ✅ / 扩展协议仅单测 ⚠️（1333 四路径、1563 冷却、1040 洗点、5999 技能槽交换 实机；1346 实现+单测入口不可达；**R153 新增 1948/2936/1219/1905 服务端+单测，UI 入口未定位**） | "
    "**Round 110–132 实机**：1333（2056 券/2057 无损/免费冷却/帝国币自建）、1563 冷却三态、1040 洗点、1020 一键拆卸返还技能点、5999 交换当前/备用技能槽；1346 实现+单测（实机入口不可达）。"
    "**Round 153（D17 剩余）**：新增 `server/hero_reset_ext.py` + `game_logic` 路由（成功 552+空 S2C、失败不存盘）+ `proto_Hero` 51/52 下发：1948 兵种重置（soldierType/selectSoldierCnt+1/1h 冷却）、2936 先天能力重置（used→0、清天赋、resetTimes+1、1 天冷却）、1219 固有技能重置（等级→1、返还技能点；第三技能须空或 Lv≤1）、1905 装配技能重置（等级→1、返还技能点、保持装配）；`coinType` 不扣费仅记录（自建 ⚠️）。单测 188→191 OK。**未完成 ⚠️：4 协议 UI 入口未定位（仅单测）；1346 实机入口未达。** | "
    "**Round 153 证据**：`analysis/r153_hero_reset_ext_evidence.md`、`server/hero_reset_ext.py`、`Round153HeroResetExtTests`（本轮无新截图/实机日志，如实） |"
)


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 124. Round 153" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 149. Round 153" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    idx = next(i for i, l in enumerate(L) if l.startswith("| D17 |"))
    cells = L[idx].split(" | ")
    assert len(cells) == 5, L[idx][:80]
    L[idx] = D17_ROW
    s = "\n".join(L)
    if "## CS. Round 153（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
