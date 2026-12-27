# 打野（世界地图清剿蛮族/野怪）协议调查与最小实现

> 2026-12-27 · hunt-dev · 配套：`server/hero_hunt.py`、`server/tests/test_hero_hunt.py`、
> `analysis/hunt_msg_ids.py`、`analysis/hunt_integration_probe.py`、`analysis/hunt_notes.md`
>
> 结论分三层：**A. 有硬证据的**（1.28 schema / 枚举 / 客户端配置 / 实机日志已有锚点）；
> **B. 由 schema+枚举推导的最可能链路**（等实机 C2S 日志确认）；**C. 沙盒自定值**（可调）。

---

## 1. 一句话结论

- 1.28 客户端打野走 **`CreateMarch2_C2S(982)`**：`entityAction.actionType = EA_FightEntity(2)`，
  `entityAction.target.entityId = 怪物实体 ID`（本地为 `9_100_000_000 + 0..3`），字段带
  `marchSoldiers(4)`、`mainHeroId(5)`、`deputyHeroIds(6)`。
- 怪物详情：`GetWorldEntityDetail(990→991)`；出征预览：`ForecastMarch(1326→1327)`。
- 击杀奖励推送：**`MonsterRewardNtf(1028)`**（`MonsterRewardItems{firstKillRewardItems, killRewardItems}`，
  `entityType=WET_Monster(7)`）；怪物消失：**`WorldEntityNtf(994).deleteInfo`**（`reason=MOCR_MonsterKilled(22)`）
  + `InViewEntityListNtf(1415)`；英雄经验/升级、道具、铜币：**`RootAttrNtf(552)`**（现有 `player_data.build_root_attr_ntf`，
  `heroInfo.heroData` 已含 `level(4)` / `exp(20)`）。
- 配置证据：`MonsterUnitConf` 的 `f8=等级`（12→Lv15，211→Lv30）、`f14=奖励组`
  （12→1700621，211→1700623）；`RewardConfData_7`：1700621 = 2020×500 + 2021×500 + 7003×10，
  1700623 = 2020×500 + 2021×500 + 7003×30。2020/2021 是 `IT_LordSkillPoint(80)` 道具、
  7003 是 `IT_Currency(19)` 货币道具（`ItemConfData`）。
- **`ItemConfData` 中 `IT_HeroExp(5)` / `IT_HeroExpItem(169)` 均 0 行** → 英雄经验只能由服务端直接加
  （`player_data.add_hero_exp`，每 300 经验升 1 级）；这正是文案“清剿蛮族获得英雄经验”的来源。
- 本模块已实现“收到 982 攻怪 → 立即结算 → 加经验/道具/铜币 → 推送 983/1028/994/1415/552”，
  单测 29 项 + 全量 99 项通过；用 `analysis/hunt_integration_probe.py` 在**临时拷贝**的 game_logic 上
  验证了集成 patch（21/21 通过），**未改动任何现有文件**。

---

## 2. 协议 ID（1.28.0.66）与证据

### 2.1 推导方法（`analysis/hunt_msg_ids.py`）

`analysis/metadata/types_full.json` 中 `Protocol.MessageType` 共 **6050** 个消息字段（声明顺序）；
`analysis/pc_proto_ids.json` 是 PC 1.26 的 `id -> names` 表。两边按消息名做 LIS 锚定：锚点两侧
若 `位置差 == ID 差` 则逐项 1:1 推出 1.28 ID。已知锚点全部吻合：`WorldEntityNtf=994`、
`InViewEntityListNtf=1415`、`FogMapGetNtf=695`、`EntityMoveNtf=2302`、`EntityHighFreqDataNtf=2303`、
`WorldEntityDetailNtf=2519`。用法：`python analysis/hunt_msg_ids.py "<regex>"`。

### 2.2 关键消息

