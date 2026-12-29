# -*- coding: utf-8 -*-
"""Round 169 文档更新：D10 连续招募实机闭环——入口=精锐招募（pool 1, HRPT_Base）、493 补 field6、207 测试。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 169（2026-12-29）**：**D10 连续招募实机闭环——入口=精锐招募（pool 1, HRPT_Base）；492 连续请求（recruitType=4, continueRecruitNum=N）→ 493（补 field6 realRecruitNumInContinue）→ PopupBox_HeroLotteryNew 汇总页（207 测试）**——"
    "实机 10/51/687 三档（滑块拖动 + 重连后默认拉满 687=343,919 铜币÷500）：实抓 492 `4800180138005000400110040801300a2000`(10)、`…0130332000`(51)、`…0130af052000`(687) → `RecruitHero pool=1 xN spentRes={'resource_id':7,'amount':500*N}` → 493（192/887/11692B）；"
    "修复 493 缺 field6 导致 `PopupBox_HeroLotteryNew.RefreshUI` 在 `HeroLotteryUtil.lua:758` nil 报错（汇总页曾显示 完成0次/360,000,000，r2623）；补 field6 后汇总页正确显示 完成招募51次/25500、完成招募687次/343500/获得4星结果 李道玄 x1（r2628/r2636）；`MAX_RECRUIT_COUNT` 30→9999；"
    "新增 env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 诊断开关临时展示 1/2（默认仍隐藏普通池，收尾 1288=1053B 51 池）；687 抽后 heroes 21→34、items 48→70、poolTotal['1']=748、total=790；重连后弹窗默认 687/343,500 + 保底文案保持；单测 +4（203→**207 OK**）；干净存档恢复（15 英雄/22 道具/coins15=1000013746/poolTotal 无 1/2/total 42）。"
    "边界 ⚠️：精锐招募默认隐藏（R32 用户要求）→ 连续招募常态入口不可达（诊断 env 实机验证）；自动停止仅入口余额判定+单测；奖励总览只汇总绿/蓝/紫（687 抽的 4★李道玄已实机渲染）；autoCost>0 汇总未实机。D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 仅入口明确一轮闭环时做 3618 分解/3655 拓印（装备碎片/碎片分解入口线索已定位）→ D10 复刻池 5 连/10 连抽查 → D15 判定源（如需运行时打点）。**"
)

README_SEC = """
## 140. Round 169（2026-12-29）：D10 连续招募实机闭环——入口=精锐招募（pool 1, HRPT_Base）、493 补 field6、汇总页修复（203→207 项测试）

- **目标**：D10 连续招募此前仅协议+单测（R134），入口未定位。本轮定位真实入口并实机打通弹窗→492→493→汇总页。
- **入口定位（修正 R134 结论）**：连续招募按钮只在 **精锐招募（pool 1，HRPT_Base）** 看板出现（普通招募 500 铜币 / 高级招募 2500 铜币 / **连续招募**，r2618）；传奇现世（pool 2）与 type=4 限时/复刻池均无该按钮（r2604/r2574）。`Menu_HeroLotteryMain_UGUI.InitBtnUI`：`m_BtnContinuous:SetVisible(lotterType == HRPT_Base)`；`PopupBox_HeroLotteryContinuous` 滑块 `maxNum=min(上限, GetCostMaxCount)`（=铜币÷500，客户端与服务器同读 `resources['7']`），文案 `Text_ContinuousRecruit_Intro`。
- **诊断展示**：精锐招募按 R32 用户要求默认隐藏。新增 env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 把 1/2 临时加入 `DISPLAY_POOL_IDS`（1288 1079B/53 池）供实机验收；**默认仍为 51 池/1053B（R168 行为不变）**。收尾已以默认模式重启并复核（r2638）。
- **服务端改动（`server/hero_recruit.py`）**：
  - 493 构建增加 `if is_continue_recruit: proto.vint(6, count)`（`realRecruitNumInContinue`=实际完成次数；自动停止时为实际抽数）。根因：缺 field6 → `PopupBox_HeroLotteryNew.RefreshUI`→`HeroLotteryUtil.GetCostCoinByType` 对 nil 做算术报错（`HeroLotteryUtil.lua:758`），汇总页停在预制默认 完成0次/招募消耗360,000,000/分解消耗360,000,000（r2623；logcat 栈见证据）。
  - `MAX_RECRUIT_COUNT` 30→**9999**（官方滑块默认拉满可达 748/687，旧上限会截断请求）。
