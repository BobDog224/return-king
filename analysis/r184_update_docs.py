# -*- coding: utf-8 -*-
"""Round 184 文档更新：E3 宝箱/补给道具（type=18 useType=1，15 种）实机 ✅；随机符文石箱/图纸碎片等 11 种缺奖励组 ⚠️（239 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 184（2027-01-01）**：**E3 宝箱/补给道具（ItemConfData type=18 useType=1，15 种奖励组）实机 ✅；随机符文石箱/图纸碎片等 11 种缺奖励组 ⚠️**——① 配置：`analysis/r184_build_box_config.py` 由 `ItemConfData`(type=18,useType=1,f5=奖励组) + `RewardConfData_*.pbin`（组→`{itemId,num}`）生成 `server/item_boxes.json`：收录 15 种（1/2/3 级资源宝箱 201–203、30001/30002、高级战功补给 205–207、战斗补给 208–210、10/20/30/50 万资源宝箱 100506–100509）；缺失奖励组 11 种记入 meta.missing_groups（25005–25008 组 1702801+、25038–25040 组 3000104+、25041/25042/25043/25046 随机符文石箱 组 3000111–3000115）⚠️。"
    "② 服务端：`server/player_data.py` +`load_box_config/_BOX_CONFIG` 与 `use_item` 宝箱分支（扣宝箱；奖励 itemId∈`RESOURCE_ITEM_REWARDS`（101–154）→ `resources[key].stock` 加每份×数量（cap clamp），其它 itemId → 入背包；返回 `reward-box`）；`player_data.py` 本轮改动、`item_boxes.json` 新增；单测 `EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。"
    "③ 实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json` 注入 201×2/202/205/100506/25041）：202「2级资源宝箱」→ `178 seq=50 body=5 100108ca01` → `UseItem id=202 number=1 -> ok (reward-box)` → HUD 木220→225万/食288→293万/石295→300万（r3021/r3022）；205「高级战功补给」→ `178 seq=56 100108cd01` → 木/石/金各+70万（295/370/289万，r3023）；25041「稀有随机符文石箱」→ `178 seq=65 100108d1c301` → `ITEM_USE_UNSUPPORTED` → 客户端弹「protoId: 178 errorCode: 1」（r3024）⚠️；201×2「1级资源宝箱」→ `178 seq=72 body=5 100208c901` → 木305万/食303万（r3025/r3026）；100506「10万资源宝箱」→ `178 seq=81 body=6 1001089a9106` → 木315/石380/金299万（r3027/r3028）；存档 items 201/202/205/100506=0、25041=1。"
    "④ 环境注记：R183 收尾后环境挂起约 2 天 20 小时（时钟 2027-01-01 21:06 恢复），服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连 Login 成功、离线产出按 7200/h 结算（木 168→220 万，r3019）。"
    "边界 ⚠️：随机符文石箱/图纸碎片/25005–25008 共 11 种缺奖励组未实现（随机符文石箱为 D16 符文石游戏内获取途径，奖励组 3000111+ 缺失）；资源类奖励直接入资源为自建规则（官方 178 宝箱处理未抓包；无「恭喜获得」弹窗，仅 HUD/背包刷新）；useType=4 的 type=18 道具（7201/17300 等）仍不支持；测试为注入。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 155. Round 184（2027-01-01）：E3 宝箱/补给道具（type=18 useType=1，15 种奖励组）实机 ✅；随机符文石箱等 11 种缺奖励组 ⚠️——`item_boxes.json` + `use_item` 宝箱分支（238→239 项测试）

- **目标**：E3 剩余类型「宝箱/补给」：背包「打开」→ 178 → 按官方奖励组（`RewardConfData_*.pbin`）发放资源/道具。**结果：15 种宝箱（201–210/30001/30002/100506–100509）协议+单测+实机 5 次（201×2、202、205、100506 成功；25041 随机符文石箱因奖励组缺失被拒）✅；11 种缺奖励组 ⚠️；239 测试通过**。
- **配置**：`analysis/r184_build_box_config.py` → `server/item_boxes.json`（`ItemConfData` type=18 useType=1 field5=奖励组；`RewardConfData_*.pbin` field1=组 id、field5=repeated `{1:itemId,2:num}`）：201→木材101×50000+食物102×50000；202→+石头103×50000；203/30001/30002→木/食/石/金各 50000；205/206/207→木/石/金各 700000/850000/1000000；208/209/210→各 2000000/2500000/3000000；100506–100509→141/143/144（10 万木/石/金资源道具）×1/2/3/5。缺失组 11 种：25005–25008（1702801–1702804）、25038–25040（3000104–3000106）、25041/25042/25043/25046（3000111–3000115）→ `meta.missing_groups` ⚠️。
- **服务端改动**：`server/player_data.py` 新增 `_BOX_CONFIG`/`load_box_config()` 与 `use_item` 宝箱分支（扣宝箱；奖励 itemId∈`RESOURCE_ITEM_REWARDS` → `p.resources[key].stock += 每份×数量`（`resource_cap` clamp）；其它 itemId → `p.items[id] += num×数量`；成功 `reward-box`，日志 `UseItem id=… number=… -> ok (reward-box)`）。
- **单测**：`EconomyTests.test_use_item_178_reward_boxes_round184`（配置 15 种/奖励核对/missing 含 25041+25038；201×2、202、100506、205、208 资源增量与 cap clamp；7201 useType=4 不支持；不足拒绝；落盘）→ **238→239 OK**。
- **实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json` = 干净档 + 201×2/202/205/100506/25041；环境挂起 2 天 20 小时后恢复，服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连；离线产出结算 木168→220万 r3019）**：
  - 202「2级资源宝箱」（描述 5 万木/食/石）→「打开」→ **`178 seq=50 body=5 100108ca01`** → `ok (reward-box)` → HUD 木 220→225万 / 食 288→293万 / 石 295→300万；202→0（r3021/r3022）。
  - 205「高级战功补给」（70 万木/石/金）→ **`178 seq=56 body=5 100108cd01`** → ok → 木 225→295万 / 石 300→370万 / 金 219→289万；205→0（r3023）。
  - 25041「稀有随机符文石箱」（随机稀有方/圆/六角符文石）→ **`178 seq=65 body=6 100108d1c301`** → `ITEM_USE_UNSUPPORTED` → 客户端「protoId: 178 errorCode: 1」（r3024）；道具保持 1 ⚠️。
  - 201×2「1级资源宝箱」（使用数量 2/2）→ **`178 seq=72 body=5 100208c901`** → ok → 木 295→305万 / 食 293→303万；201→0（r3025/r3026）。
  - 100506「10万资源宝箱」（10 万木/石/金）→ **`178 seq=81 body=6 1001089a9106`** → ok → 木 305→315万 / 石 370→380万 / 金 289→299万；100506→0（r3027/r3028）。
  - 存档：resources 1=3152690/2=3037707/3=3806364/4=2999690；items 201/202/205/100506=0、25041=1。
- **边界 ⚠️**：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石游戏内获取途径）；资源类奖励直接入资源/其它入背包为自建规则（官方 178 宝箱处理未抓包；无「恭喜获得」明细弹窗，仅 HUD/背包刷新）；useType=4 的 type=18 道具（7201 生铁X30、17300 内政官宝箱等）不支持；测试为注入。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]）→ r3029 干净主城；`analysis/r184_box_evidence.md`、`r184_box_live_log.txt`（12 行）、图 957–967；清单 E3/D16/§CS Round 184、README §155、update-record §180。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 180. Round 184（2027-01-01）：E3 宝箱/补给道具（type=18 useType=1，15 种）实机 ✅；随机符文石箱等 11 种缺奖励组 ⚠️——`item_boxes.json` + `use_item` 宝箱分支（239 项测试）

- 配置：`analysis/r184_build_box_config.py` → `server/item_boxes.json`（ItemConfData type=18/useType=1/f5=奖励组 + RewardConfData_*.pbin 组→奖励）：15 种宝箱（201–210/30001/30002/100506–100509）；缺失组 11 种（25005–25008、25038–25040、25041/25042/25043/25046 随机符文石箱）记 meta.missing_groups。
- 服务端：`server/player_data.py` +`_BOX_CONFIG`/`load_box_config()` 与 `use_item` 宝箱分支（奖励 itemId∈RESOURCE_ITEM_REWARDS → resources stock += 每份×数量（clamp）；其它→背包）；`test_protocol.py` +`EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。
- 实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json`）：202 → `178 seq=50 100108ca01` → 木220→225万/食288→293万/石295→300万；205 → `178 seq=56 100108cd01` → 木/石/金各+70万（295/370/289万）；25041 → `178 seq=65 100108d1c301` → `ITEM_USE_UNSUPPORTED` + 客户端「protoId: 178 errorCode: 1」（r3024）⚠️；201×2 → `178 seq=72 100208c901` → 木305万/食303万；100506 → `178 seq=81 1001089a9106` → 木315/石380/金299万；items 201/202/205/100506=0、25041=1。
- 环境注记：R183 收尾后环境挂起约 2 天 20 小时（2027-01-01 21:06 恢复）；服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连成功；离线产出按 7200/h 结算（木 168→220万，r3019）。
- 边界 ⚠️：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石获取途径）；资源类奖励直接入资源为自建；useType=4 的 type=18 不支持；无「恭喜获得」明细弹窗；测试注入。收尾恢复干净档（主档/`.bak` 15222B、15 英雄/22 道具/coins2=375085）→ r3029 干净主城。
- 证据 `analysis/r184_box_evidence.md`、`r184_box_live_log.txt`（12 行）、图 957–967；文档 清单 E3/D16/§CS Round 184、README §155、本 §180。
- 下一批：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 184（2027-01-01）：E3 宝箱/补给道具实机 ✅（15 种奖励组）＋ 随机符文石箱等 11 种缺奖励组 ⚠️——`item_boxes.json` + `use_item` 宝箱分支（239 项测试）

- **结论**：E3 新增「宝箱/补给」道具（ItemConfData type=18 useType=1）——背包「打开」→ `178` → 服务端按官方奖励组发放资源/道具 → `[552,179]`；实机 5 次（201×2、202、205、100506 成功，25041 随机符文石箱因奖励组 3000111 缺失被拒并弹错）；15 种可开、11 种缺奖励组 ⚠️。
- **配置**：`analysis/r184_build_box_config.py` → `server/item_boxes.json`：201→101×50000+102×50000；202→+103×50000；203/30001/30002→木/食/石/金各 50000；205/206/207→木/石/金各 700000/850000/1000000；208/209/210→各 2000000/2500000/3000000；100506–100509→141/143/144（10 万木/石/金资源道具）×1/2/3/5。缺失组 11 种：25005–25008（1702801–1702804）、25038–25040（3000104–3000106）、25041/25042/25043/25046（随机符文石箱 3000111–3000115）→ `meta.missing_groups`。
- **服务端/测试**：`server/player_data.py` +`_BOX_CONFIG`/`load_box_config()` + `use_item` 宝箱分支（奖励 itemId∈`RESOURCE_ITEM_REWARDS` → `resources[key].stock += 每份×数量`（`resource_cap` clamp）；其它 → 入背包；返回 `reward-box`）；`test_protocol.py` +`EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。
- **实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json` 注入 201×2/202/205/100506/25041）**：202「2级资源宝箱」→ `178 seq=50 body=5 100108ca01` → `ok (reward-box)` → HUD 木220→225万/食288→293万/石295→300万（r3021/r3022）；205「高级战功补给」→ `178 seq=56 100108cd01` → 木/石/金各+70万→295/370/289万（r3023）；25041「稀有随机符文石箱」→ `178 seq=65 100108d1c301` → `ITEM_USE_UNSUPPORTED` → 客户端「protoId: 178 errorCode: 1」（r3024）⚠️；201×2「1级资源宝箱」→ `178 seq=72 100208c901`（{1:201,2:2}）→ 木305万/食303万（r3025/r3026）；100506「10万资源宝箱」→ `178 seq=81 1001089a9106` → 木315/石380/金299万（r3027/r3028）；存档 resources 1=3152690/2=3037707/3=3806364/4=2999690、items 201/202/205/100506=0、25041=1。
- **环境注记**：R183 收尾后环境挂起约 2 天 20 小时（2027-01-01 21:06 恢复）；服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连 Login 成功；离线产出按 7200/h 结算（木 168→220 万，r3019）。
- **边界 ⚠️**：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石游戏内获取途径，奖励组 3000111+ 在已解密分片缺失）；资源类奖励直接入资源/其它入背包为自建规则（官方 178 宝箱处理未抓包；无「恭喜获得」明细弹窗，仅 HUD/背包刷新）；useType=4 的 type=18 道具（7201 生铁X30/17300 内政官宝箱等）不支持；测试为注入。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]）→ r3029 干净主城；`analysis/r184_box_evidence.md`、`r184_box_live_log.txt`（12 行）、图 957–967；清单 E3/D16/本 §CS Round 184、README §155、update-record §180。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 155. Round 184" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 180. Round 184" not in s:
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
        "；**R184 宝箱/补给（ItemConfData type=18 useType=1，15 种奖励组）实机 ✅**——`server/item_boxes.json`（analysis/r184_build_box_config.py 由 ItemConfData + RewardConfData_*.pbin 生成）+ `use_item` 宝箱分支（奖励 itemId∈RESOURCE_ITEM_REWARDS → resources stock += 每份×数量（clamp）；其它入背包；返回 reward-box）；实机：202 2级资源宝箱→`178 seq=50 100108ca01`→木220→225万/食288→293万/石295→300万；205 高级战功补给→`178 seq=56 100108cd01`→木/石/金各+70万；201×2 1级资源宝箱→`178 seq=72 100208c901`→木305万/食303万；100506 10万资源宝箱→`178 seq=81 1001089a9106`→木315/石380/金299万（r3021–r3028）；25041 稀有随机符文石箱→`178 seq=65 100108d1c301`→`ITEM_USE_UNSUPPORTED`+客户端「protoId: 178 errorCode: 1」（r3024）⚠️；15 种可开、11 种缺奖励组（25005–25008/25038–25040/25041/25042/25043/25046）⚠️（239 测试）"
    )
    cells[3] = cells[3].rstrip() + (
        "；**Round 184（E3 宝箱/补给道具实机 ✅；11 种缺奖励组 ⚠️）**：`server/item_boxes.json`（15 宝箱：201–210、30001/30002、100506–100509；奖励组来自 RewardConfData_*.pbin）；`server/player_data.py` +`_BOX_CONFIG`/`load_box_config()` + `use_item` 宝箱分支；`test_protocol.py` +`EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。实机 2027-01-01 21:06–21:11（图 957–966；测试档 `_save_r184_box_test.json`）：202→木220→225万/食288→293万/石295→300万（`178 seq=50 body=5 100108ca01`）；205→木/石/金各+70万（`seq=56 100108cd01`）；25041 随机符文石箱→`ITEM_USE_UNSUPPORTED`+客户端错误弹窗（`seq=65 100108d1c301`，r3024）；201×2→木305万/食303万（`seq=72 100208c901`）；100506→木315/石380/金299万（`seq=81 1001089a9106`）；存档 resources 1=3152690/2=3037707/3=3806364/4=2999690、items 201/202/205/100506=0、25041=1。环境挂起约 2 天 20 小时（2027-01-01 21:06 恢复），服务端常驻 RSS 16.4/42.9MB、客户端自动重连成功、离线产出按 7200/h 结算（木 168→220万，r3019）。边界 ⚠️：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石获取途径）；资源类奖励直接入资源为自建（无「恭喜获得」明细弹窗）；useType=4 的 type=18 不支持；测试注入；详见 §CS Round 184"
    )
    L[j] = " | ".join(cells)

    # D16 row: note random rune stone box missing group
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    cells[3] = cells[3].rstrip() + (
        "；**Round 184（符文石获取途径线索 ⚠️）**：发现官方随机符文石箱 `ItemConfData` type=18：25041 稀有随机符文石箱（组 3000111）/25042 史诗（3000112）/25043 传说（3000113）/25046（3000115）——描述「可以随机获得稀有方形、圆形或者六边形符文石」；但奖励组 3000111–3000115 不在已解密 `RewardConfData_*` 分片 → 未实现，实机 25041「打开」→`178 seq=65 100108d1c301`→`ITEM_USE_UNSUPPORTED`+客户端「protoId: 178 errorCode: 1」（r3024）；若补齐奖励组/语义即可作为符文石游戏内获取途径"
    )
    L[j] = " | ".join(cells)

    s = "\n".join(L)
    if "## CS. Round 184（2027-01-01）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
