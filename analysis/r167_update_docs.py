# -*- coding: utf-8 -*-
"""Round 167 文档更新：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（200 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 167（2026-12-29）**：**D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（492→493+552；200 测试）**——"
    "R155“复刻日历无选池/复刻抽卡入口”精确化为：复刻日历弹窗内仍只有预览/推荐；但**复刻池作为限时池列在招募页左侧列表**，选中「决胜千里」→ 普通招募（198 帝国币）→ 实抓 **`CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`** = {1:poolId=512, 2:recruitType=1, 3:poolType=4, 7:0, 8:payMode=1, 9:0, 10:0} → `RecruitHero pool=512 x1 spentSilver=198` → 493(43B)+552 → 结果 3★技能「锐锋」、技能点 +10；"
    "存档 coins15 1000013746→1000013548（-198）、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连后仍显示「决胜千里」保底 10→9、货币保持（r2569）；单测 +1（199→**200 OK**，`Round167ReplicaPoolRecruitTests`）。"
    "边界：仅实机 pool 512；511/513/411/412/413 未逐一实机；复刻日历弹窗内无入口保持；抽卡概率/保底仍自建 ⚠️。D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D10 其余复刻池核查/连续招募滑块 → D16 仅入口明确一轮闭环时做 3618/3655 → D15 判定源（如需运行时打点）。**"
)

README_SEC = """
## 138. Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（199→200 项测试）

- **目标**：核实“复刻池/复刻抽卡”是否真的没有入口（R155 结论：复刻日历弹窗内仅奖池预览/推荐、点卡片无反应）。
- **发现与实机（图 741–747）**：
  - 招募页左侧卡池列表可滚动，列出多个限定/复刻池，含 **决胜千里（=复刻池 512）**、军神英姿、千机绝妙、乱世枭雄、雄绝千军、霸王降世等（r2564）。
  - 点选「决胜千里」→ 看板 秋奥多拉/张良、“10 次普通招募内必得传奇”、普通招募 198 / 高级招募 928（r2565）；点「普通招募」→ 确认弹窗「是否消耗 198 帝国币 开始招募?」（r2566）→ 确定 → **实抓 `CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`** = `{1:poolId=512, 2:recruitType=1, 3:poolType=4, 7:0, 8:payMode=1, 9:0, 10:0}`（18:55:26）。
  - 服务端：`RecruitHero pool=512 x1 free=False spentSilver=198 …` → `S2C 493 (43 bytes) note=recruit pool=512 x1`；客户端 `PopupBox_HeroLotteryShowReward` 显示 **3★技能「锐锋」**、技能点 +10（r2567）。
- **存档效果**：`coins15` 1000013746→**1000013548**（-198 帝国币）；`skill_points` 1350→**1360**（+10）；`items` 22→**23**（技能卡 20000 +1）；`hero_recruit.poolTotal['512']=1`、`totalRecruitCnt` 42→**43**；保底 10→9。
- **重登保持**：重启服务端重连（18:56:57 Login_C2S）→ 招募页仍为「决胜千里」、保底提示 **9 次普通招募内必得传奇**、帝国币 1000013548、技能点 1360（r2569）→ 关闭回主城（r2570）。
- **单测**：`Round167ReplicaPoolRecruitTests`（实抓 492 body；字段断言 + `[493,552]` + errorCode 0 + coins15−198/技能点+10/poolTotal['512']=1/total+1 + 读落盘 JSON 复核）→ **199→200 OK**。
- **口径精确化**：R155“复刻日历不提供选池/复刻抽卡入口”仅指**复刻日历弹窗**（`PopupBox_ReplicaCalendar` 内仍只有预览/推荐）；复刻池本身作为限时池列于招募页，可直接抽取。
- **边界 ⚠️**：本轮仅实机验证 pool 512；其余复刻池 511/513/411/412/413 未逐一在招募页定位/抽卡（滚过列表未见其名，是否在未滚到位置/其它名称未知）；抽卡概率/保底仍为既有自建（D8 ⚠️）；本轮无服务端代码改动（仅新增单测）。
- **干净态**：备份 `_save_before_r167.json`；收尾恢复并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal 无 512 / totalRecruitCnt=42**；主城（r2570）；服务端运行中。
- **证据/文档**：`analysis/r167_replica_pool_recruit_evidence.md`、`r167_replica_pool_recruit_live_log.txt`（10 行）、`r167_replica_pool_recruit_live_logcat.txt`（2 行）、图 741–747；清单 D10/复刻日历/§CS Round 167、README §138、update-record §163。
- **下一批**：D10 其余复刻池（511/513/411/412/413）核查、连续招募滑块入口 → D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印（重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”）→ D15 判定源（如需运行时打点再续）。
"""

PLAN_SEC = """
## 163. Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（200 项测试）

- 招募页左侧列表滚动可见「决胜千里」（复刻池 512）等限定/复刻池；点选→普通招募 198 帝国币→确认→实抓 `492 seq=221 body=4800180438005000400110010880042000` = {1:poolId=512,2:recruitType=1,3:poolType=4,7:0,8:payMode=1,9:0,10:0}。
- 服务端 `RecruitHero pool=512 x1 spentSilver=198` → 493(43B)+552 → 结果 3★技能「锐锋」/技能点+10；存档 coins15 -198(→1000013548)、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连后仍显示决胜千里/保底 10→9（r2569）。
- 单测 `Round167ReplicaPoolRecruitTests` +1（199→200 OK）；口径精确化：R155“无复刻抽卡入口”仅指复刻日历弹窗内；复刻池作为限时池在招募页可直接抽。
- 边界：仅实机 pool 512；511/513/411/412/413 未逐一实机；概率/保底仍自建。
- 存档恢复干净（coins15 1000013746/sp 1350/items 22/poolTotal 无 512/total 42）；证据 `analysis/r167_replica_pool_recruit_evidence.md`、`r167_replica_pool_recruit_live_log*.txt`、图 741–747；文档 清单 D10/复刻日历/§CS Round 167、README §138、本 §163。
- 下一批：D10 其余复刻池/连续招募滑块 → D16 仅入口明确一轮闭环时做 3618/3655 → D15 判定源（如需运行时打点）。
"""

CHECKLIST_SEC = """
## CS. Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（199→200 项测试）