- **实机（19:19–19:33，图 768–781）**：
  | 次数 | 实抓 492（CSHeader） | 服务端 | 493 | 结果/存档 |
  | --- | --- | --- | --- | --- |
  | 10 | `seq=59 body=18 4800180138005000400110040801300a2000` = {1:1,2:4,3:1,4:0,6:10,7:0,8:1,9:0,10:0} | `RecruitHero pool=1 x10 spentRes={'resource_id':7,'amount':5000} newHeroes=[83] continueReq=10 continueAct=10 continueStop=False` | 192B | 铜币−5,000；poolTotal['1']=10；heroes 15→16；items 22→31 |
  | 51 | `seq=31 body=18 …0130332000`（6:51） | `pool=1 x51 spentRes=…25500 newHeroes=[21,58,41,8,37]` | 887B | 铜币 369,373→343,903；poolTotal['1']=61；total 103；heroes 21；items 48 |
  | 687 | `seq=62 body=19 …0130af052000`（6:687） | `pool=1 x687 spentRes=…343500 newHeroes=[17,10,20,88,42,44,12,201,11,39,26,38,36]` | 11,692B | 铜币 343,919→~453；poolTotal['1']→**748**；total→**790**；heroes 21→**34**；items 48→70 |
  - 汇总页：修复前 10 抽 r2623 显示 完成0次/360,000,000；修复后 51 抽 r2628 显示 完成招募 **51 次**、招募消耗 **25500**、分解消耗 0/0；687 抽 r2636 显示 完成招募 **687 次**、招募消耗 **343500**、分解消耗 0/0、总览=获得技能点 0 + **获得4星结果：李道玄 x1**（绿/蓝/紫分组渲染验证）。
  - 重登保持：51 抽后重启重连（19:29:41 Login）→ 主城 HUD 铜币 34.3万（r2629）；精锐招募看板三按钮/保底文案保持（r2632）；连续招募弹窗默认 **687 次/343,500**（r2635）=持久化余额 343,919÷500；`extroByPool['1']={gainedOrange:5,totalRecruitCnt:61,sinceOrange:0,sincePurple:0,pityOrange:0}`。
- **单测**：新增 `Round169ContinuousRecruitTests` 4 项（实抓 492 字段+10 抽→field6=10/铜币−5000/池累计；60 抽>旧上限+普通单抽不写 field6；自动停止余额 1200 请求 10→2 抽 field6=2；默认隐藏 1/2+诊断 53 池）→ **203→207 OK**。
- **边界 ⚠️**：① 连续招募入口仅精锐招募，默认隐藏 → 常态 UI 不可达（诊断 env 实机验证；若需常驻入口需重新展示精锐招募，待用户决策）；② 自动停止在入口按余额判定（正常 UI 滑块上限=余额/500，未自然触发；`continueStop` 由 R134+R169 单测覆盖）；官方“过程中自动分解额外铜币耗尽提前停止”未抓包对齐，本服一次性预扣招募费（自建 ⚠️）；③ 奖励总览只汇总绿/蓝/紫英雄/技能卡（10/51 抽仅 5★卡与信物 → 仅技能点行；687 抽 4★李道玄已渲染；绿/蓝行样本未出现）；④ `autoCost>0` 汇总未实机（池 1 不产技能卡，autoCost=0/0）；⑤ 748 未提交，687 已覆盖大批量与 MAX 上调。
- **干净态**：备份 `_save_before_r169.json`；收尾恢复并以**默认模式**重启（19:32:57 Login）→ 主城（r2637），开招募 `1288 (1053 bytes)` 51 池、无精锐招募（r2638）→ 关闭；核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6} / totalRecruitCnt=42 / hero_arms=[] / 无 talents**；服务端运行中（默认模式）。
- **证据/文档**：`analysis/r169_continuous_recruit_evidence.md`、`r169_continuous_recruit_live_log.txt`（19 行）、`r169_continuous_recruit_live_logcat.txt`（11 行）、`r169_dump_mem.py`、图 768–781；清单 D10/E4/§CS Round 169、README §140、update-record §165。
- **下一批**：D16 仅入口明确且一轮可闭环时做 **3618 分解**或 **3655 拓印**（R169 文案线索：装备碎片可分解为熔火石/乌金陨铁，装备碎片来自锻造/转换）→ D10 复刻池 5 连/10 连抽查 → D15 判定源（如需运行时打点再续）。
"""

PLAN_SEC = """
## 165. Round 169（2026-12-29）：D10 连续招募实机闭环——入口=精锐招募（pool 1）、493 补 field6、汇总页修复（207 项测试）

