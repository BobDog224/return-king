# -*- coding: utf-8 -*-
"""Round 155 文档更新：D10 复刻日历/海报 + D13 入口核对（实机勘查结论；无新实现；193 测试保持）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 155（2026-12-29）**：**D10 复刻日历/奖池海报 + D13 入口核对（实机勘查；无新实现）**——"
    "复刻日历 `PopupBox_ReplicaCalendar` 6 卡（411/412/413/511/512/513），每卡仅「奖池预览」「奖池推荐」；**点卡片本体无反应、无 C2S** → 复刻日历不提供选池/复刻抽卡入口（仅信息+预览/推荐）。"
    "「奖池推荐」`PopupBox_LotteryPoster` 再次打开正常（无 nil/无资源报错、3 页轮播），但画面仍深色模糊、无可辨识文案（非加载中；APK 有 87 个 `pan_lotterypostercell*` 海报格，原因未定位 ⚠️）。"
    "D13：背包→信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡易忽略）、英雄信物满阶显示“已进阶至最高级5阶/转换技能点”；进阶面板 `Menu_HeroUpStarN` 曹操=“已进阶”、孙武=「进阶」1/2 信物（246）→ **无 1031/244/490 按钮**；当前 server.log 中 244/490/1031/4739 等计数为 0（R128 早期证据早于日志窗口）→ 1031/244/490 保持单测+⚠️。"
    "本轮无代码/存档改动；测试保持 **193 OK**。**下一批：D10 海报内容定位 → D15 剩余（839/觉醒 schema、第二装配槽口径）→ D17 实机入口 → D16 仅线索明确时。**"
)

README_SEC = """
## 126. Round 155（2026-12-29）：D10 复刻日历/奖池海报 + D13 入口核对（实机勘查；无新实现，193 项测试保持）

- **目标**：按监督批次核对 D13 1031/244/490 入口（如确无入口保持单测+⚠️），并核实 D10 复刻日历的选池/抽卡入口与奖池海报内容。
- **D10 实机（图 702–703）**：
  - 复刻日历 `PopupBox_ReplicaCalendar`（r2430）：两档日期 + 6 卡（411 争锋集结1/412 四海月明/413 机算无遗；511 争锋集结2/512 决胜千里/513 照夜明玉），每卡仅「奖池预览」「奖池推荐」。**点卡片本体（≈(500,450)）无任何反应**（无新 stack UI、无 C2S；17:17–17:19 server.log 无业务请求）→ **复刻日历不提供复刻选池/复刻抽卡入口**。
  - 「奖池推荐」`PopupBox_LotteryPoster`（r2431）：再次打开正常（无 `lotteryCfg nil`、无资源缺失日志；3 页轮播：左右箭头/3 页码点/分享全屏/X）；**画面仍深色模糊、无可辨识文案**（等待/切页后相同，非加载中）。APK 内 87 个 `pan_lotterypostercell*_ugui.prefab.k` 海报格（引用 `effectanim/a_fx_ui_1_bg`、`tex/_fanrongdu_*.dp.art.k` 等混淆资源名）、`popupbox_lotteryposter_ugui.prefab.k` 仅见 `ListBox/Item_LotteryPoster`；未捕获资源缺失报错 → 原因（素材缺失或推荐数据）**未定位** ⚠️。
  - 「奖池预览」1338→1337 仍正常（R152 r2419）。
- **D13 入口核对（图 704–705，仍未定位 → 保持单测+⚠️）**：
  - 背包 `Menu_Package`→「信物」页（r2436）：顶部有「**一键进阶**」按钮（此前被横幅遮挡；R128 已实机=**4739 OneClickLevelUp**）；英雄信物（半月信物）显示“英雄半月已进阶至最高级5阶”，仅「转换技能点」；无升红/一键升星/合成按钮。左侧页签：全部/活动/增益/其他/加速/信物 9/800/挂饰 0/300/装备碎片 0/1000。
  - 英雄页→满阶/进阶（`Menu_HeroUpStarN`）：曹操 5★（r2438）“已进阶”、属性点 +0；孙武未满阶（r2440）“进阶需求 孙武信物 1/2 + 「进阶」”（=246）→ 均无 1031/244/490 按钮。
  - `server/logs/server.log`（约 12:41 起）CSHeader 计数：244/490/1004/1031/4739/837/841/843/839/1948/2936/1219/1905/5294/5377 全为 0；246 仅 2 次（12:41，R145 实机）。注：R128 的 4739 实机早于当前日志窗口，不据此否定。
- **本轮无代码改动、无存档改动**（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/talent_cores=[]；wish_season=10087）；全量测试保持 **193 OK**（无新功能故未新增单测，如实）。
- **证据/文档**：`analysis/r155_d10_d13_entry_probe_evidence.md`、`r155_probe_live_log.txt`（115 行）、`r155_probe_live_logcat.txt`（2 行；17:17–17:25 Open stack 行被 logcat 缓冲冲刷，以当时工具输出+截图为准）、图 702–706；清单 D13/复刻日历/§CS Round 155、README §126、update-record §151。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位（素材/推荐数据）→ D15 剩余（839/觉醒 schema 若可从运行时内存补全；第二装配槽客户端口径复核）→ D17 实机入口 → D16 仅入口线索明确时。
"""

PLAN_SEC = """
## 151. Round 155（2026-12-29）：D10 复刻日历/海报 + D13 入口核对（实机勘查；无新实现，193 项测试保持）

