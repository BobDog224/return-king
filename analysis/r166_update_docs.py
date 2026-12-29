# -*- coding: utf-8 -*-
"""Round 166 文档更新：D15 判定源终判（GetSkillLevelInMax 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（本版本无文本/配置，不可实机）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 166（2026-12-29）**：**D15 判定源终判（`GetSkillLevelInMax` 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（本版本无文本/配置，不可实机）**（仅勘查；199 测试保持）**——"
    "穷尽两个 `GetSkillLevelInMax` TString 引用（tstr1 9 refs→5 K proto；tstr2 5 refs→仅 `HeroDataCtrl:3535` NewData 包装）→ **无定义 proto**；`HeroSkillUtil` 全 27 proto 无该常量；实现体疑 C#/xLua 侧或非当前堆 → **判定数据源仍未定位 ⚠️**（R156 现象根因待运行时打点）。"
    "觉醒 5294+：`pc_proto_ids` 名=`HeroAwakenLevelUp/UnlockSkill/ExchangeItem`，但 `apk_net_pb` 无 schema；本版本客户端 `TextClient` 含 awaken 的 key **0 个**（“觉醒”文本均为名人/内政官）、无 HeroAwaken 配置表、APK 仅名人觉醒贴图 → **不可实机验收，保持未实现 ⚠️**。"
    "D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。**下一批：R167 转 D10 复刻/抽卡剩余项——核实复刻池 411/412/413/511/512/513 在招募页限时池是否可直接抽卡（有入口则实机验证复刻抽卡）；D16 仅入口明确且一轮可闭环时做 3618/3655。**"
)

README_SEC = """
## 137. Round 166（2026-12-29）：D15 判定源终判（`GetSkillLevelInMax` 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（仅勘查；199 项测试保持）

- **D15 终判（未定位 ⚠️）**：穷尽两个 `GetSkillLevelInMax` TString 引用（`0x28760e32ff0` 9 refs→5 个 K proto；`0x28760e50a80` 5 refs→仅 `HeroDataCtrl:3535` NewData 包装）→ **无定义 proto**；`HeroSkillUtil.lua` 全 27 proto 无该常量；表项→closure `0x28760e93680` 为 `HeroDataCtrl:3534` 转发包装，`GETTABUP upval0.GetSkillLevelInMax` 的实现体不在已加载 Lua 堆（疑 C#/xLua 侧或非当前堆）→ R156 现象（552 Lv10/阶10/category=2 正确下发但 Title2 finish 仍 falsy）**根因数据源仍未定位**；按监督不再无限扩展（后续如需：Frida 运行时打点转发目标/内存表扫描）。D15 口径保持“判定源未明、第二装配槽实机未闭环 ⚠️”。
- **觉醒 5294+ 可行性判定（不可实机 → 保持未实现 ⚠️）**：`pc_proto_ids`：5294/5295 `HeroAwakenLevelUp`、5296/5297 `HeroAwakenUnlockSkill`、5377/5378 `HeroAwakenExchangeItem`、839 `HeroTalentReset`、837 `HeroTalentUp`；`apk_net_pb` 无 descriptor；APK 仅 3 个名人觉醒贴图；`TextClient` 含 `awaken` key **0 个**（“觉醒”文本均名人/内政官 `Celebrity_Awake_*`/`Mingren_Huiji_Juexing_*`）；`decrypted_pbin` 无 HeroAwaken 配置表（仅 `TextErrorCode` 有 awaken 错误码）；内存 `HeroAwaken*` 仅 net 协议名注册表 → **本版本客户端无英雄觉醒 UI/文本/配置，schema 不可补 → 无法按官方字段实现与实机验收**。
- **仅勘查**：无代码/单测/存档改动，**199 OK**；存档干净（15 英雄/22 道具/7003=150/coins15=1000013746）。证据 `analysis/r166_d15_final_negative_and_awaken_feasibility.md`；文档 清单 D15/§CS Round 166、README §137、update-record §162。
- **下一批（R167）**：**D10 复刻/抽卡剩余项**——核实复刻池 411/412/413/511/512/513 在招募页限时池是否可直接抽卡（有入口则以既有 492 链路实机验证“复刻抽卡”；无入口则留可复核证据）；其次连续招募滑块入口。D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印；重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。
"""

PLAN_SEC = """
## 162. Round 166（2026-12-29）：D15 判定源终判（GetSkillLevelInMax 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（本版本无文本/配置）（仅勘查；199 项测试保持）

