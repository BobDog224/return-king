# -*- coding: utf-8 -*-
"""Round 170 文档更新：D16 装备碎片分解实机闭环（背包→装备碎片→PopupBox_EquipageRefineResolve→3618→3619+552；210 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 170（2026-12-29）**：**D16 装备碎片分解实机闭环——背包「装备碎片」→ 分解弹窗（PopupBox_EquipageRefineResolve）→ 3618 DecomposeArms → 3619（熔火石/乌金陨铁）+552（207→210 测试）**——"
    "定位装备碎片=ItemConfData type=196 IT_HeroArmsCore（itemId 211000–211972，61 项 q3/q4/q5，f5=装备 confId，重复获取装备转化为碎片）；"
    "实机：背包左侧「装备碎片 7/1000」→（注入 211000×3 竹节弓碎片 q3、211004×2 洞幽羽扇碎片 q4、211050×2 百里剑碎片 q5）→「分解」→弹窗按品质筛选/全部放入/预计材料 → 实抓 3618 `0a080a06100308b8f00c`（{1:coreItem ItemArray{items:[{itemId:211000,itemNum:3}]}}）→ 服务端 `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552；"
    "第二次 `0a100a06100208eaf00c0a06100208bcf00c`（211050×2+211004×2）→ `ret={25034:44,25035:40}` → 3619(39B)+552；规则 `Equip_CoreItem_DecomposeRule`（q3→1 熔火石、q4→2 熔火石、q5→20 熔火石+20 乌金陨铁）；"
    "HUD 熔火石 3→47、乌金陨铁 0→40，背包装备碎片 7→4→0/1000，重启重连后背包「全部」仍见 熔火石×47/乌金陨铁×40；单测 +3（207→**210 OK**）；收尾恢复干净存档（15 英雄/22 道具/无碎片与 25034/25035）。"
    "边界 ⚠️：碎片为注入（重复装备→碎片转化/锻造产出碎片、coreTotalCnt、满仓提示未实现/未实机）；不校验锁定；命定/专属特殊档未实机；弹窗左侧列表同会话不即时刷新。D16 口径：穿戴/卸下/重置主流程/装备碎片分解实机 ✅，重置成功弹窗返还明细 ⚠️。"
    "**下一批：D16 装备碎片来源（重复装备→碎片转化/锻造重复处理）或 3655 拓印 → D10 复刻池 5 连/10 连 → D15 判定源（如需运行时打点）。**"
)

README_SEC = """
## 141. Round 170（2026-12-29）：D16 装备碎片分解实机闭环——背包「装备碎片」→ 分解弹窗 → 3618 → 3619（熔火石/乌金陨铁）+552（207→210 项测试）

- **目标**：D16 装备碎片分解（`3618 DecomposeArms_C2S {1: coreItem ItemArray}` → `3619 {1: itemRet ItemArray}`）此前仅协议/schema（R151），未定位入口与对象、未实现。
- **对象与入口定位**：
  - 装备碎片 = ItemConfData **type=196 (`IT_HeroArmsCore`)** 的普通道具（`p.items`），itemId **211000–211972**（61 项；f5=装备 confId 200xxx；名称“<装备名>碎片”；q3 稀有/q4 史诗/q5 传说；描述“重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”）。
  - 背包 `Menu_Package` 左侧页签含 **「装备碎片 n/1000」**（r2643/r2644）；有碎片时右下出现 **「分解」**（r2645）→ `PopupBox_EquipageRefineResolve`（装备碎片分解，r2646）：品质筛选（全部/命定/专属/传说/史诗/稀有）、装备碎片背包、待分解、获得材料（熔火石/乌金陨铁）、全部放入/全部取消/分解。
- **规则（TextClient `Equip_CoreItem_DecomposeRule`）**：稀有(q3)→**1 熔火石**；史诗(q4)→**2 熔火石**；传说/专属传说(q5)→**20 熔火石 + 20 乌金陨铁**（熔火石 25034、乌金陨铁 25035）。
- **服务端改动**：
  - `server/equip_arms.py`：新增 `FRAGMENT_QUALITY`（61 项 itemId→品质）、`FRAGMENT_DECOMPOSE_REWARD`、`decompose_arms()`（解析 `{1: coreItem ItemArray}` → 校验 NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM → 扣碎片、入包材料 → 3619 body `{1: itemRet ItemArray}`；校验通过后才扣减）。
  - `server/game_logic.py`：新增 3618 分支 → 失败 3619 errorCode=1；成功 `store.save` + `Reply(3619)` + `RootAttrNtf(552)`；日志 `DecomposeArms ok consume={…} ret={…}`。
