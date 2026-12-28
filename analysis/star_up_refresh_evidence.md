# 246 进阶后面板刷新与信物数量修复证据 — Round 88（2026-12-28）

## 1. 问题（Round 86 监督指出 / 现场复现）

- 腓力四世 3★→4★（15:17:04）：246 成功 → 回复顺序为 `[247, 552]`。客户端在 247 回调里立刻 `OnClickSelect→RefreshUI` 重算；此时 552 尚未处理 → 面板仍把当前星级当 3★：
  - 进阶成功后回到 `Menu_HeroUpStarN`：五阶被选中（越界），提示“请先进阶到四阶。”（r974/图 281）；
  - 重新打开面板（r991）：信物仍显示旧数量“腓力四世信物 2/2”（背包 `19016` 已被消耗为 0；`_item_info` 只发全量列表，未清客户端缓存）。
- 根因：
  1. **552 排在 247 之后**：客户端 246 成功回调 `OnClickSelect→RefreshUI` 时英雄星级还是旧值。
  2. **`itemInfo.item` 是增量合并**：客户端 `UserAttrMerger`/`DataMerger` 对 repeated message 数组按 id 合并、保留旧条目；删除的物品（19016）从 552 列表消失但客户端仍保留旧数量。`_city_queue_info` 此前已用 `*_is_cleared=true` 解决同类问题（见该函数注释），但 `_item_info` 漏加 `item_is_cleared(4001)`。

## 2. 修复

- `server/game_logic.py` 246 成功回复顺序改为 **`[552 RootAttrNtf, 247 hero-star-up]`**：先让新星级与全量背包落地，再处理 247 成功回调 → 面板 `RefreshUI` 读到新星级；`OnClickSelect` 的 `Math.Clamp(…, GetHeroMaxStar(heroId))` 亦按新星级限制选择范围。
- `server/player_data.py` `_item_info`：在道具列表前加 **`item_is_cleared(4001)=true`**（全量同步先清客户端缓存，再写当前全部道具），使已消耗/移除的道具不再残留。所有 552 全量根属性（登录/各种操作后）都会带上。
- 客户端侧核实（mem13 `Menu_HeroUpStarN`）：
  - `OnClickUpgrade`（0x20f17dce100）：`owned = GetPackDataNumByID(sacredObjectId) + commonSacredObjectNum`；`need = GetStarCfgDataByKey(selectIndex, heroId).needHeroSacredObjectCnt`；`owned < need` → `mgr.getPath:ShowView(83)`（道具获取途径弹窗）并 return，**不发 246** → 信物不足时按钮不会触发错误。
  - `OnClickSelect`（0x20f17dce300）：`selectIndex = Math.Clamp(selectIndex, 0, GetHeroMaxStar(heroId))` → `RefreshUI`。

## 3. 测试

- 新增 `test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache`（艳后 2★→3★：回复 `[552, 247]`；552.itemInfo `item_is_cleared(4001)=1`、已消耗的 19004 不在列表、其它信物仍全量；552.heroInfo 中 hero 4 星级先于 247 已为 3）。
- 更新 `test_hero_items_starup_stageup` 断言 246 顺序 `[552, 247]`、552.itemInfo 清缓存与全量道具。
- 共 **119 项测试全绿**。

## 4. 实机（2026-12-28 15:31–15:34；重启服务端与客户端，默认配置）

- 15:31:53 英雄面板（`Menu_HeroListN`）选艳后（hero 4，2★）→ 星级“+” → `Menu_HeroUpStarN`（图 289/r1001）：一/二阶金星、三阶选中、四/五阶白星；进阶效果“艳后属性点 +0”；需求“**艳后信物 1/1**”（背包 `19004=1`）。
- 15:32:05 点“进阶”（1434,978）：
  - 客户端 `CSHeader type=246 body=4 08041003`（heroId=4, aimStar=3）；
  - 服务端 `HeroStarUp hero=4 star=2->3 item=19004 cost=1 left=0`；
  - 回复顺序：`S2C type=552 (6773 bytes) note=RootAttrNtf` → `S2C type=247 (21 bytes) note=hero-star-up`；
  - 客户端 `PopupBox_HeroStageUpSuccess_UGUI`“进阶成功”（图 290/r1002）：艳后属性点 **+0**、“夺神迷情的触发概率提升4%。”、战力 **3570**。
- 15:32:07 点屏继续（`Close stack UI`）→ 回 `Menu_HeroUpStarN`（**图 291/r1003**）：
  - **一/二/三阶金星**（当前 3★），**四阶选中**（金环白星），五阶白星；
  - 进阶效果：**艳后属性点 +20**（下一阶 4 阶预览）；
  - 进阶需求：**艳后信物 0/2**（“0”红色，数量已刷新；不再显示旧 1/1）；
  - **不再出现“请先进阶到四阶”**；面板当前星级、下一阶与按钮状态一致。
- 15:32:38 在 0/2 时点“进阶” → 客户端 `PopupBox_ItemGetWay`“进阶需要的信物不足 / 招募获得重复【英雄或技能】时会转化成信物…/ 前往点将台【招募】获得 [前往]”（图 292/r1004）；服务端无 246、无错误弹窗。
- 重登保持（15:32:59 force-stop → 15:34:06 图 293/r1005）：英雄面板 → 艳后 → 进阶面板：一~三阶金星、四阶选中 +20、需求 0/2 红；存档 `heroes[id=4].star_level=3`、`items` 无 19004。

## 5. 仍未解决（如实保留）

- **成功弹窗“属性点 +0” vs 预览“+20”**（r1002 vs r1003）：客户端成功弹窗 `PopupBox_HeroStageUpSuccess_UGUI.RefreshUI` 取 `GetStarCfgDataByKey(_starClassLvOld, heroId).giveAttrPoint`（旧阶配置），预览取 `GetStarCfgDataByKey(selectIndex, heroId).giveAttrPoint`（目标阶配置）；服务端 246 不修改 `attr_point`。该差异属官方配置/更新记录/抓包才能确认的口径问题（`giveAttrPoint` 在未解密 HeroStar 配置中），**本轮未改动属性点发放数值**，按未解决差异保留，后续用官方配置/抓包核对后再定。
- D13 其余入口（一键升星 490 / 升红 1031 / 合成 244）UI 仍未通（见 `analysis/d13_star_up_evidence.md`）。
