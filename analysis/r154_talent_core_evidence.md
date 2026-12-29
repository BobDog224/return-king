# Round 154（2026-12-29）：D15 后续——天赋核心 841 镶嵌 / 843 吞噬升级（服务端实现+单测；UI 入口未定位 ⚠️）；839/觉醒协议 schema 缺失

## 0. 结论

- **天赋核心协议 841/843 本轮实现**（`server/hero_talent_core.py` + `game_logic` 路由 + 552 `proto_HeroInfo.talentCoreItem(4)`），单测 **191→193 OK**；**客户端 UI 入口本轮未定位**（保持“单测+⚠️”，不造假入口/假按钮）。
- **协议/字段（已核对）**：
  - `cs_hero.pb`：**841 `HeroTalentCorePositionSet {1:heroId, 2:talentId, 3:coreItemId}` → 842（空）**；**843 `HeroTalentCoreEat {1:coreItemId, 2:repeated foodCoreItemId}` → 844（空）**；`837 HeroTalentUp {heroId, talentId, auto}`（未实现，沿用 R147 的 1213 激活模型）。
  - `attr_combine.pb`：`proto_HeroInfo.talentCoreItem(4) repeated proto_HeroTalentCoreItem{1:id, 2:confId, 3:level, 4:exp, 5:subAttrId, 6:bindHeroId}`（`talentCoreItem_is_cleared(4004)`）；`proto_HeroTalentCoreItem` 无 talentId/节点位字段。
  - **839 `HeroTalentReset`**：`HeroTalentReset` 名称仅见 `ResKeywords.pb`（错误/枚举串），`apk_net_pb` 中无对应 message schema → **无法按官方字段实现**（保持未实现 ⚠️）。
  - **觉醒 5294–5297/5377/5378（`HeroAwaken*`）**：`apk_net_pb` 中无 schema（仅 pc_proto_ids/ResKeywords 有名字）→ **无法按官方字段实现**（保持未实现 ⚠️）。
- **自建规则 ⚠️**（官方数值 AOEPBIN 不可读 / 未抓到）：
  - **841**：`talentId` 合法 1..8（与 R147 天赋 8 节点一致）；每个 (hero,talent) 节点只保留一个核心（旧核心 `bindHeroId→0`）；一个核心只能绑一个位置（改绑时更新 `bindHeroId/talentId`）；核心需存在于 `p.talent_cores`。
  - **843**：狗粮经验 = `100 × 狗粮等级`；当前等级 L→L+1 需 `100 × L` 经验；等级上限 10；狗粮必须未绑定（`bindHeroId=0`）、不可重复、不可吃自己；吞噬后狗粮移除；失败不扣任何核心。
  - 节点位置（talentId）仅服务端内部保存；552 仅能下发 `bindHeroId`（官方 `proto_HeroTalentCoreItem` 无节点位字段），客户端如何展示节点位未确认 ⚠️。
- **单测（`Round154TalentCoreTests` 2 项，191→193 OK）**：
  1. `test_talent_core_552_and_position_set_841_round154`：空背包 552 `heroInfo` 发 `4004=true` 且无 field4；注入 3 核心 → 841(hero18,talent2,core1) → [552,842]、core1 绑定 (18,2)、552 field4 `{1:1,2:910001,3:1,4:0,6:18}`；同节点换 core3 → core1 解绑、core3 绑定；core3 改绑 (16,5)；`HERO_NOT_FOUND`/`TALENT_NOT_FOUND`/`CORE_NOT_FOUND`。
  2. `test_talent_core_eat_843_round154`：core1 吃 core2(Lv2) → gain 200 → Lv2 exp100、core2 移除、552 field4 核对；`NO_FOOD_CORE`/`FOOD_IS_SELF`/`FOOD_DUPLICATE`/`FOOD_NOT_FOUND`/`FOOD_BOUND`/`CORE_NOT_FOUND` 失败均不扣狗粮；解绑后继续吃 core3 → Lv3 exp0。
- `run-tests.cmd` → All tests passed（193）。

## 1. 边界 / 未完成（如实）

- **UI 入口未定位**：841/843 仅服务端+单测，无客户端实机画面/日志/抓包/存档证据；本轮未改玩家存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；`wish_season.json=10087`）。
- 839 `HeroTalentReset` 与 5294+ 觉醒协议 schema 在已抽取 `apk_net_pb` 中不存在 → 未实现（未伪造字段）；837 `HeroTalentUp` 未实现（沿用 1213）。
- 天赋核心数值（经验/等级上限/节点映射/是否可绑定后吞噬等）为自建 ⚠️；`proto_HeroTalentCoreItem.subAttrId` 语义未明（仅透传保存）。
- 第二装配槽实机口径（R147：注入固有技能 Lv10 后客户端仍显示未达成）本轮未复查；D15 仍 ⚠️ 部分完成（1213 实机 8 节点；841/843 单测；839/觉醒/837 未实现；第二装配槽未闭环）。

## 2. 代码/证据

- `server/hero_talent_core.py`（新增 `set_core_position`/`eat_core`）；`server/game_logic.py`（`import hero_talent_core` + `if t in (841, 843)`：成功 `552+842/844`、失败 error 不存盘、日志 `TalentCore …`）；`server/player_data.py`（`Player.talent_cores` 字段 + `_hero_info` 发 `heroInfo.talentCoreItem(4)` / 空发 `4004=true`）。
- `server/tests/test_protocol.py::Round154TalentCoreTests` 2 项；全量 **193 OK**。
- 文档 `analysis/r154_update_docs.py`；清单 D15/§CS Round 154、README §125、update-record §150。

## 3. 下一批

D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D10 剩余（`PopupBox_LotteryPoster` 海报内容核实、复刻选池/抽卡）→ D15 剩余（839/觉醒 schema 仅能从运行时内存/新包补全；第二装配槽客户端口径复核）→ D17 实机入口 → D16 仅入口线索明确时。
