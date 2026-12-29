# -*- coding: utf-8 -*-
"""Round 183 文档更新：I5 稳定性/存档损坏恢复——PlayerStore .bak 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机（238 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 183（2026-12-30）**：**I5 稳定性/存档损坏恢复【`PlayerStore` `.bak` 轮转 + 损坏隔离 + `.bak` 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级采样 ⚠️】——`server/player_data.py::PlayerStore`：`save()` 仅在现有主档仍为合法 JSON 时轮转进 `player-<uid>.bak.json`（损坏主档不覆盖备份），写 `.json.tmp` + `flush` + `os.fsync` + `os.replace` 原子替换；`get_or_create()` 主档损坏 → 隔离为 `player-<uid>.corrupt-<ms>.json` → 尝试 `.bak` 回滚（回滚后重写主档）→ 仅当 `.bak` 也不可用才新建角色（保留旧行为）；主档缺失但 `.bak` 合法 → 从 `.bak` 恢复；读取改用 `utf-8-sig` 容忍 BOM。"
    "实机（01:10–01:15，r3013–r3017；图 953–956）：① 01:10:10 干净档登录 → `players/` 生成 `.bak.json`(15149B) + 主档 15222B；② 损坏#1（BOM 40B）→ `[player_store] failed to load … corrupt copy saved to player-7116277387.corrupt-1798564251542.json; trying backup` → `recovered … from player-7116277387.bak.json (uid=7116277387, heroes=15)` → Login+552 → r3014 主城；③ 损坏#2（截断 54B）→ `corrupt-1798564316527.json` → `.bak` 回滚 heroes=15 → 主档重写 15222B → r3015；④ 损坏#3（截断 45B）→ `corrupt-1798564460796.json` → `.bak` 回滚（stdout 两行留存 `analysis/r183_recovery_stdout.log`）→ r3016；每次恢复后存档 15 英雄/22 道具/coins15=1000013746/sp=1350/arms=[]/stones=[]；⑤ 长稳：30s 空闲 RSS 58.6/58.6/58.5MB；3 次重启循环主档 15221B 合法、tmp 0、RSS 57.5/57.5/57.0MB、客户端 01:13:43 重连成功。"
    "单测：`Round183StabilityTests` +3（轮转/损坏回滚/双坏新建/缺失恢复；30 次连续 save+reload；BOM 容忍）→ **235→238 OK**。"
    "边界 ⚠️：长稳仅分钟级（未做小时/天级与内存曲线）；`.bak` 仅保留上一份合法档（连续坏写/双坏退化为新角色并保留 `.corrupt-*`）；`reload()` 不自动回滚；损坏为人工写坏模拟；测试用 `.corrupt-*` 已清理。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。**"
)

README_SEC = """
## 154. Round 183（2026-12-30）：I5 稳定性/存档损坏恢复【`.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级 ⚠️】——`PlayerStore` 存档健壮性（235→238 项测试）

- **目标**：I5「稳定性/长时间运行/内存/存档损坏恢复」——原实现损坏主档只做 `.corrupt-*` 备份后新建角色（丢进度）；本轮加 `.bak` 轮转与自动回滚、原子写 + fsync、BOM 容忍，并做损坏恢复/短时长稳/重启循环实机。**结果：3 次损坏恢复实机 ✅、30s RSS 稳定 + 3 次重启循环 ✅；小时级长稳未做 ⚠️；238 测试通过**。
- **服务端改动**（`server/player_data.py::PlayerStore`）：`_bak_path`、`_read_player_file`（`utf-8-sig` + 根节点对象校验）、`_quarantine`（毫秒时间戳 + 冲突去重）；`save()`：仅当旧主档仍为合法 JSON 才轮转进 `.bak.json`（损坏主档不覆盖备份），随后 `.json.tmp` + `flush` + `fsync` + `os.replace` 原子替换；`get_or_create()`：主档损坏 → 隔离 → 尝试 `.bak` 回滚（打印 `recovered …`，回滚后重写主档）→ `.bak` 不可用才新建角色；主档缺失但 `.bak` 合法 → 从 `.bak` 恢复；`reload()` 改用 `_read_player_file`（损坏返回 None、不改主档）。
- **单测**（`Round183StabilityTests` +3 → **235→238 OK**）：轮转（两次 save 后 `.bak`=上一份/主档=最新、无 tmp）、主档损坏隔离+`.bak` 回滚（内容原样保留、主档重写、`.bak` 保留）、双坏新建角色+至少 2 份隔离、主档缺失从 `.bak` 恢复；30 次连续 save（主档逐次一致/`.bak`=29/无 tmp）+ `reload` 合法/损坏；BOM 容忍（不触发隔离）。
- **实机（01:10–01:15，r3013–r3017；图 953–956）**：
  - 01:10:10 干净档登录：`players/` 出现 `player-7116277387.bak.json`(15149B) + 主档 15222B；Login 552 正常（r3013）。
  - 损坏#1（BOM 40B）：`[player_store] failed to load … corrupt copy saved to player-7116277387.corrupt-1798564251542.json; trying backup` → `recovered … from player-7116277387.bak.json (uid=7116277387, heroes=15)` → Login+552 → r3014 干净主城。
  - 损坏#2（截断 54B）：`corrupt-1798564316527.json` 隔离 → `.bak` 回滚 heroes=15 → 主档重写 15222B → r3015。
  - 损坏#3（截断 45B）：`corrupt-1798564460796.json` 隔离 → `.bak` 回滚 heroes=15（stdout 两行留存 `analysis/r183_recovery_stdout.log`）→ r3016。
  - 长稳：30s 空闲 RSS 58.6/58.6/58.5MB（主档 15221B、tmp 0）；3 次停止→启动循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、15 英雄/22 道具/coins15=1000013746 不变、客户端 01:13:43 重连成功。
  - 收尾：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15/coins1/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]），清理测试 `.corrupt-*` → r3017 干净主城。