- **实机（19:43–19:56，图 782–796）**：
  - 注入测试碎片 `211000×3`（竹节弓碎片 q3）、`211004×2`（洞幽羽扇碎片 q4）、`211050×2`（百里剑碎片 q5）→ 背包「装备碎片 7/1000」显示金/紫/蓝三卡（r2645）。
  - 首次点分解（未实现时）实抓 **`3618 seq=28 body=10 0a080a06100308b8f00c`** = `{1: coreItem ItemArray{items:[{itemId:211000,itemNum:3}]}}`（服务端当时回 generic-empty 3619）。
  - 实现后：稀有筛选→全部放入 待分解竹节弓×3、预计 **熔火石 3/乌金陨铁 0**（r2647）→ 19:48:26 分解 → `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552；HUD 熔火石 **3**（r2650）；关开背包装备碎片 **4/1000**（r2651）。
  - 筛选「全部装备碎片」（r2653）→全部放入：百里剑×2+洞幽羽扇×2 待分解、预计 **44 / 40**（r2655）→ 19:52:12 分解 → 实抓 **`3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c`** → `DecomposeArms ok consume={211050:2, 211004:2} ret={25034:44, 25035:40}` → 3619(39B)+552；HUD **熔火石 47 / 乌金陨铁 40**（r2656）；背包装备碎片 **0/1000**（r2657）；稀有筛选为空显示 `DecomposeTips`“装备碎片不足以分解，锻造获得更多装备碎片”+「前往锻造」（r2652）。
  - 存档：碎片键全部移除，`25034=47`、`25035=40`（注入 7 碎片 → 累计 47 熔火石 + 40 乌金陨铁）。
  - **重登保持**：重启重连（19:53:31 Login）→ 背包「全部」可见 **熔火石 ×47、乌金陨铁 ×40**（r2660）。
- **单测**：新增 `Round170DecomposeArmsTests` 3 项（实抓 3618 body 解析+3 稀有→3 熔火石+落盘 JSON；三品质全量→47/40；错误请求 ITEM_NOT_ENOUGH/NOT_FRAGMENT/EMPTY_CORE_ITEM 拒绝且不改存档）→ **207→210 OK**。
- **边界 ⚠️**：① 碎片为**存档注入**（真实 itemId）；碎片来源链“重复获取装备→转化为碎片（`EquipTransformDone`）/锻造获得更多装备碎片”及 `heroArmsInfo.coreTotalCnt`、满仓 1000 提示/「前往分解」跳转未实现/未实机（当前锻造仍每次生成新 uniqueId 实例）；② 3618 不校验锁定（本服无锁定模型）；命定/专属碎片按品质同表（`_Fate` 档未单独实机）；`itemRet` 未附 time（与 R161 reset 口径一致，客户端正常）；③ 弹窗左侧列表同会话不即时刷新（关开正确；HUD/背包即时）；④ 未实机 全部取消/逐项点选/满仓/说明弹窗。
- **干净态**：备份 `_save_before_r170.json`；恢复后默认重启（19:56:28 Login）→ 主城（r2661）；核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal 同 R168 / totalRecruitCnt=42 / hero_arms=[] / 无 talents；无 211000/211004/211050/25034/25035**；服务端运行中（默认模式）。
- **证据/文档**：`analysis/r170_decompose_arms_evidence.md`、`r170_decompose_arms_live_log.txt`（16 行）、`r170_scan_coreitem_scripts.py`、图 782–796；清单 D16/§CS Round 170、README §141、update-record §166。
- **下一批**：D16 装备碎片来源（重复装备→碎片转化/锻造重复处理）或 **3655 拓印**（`PopupBox_EquipageChange` 已加载）→ D10 复刻池 5 连/10 连 → D15 判定源（如需运行时打点）。
"""

PLAN_SEC = """
## 166. Round 170（2026-12-29）：D16 装备碎片分解实机闭环——3618→3619+552（210 项测试）

- 装备碎片=ItemConfData type=196 IT_HeroArmsCore（211000–211972，61 项，q3/q4/q5，f5=装备 confId）；背包 Menu_Package 左侧「装备碎片 n/1000」→有碎片时「分解」→PopupBox_EquipageRefineResolve（品质筛选/全部放入/预计材料/分解）。
- 规则 Equip_CoreItem_DecomposeRule：q3→1 熔火石；q4→2 熔火石；q5→20 熔火石+20 乌金陨铁（25034/25035）。
- 服务端：equip_arms.py +FRAGMENT_QUALITY/FRAGMENT_DECOMPOSE_REWARD/decompose_arms；game_logic 3618→3619+552；校验 NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM。
- 实机 19:43–19:56（图 782–796）：注入碎片 211000×3/211004×2/211050×2 → 背包 7/1000；首次实抓 `3618 seq=28 body=0a080a06100308b8f00c`（当时 generic-empty 3619）；实现后 `seq=24` 同 body → `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552，HUD 熔火石 3，背包装备碎片 4/1000；第二次 `seq=66 body=0a100a06100208eaf00c0a06100208bcf00c` → `consume={211050:2,211004:2} ret={25034:44,25035:40}` → 3619(39B)+552，HUD 47/40，装备碎片 0/1000；重连后背包「全部」见 熔火石×47/乌金陨铁×40（r2660）。
- 单测 Round170DecomposeArmsTests +3（207→210 OK）。干净存档恢复（15 英雄/22 道具/无碎片与 25034/25035），默认重启回主城 r2661。
- 边界：碎片为注入（重复装备→碎片转化/锻造产碎片/coreTotalCnt/满仓提示未做）；不校验锁定；命定/专属特殊档未实机；弹窗左侧同会话刷新延迟。
- 证据：analysis/r170_decompose_arms_evidence.md、r170_decompose_arms_live_log.txt（16 行）、图 782–796；文档 清单 D16/§CS Round 170、README §141、本 §166。
- 下一批：D16 碎片来源/3655 拓印 → D10 复刻池 5/10 连 → D15 判定源。
"""

CHECKLIST_SEC = """
## CS. Round 170（2026-12-29）：D16 装备碎片分解实机闭环——背包「装备碎片」→ 分解弹窗 → 3618 → 3619（熔火石/乌金陨铁）+552（210 项测试）