| 用途 | C2S | S2C / Ntf | 1.28 schema 来源 |
|---|---|---|---|
| 攻怪/出征（创建行军） | `CreateMarch2_C2S=982` | `CreateMarch2_S2C=983` | `cs_march.pb` |
| 点怪物看详情 | `GetWorldEntityDetail_C2S=990` | `GetWorldEntityDetail_S2C=991` | `cs_world.pb` |
| 出征预览（选队伍后） | `ForecastMarch_C2S=1326` | `ForecastMarch_S2C=1327` | `cs_march.pb` |
| 击杀奖励推送 | — | `MonsterRewardNtf=1028` | `cs_world.pb` / `common.pb` |
| 怪物从地图删除 | — | `WorldEntityNtf=994`（`deleteInfo(5)`） | `new_cs_world.pb` |
| 视野实体列表 | — | `InViewEntityListNtf=1415` | `new_cs_world.pb` |
| 英雄经验/升级、道具、铜币 | — | `RootAttrNtf=552`（既有） | 现有实现 |
| 战报/战斗结束（未接入） | `GetBattleReport=428`、`GetBattleReportDetail=846` | `BattleFinishNtf=757`、`CSBattleResultNtf=430`、`BattleReportDetailNtf=1471`、`GetBattleReportV2=1225` | 仅查到 schema，无 PvE 抓包样本 |

`CreateMarch_C2S_Msg(159)` 仍存在于 1.28 `MessageType` 枚举（1.26 旧消息），但 **`apk_net_pb` 中无 1.28
schema**；`identifiers.txt` 同时有 `CreateMarch_C2S_Msg` 与 `CreateMarch2_C2S_Msg`，实际报文格式只有
`CreateMarch2` 可读，故按 982 实现。若实机日志出现 `CSHeader type=159(cmd159)`，需要另找 1.26 schema。

### 2.3 字段（`python analysis/proto_dump.py <Msg>`）

```
CreateMarch2_C2S_Msg [cs_march.pb]
  1  int32  sceneId
  2  int64  srcCityId
  4  repeated MarchSoldier marchSoldiers {1 int32 id, 2 int64 number, ...}
  5  int32  mainHeroId
  6  repeated int32 deputyHeroIds
  7  proto_MoveCostData marchCost
  8  proto_BehaviorAttr entityAction
  9  int32  presetTeamId
  10 repeated int32 presetTeamIdList

proto_BehaviorAttr [attr_combine.pb]
  1  EntityActionType actionType   # EA_FightEntity=2；EA_MoveToPos=3；EA_ScoutEntity=1 ...
  2  proto_EntityActionTarget target {1 int64 entityId, 2 WorldPosition targetPosition, 3 targetGrid}
  3  proto_BehaviorContext context {11 targetPoint, ...}
CreateMarch2_S2C_Msg: 1 int64 marchId; 2 map<int32,int32> stateMap

GetWorldEntityDetail_C2S_Msg: 1 WorldPosition position, 2 int64 entityId, 3 string clientInterfaceId
GetWorldEntityDetail_S2C_Msg: 1 proto_WorldEntityAttr detail, 2 WorldPosition curPosition, ...

ForecastMarch_C2S_Msg: 1 repeated int32 presetTeamIdList, 2 WorldEntityType selfType,
  3 proto_BehaviorAttr entityAction, 5 WorldSceneType sceneType, 7 repeated int64 teamEntityIdList, ...
ForecastMarch_S2C_Msg: 1 repeated ForecastMarchResp respList, 2 ForecastMarchTargetInfo targetInfo,
  3 int32 shieldCd, 4 bool isPvp, 5 WorldPosition target
ForecastMarchResp: 1 costTime, 2 float teamPower, 3 float teamHurtValue, 4 float teamSufferDamageValue,
  5 presetTeamId, 8 isStrongOverbear, 9 isOverBear, 10 isSoliderStrong, 1001 int32 code
ForecastMarchTargetInfo: 1 float targetEntityPowerInfo, 2 int32 targetArmyCnt, 3 int64 targetTotalSoldierCnt

MonsterRewardNtf [cs_world.pb]: 1 MonsterRewardItems rewardItems, 2 WorldEntityType entityType(=7)
MonsterRewardItems [common.pb]: 1 ItemArray firstKillRewardItems, 2 ItemArray killRewardItems
ItemArray: 1 repeated ItemInfo{1 int32 itemId, 2 int32 itemNum}, 2 int64 time
WorldEntityDeleteInfo: 1 int64 entityId, 2 MapObjectChangeReason reason
  (MOCR_Default=1, MOCR_Kill=3, MOCR_MonsterKilled=22)
```

枚举来源 `ResKeywords.pb`：`EntityActionType.EA_FightEntity=2`、`WorldEntityType.WET_Monster=7`、
`MapObjectChangeReason.MOCR_MonsterKilled=22`、`MarchAction.MA_FightMonster=22`。

### 2.4 与官方抓包的关系

