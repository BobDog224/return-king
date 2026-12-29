# -*- coding: utf-8 -*-
"""Round 154 文档更新：D15 后续 天赋核心 841/843 服务端+单测（UI 入口未定位 ⚠️）；839/觉醒 schema 缺失。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 154（2026-12-29）**：**D15 后续——天赋核心 841 镶嵌 / 843 吞噬升级（服务端+单测；UI 入口未定位 ⚠️）**——"
    "`cs_hero.pb`：841 `HeroTalentCorePositionSet{heroId,talentId,coreItemId}→842`、843 `HeroTalentCoreEat{coreItemId,foodCoreItemId[]}→844`；`proto_HeroInfo.talentCoreItem(4)` `proto_HeroTalentCoreItem{id,confId,level,exp,subAttrId,bindHeroId}`（空发 `4004=true`）；"
    "新增 `server/hero_talent_core.py` + `game_logic` 路由 + 552 下发；自建数值 ⚠️（狗粮经验=100×等级、L→L+1 需 100×L、上限 10、绑定核心不可作狗粮；节点位置仅服务端保存，官方 core 无 talentId 字段）。"
    "839 `HeroTalentReset` / 觉醒 5294–5297/5377/5378（`HeroAwaken*`）在 `apk_net_pb` 无 message schema → 未实现（不伪造字段 ⚠️）。单测 **191→193 OK**（Round154TalentCoreTests 2 项）。本轮未改存档（干净）。"
    "**下一批：D13 1031/244/490 入口核对 → D10 剩余（海报内容/复刻选池抽卡）→ D15 剩余（839/觉醒 schema、第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。**"
)

README_SEC = """
## 125. Round 154（2026-12-29）：D15 后续——天赋核心 841 镶嵌 / 843 吞噬升级 服务端+单测（UI 入口未定位 ⚠️，193 项测试）

- **目标**：按监督批次推进 D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽口径）。
- **协议/字段**：
  - `cs_hero.pb`：**841 `HeroTalentCorePositionSet {1:heroId, 2:talentId, 3:coreItemId}` → 842（空）**；**843 `HeroTalentCoreEat {1:coreItemId, 2:repeated foodCoreItemId}` → 844（空）**；`837 HeroTalentUp {heroId, talentId, auto}`。
  - `attr_combine.pb`：`proto_HeroInfo.talentCoreItem(4) repeated proto_HeroTalentCoreItem{1:id, 2:confId, 3:level, 4:exp, 5:subAttrId, 6:bindHeroId}`（空时 `talentCoreItem_is_cleared(4004)=true`）；官方 `proto_HeroTalentCoreItem` **无 talentId/节点位字段**（节点位置仅服务端内部保存，客户端展示口径未确认 ⚠️）。
  - **839 `HeroTalentReset`**：仅 `ResKeywords.pb` 有名字，`apk_net_pb` 无 message schema → 未实现（不伪造字段 ⚠️）；**觉醒 5294–5297/5377/5378 `HeroAwaken*`**：`apk_net_pb` 无 schema → 未实现 ⚠️。
- **服务端（`server/hero_talent_core.py` 新增 + `game_logic` 路由 + `player_data`）**：
  - `Player.talent_cores` 新字段；`_hero_info` 发 `heroInfo.talentCoreItem(4)`（空发 4004=true）。
  - 841 → 842+552：校验 hero/talentId(1..8)/core；同节点旧核心解绑、核心改绑（一个核心只绑一个位置）。
  - 843 → 844+552：自建数值 ⚠️：狗粮经验=`100×狗粮等级`；L→L+1 需 `100×L`；上限 10；狗粮须未绑定、不可重复、不可吃自己；吞噬后狗粮移除；失败不扣。
  - 错误：`HERO_NOT_FOUND` / `TALENT_NOT_FOUND` / `CORE_NOT_FOUND` / `NO_FOOD_CORE` / `FOOD_IS_SELF` / `FOOD_DUPLICATE` / `FOOD_NOT_FOUND` / `FOOD_BOUND`；失败 `error_code=1` 不存盘；成功日志 `TalentCore …`。
