# -*- coding: utf-8 -*-
"""Round 156 文档更新：D15 第二装配槽口径——proto_HeroSkill.category(5) 补发 + 实机复核（仍未达成 ⚠️，194 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 156（2026-12-29）**：**D15 第二装配槽口径——`proto_HeroSkill.category(5)` 补发（1 主将/2 固有/3 装配）+ 孙武天赋 I–IV/兵者诡道 Lv10/阶10 实机复核**——"
    "在 552 `hero.skill(7)` 与 `heroInfo.skill(13)` 补发 category；单测 193→**194 OK**（Round156HeroSkillCategoryTests）。"
    "实机 `PopupBox_ItemGetWay`「解锁技能槽位」：孙武初始=20级已达成/兵者诡道前往/天赋II前往（r2443）；注入天赋 I–IV → 天赋II **已达成**、兵者诡道仍前往（r2444）；再补 200063 Lv10+阶10+category=2 → 仍前往（r2446）；本地核对 552 中 200063 `{level:10,stage:10,category:2}` 已正确下发 → **客户端“固有技能等级达到10级”判定源仍未明，第二装配槽实机未闭环 ⚠️**（R147 注入对象本身正确：孙武固有=兵者诡道=200063、腓力四世=200060）。"
    "存档已恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms）。**下一批：D10 海报内容定位 → D15 第二装配槽判定源（内存定位）/839/觉醒 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。**"
)

README_SEC = """
## 127. Round 156（2026-12-29）：D15 第二装配槽口径——`proto_HeroSkill.category(5)` 补发 + 孙武天赋/兵者诡道 Lv10 实机复核（仍不达成 ⚠️，194 项测试）

- **目标**：推进 D15 第二装配槽实机口径（R147 注入固有技能 Lv10 后客户端仍显示未达成）。
- **代码修正**：`proto_HeroSkill.category(5)`（HeroSkillCategory：1 主将技 genera / 2 固有技能 inherent / 3 装配技能 equipSkill）此前 552 的 `hero.skill(7)` 与 `heroInfo.skill(13)` 均未下发；R156 按 `HERO_SKILLS[hero]` 基技能顺序补发（index0→1、index1→2、其余→3），改动 `player_data._hero_entry` / `_hero_info`。
- **实机复核（`PopupBox_ItemGetWay`「解锁技能槽位」）**：
  - 孙武（14）初始（r2443）：`孙武达到20级` 已达成；`兵者诡道技能达到10级` 前往；`激活天赋II阶` 前往。
  - 注入 孙武 `talents=[I,II,III,IV]`（activate）+ `兵者诡道 200063 level=10`（r2444）：20级 已达成、**天赋II 已达成**、兵者诡道仍「前往」。
  - 再补 `200063 stage=10`、`200016 stage=10` + category（r2446）：仍为 已达成 / 前往 / 已达成。
  - 本地核对 552：`hero14 skill7` = `{1:200016,2:1,3:1,5:1,6:14}`、`{1:200063,2:10,3:1,5:2,6:14}`；`heroInfo.skill(13)` 同（200063 level=10）→ level=10/stage=10/category=2 均已正确下发，客户端仍未判定达成。
- **结论**：R147 现象复现；排除“注入错技能”（孙武固有=兵者诡道=200063；腓力四世固有=200060；R147 注腓力四世 200060 正确）、天赋状态、等级/阶/category 假设 → 客户端「兵者诡道技能达到10级」**判定数据源仍未明**（可能另一字段/消息/升阶历史/本地技能表）；**第二装配槽实机装配仍未闭环 ⚠️**；服务端 `equip_skill_slots` 三条件实现+单测保持（1018 slot=1 仅单测）。
- **单测（193→194 OK）**：`Round156HeroSkillCategoryTests`（给孙武配第三技能 200034 → hero.skill(7) category `{200016:1,200063:2,200034:3}`；heroInfo.skill(13) 同）。`run-tests.cmd` All tests passed。
- **存档**：注入 孙武 talents I–IV / 200063 Lv10 阶10 / 200016 阶10（及前一步腓力四世 16 talents I–IV、200060 Lv10）；已恢复 `analysis/_save_before_r156_slot2.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 均 Lv1 阶1；wish_season=10087）；客户端退回主城（r2447）。
- **边界**：本轮为“口径排查+字段修正+单测”，无实机功能闭环；第二装配槽判定源待内存定位（`Menu_HeroListN`/`PopupBox_ItemGetWay` 相关 Lua 常量/字段）；无 1018/1213 请求（注入态直接改存档）。
- **证据/文档**：`analysis/r156_slot2_category_evidence.md`、`r156_slot2_live_log.txt`（5 行 Login_C2S）、图 707–710；清单 D15/§CS Round 156、README §127、update-record §152。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位 → D15 第二装配槽判定源（内存定位）/839/觉醒 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
"""

PLAN_SEC = """
## 152. Round 156（2026-12-29）：D15 第二装配槽口径——proto_HeroSkill.category(5) 补发 + 实机复核（仍不达成 ⚠️，194 项测试）

- 代码：`player_data._hero_entry`/`_hero_info` 给 skill(7)/skill(13) 补发 `category(5)`（1 主将/2 固有/3 装配）；单测 Round156HeroSkillCategoryTests（193→194 OK）。
- 实机（PopupBox_ItemGetWay 解锁技能槽位）：孙武初始=20级已达成/兵者诡道前往/天赋II前往（r2443）；注入天赋 I–IV → 天赋II 已达成、兵者诡道仍前往（r2444）；再补 200063 Lv10/阶10+category → 仍前往（r2446）；552 核对 200063 `{level:10,stage:10,category:2}` 正确下发 → 客户端判定源未明，第二装配槽未闭环 ⚠️；R147 注入对象本身正确。
- 存档：注入 孙武 talents/200063 等；已恢复 `_save_before_r156_slot2.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/200063&200060 Lv1/无 talents）；客户端回主城 r2447。
- 证据 `analysis/r156_slot2_category_evidence.md`、`r156_slot2_live_log.txt`（5 行）、图 707–710；文档 清单 D15/§CS Round 156、README §127、本 §152。
- 下一批：D10 海报内容定位 → D15 第二装配槽判定源/839/觉醒 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 156（2026-12-29）：D15 第二装配槽口径——`proto_HeroSkill.category(5)` 补发 + 孙武天赋 I–IV/兵者诡道 Lv10 实机复核（仍不达成 ⚠️，194 项测试）