- **边界 ⚠️**：长稳仅分钟级采样（未做小时/天级与内存曲线）；`.bak` 仅上一份合法档（连续坏写/双坏退化新角色并保留 `.corrupt-*`）；`reload()` 不自动回滚；损坏为人工写坏（BOM/截断）模拟；I5 仍 ⚠️（改善未全绿）。
- **证据/文档**：`analysis/r183_stability_evidence.md`、`r183_stability_live_log.txt`（24 行，01:10:01–01:14:20）、`r183_recovery_stdout.log`、图 953–956；清单 I5/§CS Round 183、README §154、update-record §179。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。
"""

PLAN_SEC = """
## 179. Round 183（2026-12-30）：I5 稳定性/存档损坏恢复【`.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级 ⚠️】——`PlayerStore`（238 项测试）

- 背景：旧 `PlayerStore` 主档损坏只做 `.corrupt-*` 备份后新建角色（丢进度）；本轮加 `.bak` 轮转与自动回滚。
- 服务端（`server/player_data.py::PlayerStore`）：`_bak_path/_read_player_file(utf-8-sig)/_quarantine(ms+去重)`；`save()` 仅当旧主档合法才轮转入 `.bak`，`.json.tmp`+`flush`+`fsync`+`os.replace` 原子替换；`get_or_create()` 损坏 → 隔离 → `.bak` 回滚（重写主档）→ 否则新建；主档缺失但 `.bak` 合法 → 恢复；`reload()` 损坏返回 None。
- 单测：`Round183StabilityTests` +3（轮转/损坏回滚/双坏新建/缺失恢复；30 次 save+reload；BOM 容忍）→ **235→238 OK**。
- 实机（01:10–01:15，r3013–r3017；图 953–956）：01:10:10 登录生成 `.bak`(15149B)+主档(15222B)；损坏#1 BOM 40B → `corrupt-1798564251542.json` + `recovered … heroes=15` → r3014；损坏#2 截断 54B → `corrupt-1798564316527.json` + `.bak` 回滚 → r3015；损坏#3 截断 45B → `corrupt-1798564460796.json` + `.bak` 回滚（stdout 留存 `analysis/r183_recovery_stdout.log`）→ r3016；30s RSS 58.6/58.6/58.5MB；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0、客户端 01:13:43 重连成功；收尾恢复干净档（主档与 `.bak` 均 15222B 干净）、清 `.corrupt-*` → r3017。
- 边界 ⚠️：长稳仅分钟级；`.bak` 仅上一份合法档；`reload()` 不回滚；人工写坏模拟；I5 仍 ⚠️。
- 证据 `analysis/r183_stability_evidence.md`、`r183_stability_live_log.txt`（24 行）、`r183_recovery_stdout.log`、图 953–956；文档 清单 I5/§CS Round 183、README §154、本 §179。
- 下一批：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。
"""

CHECKLIST_SEC = """
## CS. Round 183（2026-12-30）：I5 稳定性/存档损坏恢复【`.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级 ⚠️】——`PlayerStore` 存档健壮性（238 项测试）