`analysis/official_capture_world*` 只抓到服务端推送（`994/2302/552` 等），没有 C2S 行军队列样本，
也没有 `MonsterRewardNtf` / `BattleFinishNtf` 样本。已确认的官方形状：
`994` 完整实体批用 tag `0x40` + `compatibleComponentMap(51)`，而 `deleteInfo(5)` 子帧用 **tag 0**；
`WET_Monster(7)` 实体带 `monster{confId, belongCityId}` + `baseCombat` + `troop` + `position` + `move` +
`behavior`（`analysis/official_capture_world3/994_full_entities.json`）。本地
`world.build_monster_world_entity()` 已在实机被客户端实体层消费（Round 32 记录），本模块的 991 detail
直接复用它，保证与 994 的实体格式一致。

---

## 3. 配置证据（客户端 pbin，只读）

### 3.1 `MonsterUnitConf.pbin`（8617 行）

| conf | f1 | f8 等级 | f9 | f14 奖励组 | f15 | f32 | f46 |
|---|---|---|---|---|---|---|---|
| 12 | 12 | 15 | 1500 | 1700621 | 6 项掉落条目（1300101/1301024/1300103/1300104/1320002/1300105，权重 1.0） | 3001 | 6056 |
| 211 | 211 | 30 | 1500 | 1700623 | 6 项 | 3003 | 6059 |

- `f8` 只出现 0/15/30（wild 怪 15/30 级）；`f14` 取值 1700601..1700636 全部能在
  `RewardConfData_7.pbin` 找到行 → 判定 `f14` 为击杀/伤害奖励组。
- `f7`（1704301..1707340）是另一类奖励组（仅 526 行，非 wild 怪），未使用。
- `MonsterHurtRewardGroupConfData.pbin` 是“伤害百分比区间→奖励组(17003xx)”的机制，与 wild 怪 f14 不同，未使用。
- `f15` 的 13xxxxx id 在 `ItemConfData` 中不存在，更像掉落/权重组 id，未使用。

### 3.2 `RewardConfData_7.pbin` 解码

```
1700621: ItemInfo{1:2020, 2:500, 4:1.0} + {1:2021, 2:500, 4:1.0} + {1:7003, 2:10, 4:1.0}
1700623: ItemInfo{1:2020, 2:500, 4:1.0} + {1:2021, 2:500, 4:1.0} + {1:7003, 2:30, 4:1.0}
```

`ItemConfData.pbin`：`2020/2021/2022` 的 `f4=80=IT_LordSkillPoint`（领主技能点类道具，三档循环链）；
`7003` 的 `f4=19=IT_Currency`、`f34=['icon_resources','icon_coin']`（货币类道具）。**没有** `f4=5`
（IT_HeroExp）或 `f4=169`（IT_HeroExpItem）的行 → 与 `docs/update-record-plan.md` §35.4 一致，英雄经验
不是道具，必须服务端结算时直接加到英雄上。

### 3.3 体力/次数限制

- `proto_LordInfo(4)` 有 `proto_LordEnergyInfo{1 energy, 2 buyTimes, 3 lastEnergyIncTime, 4 lastBuyTime,
  5 action, 6 lastActionIncTimeMs}`；`player_data._lord_info` 目前只发 `level(1)/exp(2)/territoryPower(14)`，
  **没有下发 lordEnergyInfo**。客户端可能因此按 0/默认体力处理。
- 未找到可靠的“攻怪消耗体力/次数”配置表字段（`MonsterMiscConf`、`WorldMiscConf` 字段语义不明）；
  `PlayerMonsterInfo.firstKill`、`MonsterDailyLimit` 等属 `userAttr` 但本地存档没有。
- 最小版本：**不扣体力、不限制次数**，避免客户端或服务端因体力不足拦截出征。若实机发现客户端因体力=0
  不放行，集成 side 需在 `player_data._lord_info` 补 `lordEnergyInfo`（例如 energy=200/200、action=...），
  这属于 player_data 改动，未在本次范围内。

---

## 4. 最小链路设计（`server/hero_hunt.py`）

### 4.1 流程