- D10：复刻日历 6 卡仅「奖池预览/奖池推荐」；点卡片本体无反应无 C2S → 无复刻选池/抽卡入口；奖池推荐 PopupBox_LotteryPoster 再次打开正常（无 nil/无资源报错、3 页轮播），画面仍深色模糊无可辨识文案（APK 有 87 个 pan_lotterypostercell* 海报格；原因未定位 ⚠️）。
- D13：背包→信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡）；英雄信物满阶=“已进阶至最高级5阶/转换技能点”；进阶面板曹操=已进阶、孙武=进阶(246) 1/2 信物 → 无 1031/244/490 按钮；当前 server.log 中 244/490/1031/4739 计数 0（R128 证据早于日志窗口）→ 保持单测+⚠️。
- 无代码/存档改动；测试保持 193 OK；证据 `analysis/r155_d10_d13_entry_probe_evidence.md`、`r155_probe_live_log.txt`（115 行）、`r155_probe_live_logcat.txt`（2 行）、图 702–706；文档 清单 D13/复刻日历/§CS Round 155、README §126、本 §151。
- 下一批：D10 海报内容定位 → D15 剩余（839/觉醒、第二装配槽口径）→ D17 实机入口 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 155（2026-12-29）：D10 复刻日历/奖池海报 + D13 入口核对（实机勘查；无新实现，193 项测试保持）

- **目标**：核对 D13 1031/244/490 入口（如确无入口保持单测+⚠️）；核实 D10 复刻日历选池/抽卡入口与奖池海报内容。
- **D10 实机（图 702–703）**：复刻日历 `PopupBox_ReplicaCalendar` 6 卡（411/412/413/511/512/513），每卡仅「奖池预览」「奖池推荐」；**点卡片本体无反应、无 C2S** → 复刻日历不提供选池/复刻抽卡入口。「奖池推荐」`PopupBox_LotteryPoster` 再次打开正常（无 nil、无资源缺失日志；3 页轮播），画面仍深色模糊、无可辨识文案（非加载中；APK 87 个 `pan_lotterypostercell*` 海报格；原因未定位 ⚠️）。「奖池预览」1338→1337 正常（R152）。
- **D13 入口核对（图 704–705，仍未定位 → 保持单测+⚠️）**：背包→信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡）；英雄信物（半月）显示“已进阶至最高级5阶/转换技能点”；进阶面板 `Menu_HeroUpStarN`：曹操 5★=“已进阶”，孙武未满阶=「进阶」1/2 信物（246）→ 无升红/一键升星/合成按钮。当前 `server.log`（约 12:41 起）244/490/1031/4739 等 CSHeader 计数 0（R128 4739 实机早于窗口）。
- **无代码改动、无存档改动**（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/talent_cores=[]；wish_season=10087）；测试保持 **193 OK**（无新功能故未新增单测，如实）。
- **证据/文档**：`analysis/r155_d10_d13_entry_probe_evidence.md`、`r155_probe_live_log.txt`（115 行）、`r155_probe_live_logcat.txt`（2 行；17:17–17:25 Open stack 行被冲刷，以当时工具输出+截图为准）、图 702–706；清单 D13/复刻日历/本 §CS Round 155、README §126、update-record §151。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位 → D15 剩余（839/觉醒 schema、第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 126. Round 155" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 151. Round 155" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    # D13 row append R155 finding
    i = next(k for k, l in enumerate(L) if l.startswith("| D13 |"))
    cells = L[i].split(" | ")
    assert len(cells) in (4, 5), (len(cells), L[i][:80])
    add = "**R155 入口核对**：背包信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡）；英雄信物满阶显示“已进阶至最高级5阶/转换技能点”；进阶面板曹操=已进阶、孙武=进阶(246)1/2 信物；无 1031/244/490 按钮；当前 server.log 中 244/490/1031/4739 计数 0（R128 早于窗口）→ 1031/244/490 保持单测+入口未定位 ⚠️（见 §CS Round 155）。"
    cells[3] = cells[3].rstrip() + " " + add
    cells[2] = cells[2].rstrip() + "；R155 入口核对仍无 1031/244/490 按钮（单测保持 ⚠️）"
    L[i] = " | ".join(cells)
    # 复刻日历 row append R155
    j = next(k for k, l in enumerate(L) if l.startswith("| 复刻日历 |"))
    cells = L[j].split(" | ")
    assert len(cells) in (4, 5), (len(cells), L[j][:80])
    cells[2] = cells[2].rstrip("）") + "；R155：卡片本体点击无反应/无 C2S、海报深色模糊待定位）"
    cells[3] = cells[3].rstrip() + "；R155 复核：6 卡可显示、点卡片无反应、奖池推荐 Poster 深色模糊（无资源报错日志）"
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 155（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
