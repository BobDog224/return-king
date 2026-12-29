# -*- coding: utf-8 -*-
"""Round 171 文档更新：D10 复刻池 5 连实机（6 池）+ R169 连续招募口径修正（212 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 171（2026-12-29）**：**D10 复刻池 5 连实机抽查（6 池）——411/412/413/511/512/513「高级招募 928 帝国币」→ 492 recruitType=2（HRT_Five）→ 各 5 抽 → 493+552（210→212 测试）；10 连该版本客户端无入口 ⚠️**——"
    "6 池逐一实机：492 `seq=198/214/240/254/282/311` body 17B `48001804380050004001100208…2000`（recruitType=2）→ `RecruitHero pool=<pid> x5 spentSilver=928 newHeroes=[42/38/36/41/37/44] skillPoint+50`；"
    "存档 coins15 1000013746→1000008178（−5568=6×928）、skill_points 1350→1650（+300）、heroes 15→21（新英雄 36/37/38/41/42/44）、items 22→39、poolTotal 六池各=5、total 42→72；"
    "重启重连后恢复新英雄展示（左慈 512/44）→ 列表仍选决胜千里、HUD 1000008178、poolTotal/total/sp 保持；收尾恢复干净存档（15 英雄/22 道具/coins15 1000013746/total 42）。"
    "**R169 口径修正（监督验收）**：连续招募统一为“**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️**”，**不称闭环**（清单 D10、README §140、update-record §165、CS169、E4、HEADER、证据均已改，提交 1fb8677）。"
    "D16（R170）：装备碎片分解实机 ✅（3618→3619+552，碎片为注入；来源链⚠️）；D16 口径：穿戴/卸下/重置主流程/装备碎片分解实机 ✅，重置成功弹窗返还明细 ⚠️。"
    "**下一批：D16 仅入口明确且一轮可闭环时做（碎片来源/3655 拓印）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。**"
)

README_SEC = """
## 142. Round 171（2026-12-29）：D10 复刻池 5 连实机抽查（6 池）——高级招募 928 → 492 recruitType=2 → 5 抽（210→212 项测试）+ R169 口径修正

- **R169 口径修正（监督验收）**：连续招募统一口径为“**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️**”，**不称闭环**；D10 行、README §140、update-record §165、§CS Round 169、E4、HEADER、`r169_continuous_recruit_evidence.md` 均已修正（脚本 `analysis/r171_fix_r169_wording.py`，提交 `1fb8677`）。
- **目标**：监督要求下一批优先 D10 复刻池 5 连/10 连抽查（6 池）。本轮在**默认 51 池展示**下逐一实机 6 个复刻池的 5 连（高级招募 928 帝国币）。
- **实机（20:13–20:24，图 798–805；无 env、默认展示）**：
  | 池 | 时间 | 实抓 492（CSHeader） | 服务端 RecruitHero | 结果/增量 |
  | --- | --- | --- | --- | --- |
  | 513 照夜明玉 | 20:13:32 | `seq=198 body=17 4800180438005000400110020881042000` | `pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50` | 新英雄 42；技能卡 4 |
  | 413 机算无遗 | 20:14:29 | `seq=214 …089d032000` | `pool=413 x5 spentSilver=928 newHeroes=[38] skillPoint+50` | 新英雄 38 |
  | 411 争锋集结1 | 20:16:27 | `seq=240 …089b032000` | `pool=411 x5 spentSilver=928 newHeroes=[36] skillPoint+50` | 新英雄 36 |
  | 511 争锋集结2 | 20:17:24 | `seq=254 …08ff032000` | `pool=511 x5 spentSilver=928 newHeroes=[41] skillPoint+50` | 新英雄 41 |
  | 412 四海月明 | 20:19:31 | `seq=282 …089c032000` | `pool=412 x5 spentSilver=928 newHeroes=[37] skillPoint+50` | 新英雄 37；结果 5 卡：战争祝福/正义裁决/铁壁/吕布/攻城训练（r2683） |
  | 512 决胜千里 | 20:21:28 | `seq=311 …0880042000` | `pool=512 x5 spentSilver=928 newHeroes=[44] skillPoint+50` | 新英雄 44 左慈（r2686 展示） |
  - 492 结构：`{1:poolId, 2:recruitType=2 (HRT_Five), 3:poolType=4, 8:payMode=1…}`；确认弹窗「是否消耗 928帝国币 开始招募?」（r2666）；看板仅 普通招募 198 / 高级招募 928 / 快速招募开关（r2684）。
  - 存档（对比 `_save_before_r171.json`）：`coins15` 1000013746→**1000008178**（−5568=6×928）；`skill_points` 1350→**1650**（+300）；`heroes` 15→**21**（36/37/38/41/42/44）；`items` 22→**39**（16 技能卡 + 信物 19007）；`poolTotal` 六池**各=5**；`totalRecruitCnt` 42→**72**；`extroByPool[pid]` 各 `{gainedOrange:1,totalRecruitCnt:5,…}`。
  - **重登保持**：重启重连（20:23:10）→ 恢复新英雄左慈展示（r2686）→ 列表仍选「决胜千里」、HUD 帝国币 **1000008178**、保底文案刷新为“再普通招募 5 次必赠史诗或传奇 / 25 次必赠传奇”（r2687）；存档 poolTotal 各 5、total 72、sp 1650、heroes 21、items 39 保持。
