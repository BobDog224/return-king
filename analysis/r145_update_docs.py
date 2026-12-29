# -*- coding: utf-8 -*-
"""Round 145 文档更新：D13 属性点 +20 对齐（实机）、1031/244 入口复核、历史句标记。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 145（2026-12-29）**：**D13 悬项「属性点 +0/+20」解决并实机对齐**——"
    "官方 `HeroStarConfig.giveAttrPoint` 仅 4★=20（其余 0；由客户端运行时读数还原：预览 4★=+20、5★=+0；R88 的 `[552,247]` 顺序修复后"
    "弹窗读当前新阶：3★→4★ 显示 +20、4★→5★ 显示 +0）；服务端新增 `HERO_STAR_ATTR_POINTS={4:20}`，`star_up_hero`/`surmount_hero` 在升到 4★ 时"
    "发放 `attr_point +20`（覆盖 246/490/4739/1031）；单测 175→176（`Round145StarAttrPointTests`）。实机：艳后 3★→4★（`246 body=4 08041004`，"
    "`attrPointGain=20 attrPoint=30`，弹窗 +20、战力 3570→3710、加点 10→30）→ 4★→5★（`08041005`，`attrPointGain=0`，弹窗 +0、战力 3850、加点仍 30）"
    "→ 重登保持（552 11,088B，hero4 attrPoint=30）→ 恢复干净档（艳后 3★/属性点 10），图 584–597。**1031/244 入口复核仍为负结果**"
    "（5★曹操进阶面板仅「已进阶」；英雄卡 1011/将印 27052 无「使用」；HeroNet 包装方法无已加载调用方；无 Surmount 配置表/“升红”文案）→ "
    "1031/244/490 继续仅单测、D13 仍 ⚠️。R144 D10 心愿接入（26 池/2199/2205/552 wishControl/493 field14，实机 376 池）与 R143 D18/D9 对齐保持。"
    "**D9 官方阈值仍 ⚠️（AOEPBIN）；下一批 D15/D16 天赋装备（先勘查可做项）→ 奖池推荐/复刻日历 → D17 剩余。**"
)

D13_OLD_STATUS = "| D13 | 一键升星 490、升红/指定道具进阶 1031、合成 244；碎片合成 1004；一键进阶 4739 | ⚠️ |"
D13_NEW_STATUS = (
    "| D13 | 一键升星 490、升红/指定道具进阶 1031、合成 244；碎片合成 1004；一键进阶 4739 | "
    "**⚠️（R145：属性点 +0/+20 已解决并实机——3★→4★ 发 attr_point +20、弹窗/预览均 +20、4★→5★ +0；1031/244/490 仅单测、入口仍未定位；"
    "246/4739/1004 实机）** |"
)

D13_END = "英雄页星级「+」→`Menu_HeroUpStarN`（图 391/r1563）沿用 |"
D13_APPEND = (
    " **R145 属性点对齐（实机，图 584–597；`analysis/r145_d13_attr_point_and_entry_evidence.md`）**："
    "官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；由客户端运行时读数还原 `StarConfig.giveAttrPoint`：目标 4★=+20（进阶面板 r2169）、"
    "5★=+0（r2173/R87）；R88 的 `[552,247]` 顺序修复后成功弹窗读当前新阶：3★→4★ 显示 **+20**（r2170）、4★→5★ 显示 **+0**（r2174）"
    "（R86/R88 时 +0 是当时 `[247,552]` 下读旧阶 3=0 所致）。服务端新增 `HERO_STAR_ATTR_POINTS={4:20}` + `_grant_star_attr_points`，"
    "`star_up_hero`/`surmount_hero` 升到 4★ 时 `attr_point += 20`、`attr_point_from_star += 20`，`info` 返回 `attrPointGain/attrPoint`；"
    "246/490/4739/1031 全部经此生效；2★→3★、4★→5★ 不发；初始/旧档 4★+ 不追溯（官方对照 ⚠️）。单测 175→176：`Round145StarAttrPointTests`"
    "（246 3→4 10→30、4→5 不变；2→3 不变、3→4 +20；1031/490/4739 均 +20；4739 预校验失败不扣不发；直接 info；初始 5★/4★ 不追溯）。"
    "实机：注入 19004×4（注入态）→ 艳后 3★（战力 3570、加点 **10**，图 587/588）→ 进阶层四阶“属性点 +20/需求 4/2”（图 589）→ "
    "`246 body=4 08041004` → `HeroStarUp hero=4 star=3->4 item=19004 cost=2 used=[(19004,2)] attrPointGain=20 attrPoint=30`（图 590 弹窗 +20、"
    "战力 3710）→ 4★ 面板（图 591）、加点 **30**（图 592）→ 五阶“+0/需求 2/2”（图 593）→ `246 body=4 08041005` → "
    "`attrPointGain=0 attrPoint=30`（图 594 弹窗 +0、战力 3850）→ 5★ 加点仍 **30**（图 595）→ 重登（552 11,088B；hero4 `attrPoint(22)=30`）"
    "加点 30 保持（图 596）→ 恢复干净档（艳后 3★ attr 10、无 19004；加点 10，图 597）。"
    "**1031/244 入口复核（负结果，图 584–586）**：5★ 曹操进阶面板仅「已进阶」、无升红/一键升星（r2161）；背包英雄卡 1011 布狄卡仅说明、"
    "无「使用」（r2163）；信物页将印 27052 仅说明、无「使用」（r2165）；`mem23` 扫描 `RequestComposeHero`/`RequestHeroSurmount` 仅存在于 "
    "HeroNet 方法名表（`0x2e34688`/`0x2e34808`）、无已加载调用方，`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 仅 UIName 元数据；"
    "APK 无 Surmount 配置表、TextClient 无“升红”文案 → 当前客户端可见 UI 无 1031/244/490 入口，协议/服务端/单测保留、不伪造入口。"
)

CS145 = """

