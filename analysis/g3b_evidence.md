# G3b 证据（Round 61，2026-12-28）：1056→1057 网格信息修复「当前最高可挑战」+ 默认世界搜索定位

## 1. 现象与根因

- 现象：打开世界地图 → 放大镜 → `PopupBox_Search`；面板「当前最高可挑战：」后空白，等级滑条停在最左且加减/拖动无效；点击「搜索」后 1042→1043 正常、镜头能定位到怪，但面板内等级提示始终不刷新。
- 客户端数据流（mem6 反汇编，arena base `0x4c9e0000000`，脚本 `@./Outside/UI/PopupBox_Search.lua.bytes`）：
  - `0x4c9e72a9580`（Init，L18-166）：`m_PanNormalLabHint:SetTextContent("")`、`m_PanNormalLabLv:SetTextKey("WildLevel_#1")`；注册 `UIEvt.OnRefreshMaxSearchLevel` / `UIEvt.OnGetSearchResulteBack`。
  - `0x4c9e72ab480`（RefreshMaxSearchLevel，L854-939）：开头 `curMax = self:GetCurMaxMonsterLevel()`；**`curMax == 0` 时把 `m_PanNormalLabLv`/`m_PanNormalLabHint` 清空、滑条设为 1/1 并 return**；否则 `self.lvMin=self:GetMinSearchLevel()`、`self.lvMax=self:GetMaxSearchLevel()`，设置滑条后调用 `RefreshSlider`。读取 `searchData.monster.curSoliderTypeNums`、`searchData.quality`、`selectedID`、`outsideMap.maxResourceLevelInpMap` 等。
  - `0x4c9e72aa900`（RefreshSlider，L558-595）：`m_PanNormalLabLv:SetTextContent(Text_Monster_Atk_Level, tostring(floor(slider:GetCurValue())), tostring(self.lvMax))`（`<color=#ffffff>{0}</color>/{1}级`）；`m_PanNormalLabHint:SetTextContent(Text_Monster_Atk_Level_Max, tostring(self:GetCanAtkMaxMonsterLevel()))`（`{0}级`）。
  - `0x4c9e72aa680`（GetCanAtkMaxMonsterLevel）：读 `sceneUserAttr.monsterInfo.commonMonster.curMaxLevel`，`math.min(curMaxLevel+1, self:GetCurMaxMonsterLevel())`，下限 1。
  - `0x4c9e72aa600`：`mgr.outsideMap.maxMonsterLevelInMap or 1`（GetCurMaxMonsterLevel）。
  - `0x4c9e72aa780`（GetResourceMaxLevel）/`0x4c9e72aa280`（OnRefreshMaxSearchLevel）：使用 `outsideMap.gridInfoArray`、`cityInfo.belongProvinceConfId`、`GetBigWorldProvinceConfDataById(...).foodLevel/woodLevel/stoneLevel/goldenLevel/rareLevel` 与 `maxMonsterLevelInMap/maxResourceLevelInpMap`。
- 协议映射（`analysis/pc_proto_ids.json`）：`1056 = BatchGetGridPointInfo_C2S_Msg`、`1057 = BatchGetGridPointInfo_S2C_Msg`。
  - C2S 1056（实测 body `0a0b189e0a20b40a08f5081001`）：`{1: repeated proto_WorldGrid{1 zoneId, 2 sceneId, 3 gridx, 4 gridy}}` = `{zoneId:1141, sceneId:1, gridx:1310, gridy:1332}`（玩家城格）。
  - S2C 1057：`{1: repeated CSWorldGridInfo{1 proto_WorldGrid grid, 2 belongCityId, 3 belongProvinceConfId}, 2 maxMonsterLevel, 3 maxResourceLevel}`。
- 根因：旧服务端未处理 1056，落入通用回包 `1057`（仅 21B 空 body）。客户端 `outsideMap` 收不到 `gridInfoArray`/`maxMonsterLevelInMap` → `GetCurMaxMonsterLevel()` 得 0 → `RefreshMaxSearchLevel` 提前 return → 标签空白、滑条 1/1 锁死。**与 1043.reqLevel、552 的 curMaxLevel/userSearchMonsterInfo 是否下发无关**（这些早已下发）。

## 2. 服务端修复