- 入口：连续招募按钮仅在精锐招募（pool 1，HRPT_Base）看板（普通 500/高级 2500 铜币 + 连续招募，r2618）；传奇现世/限时复刻池无（r2604/r2574）。修正 R134“仅 HRPT_Advanced”。
- 诊断：env CFDG_RECRUIT_SHOW_BASE_POOLS=1 临时展示 1/2（1288 1079B/53 池）；默认仍隐藏（1053B/51 池）。
- 服务端：493 增 field6 realRecruitNumInContinue（连续招募实际完成次数；自动停止=实际抽数）；MAX_RECRUIT_COUNT 30→9999。
- 实机 19:19–19:33（图 768–781）：10 次（`492 seq=59 body=4800180138005000400110040801300a2000`，铜币−5000，493 192B，新英雄 83）；51 次（`seq=31 …0130332000`，−25500，493 887B，heroes→21）；687 次（`seq=62 …0130af052000`，−343500，493 11692B，poolTotal['1']→748，total→790，heroes→34，items→70）。
- 汇总页缺陷：缺 field6 → PopupBox_HeroLotteryNew.RefreshUI→HeroLotteryUtil.lua:758 nil 报错（完成0次/360,000,000，r2623）；补 field6 后 51 抽显示 完成51次/25500（r2628）、687 抽显示 完成687次/343500 + 获得4星结果 李道玄 x1（r2636）。
- 重登保持：19:29:41 重启重连 → HUD 铜币 34.3万（r2629）、精锐招募看板三按钮（r2632）、连续招募弹窗默认 687/343,500（r2635）；extroByPool['1'] total=61。
- 单测：Round169ContinuousRecruitTests +4（203→207 OK）。干净存档恢复（15 英雄/22 道具/coins15=1000013746/poolTotal 无 1/2/total 42）；默认模式重启 1288=1053B（r2637/r2638）。
- 边界：入口默认隐藏；自动停止仅入口判定+单测；奖励总览仅绿/蓝/紫；autoCost>0 未实机。
- 证据：analysis/r169_continuous_recruit_evidence.md、r169_continuous_recruit_live_log*.txt、r169_dump_mem.py、图 768–781；文档 清单 D10/E4/§CS Round 169、README §140、本 §165。
- 下一批：D16 3618 分解/3655 拓印（碎片/转换入口线索）→ D10 复刻池 5 连/10 连 → D15 判定源。
"""

CHECKLIST_SEC = """
## CS. Round 169（2026-12-29）：D10 连续招募实机闭环——入口=精锐招募（pool 1, HRPT_Base）、493 补 field6、汇总页修复（207 项测试）