## CS. Round 145（2026-12-29）D13 悬项：升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果，176 项测试）

- **目标**：D13 悬项「1031/244 入口、属性点 +0/+20」——定位并解决升星属性点差异；复核 1031（HeroSurmount）/244（ComposeHero）/490 入口。
- **属性点结论（已解决，实机 ✅ / 官方对照 ⚠️）**：官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；由客户端运行时读数闭合 `StarConfig.giveAttrPoint`：**仅 4★=20，其余 0**（进阶面板预览：目标 4★“属性点 +20”r2169、目标 5★“+0”r2173/R87；成功弹窗在 R88 `[552,247]` 修复后读当前新阶：3★→4★ **+20** r2170、4★→5★ **+0** r2174；R86/R88 的 +0 为当时 `[247,552]` 读旧阶 3=0 所致）。**+0/+20 不是服务端字段缺失，但服务端此前未发放 giveAttrPoint**；R145 起升到 4★ 发放 `attr_point +20`。
- **服务端**：`player_data.HERO_STAR_ATTR_POINTS={4:20}`、`_grant_star_attr_points(hero, aim)`（`attr_point += gain`；`attr_point_from_star += gain` 记录来源）；`star_up_hero`（246）与 `surmount_hero`（1031）调用；`one_key_star_up`（490）与 `one_click_level_up`（4739）逐级复用 `star_up_hero` 自动生效；`info` 追加 `attrPointGain/attrPoint`；`game_logic` 246 日志追加 `attrPointGain=%d attrPoint=%d`。未改 `hero_attr_pool`/加点/洗点逻辑；初始/旧档 4★+ 不追溯。
- **单测（175→176 OK）**：`Round145StarAttrPointTests.test_star_up_attr_point_round145`——A 246 腓力四世 3★→4★ attr 10→30、from_star 20、存档/属性池；4★→5★ 不变；B 艳后 2★→3★ 不变、3★→4★ →30；C 1031 3★→4★ +20；D 490 3★→4★ +20；E 4739 3★→4★ +20 + 失败预校验 `SACRED_NOT_ENOUGH` 不扣不发；F 直接 info（star_up/surmount/one_key）与初始 5★/4★ 不追溯（attr 20/20）。
- **实机（图 584–597；`analysis/r145_attr_point_live_log.txt` 14 行）**：① 干净档 `_save_before_r145_attr.json`（15 英雄/22 道具；艳后 3★ Lv10 attr_point 10）→ 注入 `19004=4`（注入态）→ 12:39:55 重登（552 11,086B）。② 艳后 3★：英雄面板 3 红星/战力 3570（图 587）；加点面板 **剩余可分配点数 10**（图 588）；进阶层四阶“艳后属性点 +20/需求 4/2”（图 589）。③ 12:40:56 `246 body=4 08041004` → `HeroStarUp hero=4 star=3->4 item=19004 cost=2 used=[(19004, 2)] left=2 attrPointGain=20 attrPoint=30` → 552(11,096B)+247 → 弹窗「进阶成功」**艳后属性点 +20**、战力 3710（图 590）→ 4★ 面板（图 591）→ 加点 **30**（图 592）。④ 五阶预览 “+0/需求 2/2”（图 593）→ 12:41:51 `246 body=4 08041005` → `HeroStarUp hero=4 star=4->5 ... left=0 attrPointGain=0 attrPoint=30` → 552(11,088B)+247 → 弹窗 **+0**、战力 3850（图 594）→ 5★ 加点仍 **30**（图 595）。⑤ 12:42:35 重登：552 11,088B、hero4 `attrPoint(22)=30`、加点 30、战力 3850 保持（图 596）；存档 `star_level=5, attr_point=30, attr_point_from_star=20, cost_sacred={19004:4}`。⑥ 12:43:15 恢复干净档重登：15 英雄/无 19004、艳后 3★ attr 10、加点 **10**、战力 3570（图 597）。
- **1031/244 入口复核（负结果，更新证据；图 584–586）**：5★ 曹操（满阶）→ `Menu_HeroUpStarN` 五阶全金、“曹操属性点 +0”、底部仅「已进阶」，无升红/突破/一键升星（r2161）；背包“全部”选英雄卡 1011 布狄卡（type=72）仅立绘+说明“获得后，将解锁英雄布狄卡…”，无「使用」（r2163）；“信物”页选芈月将印 27052（type=206）说明“仅能用于英雄进阶”，无「使用」/进阶按钮（r2165）；`mem23/arena.bin` 扫描：`RequestComposeHero` 仅 `0x2e34688`、`RequestHeroSurmount` 仅 `0x2e34808`（均 HeroNet 方法名表），无已加载调用方；`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 仅 UIName 元数据（未加载）；APK `cfg` 无 Surmount 配置表；TextClient 无“升红/超越”按钮文案；前轮已排除背包/英雄列表/长按/传奇殿堂/筛选等（R128）。结论：当前客户端可见 UI 不暴露 1031/244/490 入口；协议/服务端/单测保留，不伪造入口 → **D13 仍 ⚠️**。
- **边界（如实）**：① `giveAttrPoint` 非官方表直读（AOEPBIN），由客户端 UI 运行时读数还原（4★=20、2/3/5★=0），无官方升星抓包 → 官方对照 ⚠️；② 初始/旧档 4★+ 不追溯（默认孙武5★ attr20、曹操4★ attr20、腓力四世3★ attr10、艳后2★ attr10；`test_hero_attr_points` 保持 [20,20,10,10]）；仅 R145 起 4★ 升星发放；③ `attr_point_from_star` 为本服新增来源记录字段（客户端不读）；④ 19004×4 为测试注入态（已恢复干净档）；⑤ 1031/244/490 入口无；服务端规则沿用 R127/R128 自建、仅单测。
- **证据/文档**：`analysis/r145_d13_attr_point_and_entry_evidence.md`、`r145_attr_point_live_log.txt`（14 行）、`_save_before_r145_attr.json`、`_save_after_r145_attr_live.json`、图 584–597；`server/player_data.py`、`server/game_logic.py`、`server/tests/test_protocol.py`；清单 D13/§CS Round 145、README §116、update-record §141。
- **下一批**：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续（概率提升曲线/赛季跨赛季规则/330 与 539 实机）。
"""

README_SEC = """

## 116. Round 145（2026-12-29）：D13 悬项——升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果，176 项测试）

- **属性点 +0/+20 结论**：官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；客户端运行时读数闭合 `StarConfig.giveAttrPoint`：**仅 4★=20，其余 0**。进阶面板预览：目标 4★=“属性点 +20”（r2169）、目标 5★=“+0”（r2173/R87）；成功弹窗在 R88 将 246 回包改为 `[552,247]` 后读当前新阶：3★→4★ 显示 **+20**（r2170）、4★→5★ 显示 **+0**（r2174）——R86/R88 记录的 +0 是当时 `[247,552]` 下读旧阶 3=0 所致；**+0/+20 不是服务端字段缺失，但服务端此前未发放 giveAttrPoint**。
- **服务端**：`player_data.HERO_STAR_ATTR_POINTS={4:20}` + `_grant_star_attr_points(hero, aim)`（`attr_point += gain`、`attr_point_from_star += gain`）；`star_up_hero`（246）与 `surmount_hero`（1031）调用；`one_key_star_up`（490）与 `one_click_level_up`（4739）逐级复用 `star_up_hero` 自动生效；`info` 返回 `attrPointGain/attrPoint`；`game_logic` 246 日志追加 `attrPointGain/attrPoint`。2★→3★、4★→5★ 不发；初始/旧档 4★+ 不追溯（官方对照 ⚠️）。
- **单测（175→176 OK）**：`Round145StarAttrPointTests.test_star_up_attr_point_round145`（A 246 3★→4★ attr 10→30、from_star 20、4→5 不变；B 2→3 不变、3→4 +20；C 1031 +20；D 490 +20；E 4739 +20 + 失败预校验不扣不发；F 直接 info 与初始 5★/4★ 不追溯）。
- **实机（图 584–597；`analysis/r145_attr_point_live_log.txt` 14 行）**：干净档 + 注入 `19004=4`（注入态）→ 艳后 3★：战力 3570、加点 **剩余可分配点数 10**（图 587/588）→ 进阶面板四阶“属性点 +20/需求 4/2”（图 589）→ `246 body=4 08041004` → 日志 `HeroStarUp hero=4 star=3->4 item=19004 cost=2 used=[(19004, 2)] left=2 attrPointGain=20 attrPoint=30` → 552(11,096B)+247 → 弹窗 **+20**、战力 3710（图 590）→ 4★ 面板/加点 **30**（图 591/592）→ 五阶“+0/需求 2/2”（图 593）→ `246 body=4 08041005` → `attrPointGain=0 attrPoint=30` → 弹窗 **+0**、战力 3850（图 594）→ 5★ 加点仍 **30**（图 595）→ 重登（552 11,088B；hero4 field22=30）加点 30 保持（图 596；存档 `star_level=5, attr_point=30, attr_point_from_star=20`）→ 恢复干净档（艳后 3★ attr 10、无 19004、加点 10；图 597）。
- **1031/244 入口复核（负结果，图 584–586）**：5★ 曹操进阶面板仅「已进阶」、无升红/一键升星（r2161）；背包英雄卡 1011 布狄卡仅说明、无「使用」（r2163）；信物页将印 27052 仅说明、无「使用」（r2165）；`mem23` 扫描 `RequestComposeHero`/`RequestHeroSurmount` 仅 HeroNet 方法名表（`0x2e34688`/`0x2e34808`）、无已加载调用方；`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 仅 UIName 元数据；APK 无 Surmount 配置表、TextClient 无“升红”文案 → 当前客户端可见 UI 无 1031/244/490 入口，协议/服务端/单测保留、不伪造入口 → D13 仍 ⚠️。
- **边界**：`giveAttrPoint` 非官方表直读（AOEPBIN，客户端运行时读数）；无官方升星抓包 → 官方对照 ⚠️；初始/旧档 4★+ 不追溯（默认 `[20,20,10,10]` 保持）；`attr_point_from_star` 为新增来源字段；19004×4 注入态已恢复干净档；1031/244/490 入口无、仅单测。
- **证据/文档**：`analysis/r145_d13_attr_point_and_entry_evidence.md`、`r145_attr_point_live_log.txt`、`_save_before_r145_attr.json`、`_save_after_r145_attr_live.json`、图 584–597；清单 D13/§CS Round 145。
- **下一批**：D15/D16 天赋装备（先勘查可做项）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余。
"""

PLAN_SEC = """