```
[点怪物]  C2S 990 {entityId}                          → 991 {detail=build_monster_world_entity, curPosition}
[选队伍]  C2S 1326 {presetTeamIdList, entityAction}   → 1327 {respList(teamPower/costTime/code=0), targetInfo, target}
[出征]    C2S 982 {marchSoldiers, mainHeroId, deputyHeroIds, entityAction{actionType=2, target.entityId}}
          → S2C 983 {marchId}
          → NTF 1028 MonsterRewardNtf（击杀+首杀道具）
          → NTF 994 deleteInfo{entityId, reason=22}（tag 0）
          → NTF 1415 InViewEntityListNtf（全实体去掉已死怪物；含城+3怪+48资源地=52）
          → NTF 552 RootAttrNtf（英雄 level/exp、背包道具、铜币）
```

- 判定：`team_power = Σ hero_power(main+deputies, 已在玩家英雄列表内) + Σ soldiers`；
  `monster_power = level × 400`（12→6000，211→12000）。`team_power >= monster_power` 胜。
  开局 3 英雄（14/18/16）+1500 兵 = **17005**，两只怪都能打赢；单英雄 4 号（Lv10，无兵）打 211 会输。
- 胜利：每个参战英雄 `add_hero_exp(level × 20)`（12→**300**=升 1 级；211→**600**=升 2 级；上限 30 级跳过）；
  道具 = 配置奖励组 + 首杀额外（沙盒：12→2020×100/2021×100/7003×5；211→×200/×200/×10）；
  铜币 = `level × 100`（12→1500，211→3000）加到资源 7 并按既有约定同步 `coins["2"]`（受仓库上限约束）。
- 失败：不加经验/道具/铜币，怪物不消失；仍回 983 `marchId` + 552 RootAttr。**失败提示/战报未做**（见 §7）。
- 状态：`server/data/hunt_state.json`（按 uid）：`kills{confId:次数}`、`first_kill[confId]`、
  `dead{entityId:{conf_id,killed_at_ms,respawn_at_ms}}`、`march_seq`。默认刷新 **300 秒**
  （`CFDG_HUNT_RESPAWN_SEC` 可覆盖，0=立即刷新）。击杀后 `UpdatePlayerView(115)` 的 994/1415
  会过滤掉死亡怪物；刷新后下次 115 自动重新下发（客户端重新添加实体）——**依赖补丁第 2 处**。
- 实体 ID ↔ conf/坐标：沿用 `world.DEFAULT_MONSTERS`（index 0..3）与 `world.monster_entity_id(i)`，
  不新增任何实体；`MonsterUnitConf` 未收录的 confId 走 Lv15 通用兜底。

### 4.2 模块 API

| 函数 | 作用 |
|---|---|
| `parse_create_march2(body)` | 解析 982（对截断/垃圾包安全），返回 soldiers/mainHeroId/deputyHeroIds/actionType/targetEntityId/targetX,Y 等 |
| `resolve_target(req)` | `target.entityId` → 怪物；或按 `targetPosition` 找 800 单位内最近怪 |
| `resolve_hunt(player, state, uid, req, now_ms=, monsters=, respawn_ms=)` | 纯逻辑结算，返回 `HuntOutcome`（`ok/error/won/team_power/hero_results/items/first_kill_items/copper/dead_entity_ids/march_id/...`） |
| `handle_create_march2(player, store, uid, body, ...)` | 返回 `(outcome, notifications)`；非攻怪返回 `(None, [])` |
| `handle_get_world_entity_detail(player, uid, body)` | 990→991 字节；非怪物返回 `None` |
| `handle_forecast_march(player, uid, body)` | 1326→1327 字节；非攻怪返回 `None` |
| `alive_world_entities(player, state, now_ms=)` / `dead_entity_ids(state)` / `filter_world_entities(state, entities)` | 供 115 推送过滤死亡怪物 |
| `build_create_march2_ack(march_id)` / `build_monster_reward_ntf(outcome)` / `build_world_entity_delete_ntf(ids, reason)` / `build_item_array(items)` | 报文构造 |
| `HuntStore(path=None)` / `default_store()` | `server/data/hunt_state.json` 读写（原子替换） |
| `MONSTER_DEFS` / `monster_def(conf_id)` / `FALLBACK_MONSTER_DEF` | 怪物定义，可改数值/奖励 |

`Notification(msg_type, body, note, tag)` 由调用方映射为现有 `Reply(msg_type, body, ntf=True, tag=tag, note=note)`。

---

## 5. `game_logic.py` 集成 patch（精确）

> 未直接修改 `game_logic.py`（主控负责集成）。以下 3 处改动已通过
> `python analysis/hunt_integration_probe.py` 在**临时目录拷贝**的 game_logic 上验证 21/21 通过
> （脚本里的 `IMPORT_NEW` / `FILTER_NEW` / `HANDLERS` 即下述代码，可直接复制）。