- **结论**：D10 连续招募从“协议+单测（R134，入口未定位）”推进为**实机闭环 ✅**（弹窗→492→493→汇总页），并修正 R134 入口结论。
- **入口**：连续招募按钮仅在**精锐招募（pool 1，HRPT_Base）** 看板（r2618：普通 500 / 高级 2500 / 连续招募）；传奇现世 pool 2 与 type=4 限时/复刻池无该按钮（r2604/r2574）。`Menu_HeroLotteryMain_UGUI.InitBtnUI` m_BtnContinuous 条件=HRPT_Base；`PopupBox_HeroLotteryContinuous` maxNum=min(上限, GetCostMaxCount)=铜币÷500（`HeroLotteryUtil.GetCostCoinByType` 读 `GetResNumberByType(7)`，与服务器同源）。
- **诊断展示**：env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 临时展示 1/2（1288 1079B/53 池）；默认仍隐藏普通池（1053B/51 池，R32 用户要求不变）。
- **服务端**：① 493 增 `field6 realRecruitNumInContinue`=实际完成次数；② `MAX_RECRUIT_COUNT` 30→9999；③ 诊断展示 env 开关。
- **实机（图 768–781）**：
  - 10 次：`492 seq=59 body=18 4800180138005000400110040801300a2000`={1:1,2:4,3:1,4:0,6:10,7:0,8:1,9:0,10:0} → `RecruitHero pool=1 x10 … spentRes={'resource_id':7,'amount':5000} newHeroes=[83] continueReq=10 continueAct=10 continueStop=False` → 493 192B；铜币−5,000、poolTotal['1']=10、heroes 15→16、items 22→31。
  - 51 次：`492 seq=31 …0130332000`（6:51）→ `x51 … amount=25500 newHeroes=[21,58,41,8,37]` → 493 887B；铜币→343,903、poolTotal['1']=61、total=103、heroes 21、items 48。
  - 687 次：`492 seq=62 body=19 …0130af052000`（6:687）→ `x687 … amount=343500 newHeroes=[17,10,20,88,42,44,12,201,11,39,26,38,36]` → 493 11,692B；铜币→~453、poolTotal['1']=748、total=790、heroes 21→34、items 48→70。
  - 汇总页：修复前 r2623 显示 完成0次/360,000,000（logcat `HeroLotteryUtil.lua:758 nil count`←`PopupBox_HeroLotteryNew.RefreshUI:135`）；补 field6 后 r2628 显示 **完成招募51次/招募消耗25500/分解消耗0·0**；r2636 显示 **完成招募687次/招募消耗343500/分解消耗0·0/获得4星结果：李道玄 x1**。
  - 重登：51 抽后重启（19:29:41 Login）→ HUD 铜币 34.3万（r2629）、精锐招募三按钮+保底文案（r2632）、连续招募弹窗默认 **687次/343,500**（r2635）；`extroByPool['1']={gainedOrange:5,totalRecruitCnt:61,sinceOrange:0,sincePurple:0,pityOrange:0}`。