- **单测（191→193 OK）**：`Round154TalentCoreTests` 2 项（①空背包 552 4004=true；841 镶嵌/同节点替换/改绑/3 类错误 + 552 field4 解析；②843 吞噬升级 Lv1→2 exp100、552 field4 核对、6 类错误不扣、继续吞噬 Lv3 exp0）。`run-tests.cmd` All tests passed。
- **未完成 ⚠️**：841/843 **UI 入口未定位** → 仅服务端+单测（无实机画面/日志/存档证据）；839/觉醒/837 未实现；天赋核心数值与节点映射为自建；第二装配槽实机口径本轮未复查（R147 记录客户端仍显示未达成）。
- **边界**：本轮未改存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；无新截图/实机日志（如实）。
- **证据/文档**：`analysis/r154_talent_core_evidence.md`、`server/hero_talent_core.py`、`Round154TalentCoreTests`；清单 D15/§CS Round 154、README §125、update-record §150。
- **下一批**：D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D10 剩余（`PopupBox_LotteryPoster` 海报内容核实、复刻选池/抽卡）→ D15 剩余（839/觉醒 schema 若能从运行时内存/新包补全；第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。
"""

PLAN_SEC = """
## 150. Round 154（2026-12-29）：D15 后续 天赋核心 841/843 服务端+单测（UI 入口未定位 ⚠️，193 项测试）

- 协议：841 HeroTalentCorePositionSet{heroId,talentId,coreItemId}→842；843 HeroTalentCoreEat{coreItemId,foodCoreItemId[]}→844；proto_HeroInfo.talentCoreItem(4) proto_HeroTalentCoreItem{id,confId,level,exp,subAttrId,bindHeroId}（空 4004=true）；839/觉醒 5294+ 无 message schema → 未实现。
- 实现：新增 `server/hero_talent_core.py`（set_core_position/eat_core）；`game_logic` 路由（成功 552+842/844、失败不存盘、日志 TalentCore）；`player_data` Player.talent_cores + _hero_info 下发 field4/4004。
- 自建 ⚠️：狗粮经验 100×等级、升级 100×L、上限 10、绑定不可作狗粮；节点位置仅服务端保存（官方 core 无 talentId）。
- 单测 191→193 OK（Round154TalentCoreTests 2 项：552 4004/field4、841 镶嵌/替换/改绑/错误、843 吞噬/升级/错误不扣）；run-tests.cmd 全过。
- 未完成 ⚠️：UI 入口未定位（仅单测）；839/觉醒/837 未实现；第二装配槽口径未复查；本轮未改存档（干净）。
- 证据 `analysis/r154_talent_core_evidence.md`；文档 清单 D15/§CS Round 154、README §125、本 §150。
- 下一批：D13 入口核对 → D10 剩余 → D15 剩余 → D17 实机入口 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 154（2026-12-29）：D15 后续——天赋核心 841 镶嵌 / 843 吞噬升级（服务端+单测；UI 入口未定位 ⚠️，193 项测试）

