# -*- coding: utf-8 -*-
"""Round 152 文档更新：D10 复刻日历/奖池推荐——热更表补齐 4 复刻池（411/413/511/513）→ lotteryCfg nil 修复、PopupBox_LotteryPoster 打开；并修正 D16 状态列口径。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 152（2026-12-29）**：**D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 个缺失池 → 奖池推荐打开**——"
    "查明复刻日历 `PopupBox_ReplicaCalendar` 由官方 `RecruitTimeLinePreview` 驱动：row1 绝对档期 f3=[511,512,513]、row2 相对档期(+12h~+48h) f3=[411,412,413]；对应官方 HeroRecruitGeneralPool 411 争锋集结1/412 四海月明/413 机算无遗/511 争锋集结2/512 决胜千里/513 照夜明玉（type4）。"
    "138 行热更表只含 412/512 → 点缺失卡的「奖池推荐」`Menu_HeroLotteryReward` 报 `lotteryCfg nil`；`analysis/r152_build_hotfix_pool.py` 并入官方 65535 原始 4 行 → **142 行**（备份 `.r151.bak`；1379 79,914B；设备 md5 `99a5b0dc…`）；冷启动后「奖池推荐」→ **`PopupBox_LotteryPoster` 打开**（3 页海报轮播，无 nil 报错；画面偏暗/模糊待核实 ⚠️）；「奖池预览」走 **1338→1337 pool-preview 511** 正常渲染英雄/技能（r2419）。"
    "单测 **187→188 OK**。D16 状态列已按监督口径写明分轮进展与未做项（仅口径修正，本轮不续做 D16）。**下一批：D10 剩余（海报内容/复刻选池抽卡）→ D17 剩余（1948/2936/1219/1905/1346、5999）→ D13 1031/244/490 入口 → D15 后续（天赋核心/839/觉醒/第二装配槽）。**"
)

README_SEC = """
## 123. Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 池（411/413/511/513）→ 奖池推荐 `PopupBox_LotteryPoster` 打开（188 项测试）

- **目标**：按监督批次转 D10 抽卡线剩余——奖池推荐/复刻日历（D16 收住，本轮不续做）。
- **配置链查明**：复刻日历 `PopupBox_ReplicaCalendar`（招募页左下「复刻日历」）由官方 **`RecruitTimeLinePreview.pbin`** 驱动：
  - row1 绝对档期 2023-5-6 11:00~5-18 23:59（UI 显示 05月06日~05月18日）f3 packed `ff0380048104` = **[511,512,513]**；
  - row2 相对档期 f6=12h/f7=48h（UI 12月30日 02:14~01月01日 02:14）f3 packed `9b039c039d03` = **[411,412,413]**；
  - 对应官方 `HeroRecruitGeneralPool`（65535）行：**411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉**（均 type4）。
- **根因与修复**：1379 热更表（R148 后 138 行）只含 412/512，缺 411/413/511/513 → 点这些卡「奖池推荐」（`Menu_HeroLotteryReward`）按 poolId 查配置为空 → `Menu_HeroLotteryReward.lua:229 lotteryCfg nil`（15:17:40 实测）。`analysis/r152_build_hotfix_pool.py` 把官方 65535 原始 4 行并入热更表（138→**142 行**；原行不动；备份 `analysis/r152_HeroRecruitGeneralPool_replace.r151.bak`）；登录 1379 推 **79,914B**；冷启动后设备覆盖表 md5 `99a5b0dcad0a355ff99f5505d3d7756d`=本地。
- **实机（图 698–701）**：
  - 复刻日历打开（r2416）：两档日期；每档 3 张复刻卡（每卡「奖池预览」「奖池推荐」）；关闭顺序 `PopupBox_LotteryPoster`→`PopupBox_ReplicaCalendar`→`Menu_HeroLotteryMain_UGUI`（15:58:43/45/48）。
  - 「奖池预览」：客户端发 **1338 GetHeroRecruitPoolPreview {1:511}** → 服务端 1337 `pool-preview 511`（461B）→ 界面正常（英雄/技能页签、概率详情、显示传奇秘宝激活状态、筛选、凯撒/项楚/贞德/花木兰/康斯坦丁/弗里德里希…，r2419；15:17:39 服务端日志）。
  - 修复后「奖池推荐」（卡1≈(490,800)）→ **`PopupBox_LotteryPoster` 打开**（15:45:55；r2424/2425/2426）：3 页海报轮播（左右箭头、底部 3 页码点、分享/全屏图标、X），无 nil 报错；当前画面整体偏暗/模糊（疑海报图资源缺失或未加载，logcat 未捕获资源缺失日志，**待核实** ⚠️）。