- `server/world.py`
  - 新增常量：`WORLD_PROVINCE_CENTERS`（`BigWorldProvinceConfData.pbin` 10 省中心 f10/f11：1:(200,860)、2:(1150,233)、3:(2200,440)、4:(2200,1750)、5:(1400,2150)、6:(400,2100)、7:(900,800)、8:(1900,1200)、9:(1000,1600)、10:(1350,1111)）、`WORLD_PROVINCE_MAX_RESOURCE_LEVEL=15`（该表 f4..f8 均为 15）、`WORLD_BELONG_CITY_ID=200380`（与 994 怪物 `belongCityId` 一致）。
  - `grid_province_conf_id(gridx, gridy)`：最近省中心匹配（s1004 `MapGridInformation.bin`(1310,1332)=10，与实测吻合）。
  - `build_grid_point_info_response(body, max_monster_level, max_resource_level=15)`：逐请求格回 `CSWorldGridInfo`（回显 zoneId/sceneId/gridx/gridy + belongCityId=200380 + belongProvinceConfId），并写 `maxMonsterLevel`/`maxResourceLevel`。
- `server/game_logic.py`：在通用回包前新增 `t == 1056` 分支 → `Reply(1057, world.build_grid_point_info_response(body, player_data._monster_max_level(player)), note="batch-get-grid-point-info")`。
- `server/player_data.py`：`_monster_max_level(p)` 支持 `CFDG_MONSTER_MAX_LEVEL` 覆盖（官方同值复测；未设置时仍按最强队伍战力 vs 怪物战力，默认 30）。
- `server/hero_hunt.py`：`build_search_response` 的 `1043.reqLevel` 在设置 `CFDG_MONSTER_MAX_LEVEL` 时同步覆盖为同值，保持与 `sceneUserAttr` 一致。
- 单测：`server/tests/test_hero_hunt.py`
  - `test_batch_get_grid_point_info_1056_returns_1057`：1057 回显 4 字段、belongCityId=200380、province 10/7、maxMonster 3/30、maxResource 15。
  - `test_monster_max_level_env_override_official_value`：`CFDG_MONSTER_MAX_LEVEL=3` 时 `_monster_max_level=3`、`sceneUserAttr.monsterInfo.commonMonster.curMaxLevel=3`、1043.reqLevel=3。

## 3. 实机 A：官方同值（`CFDG_MONSTER_MAX_LEVEL=3`，`hunt_state.json={}`，默认世界）

- 准备：`cmd /c stop-server.cmd` → `Set-Content server\data\hunt_state.json '{}'` → `CFDG_MONSTER_MAX_LEVEL=3` 启动服务端 → 重启客户端（约 64s 登录）→ 主城世界地图入口 (112,985) → 跳过视频 (1725,40) → 世界地图放大镜 (225,883)。
- 服务端日志：
  - `10:54:00,009 CSHeader type=1056 ... body=0a0b189e0a20b40a08f5081001`
  - `10:54:00,009 BatchGetGridPointInfo(1056) -> 1057 (25 bytes): maxMonsterLevel=3, maxResourceLevel=15`
  - `10:54:00,010 sent S2C type=1057 (46 bytes) note=batch-get-grid-point-info`
  - `10:54:16,069 CSHeader type=1042 body=18 08011a0a0a0818002001080110001095eb01`
  - `10:54:16,071 sent S2C type=1043 (775 bytes) note=search-map-entity(monster recommend)`
- 客户端 logcat：`10:54:01.212 PopupBox_Search`；`10:54:17.346 Close stack UI, UIName: PopupBox_Search`。
- 截图：
  - `docs/screenshots/181-g3b-search-panel-official-level3.png`：面板显示 **「当前最高可挑战：3级」**、**「搜索等级 3/3级」**（滑条满格、+/- 可用）、普通/剑士默认选中。
  - `docs/screenshots/182-g3b-search-located-monster.png`：点「搜索」后面板关闭，镜头定位到 **(1304,1337)**，弹出怪详情（「稀有蛮族 0/5」、枪兵、首胜奖励）与「攻击 15」按钮。

## 4. 实机 B：默认配置（不设环境变量）

- 准备：`cmd /c stop-server.cmd` → 不设 `CFDG_MONSTER_MAX_LEVEL` 启动 → 重启客户端 → 同上路径。
- 服务端日志：`10:56:13,087 CSHeader type=1056`；`10:56:13,088 BatchGetGridPointInfo(1056) -> 1057 (25 bytes): maxMonsterLevel=30, maxResourceLevel=15`；`10:56:30,161 1042` → `10:56:30,162 1043 (775 bytes)`。
- 截图：
  - `docs/screenshots/183-g3b-search-panel-default-30.png`：**「当前最高可挑战：30级」**、**「搜索等级 30/30级」**。
  - `docs/screenshots/184-g3b-search-located-default.png`：搜索后镜头定位 (1304,1337)+怪详情。