- **目标**：排查“第二装配槽”实机未解锁口径（R147：注入固有技能 Lv10 后客户端仍显示未达成）。
- **代码修正**：`player_data._hero_entry` / `_hero_info` 在 `hero.skill(7)` 与 `heroInfo.skill(13)` 补发 `category(5)`（HeroSkillCategory：1 主将技 / 2 固有技能 / 3 装配技能；按 `HERO_SKILLS[hero]` index0→1、index1→2、其余→3）。
- **实机（图 707–710，`PopupBox_ItemGetWay`「解锁技能槽位」）**：孙武初始=20级已达成/兵者诡道前往/天赋II前往（r2443）；注入 `talents I–IV` + `200063 level=10` → 20级 已达成、**天赋II 已达成**、兵者诡道仍「前往」（r2444）；再补 `200063 stage=10`、`200016 stage=10`+category → 仍 已达成/前往/已达成（r2446）。本地核对 552：`hero14 skill7` 200063 `{level:10, stage:10, category:2}` 正确下发、`heroInfo.skill(13)` 同 → **客户端“固有技能等级达到10级”判定源未明，第二装配槽实机未闭环 ⚠️**；R147 注入对象本身正确（孙武固有=兵者诡道=200063、腓力四世=200060）。
- **单测（193→194 OK）**：`Round156HeroSkillCategoryTests`（hero.skill(7) category `{200016:1,200063:2,200034:3}`；heroInfo.skill(13) 同）；`run-tests.cmd` All tests passed。
- **存档**：注入 孙武 talents I–IV / 200063 Lv10 阶10 / 200016 阶10（及前一步腓力四世 16 talents I–IV、200060 Lv10）；已恢复 `analysis/_save_before_r156_slot2.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 均 Lv1 阶1；wish_season=10087）；客户端退回主城（r2447）。
- **边界**：本轮为口径排查+字段修正+单测，无实机功能闭环；无 1018/1213 请求（注入态直接改存档）；第二装配槽判定源待内存定位（Menu_HeroListN/PopupBox_ItemGetWay Lua 常量）。
- **证据/文档**：`analysis/r156_slot2_category_evidence.md`、`r156_slot2_live_log.txt`（5 行 Login_C2S）、图 707–710；清单 D15/本 §CS Round 156、README §127、update-record §152。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位 → D15 第二装配槽判定源/839/觉醒 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 127. Round 156" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 152. Round 156" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    i = next(k for k, l in enumerate(L) if l.startswith("| D15 |"))
    cells = L[i].split(" | ")
    assert len(cells) in (4, 5), (len(cells), L[i][:80])
    add = ("**R156 第二装配槽口径**：补发 `proto_HeroSkill.category(5)`（1 主将/2 固有/3 装配）；实机 `PopupBox_ItemGetWay`：孙武注入 天赋 I–IV + 兵者诡道 Lv10/阶10 后 20级/天赋II 已达成、"
           "“兵者诡道技能达到10级”仍前往（552 已正确下发 level=10/stage=10/category=2）→ 判定源未明，**第二装配槽实机仍未闭环 ⚠️**（单测 194 OK；见 §CS Round 156）。")
    cells[3] = cells[3].rstrip() + " " + add
    cells[2] = cells[2].rstrip() + "；R156：补 category(5)+孙武 Lv10/阶10 实机仍不达成"
    L[i] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 156（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