- **10 连 ⚠️ 不可达**：`Menu_HeroLotteryMain_UGUI`/`HeroLotteryUtil` 仅 `HRT_Single/HRT_Five/HRT_Continue`（无 `HRT_Ten`）；`HeroMainRecruit_TenMore` 文案=「高级招募」；看板无 10 连按钮 → 本轮实机仅 5 连（recruitType=2），10 连无客户端入口（服务端 recruitType=3 仅既有单测，不冒充实机）。
- **单测**：新增 `Round171ReplicaPoolsFivePullTests` 2 项（实抓 492 body→`[493,552]`/5 抽/无 field6/金币−928/技能点+50/poolTotal=5/落盘 JSON；6 池逐一 5 连合计 −5568/+300/+30）→ **210→212 OK**。
- **干净态**：恢复 `_save_before_r171.json` → 默认重启（20:24:28 重连）→ 主城（r2688）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents。
- **证据/文档**：`analysis/r171_replica_pools_five_pull_evidence.md`、`r171_replica_pools_five_pull_live_log.txt`（20 行）、`r171_fix_r169_wording.py`、图 798–805；清单 D10/§CS Round 171、README §142、update-record §167。
- **下一批**：**D16** 仅入口明确且一轮可闭环时做（装备碎片来源/3655 拓印）→ **D15** 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。
"""

PLAN_SEC = """
## 167. Round 171（2026-12-29）：D10 复刻池 5 连实机（6 池）+ R169 口径修正（212 项测试）

- R169 口径修正（监督验收）：连续招募 = “诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️”，不称闭环；D10/README §140/plan §165/CS169/E4/HEADER/证据已统一（`r171_fix_r169_wording.py`，1fb8677）。
- 默认 51 池展示下 6 池 5 连实机（20:13–20:24，图 798–805）：高级招募 928 → 确认弹窗「是否消耗 928帝国币」→ 492 `recruitType=2`：513（`seq=198`，新英雄42）、413（`seq=214`，38）、411（`seq=240`，36）、511（`seq=254`，41）、412（`seq=282`，37；结果 5 卡含吕布）、512（`seq=311`，44 左慈）；各 `RecruitHero pool=<pid> x5 spentSilver=928 skillPoint+50`。
- 存档：coins15 1000013746→1000008178（−5568）、sp 1350→1650（+300）、heroes 15→21（36/37/38/41/42/44）、items 22→39、poolTotal 六池各=5、total 42→72；重连后 HUD 1000008178、poolTotal/total/sp 保持（r2686/r2687）。
- 10 连：客户端仅 HRT_Single/Five/Continue、无 HRT_Ten；HeroMainRecruit_TenMore=「高级招募」；看板无 10 连按钮 → 不可达 ⚠️（未实机；recruitType=3 仅既有单测）。
- 单测：Round171ReplicaPoolsFivePullTests +2（210→212 OK）；干净存档恢复（15 英雄/22 道具/coins15 1000013746/total 42），主城 r2688。
- 证据：analysis/r171_replica_pools_five_pull_evidence.md、r171_replica_pools_five_pull_live_log.txt（20 行）、图 798–805；文档 清单 D10/§CS Round 171、README §142、本 §167。
- 下一批：D16 仅入口明确且一轮可闭环时做 → D15 判定源 → D10 剩余（连续招募常态入口待用户决策；10 连无入口）。
"""

CHECKLIST_SEC = """
## CS. Round 171（2026-12-29）：D10 复刻池 5 连实机抽查（6 池）——高级招募 928 → recruitType=2 → 5 抽（212 项测试）+ R169 口径修正