- **目标**：核实复刻池/复刻抽卡是否无入口（R155：复刻日历弹窗内仅预览/推荐、点卡片无反应）。
- **实机（图 741–747）**：招募页左侧列表滚动可见限定/复刻池：**决胜千里（复刻池 512）**、军神英姿、千机绝妙、乱世枭雄、雄绝千军、霸王降世等（r2564）；点选「决胜千里」→ 秋奥多拉/张良、10 次普通招募内必得传奇、普通招募 198 / 高级招募 928（r2565）；点普通招募 → 确认「是否消耗 198 帝国币 开始招募?」（r2566）→ 确定 → 实抓 **`CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`** = `{1:poolId=512, 2:recruitType=1, 3:poolType=4, 7:0, 8:payMode=1, 9:0, 10:0}`；`RecruitHero pool=512 x1 free=False spentSilver=198` → `S2C 493 (43B) note=recruit pool=512 x1` → `PopupBox_HeroLotteryShowReward` 3★技能「锐锋」、技能点+10（r2567）。
- **存档/重登**：coins15 1000013746→1000013548（-198）、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连（18:56:57 Login）后仍「决胜千里」、保底 10→9、货币/技能点保持（r2569）→ 关闭回主城（r2570）。
- **单测**：`Round167ReplicaPoolRecruitTests`（实抓 492 body 字段、`[493,552]`、errorCode 0、金币-198/技能点+10/poolTotal['512']=1/total+1、落盘 JSON 复核）→ **200 OK**（199→200）。
- **口径精确化**：R155“复刻日历不提供选池/复刻抽卡入口”仅指**复刻日历弹窗**（仍仅预览/推荐、点卡片无反应）；**复刻池作为限时池列于招募页，可直接抽取**。
- **边界 ⚠️**：仅实机 pool 512；511/513/411/412/413 未逐一实机（列表未见其名，是否未滚到/其它名称未知）；概率/保底仍自建（D8 ⚠️）；无服务端代码改动（仅单测）。
- **干净态**：备份 `_save_before_r167.json`；收尾恢复并核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal 无 512/totalRecruitCnt=42；主城（r2570）；服务端运行中。**200 OK**。
- **证据/文档**：`analysis/r167_replica_pool_recruit_evidence.md`、`r167_replica_pool_recruit_live_log.txt`（10 行）、`r167_replica_pool_recruit_live_logcat.txt`（2 行）、图 741–747；清单 D10/复刻日历/本 §CS Round 167、README §138、update-record §163。
- **下一批**：D10 其余复刻池核查/连续招募滑块 → D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印 → D15 判定源（如需运行时打点）。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 138. Round 167" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 163. Round 167" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    # D10 row
    j = next(k for k, l in enumerate(L) if l.startswith("| D10 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add10 = "；**R167 复刻池抽卡实机 ✅**：复刻池 512「决胜千里」在招募页限时列表可直接抽取（492 pool=512→493+552：扣 198 帝国币、技能点+10、poolTotal['512']=1、totalRecruitCnt 42→43、保底 10→9 重登保持；200 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add10 + "）"
    else:
        cells[2] = cells[2].rstrip() + add10
    cells[3] = cells[3].rstrip() + (
        "；**Round 167（D10 复刻池抽卡实机）**：R155“复刻日历无选池/复刻抽卡入口”精确化为仅指**复刻日历弹窗**（PopupBox_ReplicaCalendar 内仍仅预览/推荐、点卡片无反应）；**复刻池作为限时池列在招募页左侧列表**：选中「决胜千里」（=复刻池 512）→普通招募（198 帝国币）→确认→实抓 `CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`={1:poolId=512,2:recruitType=1,3:poolType=4,7:0,8:payMode=1,9:0,10:0}→`RecruitHero pool=512 x1 spentSilver=198`→493(43B)+552→3★技能「锐锋」/技能点+10；"
        "存档 coins15 1000013746→1000013548（-198）、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连后仍「决胜千里」、保底 10→9（r2569）；单测 `Round167ReplicaPoolRecruitTests` +1（199→200 OK）。未完成：仅实机 512，511/513/411/412/413 未逐一；概率/保底仍自建 ⚠️；详见 §CS Round 167"
    )
    L[j] = " | ".join(cells)
    # 复刻日历 row
    j = next(k for k, l in enumerate(L) if l.startswith("| 复刻日历 |"))
    cells = L[j].split(" | ")
    assert len(cells) in (4, 5), (len(cells), L[j][:80])
    addc = "；**R167**：复刻池 512 决胜千里在招募页限时列表可直接抽卡（“无抽卡入口”仅指复刻日历弹窗内；200 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + addc + "）"
    else:
        cells[2] = cells[2].rstrip() + addc
    cells[3] = cells[3].rstrip() + "；R167：复刻日历弹窗内仍无选池/抽卡入口（R155 结论保持），但复刻池 512「决胜千里」作为限时池列于招募页可直接抽取（492 pool=512→493+552：-198 帝国币/技能点+10/保底 10→9 重登保持，r2565–r2569）"
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 167（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
