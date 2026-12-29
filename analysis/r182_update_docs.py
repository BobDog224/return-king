# -*- coding: utf-8 -*-
"""Round 182 文档更新：E3 资源道具实机 ✅ / 建造·科技加速道具协议+单测 ⚠️；D16 雕纹 3651/3652 入口仍不可达 ⚠️（235 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 182（2026-12-30）**：**E3 通用道具扩展【资源道具 type=1/2/3/4（木材/食物/石头/黄金 ×6 档）实机 ✅；建造加速（6020–6025）/科技加速（6002,6030–6035）协议+单测、背包无「使用」按钮 ⚠️】＋ D16 雕纹 3651/3652 入口核查（仍不可达 ⚠️）**——① 资源道具：背包选中「1万木材」→「使用数量 2/2」→ 使用 → 确认框 → 实抓 `178 seq=106 body=4 08791002`（{1:121,2:2}）→ `UseItem id=121 number=2 -> ok (resource)` → 552+179，HUD 木材 171万→173万；同法实机 122 食物 +10000→186万（`178 seq=131 087a1001`）、123 石头 +10000→193万（`seq=140 087b1001`）、124 黄金 +10000→171万（`seq=144 087c1001`）、114 黄金 +1000→172万（`seq=154 08721001`），背包条目消失、HUD/存档一致；配置 `ItemConfData` type=1..4（每类 101/111/121/131/141/151=1/1000/10000/50000/100000/200000，食物+1、石头+2、黄金+3）。② 建造加速/科技加速：`use_item` 新增 `BUILD_SPEEDUP_ITEMS`（作用于 build_queue 最早到期事件 speed_up_ms+ → finish_due_queues）与 `TECH_SPEEDUP_ITEMS`（castle_tech_queue → advance_castle_tech），无队列 NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣道具；但实机背包选中 6020「5分钟建造加速×2」右侧仅描述「使用后减少计时器中5分钟剩余时间」，无使用数量/使用按钮（r3005/r3006）→ 未实机 ⚠️（与 R100 训练加速同一客户端限制；队列面板走 454）；技能点道具 type=69（20000）同样无使用按钮（r3007）；治疗加速 6050–6055 需治疗房舍 C5 → 仍 ITEM_USE_UNSUPPORTED。③ 注入活动队列自然到期：主城显示「升级中 00:01:31」（r3001），`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`、`CityEventFinish queue=1 completed=[7]` → building7 10→11、castle_tech{'101':2}。④ D16 雕纹 `ChooseCurveProperty 3651/3652`：详情 `m_BtnCarve`（Exchange）覆盖雕纹区，~70 候选点自动扫描仅触发 Exchange 或无响应；r182mem（pid 55255，基址 `0x469ca000000`）确认 `PopupBox_EquipageCarveReplace` 未加载、`PopupBox_EquipageCarveResult` 仅 4 chunks 且 `m_BtnChange` 无点击绑定；结果弹窗 4 卡/红点/标题/数值/属性总览均非更换入口 → **入口不可达，未实现、未实机 ⚠️**。"
    "服务端：`server/player_data.py` +`BUILD_SPEEDUP_ITEMS`/`TECH_SPEEDUP_ITEMS`/`RESOURCE_ITEM_REWARDS` 与 `use_item` 资源/建造/科技分支；`test_protocol.py` +`EconomyTests.test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**；`analysis/r182_dump_mem.py` 转储 r182mem。实机（00:59–01:04，r2991–r3011；图 938–951）。"
    "边界 ⚠️：建造/科技加速 178 已实现+单测未实机；技能点道具未实现；治疗加速不支持；资源道具加算/上限 clamp 自建、测试为注入；3651/3652 未实现（入口不可达，协议 `{armId,propId,subsId}` 已确认）。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 153. Round 182（2026-12-30）：E3 通用道具扩展【资源道具（木材/食物/石头/黄金 ×6 档）实机 ✅；建造/科技加速道具协议+单测 ⚠️】＋ D16 雕纹 3651/3652 入口核查（仍不可达 ⚠️）——ItemConfData type=1/2/3/4 + type=11 f5=2/3（234→235 项测试）

- **目标**：E3 剩余类型（资源/建造加速/科技加速/技能点）实机扩展；D16 雕纹 `ChooseCurveProperty 3651/3652` 入口再探。**结果：资源道具 24 种实机 ✅（5 次使用，HUD/存档更新）；建造/科技加速与技能点道具因客户端背包无「使用」按钮未实机 ⚠️（服务端+单测已实现加速）；3651/3652 入口仍不可达 ⚠️（r182mem 确认无绑定）；235 测试通过**。
- **配置（`analysis/decrypted_pbin/ItemConfData.pbin`）**：type=1/2/3/4 资源道具（木材 101/111/121/131/141/151、食物 102/112/122/132/142/152、石头 103/113/123/133/143/153、黄金 104/114/124/134/144/154；每份 1/1000/10000/50000/100000/200000，f22=1）；type=11 加速 f5=2 建造（6020–6025=300/3600/7200/28800/43200/86400s）、f5=3 科技（6002=60s；6030–6035 同档）、f5=4 训练（6003/6040–6045，R100）、f5=5 治疗（6050–6055，需 C5）；type=69 技能点 20000（f22=9999）。
- **服务端改动**：`server/player_data.py` 新增 `RESOURCE_ITEM_REWARDS`（24 项→(资源key,每份量)）、`BUILD_SPEEDUP_ITEMS`、`TECH_SPEEDUP_ITEMS`；`use_item` 增资源（`p.resources[key].stock += 每份×数量`，`resource_cap` clamp）、建造（`build_queue` 最早到期事件 `speed_up_ms += 秒×数量×1000` → `finish_due_queues`）、科技（`castle_tech_queue` → `advance_castle_tech`）分支；无队列 NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣道具；6050 仍 ITEM_USE_UNSUPPORTED。`test_protocol.py` 新增 `test_use_item_178_resource_build_tech_speedup_round182`（资源 5 项+clamp+不足；建造完成/无队列/未完成累加；科技完成/无队列；治疗不支持；落盘）→ **234→235 OK**。
- **实机（00:59–01:04，r2991–r3011；图 938–951；测试档 `_save_r182_item_test.json` 注入 121×2/122/123/124/114/6020×2/6021/6002×2/6030/6050 + 活动 build_queue(building7→11)/castle_tech_queue(tech101→2)）**：
  - 资源道具：r3003 选「1万木材×2」（使用数量 2/2）→ 使用 → 确认 → **`178 seq=106 body=4 08791002`**（{1:121,2:2}）→ `UseItem id=121 number=2 -> ok (resource)` → 552+179；HUD 木材 171万→173万（r3004）、items 121→0；随后 122 食物（`178 seq=131 087a1001`）→186万、123 石头（`seq=140 087b1001`）→193万、124 黄金（`seq=144 087c1001`）→171万、114 黄金（`seq=154 08721001`）→172万（r3010/r3011）；存档 resources 1=1732302/2=1862443/3=1931100/4=1720302、items 均 0。
  - 注入队列自然到期：r3001 主城「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`（01:00:12）、`CityEventFinish queue=1 completed=[7]`（01:02:42）→ building7 10→11、castle_tech{'101':2}、队列清空。
  - 加速道具 ⚠️：选 6020「5分钟 建造加速×2」右栏仅描述（r3005），无使用数量/使用按钮（r3006）；技能点道具 20000 同样无使用按钮（r3007）→ 178 路径未实机。
  - 3651/3652 ⚠️：详情雕纹区 4 槽（r2991）；点图标/名字/数值/红点/标题约 70 点自动扫描：几乎全部打开 `PopupBox_EquipageCarveExchange`（r2992），个别点无响应；免费继承 3698 → 雕纹结束结果弹窗 r2996（4 卡，点卡仅关闭）；属性总览展开无更换入口（r2994）。r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）：`PopupBox_EquipageCarveReplace` 未加载；`PopupBox_EquipageCarveResult` 仅 4 chunks（`m_BtnChange` 只 SetVisible，无 OnClick 绑定/无 Replace 引用）→ **入口不可达，未实现**。
- **边界 ⚠️**：建造/科技加速 178 已实现+单测但实机背包无入口（与 R100 训练加速同客户端限制；队列面板走 454）；技能点道具未实现；治疗加速不支持；资源加算/上限 clamp 自建、测试为注入；3651/3652 未实现；既有口径保持。
- **证据/文档**：`analysis/r182_item_evidence.md`、`r182_item_live_log.txt`（13 行，00:59:53–01:04:29）、`r182_dump_mem.py`、图 938–951；清单 E3/D16/§CS Round 182、README §153、update-record §178。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 178. Round 182（2026-12-30）：E3 资源道具实机 ✅ / 建造·科技加速道具协议+单测 ⚠️；D16 雕纹 3651/3652 入口仍不可达 ⚠️——ItemConfData type=1/2/3/4 + type=11 f5=2/3（235 项测试）

- 配置：ItemConfData 解密——type=1/2/3/4 资源道具 24 种（101/111/121/131/141/151=1/1000/10000/50000/100000/200000；食物+1、石头+2、黄金+3；f22=1）；type=11 f5=2 建造 6020–6025、f5=3 科技 6002/6030–6035、f5=4 训练 6003/6040–6045、f5=5 治疗 6050–6055；type=69 技能点 20000（f22=9999）。
- 服务端：`server/player_data.py` +`RESOURCE_ITEM_REWARDS`/`BUILD_SPEEDUP_ITEMS`/`TECH_SPEEDUP_ITEMS`；`use_item` 资源（stock += 每份×数量，`resource_cap` clamp）、建造（build_queue 最早到期 speed_up_ms += → finish_due_queues）、科技（castle_tech_queue → advance_castle_tech）分支；NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣；6050 仍 ITEM_USE_UNSUPPORTED。`test_protocol.py` +`EconomyTests.test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**。
- 实机（00:59–01:04，r2991–r3011；图 938–951；测试档 `_save_r182_item_test.json`）：资源道具 5 次实机——121×2（`178 seq=106 08791002`→木材 +20000→173万）、122×1（`seq=131 087a1001`→食物→186万）、123×1（`seq=140 087b1001`→石头→193万）、124×1（`seq=144 087c1001`→黄金→171万）、114×1（`seq=154 08721001`→黄金→172万）；背包条目消失、HUD/存档一致（resources 1732302/1862443/1931100/1720302）。注入队列自然到期：r3001「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`、`CityEventFinish queue=1 completed=[7]` → building7 10→11、castle_tech{'101':2}。
- 未实机 ⚠️：6020 选中仅描述无使用按钮（r3005/r3006，与 R100 训练加速同客户端限制）；技能点 20000 无使用按钮（r3007）未实现；治疗加速不支持。
- D16 3651/3652 入口核查 ⚠️：详情 `m_BtnCarve` 覆盖雕纹区，~70 点扫描仅触发 Exchange/无响应（r2992）；r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）确认 `PopupBox_EquipageCarveReplace` 未加载、`PopupBox_EquipageCarveResult` 4 chunks 无 `m_BtnChange` 绑定；结果弹窗（r2996）点卡仅关闭；属性总览（r2994）无入口 → 仍不可达、未实现。
- 边界 ⚠️：加速道具自建规则/178 路径未实机；资源 clamp 自建、注入测试；3651/3652 未实现。收尾恢复干净存档；证据 `analysis/r182_item_evidence.md`、`r182_item_live_log.txt`（13 行）、图 938–951；文档 清单 E3/D16/§CS Round 182、README §153、本 §178。
- 下一批：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 182（2026-12-30）：E3 通用道具扩展【资源道具实机 ✅；建造/科技加速协议+单测 ⚠️】＋ D16 雕纹 3651/3652 入口仍不可达 ⚠️（235 项测试）

- **结论**：E3 资源道具（type=1/2/3/4，24 种）实机 ✅（背包使用→178→552→HUD/存档）；建造/科技加速道具（type=11 f5=2/3）服务端+单测已实现，但客户端背包无「使用」按钮 → 未实机 ⚠️；技能点道具（type=69/20000）无使用按钮未实现；治疗加速 6050–6055 不支持（C5 未做）。D16 雕纹 `ChooseCurveProperty 3651/3652` 入口仍不可达（r182mem 确认无绑定）→ 未实现、未实机 ⚠️。
- **配置**（ItemConfData 解密）：资源道具 101/111/121/131/141/151=1/1000/10000/50000/100000/200000（木材），食物 102 系、石头 103 系、黄金 104 系同理（f22=1）；type=11 f5=2 建造 6020–6025（300/3600/7200/28800/43200/86400s）、f5=3 科技 6002=60s/6030–6035、f5=4 训练 6003/6040–6045、f5=5 治疗 6050–6055；type=69 技能点 20000（f22=9999）。
- **服务端**：`server/player_data.py` +`RESOURCE_ITEM_REWARDS`/`BUILD_SPEEDUP_ITEMS`/`TECH_SPEEDUP_ITEMS`；`use_item` 资源（stock += 每份×数量、`resource_cap` clamp）/建造（build_queue 最早到期事件 speed_up_ms += → finish_due_queues）/科技（castle_tech_queue → advance_castle_tech）；无队列 NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣道具；6050 仍 ITEM_USE_UNSUPPORTED。`test_protocol.py` +`EconomyTests.test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**。
- **实机（00:59–01:04，r2991–r3011，图 938–951；测试档 `_save_r182_item_test.json` 注入）**：r3003「1万木材×2」使用数量 2/2 → 使用 → 确认 → `178 seq=106 body=4 08791002`（{1:121,2:2}）→ `UseItem id=121 number=2 -> ok (resource)` → `[552,179]`；HUD 木材 171万→173万（r3004）、items 121→0；食物 `178 seq=131 087a1001`→186万（r3009）；石头 `seq=140 087b1001`→193万；黄金 `seq=144 087c1001`→171万；黄金 114 `seq=154 08721001`→172万（r3010/r3011）；存档 resources 1732302/1862443/1931100/1720302、items 121/122/123/124/114 均 0。注入队列自然到期：r3001「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`、`CityEventFinish queue=1 completed=[7]` → building7 10→11、castle_tech{'101':2}。
- **未实机 ⚠️**：6020「5分钟建造加速×2」选中右栏仅描述「使用后减少计时器中5分钟剩余时间」（r3005）、无使用数量/使用按钮（r3006）；技能点 20000 同样无按钮（r3007）；治疗加速 6050 未支持 → 队列加速实机路径仍为 454（B6）。
- **D16 3651/3652 ⚠️**：详情雕纹区 `m_BtnChange` 被 `m_BtnCarve`（Exchange）覆盖：~70 点自动扫描（图标/名字/数值/红点/标题/边缘）几乎全部打开 `PopupBox_EquipageCarveExchange`（r2992），余无响应；免费继承 3698 → 雕纹结束结果弹窗（r2996）4 卡点击仅关闭；属性总览（r2994）无更换入口。r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）：`PopupBox_EquipageCarveReplace` 未加载；`PopupBox_EquipageCarveResult` 仅 4 chunks（`m_BtnChange` 只 SetVisible，无 OnClick 绑定/无 Replace 引用）→ 入口不可达、未实现。
- **边界 ⚠️**：建造/科技加速 178 自建规则未实机（客户端限制）；技能点道具未实现；资源加算/上限 clamp 自建、测试注入；3651/3652 未实现（协议 `{armId,propId,subsId}` 已确认）。
- **证据/文档**：`analysis/r182_item_evidence.md`、`r182_item_live_log.txt`（13 行，00:59:53–01:04:29）、`r182_dump_mem.py`、图 938–951；清单 E3/D16/本 §CS Round 182、README §153、update-record §178。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 153. Round 182" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 178. Round 182" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER

    # E3 row
    j = next(k for k, l in enumerate(L) if l.startswith("| E3 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    cells[2] = cells[2].rstrip() + (
        "；**R182 E3 道具扩展**：**资源道具（ItemConfData type=1/2/3/4，24 种 101–154 木材/食物/石头/黄金 ×6 档）实机 ✅**——背包选中 → 使用数量/使用 → 确认 → `178`→`ok (resource)`→552+179；实机 121×2 木材+20000→173万（`178 seq=106 08791002`）、122 食物→186万（`seq=131 087a1001`）、123 石头→193万（`seq=140 087b1001`）、124 黄金→171万（`seq=144 087c1001`）、114 黄金→172万（`seq=154 08721001`），HUD/存档一致；**建造加速（6020–6025）/科技加速（6002,6030–6035）服务端+单测已实现，但背包选中仅描述无「使用」按钮（r3005/r3006）→ 未实机 ⚠️**（与 R100 训练加速同客户端限制）；技能点道具 type=69（20000）无使用按钮未实现；治疗加速 6050–6055 需 C5 → 仍不支持 ⚠️（235 测试）"
    )
    cells[3] = cells[3].rstrip() + (
        "；**Round 182（E3 通用道具扩展·资源道具实机 ✅；建造/科技加速协议+单测 ⚠️）**：`server/player_data.py` +`RESOURCE_ITEM_REWARDS`（24 项→(资源key,每份量)）/`BUILD_SPEEDUP_ITEMS`（6020–6025）/`TECH_SPEEDUP_ITEMS`（6002,6030–6035），`use_item` 资源（`resources[key].stock += 每份×数量`，`resource_cap` clamp）/建造（build_queue 最早到期 `speed_up_ms +=`→`finish_due_queues`）/科技（castle_tech_queue→`advance_castle_tech`）分支；NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣。`test_protocol.py` +`test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**。实机 00:59–01:04（图 938–951）：r3003 1万木材×2 使用数量 2/2 → 确认 → `178 seq=106 08791002` → `UseItem id=121 number=2 -> ok (resource)` → 木材 171万→173万（r3004）；122/123/124/114 依次 → 食物186万/石头193万/黄金171万/172万（r3009–r3011）；注入队列自然到期 building7 10→11（`CityEventFinish queue=1`）、castle_tech{'101':2}（`CityEventFinish(castle-tech) queue=18`，r3001「升级中 00:01:31」）。未实机 ⚠️：6020 选中仅描述无使用按钮（r3005/r3006）；技能点 20000 无按钮（r3007）；6050 不支持；队列加速实机路径仍 454（B6）；详见 §CS Round 182"
    )
    L[j] = " | ".join(cells)

    # D16 row: append 3651/3652 entry re-check
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    cells[3] = cells[3].rstrip() + (
        "；**Round 182（3651/3652 入口核查·仍不可达 ⚠️）**：详情雕纹区 `m_BtnChange` 被 `m_BtnCarve`（Exchange）覆盖——~70 点自动扫描（图标/名字/数值/红点/标题/边缘）几乎全部打开 `PopupBox_EquipageCarveExchange`（r2992）、余无响应；免费继承 3698 → 雕纹结束结果弹窗（r2996）4 卡点击仅关闭；属性总览（r2994）无更换入口；r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）确认 `PopupBox_EquipageCarveReplace` 未加载、`PopupBox_EquipageCarveResult` 仅 4 chunks 且 `m_BtnChange` 只 SetVisible 无 OnClick 绑定/无 Replace 引用 → 入口不可达、未实现（协议 `{armId,propId,subsId}` 已确认）；详见 §CS Round 182"
    )
    L[j] = " | ".join(cells)

    s = "\n".join(L)
    if "## CS. Round 182（2026-12-30）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