- **结论**：D16 装备碎片分解（3618 DecomposeArms → 3619 itemRet）从“仅协议/schema（R151）”推进为**实机闭环 ✅**。
- **对象/入口**：装备碎片=ItemConfData type=196 `IT_HeroArmsCore`（itemId 211000–211972 共 61 项，f5=装备 confId 200xxx，q3 稀有/q4 史诗/q5 传说；描述“重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”）。背包 `Menu_Package` 左侧「装备碎片 7/1000」→有碎片时右下「分解」→ `PopupBox_EquipageRefineResolve`（品质筛选：全部/命定/专属/传说/史诗/稀有；待分解/获得材料 熔火石·乌金陨铁；全部放入/分解）。
- **规则**：`Equip_CoreItem_DecomposeRule`：q3→1 熔火石；q4→2 熔火石；q5→20 熔火石+20 乌金陨铁（25034/25035）。
- **服务端**：`equip_arms.py` 新增 `FRAGMENT_QUALITY`/`FRAGMENT_DECOMPOSE_REWARD`/`decompose_arms()`；`game_logic.py` 3618 分支→失败 3619 errorCode=1（NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM）；成功 3619 + 552 + 存档；日志 `DecomposeArms ok consume={…} ret={…}`。
- **实机（图 782–796）**：注入碎片 `211000×3` 竹节弓(q3)、`211004×2` 洞幽羽扇(q4)、`211050×2` 百里剑(q5) → 背包 7/1000；
  - 首次（未实现）实抓 **`3618 seq=28 body=10 0a080a06100308b8f00c`** = `{1:coreItem ItemArray{items:[{itemId:211000,itemNum:3}]}}`（当时回 generic-empty 3619）；
  - 实现后稀有筛选→全部放入（待分解竹节弓×3、预计熔火石3/乌金陨铁0，r2647）→ 19:48:26 `3618 seq=24` 同 body → **`DecomposeArms ok consume={211000:3} ret={25034:3}`** → 3619(31B)+552；HUD 熔火石 3（r2650）、背包装备碎片 4/1000（r2651）；
  - 全部装备碎片筛选（r2653）→全部放入（百里剑×2+洞幽羽扇×2、预计 44/40，r2655）→ 19:52:12 **`3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c`** → **`DecomposeArms ok consume={211050:2, 211004:2} ret={25034:44, 25035:40}`** → 3619(39B)+552；HUD **熔火石 47 / 乌金陨铁 40**（r2656）、背包装备碎片 0/1000（r2657）；稀有筛选空显示 DecomposeTips+前往锻造（r2652）。
  - 存档：碎片键移除，`25034=47`、`25035=40`；**重连保持**：19:53:31 重启重连→背包「全部」见 熔火石×47、乌金陨铁×40（r2660）。