- **单测**：`Round169ContinuousRecruitTests` +4（实抓 492 字段语义+10 抽→field6=10/铜币/池累计；60 抽>旧上限+普通单抽不写 field6；自动停止 1200 请求 10→2 抽 field6=2；默认隐藏 1/2+诊断 53 池）→ **203→207 OK**。
- **边界 ⚠️**：① 精锐招募默认隐藏 → 连续招募常态入口不可达（诊断 env 实机验证；常驻入口待用户决策）；② 自动停止仅入口余额判定（正常 UI 滑块上限=余额/500，未自然触发；`continueStop` 由 R134+R169 单测覆盖）；官方“过程中自动分解额外铜币耗尽提前停止”未对齐，本服一次性预扣招募费（自建 ⚠️）；③ 奖励总览只汇总绿/蓝/紫英雄/技能卡（10/51 抽仅 5★卡与信物→仅技能点行；687 抽 4★李道玄已渲染；绿/蓝行样本未出现）；④ autoCost>0 汇总未实机（池 1 不产技能卡，autoCost=0/0）；⑤ 748 未提交，687 已覆盖大批量与 MAX 上调。
- **干净态**：备份 `_save_before_r169.json`；恢复后默认模式重启（19:32:57 Login）→ 主城 r2637；开招募 1288=1053B、51 池、无精锐招募（r2638）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/totalRecruitCnt=42/hero_arms=[]/无 talents；服务端运行中。**207 OK**。
- **证据/文档**：`analysis/r169_continuous_recruit_evidence.md`、`r169_continuous_recruit_live_log.txt`（19 行）、`r169_continuous_recruit_live_logcat.txt`（11 行）、`r169_dump_mem.py`、图 768–781；清单 D10/E4/本 §CS Round 169、README §140、update-record §165。
- **下一批**：D16 3618 分解/3655 拓印（装备碎片/分解入口线索）→ D10 复刻池 5 连/10 连 → D15 判定源。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 140. Round 169" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 165. Round 169" not in s:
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
    add10 = "；**R169 连续招募实机 ✅**：入口=精锐招募（pool 1, HRPT_Base）；10/51/687 三档 492（recruitType=4, continueRecruitNum=N）→ `RecruitHero pool=1 xN spentRes=铜币500×N` → 493（补 field6 realRecruitNumInContinue）→ 汇总页 完成N次/招募消耗/奖励总览（687 抽显示 4★李道玄）；207 测试"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add10 + "）"
    else:
        cells[2] = cells[2].rstrip() + add10
    cells[3] = cells[3].rstrip() + (
        "；**Round 169（D10 连续招募实机）**：入口=**精锐招募（pool 1，HRPT_Base）** 看板第三按钮（r2618；pool 2/限时复刻池无，r2604/r2574）→ `PopupBox_HeroLotteryContinuous`（滑块 maxNum=铜币÷500，默认拉满 748/687）；诊断 env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 临时展示 1/2，默认仍隐藏；"
        "`hero_recruit.py`：493 增 field6 realRecruitNumInContinue（修复 `PopupBox_HeroLotteryNew.RefreshUI`→`HeroLotteryUtil.lua:758` nil 报错：修复前汇总页 完成0次/360,000,000（r2623））、`MAX_RECRUIT_COUNT` 30→9999；"
        "实机 10 抽（`492 seq=59 body=4800180138005000400110040801300a2000`，铜币−5000，493 192B，新英雄 83）、51 抽（`seq=31 …0130332000`，−25500，493 887B，heroes→21）、687 抽（`seq=62 …0130af052000`，−343500，493 11692B，poolTotal['1']→748、total→790、heroes→34、items→70）；"
        "汇总页修复后：完成51次/25500（r2628）、完成687次/343500/获得4星结果 李道玄 x1（r2636）；重连后 HUD 34.3万、弹窗默认 687/343,500、保底文案保持（r2629/r2632/r2635）；单测 `Round169ContinuousRecruitTests` +4（203→207 OK）。"
        "未完成：连续招募常态入口因精锐招募默认隐藏而不可达（诊断 env 实机验证；常驻入口待用户决策）；自动停止仅入口余额判定+单测（官方“过程中因自动分解额外铜币耗尽提前停止”未对齐，自建一次性预扣⚠️）；奖励总览只汇总绿/蓝/紫（样本仅 4★行）；autoCost>0 汇总未实机；详见 §CS Round 169"
    )
    L[j] = " | ".join(cells)
    # E4 row
    j = next(k for k, l in enumerate(L) if l.startswith("| E4 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    cells[2] = cells[2].replace(
        "E4b 连续招募自动停止等仍未做 → E4 总仍 ⚠️",
        "E4b 连续招募弹窗/请求/汇总 R169 实机✅（自动停止场景仅单测）→ E4 总仍 ⚠️（1022/1023 未实机、官方对照⚠️）",
    )
    cells[3] = cells[3].replace(
        "E4b 连续招募自动停止未做",
        "E4b 连续招募 R169 实机弹窗/请求/汇总✅（自动停止仅单测；见 §CS Round 169）",
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 169（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