- **R169 口径修正（监督验收）**：连续招募统一口径为“**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️**”，**不称闭环**；D10 行、README §140、update-record §165、§CS Round 169、E4、HEADER、证据文件均已修正（`analysis/r171_fix_r169_wording.py`，提交 `1fb8677`）。
- **本轮实机（默认 51 池、无 env，20:13–20:24，图 798–805）**：6 复刻池逐一「高级招募 928 帝国币」→ 确认「是否消耗 928帝国币 开始招募?」（r2666）→ 492 `recruitType=2 (HRT_Five)` → 服务端 x5 → 493+552 → 结果页/新英雄展示：
  - 513 照夜明玉：`seq=198 body=17 4800180438005000400110020881042000` → `pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50`；
  - 413 机算无遗：`seq=214 …089d032000` → `x5 spentSilver=928 newHeroes=[38] skillPoint+50`；
  - 411 争锋集结1：`seq=240 …089b032000` → `x5 … newHeroes=[36]`；
  - 511 争锋集结2：`seq=254 …08ff032000` → `x5 … newHeroes=[41]`；
  - 412 四海月明：`seq=282 …089c032000` → `x5 … newHeroes=[37]`；结果 5 卡：战争祝福/正义裁决/铁壁/吕布/攻城训练（r2683）；
  - 512 决胜千里：`seq=311 …0880042000` → `x5 … newHeroes=[44]`（左慈展示 r2686）。
  - 存档：coins15 1000013746→**1000008178**（−5568=6×928）；skill_points 1350→**1650**（+300）；heroes 15→**21**（36/37/38/41/42/44）；items 22→**39**；poolTotal 六池**各=5**；total 42→**72**；extroByPool 各 gainedOrange=1/total=5。
  - 重登保持：重启重连（20:23:10）→ 左慈展示→列表仍选决胜千里、HUD 1000008178、poolTotal/total/sp 保持（r2686/r2687）。
- **10 连 ⚠️ 不可达**：客户端仅 HRT_Single/HRT_Five/HRT_Continue（无 HRT_Ten）；HeroMainRecruit_TenMore 文案=「高级招募」；看板仅 普通 198/高级 928/快速招募开关（r2684）→ 10 连无入口（本轮实机仅 5 连 recruitType=2；服务端 recruitType=3 仅既有单测）。
- **单测**：`Round171ReplicaPoolsFivePullTests` +2（实抓 492 body 字段→`[493,552]`/5 抽/无 field6/金币−928/技能点+50/poolTotal['513']=5/total+5/落盘核对；6 池逐一 5 连合计 −5568/+300/+30、poolTotal 各 5）→ **210→212 OK**。
- **干净态**：恢复 `_save_before_r171.json` → 默认重启（20:24:28 Login）→ 主城 r2688；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；服务端运行中（默认模式）。**212 OK**。
- **证据/文档**：`analysis/r171_replica_pools_five_pull_evidence.md`、`r171_replica_pools_five_pull_live_log.txt`（20 行）、`r171_fix_r169_wording.py`、图 798–805；清单 D10/本 §CS Round 171、README §142、update-record §167。
- **下一批**：D16 仅入口明确且一轮可闭环时做（装备碎片来源/3655 拓印）→ D15 判定源 → D10 剩余（连续招募常态入口待用户决策；10 连无入口）。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 142. Round 171" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 167. Round 171" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| D10 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add10 = "；**R171 复刻池 5 连实机 ✅（6 池）**：411/412/413/511/512/513「高级招募 928 帝国币」→ 492 `recruitType=2 (HRT_Five)` → 各 5 抽（各扣 928、技能点+50、各出新英雄 36/37/38/41/42/44、poolTotal 各=5、total 42→72、重登保持；10 连该版本客户端无入口 ⚠️；212 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add10 + "）"
    else:
        cells[2] = cells[2].rstrip() + add10
    cells[3] = cells[3].rstrip() + (
        "；**Round 171（D10 复刻池 5 连实机，6 池；默认 51 池展示）**：6 复刻池逐一选中→「高级招募 928 帝国币」→ 确认「是否消耗 928帝国币 开始招募?」→ 492 `recruitType=2 (HRT_Five)` → 服务端 x5 发奖 → 493+552 → 5 卡结果页/新英雄展示："
        "513 照夜明玉（`492 seq=198 body=17 4800180438005000400110020881042000`→`pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50`）、413 机算无遗（`seq=214 …089d032000`→newHeroes=[38]）、411 争锋集结1（`seq=240 …089b032000`→[36]）、511 争锋集结2（`seq=254 …08ff032000`→[41]）、412 四海月明（`seq=282 …089c032000`→[37]；结果 5 卡：战争祝福/正义裁决/铁壁/吕布/攻城训练，r2683）、512 决胜千里（`seq=311 …0880042000`→[44] 左慈，r2686）；"
        "存档 coins15 1000013746→1000008178（−5568=6×928）、skill_points 1350→1650（+300）、heroes 15→21、items 22→39（16 技能卡+信物 19007）、poolTotal 六池各=5、total 42→72；重启重连后 HUD 1000008178、poolTotal/total/sp 保持（r2686/r2687）；"
        "单测 `Round171ReplicaPoolsFivePullTests` +2（210→212 OK）。"
        "未完成 ⚠️：10 连客户端无入口（仅 HRT_Single/Five/Continue，无 HRT_Ten；HeroMainRecruit_TenMore=「高级招募」；看板仅普通/高级/快速）→ 仅实机 5 连；详见 §CS Round 171"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 171（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