- **结论**：`PlayerStore` 新增 `.bak` 轮转、损坏隔离（毫秒时间戳防覆盖）、`.bak` 自动回滚、主档缺失从 `.bak` 恢复、`utf-8-sig` BOM 容忍、`.tmp`+`fsync`+`os.replace` 原子写；实机 3 次人为损坏（BOM 40B / 截断 54B / 截断 45B）均在服务启动/登录时隔离损坏档并从 `.bak` 回滚到干净档（15 英雄/22 道具/coins15=1000013746），主档被重写合法；30s RSS 58.6→58.5MB 稳定；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0、客户端重连成功。小时级长稳未做 ⚠️，I5 仍 ⚠️（改善未全绿）。
- **改动**（`server/player_data.py::PlayerStore`）：`_bak_path`、`_read_player_file`（`utf-8-sig` + 根节点对象校验）、`_quarantine`（`corrupt-<ms>[-n].json`）；`save()` 合法旧主档轮转入 `.bak.json`（损坏主档不覆盖备份），`.json.tmp` + `flush` + `fsync` + `os.replace`；`get_or_create()` 损坏→隔离→`.bak` 回滚（`recovered …`）→否则新建；主档缺失但 `.bak` 合法→恢复；`reload()` 损坏返回 None。
- **单测**（`Round183StabilityTests` +3 → **235→238 OK**）：轮转（`.bak`=上一份/主档=最新、无 tmp）、主档损坏隔离+回滚（7003=5、主档重写、`.bak` 保留、内容原样）、双坏新建角色+≥2 份隔离、主档缺失从 `.bak` 恢复；30 次连续 save（主档逐次一致/`.bak`=29/无 tmp）+ `reload` 合法/损坏；BOM 容忍（不触发隔离）。
- **实机（01:10–01:15，r3013–r3017；图 953–956）**：01:10:10 登录生成 `.bak`(15149B)+主档(15222B)；损坏#1 BOM 40B → `corrupt-1798564251542.json` + `recovered … heroes=15` → Login+552 → r3014；损坏#2 截断 54B → `corrupt-1798564316527.json` + `.bak` 回滚 → 主档重写 15222B → r3015；损坏#3 截断 45B → `corrupt-1798564460796.json` + `.bak` 回滚（`analysis/r183_recovery_stdout.log` 留存两行 `player_store` 日志）→ r3016；长稳 30s RSS 58.6/58.6/58.5MB；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、15 英雄/22 道具/coins15 不变、tmp 0、客户端 01:13:43 重连成功；收尾恢复干净档（主档与 `.bak` 均 15222B 干净）+ 清 `.corrupt-*` → r3017。
- **边界 ⚠️**：长稳仅分钟级（未做小时/天级与内存曲线）；`.bak` 仅上一份合法档（连续坏写/双坏退化为新角色并保留 `.corrupt-*`）；`reload()` 不自动回滚；损坏为人工写坏模拟（BOM/截断）；测试 `.corrupt-*` 已清理。
- **证据/文档**：`analysis/r183_stability_evidence.md`、`r183_stability_live_log.txt`（24 行，01:10:01–01:14:20）、`r183_recovery_stdout.log`、图 953–956；清单 I5/本 §CS Round 183、README §154、update-record §179。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 154. Round 183" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 179. Round 183" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| I5 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    cells[2] = "⚠️（**R183 存档损坏自动回滚 `.bak` + 原子写/fsync 实机 ✅**；长稳仅分钟级采样 ⚠️）"
    cells[3] = (
        "单测/多轮重启稳定；player-42 旧档损坏自动备份；**Round 183**：`PlayerStore` `.bak` 轮转（仅合法旧主档入备份）+ 损坏隔离（`corrupt-<ms>.json`）+ `.bak` 自动回滚 + 主档缺失从 `.bak` 恢复 + `utf-8-sig` BOM 容忍 + `.tmp`/`fsync`/`os.replace` 原子写；实机 3 次人为损坏（BOM 40B / 截断 54B / 截断 45B）均隔离并从 `.bak` 回滚到 15 英雄干净态、主档重写合法，Login+552 正常（r3014–r3016）；30s 空闲 RSS 58.6→58.5MB；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0、客户端重连成功；收尾主档与 `.bak` 均 15222B 干净档（r3017）"
    )
    cells[4] = "长稳验收（小时/天级与内存曲线）未做 ⚠️；短时采样见 §CS Round 183 |"
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 183（2026-12-30）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