- **目标**：推进 D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽口径）。
- **协议/字段**：`cs_hero.pb` 841 `HeroTalentCorePositionSet{heroId,talentId,coreItemId}→842`、843 `HeroTalentCoreEat{coreItemId,foodCoreItemId[]}→844`、837 `HeroTalentUp{heroId,talentId,auto}`；`proto_HeroInfo.talentCoreItem(4)` `proto_HeroTalentCoreItem{1:id,2:confId,3:level,4:exp,5:subAttrId,6:bindHeroId}`（空 `4004=true`）；官方 core 无 talentId 字段。839 `HeroTalentReset` / 觉醒 5294–5297/5377/5378 在 `apk_net_pb` 无 schema → 未实现（不伪造字段 ⚠️）。
- **服务端（R154）**：`server/hero_talent_core.py`（新增 `set_core_position`/`eat_core`）+ `game_logic` 路由（成功 `552+842/844`、失败 error 不存盘、日志 `TalentCore`）+ `player_data`（`Player.talent_cores` + `_hero_info` 发 field4/4004）。
- **自建规则 ⚠️**：841 talentId 1..8、同节点替换核心解绑旧核心、核心改绑；843 狗粮经验=100×狗粮等级、L→L+1=100×L、上限 10、绑定/重复/自己不可作狗粮、失败不扣；节点位置仅服务端内部保存。
- **单测（191→193 OK）**：`Round154TalentCoreTests` 2 项（552 空 4004=true + field4 解析；841 镶嵌/同节点替换/改绑/3 错误；843 吞噬 Lv1→2 exp100/继续 Lv3 exp0 + 6 错误不扣）；`run-tests.cmd` All tests passed。
- **未完成 ⚠️**：841/843 UI 入口未定位（仅单测，无实机画面/日志/存档证据）；839/觉醒/837 未实现；第二装配槽实机口径未复查；本轮未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）。
- **证据/文档**：`analysis/r154_talent_core_evidence.md`、`server/hero_talent_core.py`、`Round154TalentCoreTests`；清单 D15/本 §CS Round 154、README §125、update-record §150。（本轮无新截图/实机日志，如实。）
- **下一批**：D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D10 剩余（海报内容/复刻选池抽卡）→ D15 剩余（839/觉醒 schema、第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。
"""

D15_ROW = (
    "| D15 | 英雄天赋 837/1213/841-844、天赋核心、觉醒 | "
    "⚠️ 部分实机 ✅（1213 天赋激活 8 节点：曹操 8/8、腓力四世 I–IV 4/8 实机；**R154 天赋核心 841/843 服务端+单测，UI 入口未定位**；839/觉醒/837 无 schema 未实现；第二装配槽实机未闭环） | "
    "**Round 147 实机**：入口=英雄页「尚无天赋」横幅→`Menu_HeroTalentMain` 8 节点；1213 激活 8 节点（曹操 8/8、腓力四世 4/8），属性/战力/重登核对；`PopupBox_ItemGetWay` 技能槽解锁文案（20 级/固有 Lv10/天赋 II）。"
    "**Round 154（D15 后续）**：新增 `server/hero_talent_core.py` + `game_logic` 路由 + 552 `heroInfo.talentCoreItem(4)`：841 天赋核心镶嵌（`{heroId,talentId,coreItemId}`→842；同节点替换/改绑；自建 ⚠️）、843 吞噬升级（`{coreItemId,foodCoreItemId[]}`→844；经验=100×狗粮等级、L→L+1=100×L、上限 10、绑定/重复/自己不可作狗粮；自建 ⚠️）；空背包 552 发 `4004=true`。单测 191→193 OK（Round154TalentCoreTests 2 项）。**未实现 ⚠️**：839 `HeroTalentReset` 与觉醒 5294–5297/5377/5378 在 `apk_net_pb` 无 message schema（不伪造字段）；837 `HeroTalentUp` 未实现；841/843 UI 入口未定位（仅单测）；第二装配槽实机口径未复查。 | "
    "**Round 147–154 证据**：`analysis/r147_hero_talent_evidence.md`、`r154_talent_core_evidence.md`、`server/hero_talent_core.py`、`Round154TalentCoreTests`、图 638–661 等（R147）；R154 无新截图（如实） |"
)


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 125. Round 154" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 150. Round 154" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    idx = next(i for i, l in enumerate(L) if l.startswith("| D15 |"))
    cells = L[idx].split(" | ")
    assert len(cells) == 5, (len(cells), L[idx][:80])
    L[idx] = D15_ROW
    s = "\n".join(L)
    if "## CS. Round 154（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
