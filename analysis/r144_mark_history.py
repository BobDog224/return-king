# -*- coding: utf-8 -*-
"""Round 144 收尾一致性：给旧“心愿未接入/心愿配置缺失/700/type=8”历史句补显式标记。"""
from __future__ import annotations

WISH_MARK = "（历史误判；R142 更正为配置存在、R144 已接入）"


def patch(fn: str, pairs: list[tuple[str, str]], allow_missing: bool = False) -> None:
    s = open(fn, encoding="utf-8").read()
    for old, new in pairs:
        c = s.count(old)
        if c == 0:
            if allow_missing:
                print("  [skip]", fn, old[:40])
            else:
                print("  [MISS]", fn, old[:60])
            continue
        s = s.replace(old, new)
        print("  [ok]", fn, c, old[:38])
    open(fn, "w", encoding="utf-8", newline="\n").write(s)


def main() -> None:
    # ---------- README ----------
    patch(
        "README.md",
        [
            (
                "全表搜索仅协议 tba 命中、无心愿配置表 → 心愿 UI 不可开，不实现不伪造；D10 心愿仍 ❌，奖池推荐留待后续。",
                "全表搜索仅协议 tba 命中、当时误判无心愿配置表（历史；R142 更正为 story-1004 有表；R144 已接入）→ 当时心愿 UI 不可开；D10 心愿当时 ❌（R144 已接入，见 §115），奖池推荐留待后续。",
            ),
            (
                "**D10 心愿仍 ❌/未实现**；性质更正为“官方配置与池行存在（story-1004），本服尚未接入 26 个心愿池与选心愿/领奖流程”",
                "**D10 心愿当时 ❌/未实现（R144 已接入，见 §115）**；性质更正为“官方配置与池行存在（story-1004），当时本服尚未接入 26 个心愿池与选心愿/领奖流程（R144 已接入，见 §115）”",
            ),
            (
                "D10 心愿从“配置存在/本服未接入 → ❌”转为**功能实机 ✅ / 官方对照 ⚠️**",
                "D10 心愿由 R142 记录的“配置存在、未接入”转为**功能实机 ✅ / 官方对照 ⚠️**",
            ),
            (
                "**CfgCheck 修复**：池行 `sceneId/scenePathId/poster` 等辅助配置按 `field16`（英雄 id）关联；把自建行 700",
                "**CfgCheck 修复（历史 R99；R141 已改官方 500）**：池行 `sceneId/scenePathId/poster` 等辅助配置按 `field16`（英雄 id）关联；把自建行 700",
            ),
            (
                "- **配置/服务端**：热更行 700（type=8 `HRPT_YingJieRecruit`",
                "- **配置/服务端（历史 R99；R141 已改官方 500）**：热更行 700（type=8 `HRPT_YingJieRecruit`",
            ),
            (
                "- **实机 16:58:22**：`492 body=29 08bc05...`（pool=700 x1）",
                "- **实机 16:58:22（历史 R99；R141 已改官方 500）**：`492 body=29 08bc05...`（pool=700 x1）",
            ),
            (
                "**自建英杰池尝试（已回退；历史 R98；R141 已改官方 500）**：",
                "**自建英杰池尝试（已回退；历史 R98；R141 已改官方 500）**：",
            ),
        ],
    )
    # 心愿配置缺失 全局补标记（README/清单）
    for fn in ("README.md", "docs/official-parity-checklist.md"):
        s = open(fn, encoding="utf-8").read()
        c = s.count("心愿配置缺失")
        s = s.replace("心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）", "心愿配置缺失")
        s = s.replace("心愿配置缺失", "心愿配置缺失" + WISH_MARK)
        open(fn, "w", encoding="utf-8", newline="\n").write(s)
        print("  [phrase]", fn, c, "心愿配置缺失 -> marked")

    # ---------- checklist ----------
    patch(
        "docs/official-parity-checklist.md",
        [
            (
                "本服 `POOL_GROUP` 未含 319..549、未消费 WishRecruitControlConfig/2199/2205 → 心愿仍 ❌/未实现；性质更正为“官方配置与池行存在（story-1004）、本服尚未接入 26 个心愿池与选心愿/2205 流程”；",
                "当时本服 `POOL_GROUP` 未含 319..549、未消费 WishRecruitControlConfig/2199/2205 → 当时心愿 ❌/未实现（R144 已接入，见下）；性质更正为“官方配置与池行存在（story-1004）、当时本服尚未接入 26 个心愿池与选心愿/2205 流程（R144 已接入）”；",
            ),
            (
                "本服 `POOL_GROUP` 未含 319..549、未消费 Wish 表/2199/2205 → **D10 心愿仍 ❌/未实现**；性质由“配置缺失”更正为“官方配置与池行存在（story-1004），本服尚未接入 26 个心愿池与选心愿/领奖流程”；R119 旧结论已补注更正。",
                "当时本服 `POOL_GROUP` 未含 319..549、未消费 Wish 表/2199/2205 → **D10 心愿当时 ❌/未实现（R144 已接入，见 §CS Round 144）**；性质由“配置缺失”更正为“官方配置与池行存在（story-1004），当时本服尚未接入 26 个心愿池与选心愿/领奖流程（R144 已接入）”；R119 旧结论已补注更正。",
            ),
            (
                "；本服未实现这些池 → 当时心愿 ❌；R144 已接入，见 §CS Round 144）",
                "；当时本服未实现这些池 → 当时心愿 ❌；R144 已接入，见 §CS Round 144）",
            ),
        ],
    )

    # ---------- plan ----------
    patch(
        "docs/update-record-plan.md",
        [
            (
                "本服未接入心愿池 → 仍 ❌，见 §138）**",
                "当时本服未接入心愿池 → 当时 ❌；R144 已接入，见 §140；§138 为 R142 记录）**",
            ),
            (
                "本服 POOL_GROUP 未含319..549、未消费 Wish 表/2199/2205 → D10 心愿仍 ❌/未实现；性质更正为“官方配置与池行存在（story-1004），本服尚未接入 26 个心愿池与选心愿/领奖流程”。",
                "当时本服 POOL_GROUP 未含319..549、未消费 Wish 表/2199/2205 → D10 心愿当时 ❌/未实现（R144 已接入，见 §140）；性质更正为“官方配置与池行存在（story-1004），当时本服尚未接入 26 个心愿池与选心愿/领奖流程（R144 已接入）”。",
            ),
        ],
    )


if __name__ == "__main__":
    main()
