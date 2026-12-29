# Round 156（2026-12-29）：D15 第二装配槽口径——`proto_HeroSkill.category(5)` 补发 + 实机复核（孙武天赋 I–IV + 兵者诡道 Lv10/阶10 仍显示未达成 ⚠️）

## 0. 结论

- **代码修正**：`proto_HeroSkill.category(5)`（HeroSkillCategory：1 主将技 genera / 2 固有技能 inherent / 3 装配技能 equipSkill）此前在 552 的 `hero.skill(7)` 与 `heroInfo.skill(13)` 都**未下发**。R156 已按 `HERO_SKILLS[hero]` 基技能顺序补发：index0→1、index1→2、其余→3（`player_data._hero_entry` + `_hero_info`）。单测新增 `Round156HeroSkillCategoryTests`（193→**194 OK**）。
- **实机复核（第二装配槽「解锁技能槽位」`PopupBox_ItemGetWay`）**：
  - 孙武（14）初始（r2443）：`孙武达到20级` 已达成；`兵者诡道技能达到10级` 前往；`激活天赋II阶` 前往。→ 印证 R147：天赋 II 未激活时该条“前往”。
  - 注入 孙武 `talents=[I,II,III,IV]`（activate）+ `兵者诡道 200063 level=10`（r2444）：`孙武达到20级` 已达成、`激活天赋II阶` **已达成**、`兵者诡道技能达到10级` 仍「前往」。
  - 再补 `200063 stage=10`、`200016 stage=10`，并让 552 带 `category(5)`（r2446）：三项仍为 **已达成 / 前往 / 已达成**。
  - 本地核对 552 输出：`hero14 skill7` 两条：`{1:200016,2:1,3:1,5:1,6:14}`、`{1:200063,2:10,3:1,5:2,6:14}`；`heroInfo.skill(13)` 同（200063 level=10）；**即 level=10、stage=10、category=2 均已正确下发，客户端「兵者诡道技能达到10级」条件仍未判定达成**。
- **结论**：R147「注入固有技能 Lv10 仍显示未达成」的现象复现并排除多个假设（技能 id 正确：孙武固有=兵者诡道=200063，腓力四世固有=200060；天赋状态/等级/阶/category 均已正确下发）→ 客户端该条件的**判定数据源仍未明**（可能读另一字段/另一消息/需技能升阶历史或本地技能表）；**第二装配槽实机装配仍未闭环**（如实 ⚠️）。服务端 `equip_skill_slots` 按三条件实现+单测保持（1018 slot=1 仅单测）。
- 修正说明：R147 注入对象（腓力四世 16 → 200060）本身正确，本轮进一步以孙武（14→200063）复验，同样未达成；并非“注入错技能”。

## 1. 本轮改动 / 测试

- `server/player_data.py`：`_hero_entry` skill(7) 增加 `vint(5, category)`；`_hero_info` skill(13) 增加 `vint(5, category)`。
- `server/tests/test_protocol.py`：新增 `Round156HeroSkillCategoryTests`（现 194 项；给孙武配第三技能 200034 → hero.skill(7) category `{200016:1,200063:2,200034:3}`、heroInfo.skill(13) 同）。
- 全量 `Ran 194 tests … OK`；`run-tests.cmd` All tests passed。
- **存档**：注入 孙武 talents I–IV / 200063 level10 stage10 / 200016 stage10 / （前一轮还注入过腓力四世 16 talents I–IV、200060 Lv10）；**已恢复** `analysis/_save_before_r156_slot2.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063、200060 均回到 Lv1 阶1；`wish_season.json=10087`。客户端退出到主城（r2447）。
- 注意：`server/data` 干净；`_save_before_r156_slot2.json` 为注入前干净备份（仅本地/镜像 analysis 备份，沿用惯例）。

## 2. 边界 / 未完成

- 第二装配槽实机仍未闭环：客户端“固有技能等级达到10级”判定源未定位；本轮仅排除假设并补发正确 schema 字段（category）。下一步可考虑：dump 客户端运行时内存定位该条件读取字段/函数（`Menu_HeroListN`/`PopupBox_ItemGetWay` 相关 Lua 常量）、或试验 `skillItem(9)`/其他字段。
- 1018 slot=1 第二槽装配仍仅单测（服务端三条件已实现）。
- 本轮无实机功能闭环（仅口径排查 + 字段修正 + 单测）；无新功能 UI 证据（如实）。

## 3. 证据

- 截图 `docs/screenshots/` **707–710**：707 孙武解锁提示（初始：仅20级已达成，r2443）、708 注入天赋 I–IV 后（天赋II 已达成、兵者诡道仍前往，r2444）、709 再注入 200063 Lv10/阶10+category 后（仍前往，r2446）、710 干净主城（r2447）。
- 日志：`analysis/r156_slot2_live_log.txt`（5 行：期间 5 次 Login_C2S；无 1018/1213 请求——注入态直接改存档）；关键 logcat（当时输出）：17:28:49/17:29:49/17:31:10 `Open stack UI, UIName: PopupBox_ItemGetWay`；17:29:33/17:31:06/17:33:16 Close。
- 代码：`server/player_data.py`（skill category 下发）；`Round156HeroSkillCategoryTests`；文档 `analysis/r156_update_docs.py`。

## 4. 下一批

D10 `PopupBox_LotteryPoster` 内容定位 → D15 第二装配槽口径（内存定位判定源）/839/觉醒 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