### 5.1 顶部 import（`import hero_recruit` 之前加一行）

```python
import game_protocol
import hero_hunt          # <-- 新增
import hero_recruit
import player_data
```

### 5.2 `UPDATE_PLAYER_VIEW_C2S` 分支：推送实体时过滤已击杀怪物

找到（约 line 395）：

```python
                entities = world.build_world_entities(state.player)
```

替换为：

```python
                entities = hero_hunt.alive_world_entities(
                    state.player, hero_hunt.default_store().get(state.uid)
                )
```

### 5.3 在 `if t == CHAT_STATE_SYNC_C2S:` 之前插入三个 handler 分支

```python
    # ---- wild monster hunt (打野): entity detail / forecast / attack march ----
    if t == hero_hunt.GET_WORLD_ENTITY_DETAIL_C2S:  # 990 -> 991
        player = _ensure_player(state)
        detail = hero_hunt.handle_get_world_entity_detail(player, state.uid, body)
        if detail is not None:
            return [Reply(hero_hunt.GET_WORLD_ENTITY_DETAIL_S2C, detail, note="monster-detail")]
        # non-monster entity: fall through to the generic empty 991 reply

    if t == hero_hunt.FORECAST_MARCH_C2S:  # 1326 -> 1327
        player = _ensure_player(state)
        forecast = hero_hunt.handle_forecast_march(player, state.uid, body)
        if forecast is not None:
            return [Reply(hero_hunt.FORECAST_MARCH_S2C, forecast, note="forecast-monster")]
        # non-monster target: fall through to the generic empty 1327 reply

    if t == hero_hunt.CREATE_MARCH2_C2S:  # 982 -> 983: attack a wild monster
        player = _ensure_player(state)
        outcome, notes = hero_hunt.handle_create_march2(player, None, state.uid, body)
        if outcome is not None:
            if not outcome.ok:
                log.info(
                    "HeroHunt rejected entity=%d conf=%d: %s",
                    outcome.entity_id, outcome.conf_id, outcome.error,
                )
                return [
                    Reply(
                        hero_hunt.CREATE_MARCH2_S2C, b"",
                        note=outcome.error, error_code=1, error_msg=outcome.error,
                    )
                ]
            state.store.save(player)
            if outcome.won:
                log.info(
                    "HeroHunt WIN entity=%d conf=%d Lv%d teamPower=%d/%d heroes=%s exp=%d "
                    "heroResults=%s items=%s firstKill=%s firstItems=%s copper=%d march=%d",
                    outcome.entity_id, outcome.conf_id, outcome.monster_level,
                    outcome.team_power, outcome.monster_power, outcome.hero_ids,
                    outcome.hero_exp, outcome.hero_results, outcome.items,
                    outcome.first_kill, outcome.first_kill_items, outcome.copper,
                    outcome.march_id,
                )
                return [
                    Reply(
                        hero_hunt.CREATE_MARCH2_S2C,
                        hero_hunt.build_create_march2_ack(outcome.march_id),
                        note="hero-hunt-march(win)",
                    )
                ] + [
                    Reply(n.msg_type, n.body, ntf=True, tag=n.tag, note=n.note)
                    for n in notes
                ]
            log.info(
                "HeroHunt LOSE entity=%d conf=%d teamPower=%d/%d heroes=%s march=%d",
                outcome.entity_id, outcome.conf_id, outcome.team_power,
                outcome.monster_power, outcome.hero_ids, outcome.march_id,
            )
            return [
                Reply(
                    hero_hunt.CREATE_MARCH2_S2C,
                    hero_hunt.build_create_march2_ack(outcome.march_id),
                    note="hero-hunt-march(lose)",
                ),
                Reply(
                    ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player),
                    ntf=True, note="RootAttrNtf",
                ),
            ]
        # not a monster attack: fall through to the generic empty 983 reply
```

说明：

- 非攻怪的 982（例如采集/侦察）、非怪物目标的 990/1326 均返回 `None` → 继续走文件末尾既有的
  “generic empty reply”（`_PAIRS` 中 982→983、990→991、1326→1327 已存在），行为与集成前一致。