- D15：两个 GetSkillLevelInMax TString 引用穷尽（tstr1→5 K proto；tstr2→仅 HeroDataCtrl:3535 包装）→ 无定义 proto；HeroSkillUtil 27 proto 无该常量；实现体不在已加载 Lua 堆（疑 C#/xLua 侧/非当前堆）→ 判定数据源仍未定位；不再无限扩展。
- 觉醒 5294+：pc_proto_ids 名=HeroAwakenLevelUp/UnlockSkill/ExchangeItem；apk_net_pb 无 schema；TextClient awaken key 0；无 HeroAwaken 配置表；APK 仅名人觉醒贴图 → 不可实机验收，保持未实现。
- 仅勘查（199 OK）；证据 `analysis/r166_d15_final_negative_and_awaken_feasibility.md`；文档 清单 D15/§CS Round 166、README §137、本 §162。
- 下一批：R167 转 D10 复刻/抽卡剩余项（核实复刻池 411/412/413/511/512/513 招募页限时池抽卡入口）；D16 仅入口明确一轮闭环时做 3618/3655。
"""

CHECKLIST_SEC = """
## CS. Round 166（2026-12-29）：D15 判定源终判（`GetSkillLevelInMax` 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（仅勘查；199 项测试保持）

- **D15 终判（未定位 ⚠️）**：两个 `GetSkillLevelInMax` TString（`0x28760e32ff0`：9 refs→5 个 K proto；`0x28760e50a80`：5 refs→仅 `HeroDataCtrl:3535` NewData 包装）→ **无定义 proto**；`HeroSkillUtil` 全 27 proto 无该常量；表项→closure `0x28760e93680` 为 `HeroDataCtrl:3534` 转发包装，`upval0.GetSkillLevelInMax` 实现体不在已加载 Lua 堆（疑 C#/xLua 侧或非当前堆）→ R156 现象根因数据源仍未定位；按监督不再无限扩展（后续可 Frida 运行时打点/内存表扫描）。
- **觉醒 5294+（不可实机 → 保持未实现 ⚠️）**：`pc_proto_ids` 5294/5295=`HeroAwakenLevelUp`、5296/5297=`HeroAwakenUnlockSkill`、5377/5378=`HeroAwakenExchangeItem`、839=`HeroTalentReset`、837=`HeroTalentUp`；`apk_net_pb` 无 descriptor；APK 仅名人觉醒贴图 3 个；`TextClient` 含 `awaken` key **0 个**（“觉醒”文本均 `Celebrity_Awake_*`/`Mingren_Huiji_Juexing_*`）；`decrypted_pbin` 无 HeroAwaken 配置表（`TextErrorCode` 有 awaken 错误码）；内存 `HeroAwaken*` 仅 net 协议名注册表 → 本版本客户端无英雄觉醒 UI/文本/配置，schema 不可补。
- **仅勘查**：无代码/单测/存档改动，**199 OK**；证据 `analysis/r166_d15_final_negative_and_awaken_feasibility.md`；文档 清单 D15/本 §CS Round 166、README §137、update-record §162。
- **下一批**：R167 **D10 复刻/抽卡剩余项**（核实复刻池 411/412/413/511/512/513 招募页限时池抽卡入口，有入口则实机验证复刻抽卡）；D16 仅入口明确且一轮可闭环时做 3618/3655；D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 137. Round 166" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 162. Round 166" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| D15 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add2 = "；**R166**：GetSkillLevelInMax 实现体不在已加载 Lua proto（判定源仍未定位 ⚠️）；觉醒 5294+ 本版本无客户端文本/配置+无 schema → 不可实机（保持未实现 ⚠️）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 166（D15 终判 + 觉醒可行性）**：两个 `GetSkillLevelInMax` TString 引用穷尽（tstr1 9 refs→5 K proto；tstr2 5 refs→仅 HeroDataCtrl:3535 包装）→ **无定义 proto**；HeroSkillUtil 27 proto 无该常量；实现体不在已加载 Lua 堆（疑 C#/xLua 侧）→ 判定数据源仍未定位 ⚠️。"
        "觉醒 5294+：`pc_proto_ids` 名=HeroAwakenLevelUp/UnlockSkill/ExchangeItem，`apk_net_pb` 无 schema；TextClient 含 awaken key 0 个、无 HeroAwaken 配置表、APK 仅名人觉醒贴图 → 本版本客户端无英雄觉醒 UI/数据 → **不可实机验收，保持未实现 ⚠️**。仅勘查（199 OK）；详见 §CS Round 166"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 166（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
