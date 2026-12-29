# -*- coding: utf-8 -*-
"""Round 163：按监督指正修正 R161/R162 重置口径——D16 改为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”。"""
from __future__ import annotations

REPL = {
    "README.md": [
        (
            "## 132. Round 161（2026-12-29）：D16 装备重置实机闭环——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）",
            "## 132. Round 161（2026-12-29）：D16 装备重置主流程实机（成功弹窗返还明细 ⚠️）——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）",
        ),
        (
            "## 133. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置实机复验（198→199 项测试）",
            "## 133. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置主流程复验（成功弹窗返还明细仍 ⚠️）（198→199 项测试）",
        ),
    ],
    "docs/update-record-plan.md": [
        (
            "## 157. Round 161（2026-12-29）：D16 装备重置实机闭环（552 精炼/雕纹字段 + 3659 ResetArms → 3660；198 项测试）",
            "## 157. Round 161（2026-12-29）：D16 装备重置主流程实机（成功弹窗返还明细 ⚠️）（552 精炼/雕纹字段 + 3659 ResetArms → 3660；198 项测试）",
        ),
        (
            "## 158. Round 162（2026-12-29）：D16 重置弹窗 config nil 根因定位 + 552 健壮性 + 重置复验（199 项测试）",
            "## 158. Round 162（2026-12-29）：D16 重置弹窗 config nil 根因定位 + 552 健壮性 + 重置主流程复验（成功弹窗返还明细仍 ⚠️）（199 项测试）",
        ),
    ],
    "docs/official-parity-checklist.md": [
        (
            "## CS. Round 161（2026-12-29）：D16 装备重置实机闭环——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）",
            "## CS. Round 161（2026-12-29）：D16 装备重置主流程实机（成功弹窗返还明细 ⚠️）——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）",
        ),
        (
            "## CS. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位 + 552 字段健壮性 + 重置实机复验（198→199 项测试）",
            "## CS. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位 + 552 字段健壮性 + 重置主流程复验（成功弹窗返还明细仍 ⚠️）（198→199 项测试）",
        ),
        (
            "**R161 重置闭环**：补 552 精炼/attrGroup + 3659 ResetArms 实机成功（返还熔火石 1、精炼清零，198 测试）；**R162 重置弹窗根因**：config nil=合成雕纹 attId 非法（合法 10101/10102…），非 3660；552 unlockedNodeId 容错；199 测试）",
            "**R161 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**：补 552 精炼/attrGroup + 3659→3660 主流程实机成功（重置成功界面、熔火石返还、重开精炼归零；成功弹窗返还明细仍报错 ⚠️，198 测试）；**R162 重置弹窗根因**：config nil=合成雕纹 attId 非法（合法 10101/10102…），非 3660；552 unlockedNodeId 容错；合成数据下 ResetSucc 仍报 line 160 局部错误 → **成功弹窗返还明细仍未对齐 ⚠️**；199 测试）",
        ),
        (
            "；**Round 161（D16 重置实机闭环）**",
            "；**Round 161（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️；监督口径 R163 修正，不称“重置闭环”）**",
        ),
        (
            "**Round 162（D16 重置弹窗根因）**",
            "**Round 162（D16 重置弹窗根因；主流程复验 ✅ / 成功弹窗返还明细仍 ⚠️）**",
        ),
    ],
}

HEADER_OLD = "**D16 重置弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置实机复验（199 测试）**"
HEADER_NEW = (
    "**D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️——ResetSucc `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置主流程复验（199 测试）**"
    "（监督口径 R163 修正：R161/R162 仅为重置主流程实机；成功弹窗返还明细仍未对齐，不称“重置闭环”）"
)

TAIL_README = "\n- **监督口径（R163 修正）**：R161/R162 应表述为“**重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**”（`ResetSucc` 返还明细仍未对齐：R162 已定位 `config nil` 根因为合成雕纹 `attId` 非法，但合成数据下仍报 `line 160` 局部错误）；成功弹窗**无报错**实机验证前不称“重置闭环”。\n"
TAIL_PLAN = "\n- 监督口径（R163 修正）：R161/R162 为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”（成功弹窗返还明细未对齐）。\n"


def main() -> None:
    for fn, pairs in REPL.items():
        s = open(fn, encoding="utf-8").read()
        for a, b in pairs:
            assert a in s, (fn, a[:50])
            s = s.replace(a, b)
        if fn == "docs/official-parity-checklist.md":
            assert HEADER_OLD in s
            s = s.replace(HEADER_OLD, HEADER_NEW)
        open(fn, "w", encoding="utf-8", newline="\n").write(s)
        print("fixed", fn)
    # append correction notes
    s = open("README.md", encoding="utf-8").read()
    if "监督口径（R163 修正）" not in s:
        s = s.rstrip("\n") + "\n" + TAIL_README
        open("README.md", "w", encoding="utf-8", newline="\n").write(s)
    s = open("docs/update-record-plan.md", encoding="utf-8").read()
    if "监督口径（R163 修正）" not in s:
        s = s.rstrip("\n") + "\n" + TAIL_PLAN
        open("docs/update-record-plan.md", "w", encoding="utf-8", newline="\n").write(s)
    # verify no reset-closure wording remains
    import re

    for fn in ("README.md", "docs/update-record-plan.md", "docs/official-parity-checklist.md"):
        s = open(fn, encoding="utf-8").read()
        bad = re.findall(r"重置实机闭环|重置闭环|R161 重置闭环", s)
        print(fn, "remaining bad wording:", len(bad), bad[:5])


if __name__ == "__main__":
    main()