- 无需改 `player_data.py` / `world.py`；`state.store.save(player)` 持久化英雄等级/经验、背包道具、铜币。
- 击杀/刷新状态由 `hero_hunt.default_store()` 独立写入 `server/data/hunt_state.json`（不依赖存档迁移）。
- 若之后要改奖励数值：直接改 `MONSTER_DEFS` / `HERO_EXP_PER_MONSTER_LEVEL` / `COPPER_PER_MONSTER_LEVEL` /
  `MONSTER_POWER_PER_LEVEL`；若要把首杀改成官方值，改各 `MonsterDef.first_kill_items`。

---

## 6. 实机验证建议（由主控操作模拟器）

集成并重启服务端 + 重开客户端后：

1. **进入世界地图**（内城地图按钮），看 `server/logs/server.log`：
   - 点怪物（城附近 4 只：`9_100_000_000` conf12 Lv15、`9_100_000_001` conf211 Lv30、
     `9_100_000_002` conf12 Lv15、`9_100_000_003` conf211 Lv30）。若客户端请求详情，应出现
     `CSHeader type=990` → 回 `S2C type=991`（note `monster-detail`）。
   - 打开出征界面/选队伍时可能出现 `type=1326` → 回 `1327`（note `forecast-monster`）。
2. **点攻击/出征确认**：日志应出现 `CSHeader type=982`；随后：
   - `sent ? S2C type=983 ... note=hero-hunt-march(win)`（含 marchId）
   - `sent ? S2C type=1028 ... note=MonsterRewardNtf(conf=12 items={2020: 500, 2021: 500, 7003: 10} first={...})`
   - `sent ? S2C type=994 ... note=WorldEntityNtf(delete=[9100000000] reason=MOCR_MonsterKilled)`
   - `sent ? S2C type=1415 ... note=InViewEntityListNtf(52, killed=[9100000000])`
   - `sent ? S2C type=552 ... note=RootAttrNtf(hero exp/level, items, copper)`
   - 业务日志 `HeroHunt WIN entity=9100000000 conf=12 Lv15 teamPower=17005/6000 heroes=[14, 18, 16] exp=300 ...`
3. **客户端表现检查点**：
   - 英雄面板：孙武 14 / 曹操 18 由 Lv20→Lv21，腓力四世 16 由 Lv15→Lv16（经验条重置 0/300）；
     若面板未即时刷新，切界面/重登（RootAttr 已含新值）。
   - 背包道具：2020 +600、2021 +600、7003 +15（首杀）；再次击杀同 conf 则 +500/+500/+10。
   - 铜币：+1500（资源 7 与 `coins["2"]` 同步）。
   - 世界地图：被击杀的怪物消失；其余 3 只仍在；等 300 秒（或临时 `CFDG_HUNT_RESPAWN_SEC=10` 重启服务端）
     后再次 `UpdatePlayerView` 应重新出现。
   - 同一只怪立刻再点：日志 `HeroHunt rejected ... MONSTER_DEAD`，错误帧 `type=983 err=1`。
4. **存档核对**：
   - `server/data/players/player-<uid>.json`：`heroes[].level/exp`、`items["2020"/"2021"/"7003"]`、
     `resources["7"].stock`、`coins["2"]`。
   - `server/data/hunt_state.json`：`"<uid>": {"kills": {"12": 1}, "first_kill": [12], "dead": {"9100000000": {"respawn_at_ms": ...}}}`。
5. 若客户端弹出奖励 UI：应来自 `1028 MonsterRewardNtf`（未验证）；没弹也不影响经验/道具已入账。
6. 若 UI 卡在“行军中/等待战斗结果”：记录 `server.log` 末尾新出现的 C2S（尤其 159/537/535/428/846/1225/757
   相关），把这批日志给 hunt-dev，可继续补“战报邮件/结束通知/行军实体”。

**关于 tap 坐标**：怪物是 3D 世界实体且会随镜头移动，无固定屏幕坐标；请在服务器日志里先确认 990/982 的
实际 C2S（type 与 body），再决定点哪里。若点怪只触发 `GetWorldEntityDetail` 而不弹攻击按钮，说明还需要
`WET_Army`/`marchInfo` 或其它未实现组件，按日志继续排查。

---

## 7. 风险、假设与未决点