## 141. Round 145（2026-12-29）：D13 悬项——升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果，176 项测试）

- 属性点结论：HeroStarConfigData.pbin 为 AOEPBIN 不可读；客户端运行时读数：StarConfig.giveAttrPoint 仅 4★=20、其余 0（预览 4★=+20 r2169/5★=+0 r2173；R88 [552,247] 后成功弹窗读当前新阶：3★→4★ +20 r2170、4★→5★ +0 r2174；R86/R88 的 +0 是当时 [247,552] 读旧阶 3=0）。+0/+20 非服务端字段缺失，但服务端此前未发放 giveAttrPoint。
- 服务端：player_data.HERO_STAR_ATTR_POINTS={4:20}、_grant_star_attr_points(attr_point += gain; attr_point_from_star += gain)；star_up_hero(246)/surmount_hero(1031) 调用，one_key_star_up(490)/one_click_level_up(4739) 复用之；info attrPointGain/attrPoint；game_logic 246 日志追加；初始/旧档 4★+ 不追溯（官方对照 ⚠️）。
- 单测 175→176 OK：Round145StarAttrPointTests.test_star_up_attr_point_round145（246 3→4 10→30/4→5 不变；2→3 不变、3→4 +20；1031/490/4739 均 +20；4739 失败预校验不扣不发；直接 info；初始 5★/4★ 不追溯）。
- 实机（图 584–597；r145_attr_point_live_log.txt 14 行）：干净档+注入 19004=4 → 艳后 3★ 战力 3570/加点 10（r2167/r2168）→ 四阶面板 +20/需求 4/2（r2169）→ 246 body=4 08041004 → HeroStarUp hero=4 star=3->4 cost=2 used=[(19004,2)] left=2 attrPointGain=20 attrPoint=30 → 弹窗 +20/战力 3710（r2170）→ 4★/加点 30（r2171/r2172）→ 五阶 +0/需求 2/2（r2173）→ 246 08041005 → attrPointGain=0 attrPoint=30 → 弹窗 +0/战力 3850（r2174）→ 5★ 加点仍 30（r2175）→ 重登 552 11,088B/hero4 attrPoint=30/加点 30（r2176；存档 star_level=5, attr_point=30, attr_point_from_star=20）→ 恢复干净档（3★ attr 10/加点 10，r2177）。
- 1031/244 入口复核（负结果，图 584–586）：5★曹操进阶面板仅已进阶（r2161）；英雄卡 1011 无使用（r2163）；将印 27052 无使用（r2165）；mem23 扫描 RequestComposeHero/RequestHeroSurmount 仅 HeroNet 方法名表（0x2e34688/0x2e34808）、无已加载调用方；Menu_HeroSurmountSuccess_UGUI/Menu_HeroDetails 仅 UIName 元数据；APK 无 Surmount 配置表、TextClient 无“升红”文案 → 当前客户端无 1031/244/490 入口；协议/服务端/单测保留 → D13 仍 ⚠️。
- 证据：analysis/r145_d13_attr_point_and_entry_evidence.md、r145_attr_point_live_log.txt（14 行）、_save_before_r145_attr.json、_save_after_r145_attr_live.json、图 584–597、清单 D13/§CS Round 145、README §116。
- 下一批：D15/D16 天赋装备（先勘查可做项）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余；心愿后续。
"""


def patch(fn: str, pairs: list[tuple[str, str]], allow_missing: bool = False) -> None:
    s = open(fn, encoding="utf-8").read()
    for old, new in pairs:
        c = s.count(old)
        if c == 0:
            if not allow_missing:
                print("  [MISS]", fn, old[:60])
            continue
        s = s.replace(old, new)
        print("  [ok]", fn, c, old[:40])
    open(fn, "w", encoding="utf-8", newline="\n").write(s)


def main() -> None:
    # ---------------- checklist ----------------
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。最后核对：")
    L[4] = HEADER
    s = "\n".join(L)
    assert D13_OLD_STATUS in s, "D13 status header not found"
    s = s.replace(D13_OLD_STATUS, D13_NEW_STATUS, 1)
    assert D13_END in s, "D13 end not found"
    s = s.replace(D13_END, D13_END[:-2] + D13_APPEND + " |", 1)
    pairs = [
        (
            "## BE. Round 86（2026-12-28）D13：升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位",
            "## BE. Round 86（2026-12-28）D13：升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位**（R145：属性点已解决，见 §CS Round 145；入口仍无）**",
        ),
        (
            "Round 88（2026-12-28）修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异保留",
            "Round 88（2026-12-28）修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异**（R145 已解决：R88 顺序后弹窗读当前阶 → 3→4 +20、4→5 +0；服务端发 +20，见 §CS Round 145）**",
        ),
        (
            "- **未解决差异（保留）**：成功弹窗“属性点 +0” vs 预览“+20”仍在",
            "- **未解决差异（R145 已解决，见 §CS Round 145）**：成功弹窗“属性点 +0” vs 预览“+20”仍在",
        ),
        (
            "+0/+20 差异为客户端旧/新阶配置取值，见 `analysis/d13_star_up_evidence.md`）",
            "+0/+20 差异为客户端旧/新阶配置取值，见 `analysis/d13_star_up_evidence.md`；R145 已解决：R88 顺序后弹窗 +20/4→5 +0，服务端 4★ 发 attr_point +20）",
        ),
        (
            "+0/+20 差异保留；D13 490/1031/244 未通",
            "+0/+20 差异（R145 已解决，见 §CS Round 145）；D13 490/1031/244 未通（R145 复核入口仍无）",
        ),
        (
            "→ 均非升红/一键升星入口；490/1031/244 入口仍未找到。",
            "→ 均非升红/一键升星入口；490/1031/244 入口仍未找到（R145 复核仍无入口，见 §CS Round 145）。",
        ),
        (
            "1031/244 入口仍未定位（mem13/mem22 全 Proto 常量",
            "1031/244 入口仍未定位（R145 复核仍无入口，见 §CS Round 145；mem13/mem22 全 Proto 常量",
        ),
        (
            "`test_yingjie_daily_limit_200_round142`",
            "`test_yingjie_daily_limit_200_round142`",
        ),
    ]
    patch(p, pairs, allow_missing=True)
    s = open(p, encoding="utf-8").read()
    assert "## CS. Round 145" not in s
    s = s.rstrip("\n") + CS145 + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")

    # ---------------- README ----------------
    p = "README.md"
    patch(
        p,
        [
            (
                '## 57. Round 86（2026-12-28）：D13 升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位',
                '## 57. Round 86（2026-12-28）：D13 升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位**（R145：属性点已解决，见 §116；入口仍无）**',
            ),
            (
                "## 59. Round 88（2026-12-28）：修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异保留",
                "## 59. Round 88（2026-12-28）：修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异**（R145 已解决：R88 顺序后弹窗读当前阶 → 3→4 +20、4→5 +0；服务端发 +20，见 §116）**",
            ),
            (
                "**未解决差异（保留）**：成功弹窗 +0 vs 预览 +20（客户端旧/新阶 `giveAttrPoint` 取值；服务端 246 不改 `attr_point`；官方口径待未解密 HeroStar 配置/抓包确认，本轮未改数值）；D13 490/1031/244 未通；D12 1024/1025 未实机。",
                "**未解决差异（R145 已解决，见 §116）**：成功弹窗 +0 vs 预览 +20（客户端旧/新阶 `giveAttrPoint` 取值；服务端 246 不改 `attr_point`；官方口径待未解密 HeroStar 配置/抓包确认，本轮未改数值）；D13 490/1031/244 未通；D12 1024/1025 未实机。",
            ),
            (
                "+0/+20 差异保留；D13 490/1031/244 未通",
                "+0/+20 差异（R145 已解决，见 §116）；D13 490/1031/244 未通（R145 复核入口仍无）",
            ),
            (
                "D13 悬项（1031/244 入口、属性点差异）",
                "D13 悬项（1031/244 入口、属性点差异；R145：属性点已解决、入口仍无，见 §116）",
            ),
            (
                "D13 悬项（1031/244、属性点 +0/+20）",
                "D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §116）",
            ),
            (
                "D13 悬项（升星成功弹窗属性点差异；D17 技能点返还/装配卸载等）",
                "D13 悬项（升星成功弹窗属性点差异；R145 已解决，见 §116；D17 技能点返还/装配卸载等）",
            ),
            (
                "**未解决差异（保留）**",
                "**未解决差异（R145 已解决，见 §116）**",
            ),
        ],
        allow_missing=True,
    )
    s = open(p, encoding="utf-8").read()
    assert "## 116. Round 145" not in s
    s = s.rstrip("\n") + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")

    # ---------------- update-record ----------------
    p = "docs/update-record-plan.md"
    patch(
        p,
        [
            (
                "D13 悬项（1031/244 入口、属性点差异）",
                "D13 悬项（1031/244 入口、属性点差异；R145：属性点已解决、入口仍无，见 §141）",
            ),
            (
                "D13 悬项（1031/244、属性点 +0/+20）",
                "D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §141）",
            ),
            (
                "490 无调用方、1031/244 入口仍未定位",
                "490 无调用方、1031/244 入口仍未定位（R145 复核仍无入口）",
            ),
            (
                "D13 悬项（1031/244 入口、属性点差异）→ D15/D16",
                "D13 悬项（1031/244 入口、属性点差异；R145：属性点已解决、入口仍无，见 §141）→ D15/D16",
            ),
        ],
        allow_missing=True,
    )
    s = open(p, encoding="utf-8").read()
    assert "## 141. Round 145" not in s
    s = s.rstrip("\n") + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")


if __name__ == "__main__":
    main()