- 说明：默认 30 = 最强预设队伍战力 17919 可击败的最高怪物（Lv30/conf 211）；官方早期账号 `552_003` 同值 3 由环境变量复现（实机 A）。

## 5. 可复现步骤

1. `Set-Content server\data\hunt_state.json '{}'`（清理击杀/死亡态）。
2. 默认（不设 `CFDG_HUNT_NEAR_CITY`）；如需官方同值，设置 `CFDG_MONSTER_MAX_LEVEL=3` 后启动服务端。
3. 启动服务端 `start-server-background.cmd`，重启客户端并登录。
4. 主城世界地图入口 → 跳过视频 → 世界地图放大镜 → 截图应为「当前最高可挑战：{当前值}级」与「{当前值}/{当前值}级」。
5. 点「搜索」→ 服务端 1042→1043 → 镜头定位到怪 → 弹出怪详情/攻击。

## 6. 残留（如实）

- 默认世界「点攻击→出征确认→1182→结算/奖励/怪消失」完整击杀本轮未复跑（两次点「攻击」仅关闭了怪详情面板，未产生 1326/1182 请求）；记入 G3b-kill，下一轮随 G4/G5 一起做。
- 进世界地图时客户端仍报一条 `PlayerAndAllianceShortInfoMgr.lua.bytes:126 requestNetCallback: attempt to index a nil value (local 'data')`（ShortInfo 响应字段待补；非本项根因）。
- D8c ⚠️（600/201/202/203 预览仍回退 group 1001；概率详情/已有数量未验）；D7 ⚠️。

## 7. Round 63（2026-12-28）：默认世界完整击杀实机闭环（G3b-kill ✅）

- 环境：默认配置（未设 `CFDG_HUNT_NEAR_CITY`、`CFDG_MONSTER_MAX_LEVEL`）；`hunt_state.json={}`（Round 61 已清空）；客户端重启后主城→世界→放大镜→搜索。
- 时间线：
  - 11:18:27 `1042→1043(775B)` 定位 (1304,1337)；`PopupBox_Search` 关闭；怪详情「稀有蛮族 0/5」+「攻击 15」（图 193）。
  - 点击「攻击」(实际约 1343,284) → 11:18:45.055 `CSHeader type=1326 body=20` → 11:18:45.056 `S2C 1327 (81B) forecast-monster` → 11:18:46.113 `Open stack UI Menu_MarchFloat`（图 194：1 孙武队、克制、优势明显、行军时间 00:00:12、消耗体力 15、战斗后自动回城）。
  - 点击「出征」→ 11:19:01.897 `PopupBox_MarchConfirm`（图 195：我军总兵力 1,749 / 敌军总兵数 1,500）。
  - 点击「确定出征」→ 11:19:12.879 关闭 → 11:19:12.894 `PopupBox_Common2_h` 舰船装配提醒（图 196）。
  - 点击「坚持出征」→ 11:19:22.379 `CSHeader type=1182 body=32`（actionType=2 target=9100000001 presetTeam=1）→ `HeroHunt WIN(1182) entity=9100000001 conf=211 Lv30 teamPower=17919/12000 heroes=[14,18,16] exp=600 heroResults=[{14:21→23},{18:21→23},{16:16→18}] items={2020:500,2021:500,7003:30} firstKill=True copper=3000 march=9700773893801`。
  - 推送：`1183 (36B)`、`1028 (82B)`（items 2020×500/2021×500/7003×30 + 首胜 200/200/10）、`994 (24B delete=[9100000001] reason=MOCR_MonsterKilled)`、`1415 (277B, 52, killed=[9100000001])`、`552 (6375B)`。
  - 客户端：11:19:23.577 关闭 `Menu_MarchFloat`；11:19:25.664 打开 `PopupBox_GetItem2`（图 197 恭喜获得：首胜 1帝国币×10/帝国币×30、技术点数 200/500、文化点数 200/500）；确认（11:19:55 关闭）后镜头处怪物消失、铜币 21.6万→21.9万（+3000）（图 198）。
- 存档核验：英雄 `(14,23),(18,23),(16,18)`；items `2020=1300, 2021=1300, 7003=55`；`hunt_state.json` kills `{211:1}`、dead `9100000001`。
- 结论：G3b/G3b-kill ✅；剩余 G4/G5（真实行军动画/路线/撤回、真实战斗回放/战报）仍 ⚠️（当前为服务端即时结算，与 Round 53 一致）。复现前清空 `hunt_state.json`。