| # | 假设/风险 | 影响 | 备选/后续 |
|---|---|---|---|
| 1 | 客户端确实用 `CreateMarch2(982)` + `actionType=2` + `target.entityId` 发起攻击 | 若实际是 159 或其它消息，本模块不触发 | 看 `server.log` 的 C2S；159 需另找 schema；也可按日志新增 handler |
| 2 | 奖励弹窗由 `MonsterRewardNtf(1028)` 触发 | 不弹则只是无弹窗，经验/道具仍入账 | 可加 battle mail（`player_data` 已有 `_battle_brief`/`_battle_extra`，`Mail_Type_Battle=3`） |
| 3 | 客户端只靠 `983`/`994 delete`/`1415`/`552` 就能结束出征流程 | 可能残留“行军中”状态或无战报 | 需补 `BattleFinishNtf(757)`/`CSBattleResultNtf(430)`/战报邮件，或 `userAttr.marchInfo(48)` 行军实体（要改 player_data） |
| 4 | 立即结算（无行军耗时、无 WET_Army 实体） | 客户端可能没播行军动画，直接出结果；体验不同但目标（经验/升级）可达 | 要真实行军需 timer + 推送，工作量大 |
| 5 | 不扣体力/不限次数；`LordInfo.lordEnergyInfo(4)` 未下发 | 客户端若自己检查体力=0 可能拦截出征 | 补 `lordEnergyInfo{energy,action,...}`（player_data 改动） |
| 6 | 英雄经验 `level×20`、铜币 `level×100`、战力 `level×400`、首杀奖励为沙盒值 | 与官服数值不同 | 改常量即可；官方攻怪经验未见可读配置 |
| 7 | 道具名未解出：2020/2021=IT_LordSkillPoint、7003=IT_Currency（icon_coin） | 奖励内容与“铜币”表述可能不完全一致 | 名称映射在加密文本表，未花时间破解 |
| 8 | 怪物刷新 300s，依赖 `115` 的过滤补丁；若主控没打第 2 处补丁，死亡怪物仍会随 994 全量重下 | 击杀后怪物“复活” | 必须应用 §5.2 过滤；`CFDG_HUNT_RESPAWN_SEC` 可调 |
| 9 | `hunt_state.json` 放在 `server/data/`，与 `--data-dir` 无关 | 临时数据目录启动的测试服务也会写该文件（当前 e2e 不发 982，不受影响） | 如需隔离可给 `HuntStore` 传自定义路径 |
| 10 | 战报/邮件未接入；失败时无战报、无失败弹窗 | 失败时客户端可能以为还在行军 | 失败目前只回 983+552；可后续补 `TempMonsterBattleResult`/邮件 |
| 11 | 若主控改了 `world.DEFAULT_MONSTERS`（增加/移位），模块自动按 index 生成实体 ID；但新 confId 走 Lv15 兜底 | 新怪等级/奖励不准确 | 在 `MONSTER_DEFS` 补条目 |
| 12 | `GetWorldEntityDetail`/`ForecastMarch` 的 C2S 字段若与 schema 有出入（如客户端不传 entityAction） | handler 返回 None → 走原 generic empty，不至于报错 | 看日志 body 再调 |

**未实现（明确不在本次范围）**：真实行军计时/撤回（ReturnMarch 533 仍走 generic empty）、战报邮件、
战斗动画/回放（WatchBattle 766）、多队/联盟集结、怪物 HP 分次伤害、体力与次数限制、`player_data` 的
`userAttr.marchInfo`、`proto_PlayerMonsterInfo.firstKill` 持久化。

---

## 8. 交付物与验证结果

| 文件 | 说明 |
|---|---|
| `server/hero_hunt.py` | 打野模块（新文件，未改任何既有文件） |
| `server/tests/test_hero_hunt.py` | 29 项单测（ID、解析、结算、失败、刷新、存档、990/1326/982、报文字段、首杀/满级/无英雄等） |
| `analysis/hunt_msg_ids.py` | 1.28 协议号推导脚本（`python analysis/hunt_msg_ids.py "<regex>"`） |
| `analysis/hunt_integration_probe.py` | 在临时拷贝的 game_logic 上应用 §5 patch 并驱动 990/1326/982/115 的端到端探针（21/21 PASS） |
| `analysis/hunt_notes.md` | 本文档 |

验证命令与结果（2026-12-27）：

```
python -m unittest -v server.tests.test_hero_hunt      # Ran 29 tests ... OK
python -m unittest discover -s server\tests             # Ran 99 tests ... OK（含既有 70 + 新增 29）
python analysis\hunt_integration_probe.py               # ALL PASS（21 项）
```

注：全量测试中 `player-42.json ... 'prosperity'` 告警是既有测试夹具噪声，与本模块无关。