- **单测**：`Round170DecomposeArmsTests` +3（实抓 body→3 熔火石+落盘核对；三品质 47/40；错误请求拒绝且不改档）→ **207→210 OK**。
- **边界 ⚠️**：① 碎片为**注入**——装备碎片来源（重复获取装备→碎片 `EquipTransformDone`/锻造重复处理、`heroArmsInfo.coreTotalCnt`、满仓 1000 提示与「前往分解」跳转）未实现/未实机；② 3618 不校验锁定；命定/专属碎片按品质同表（_Fate 档未单独实机）；itemRet 未附 time（与 reset 同口径）；③ 弹窗左侧列表同会话不即时刷新（关开正确）；④ 未实机 全部取消/逐项点选/满仓/说明弹窗。
- **干净态**：备份 `_save_before_r170.json`；恢复后默认重启（19:56:28 Login）→ 主城 r2661；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal 同 R168/totalRecruitCnt=42/hero_arms=[]/无 talents；无 211000/211004/211050/25034/25035；服务端运行中。**210 OK**。
- **证据/文档**：`analysis/r170_decompose_arms_evidence.md`、`r170_decompose_arms_live_log.txt`（16 行）、`r170_scan_coreitem_scripts.py`、图 782–796；清单 D16/本 §CS Round 170、README §141、update-record §166。
- **下一批**：D16 碎片来源/3655 拓印 → D10 复刻池 5/10 连 → D15 判定源。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 141. Round 170" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 166. Round 170" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    # D16 row
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add16 = "；**R170 装备碎片分解实机 ✅**：背包→装备碎片页签→「分解」→PopupBox_EquipageRefineResolve→3618→3619（熔火石/乌金陨铁）+552（稀有×3→熔火石3；传说×2+史诗×2→44/40；累计47/40 重登保持；碎片为注入；210 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add16 + "）"
    else:
        cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 170（D16 装备碎片分解实机）**：装备碎片=ItemConfData type=196 `IT_HeroArmsCore`（itemId 211000–211972，61 项，q3/q4/q5，f5=装备 confId；描述“重复获取装备<X>时转化为<X>碎片，可用于装备精炼”）；背包 `Menu_Package` 左侧「装备碎片 n/1000」→有碎片时「分解」→ `PopupBox_EquipageRefineResolve`（品质筛选 全部/命定/专属/传说/史诗/稀有、待分解、获得材料 熔火石/乌金陨铁、全部放入/分解）；"
        "规则 `Equip_CoreItem_DecomposeRule`：q3→1 熔火石、q4→2 熔火石、q5→20 熔火石+20 乌金陨铁（25034/25035）；"
        "`equip_arms.py` 新增 `FRAGMENT_QUALITY`/`FRAGMENT_DECOMPOSE_REWARD`/`decompose_arms()`（校验 NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM 后扣碎片入包材料→3619 `{1:itemRet}`），`game_logic` 3618→3619+552+存档；"
        "实机（注入 211000×3/211004×2/211050×2 → 背包 7/1000）：首次实抓 `3618 seq=28 body=10 0a080a06100308b8f00c`（未实现时 generic-empty 3619）；实现后 `seq=24` 同 body → `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552（HUD 熔火石3，装备碎片 4/1000）；第二次 `3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c` → `consume={211050:2,211004:2} ret={25034:44,25035:40}` → 3619(39B)+552（HUD 47/40，装备碎片 0/1000，稀有筛选空显示“装备碎片不足以分解，锻造获得更多装备碎片”+前往锻造）；"
        "存档 `25034=47/25035=40`，重连后背包「全部」仍见 熔火石×47/乌金陨铁×40；单测 `Round170DecomposeArmsTests` +3（207→210 OK）。"
        "未完成 ⚠️：碎片为**注入**——装备碎片来源（重复获取装备→碎片转化 `EquipTransformDone`/锻造重复处理、`coreTotalCnt`、满仓 1000 提示与前往分解）未实现/未实机；不校验锁定；命定/专属特殊档未实机；弹窗左侧列表同会话不即时刷新；详见 §CS Round 170"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 170（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