- **单测（187→188 OK）**：`Round152ReplicaCalendarPoolTests`（热更表 142 行；6 个复刻池 id 均在表内、type=4、名称正确；R148 的 10001–10019/500/26 心愿池代表行保留）；`Round148WeaponEquipPoolTests` 行数 138→142。
- **边界/未完成 ⚠️**：海报内容偏暗/模糊待核实；复刻卡选池/复刻抽卡流程未做（本轮仅验证奖池预览+奖池推荐入口）；`RecruitTimeLineControl` 官方仅 24 条（含 512/414，不含 511/413/411）；复刻池 511/513 实际可招募性待确认（1288 仍 46 条英雄池；复刻卡点击本身未触发 C2S）；`RecruitTimeLinePreview` 为本地静态表（未经热更）。
- **存档**：本轮未注入/未改玩家存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；客户端关闭弹窗回主城（r2427）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r152_replica_calendar_evidence.md`、`r152_replica_calendar_live_log.txt`（10 行）、`r152_replica_calendar_live_logcat.txt`（10 行；15:45 打开行被 logcat 冲刷，以服务端日志+截图+当时观察为准）、`r152_build_hotfix_pool.py`、`r152_HeroRecruitGeneralPool_replace.r151.bak`、图 698–701；清单 D10/复刻日历行/§CS Round 152、README §123、update-record §148。
- **D16 状态列口径修正（监督指正）**：清单 D16 第 3 列由单个「⚠️」改为「⚠️（R148–150 已实机：铁匠铺入口+3D 场景、装备锻造+装备列表、锻造工艺 x5；R151 协议族+3989；锻造结果卡空白、穿戴入口/精炼/符文石/分解/限时池/武器未做）」。
- **下一批**：D10 剩余（海报内容/复刻选池抽卡、奖池推荐文案核对）→ D17 剩余（1948/2936/1219/1905/1346、5999 teamType）→ D13 1031/244/490 入口 → D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽）→ D16 仅入口线索明确时续做。
"""

PLAN_SEC = """
## 148. Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 池（411/413/511/513）→ PopupBox_LotteryPoster 打开（188 项测试）

- 配置链：复刻日历 PopupBox_ReplicaCalendar ← 官方 RecruitTimeLinePreview：row1 绝对档期 f3=[511,512,513]、row2 相对(+12h~+48h) f3=[411,412,413]；官方池名 411 争锋集结1/412 四海月明/413 机算无遗/511 争锋集结2/512 决胜千里/513 照夜明玉。
- 根因：138 行热更表只含 412/512 → 缺失卡「奖池推荐」Menu_HeroLotteryReward 报 `lotteryCfg nil`（15:17:40）；修复：`analysis/r152_build_hotfix_pool.py` 并入官方 65535 原始 4 行 → 142 行（备份 .r151.bak；1379 79,914B；设备 md5 99a5b0dc…）。
- 实机：复刻日历两档 3 卡（r2416）；「奖池预览」1338 {1:511}→1337 pool-preview 511（461B）正常（r2419）；冷启动后「奖池推荐」→ PopupBox_LotteryPoster 打开（r2424/2426，3 页轮播，无 nil；画面偏暗/模糊待核实）；关闭顺序 LotteryPoster→ReplicaCalendar→HeroLotteryMain。
- 单测 187→188 OK（Round152ReplicaCalendarPoolTests；Round148 行数 138→142）；证据 `analysis/r152_replica_calendar_evidence.md`、`r152_replica_calendar_live_log.txt`（10 行）、`r152_replica_calendar_live_logcat.txt`（10 行）、图 698–701；文档 清单 D10/复刻日历/§CS Round 152、README §123、本 §148。
- D16 状态列口径修正（监督指正）：第 3 列由单个「⚠️」改为明示 R148–150/151 进展与未做项；本轮不续做 D16。
- 干净态：未改存档；r2427 主城干净。下一批：D10 剩余（海报/复刻选池）→ D17 剩余 → D13 入口 → D15 后续 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 池（411/413/511/513）→ 奖池推荐 `PopupBox_LotteryPoster` 打开（188 项测试）

- **目标**：按监督批次转 D10 抽卡线剩余（奖池推荐/复刻日历）；D16 收住。
- **配置链**：复刻日历 `PopupBox_ReplicaCalendar` ← 官方 `RecruitTimeLinePreview.pbin`：row1 绝对档期 2023-5-6~5-18 f3 `ff0380048104`=[511,512,513]；row2 相对档期 f6=12h/f7=48h f3 `9b039c039d03`=[411,412,413]；官方 `HeroRecruitGeneralPool` 行：411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉（type4）。
- **根因/修复**：热更表 138 行只含 412/512 → 缺失卡「奖池推荐」`Menu_HeroLotteryReward.lua:229 lotteryCfg nil`；`analysis/r152_build_hotfix_pool.py` 并入官方 65535 原始 4 行 → **142 行**（备份 `.r151.bak`；1379 79,914B；设备覆盖表 md5 `99a5b0dcad0a355ff99f5505d3d7756d`=本地；冷启动 15:20:35）。
- **实机（图 698–701）**：复刻日历弹窗两档 3 卡（r2416）；「奖池预览」→ 客户端 1338 `{1:511}` → 服务端 1337 `pool-preview 511`(461B) → 奖池预览界面正常（英雄/技能/概率详情/筛选/凯撒等，r2419）；修复后「奖池推荐」→ **`PopupBox_LotteryPoster` 打开**（15:45:55；r2424/2425/2426，3 页海报轮播+左右箭头+3 页码点+分享/X，无 nil）；关闭顺序 LotteryPoster→ReplicaCalendar→HeroLotteryMain（15:58:43/45/48）→ 主城（r2427）。海报画面偏暗/模糊待核实 ⚠️。
- **单测（187→188 OK）**：`Round152ReplicaCalendarPoolTests`（142 行、6 复刻池 id/type/名称、R148 行保留）；`Round148WeaponEquipPoolTests` 138→142。
- **未完成 ⚠️**：海报内容待核实；复刻卡选池/复刻抽卡未做；`RecruitTimeLineControl` 官方仅 24 条（含 512/414，不含 511/413/411）；复刻池 511/513 实际可招募性待确认（1288 仍 46 条；复刻卡点击未触发 C2S）；`RecruitTimeLinePreview` 为本地静态表。
- **D16 状态列口径修正（监督指正）**：第 3 列由单个「⚠️」改为明示「R148–150 已实机…；R151 协议族+3989；锻造结果卡空白、穿戴入口/精炼/符文石/分解/限时池/武器未做」；本轮不续做 D16。
- **边界**：未注入/未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r152_replica_calendar_evidence.md`、`r152_replica_calendar_live_log.txt`（10 行）、`r152_replica_calendar_live_logcat.txt`（10 行）、`r152_build_hotfix_pool.py`、`r152_HeroRecruitGeneralPool_replace.r151.bak`、图 698–701；清单 D10/复刻日历/本 §CS Round 152、README §123、update-record §148。
- **下一批**：D10 剩余（海报内容/复刻选池抽卡）→ D17 剩余（1948/2936/1219/1905/1346、5999 teamType）→ D13 1031/244/490 入口 → D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽）→ D16 仅入口线索明确时续做。
"""

D16_STATUS = "⚠️（R148–150 已实机：铁匠铺入口+3D场景、装备锻造+装备列表、锻造工艺 x5；R151 协议族+3989；锻造结果卡空白、穿戴入口/精炼/符文石/分解/限时池/武器未做）"

REPLICA_ROW = (
    "| 复刻日历 | 招募页左下；复刻池/自选池 | ⚠️（R152：弹窗+6 卡（411/412/413/511/512/513）+奖池预览（1338→1337）+奖池推荐 `PopupBox_LotteryPoster` 可开；海报内容偏暗待核实、复刻选池/复刻抽卡未做） | "
    "**Round 152 实机**：`PopupBox_ReplicaCalendar` 由官方 `RecruitTimeLinePreview` 驱动（row1 [511,512,513] 绝对档期、row2 [411,412,413] 相对档期）；热更表 138→142 行补齐 411/413/511/513（官方 65535 原始行）→ 缺失卡「奖池推荐」`lotteryCfg nil` 修复、`PopupBox_LotteryPoster` 打开（r2424/r2426）；「奖池预览」1338→1337 pool 511 正常（r2419）；详见 §CS Round 152 |"
)


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 123. Round 152" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 148. Round 152" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    # D16 status column fix (supervisor)
    idx = next(i for i, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[idx].split(" | ")
    assert len(cells) == 5, L[idx][:80]
    cells[2] = D16_STATUS
    L[idx] = " | ".join(cells)
    # 复刻日历 row update
    ridx = next(i for i, l in enumerate(L) if l.startswith("| 复刻日历 |"))
    assert len(L[ridx].split(" | ")) in (4, 5), L[ridx][:80]
    L[ridx] = REPLICA_ROW
    s = "\n".join(L)
    if "## CS. Round 152（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
