# Round 151（2026-12-29）：D16 装备协议族勘查（Arms 族 3620/3659/3618/3655/3607/3989 等）+ 3989 GetShowTimeArms→3990 实现 + 锻造等级 UI（Menu_EquipageMakeTactics）与礼盒/进度 552 语义探测

## 0. 结论

- **重要勘查更正**：R148–R150 以为装备穿戴走 2966/2968（`HeroEquipEquipmemt/HeroUnloadEquipmemt`），本轮在 `analysis/pc_proto_ids.json` + 反序列化 `cs_hero_arms.pb` 发现**真正的装备（Arms）协议族**（此前未列入）：
  - **3620 `EquipArms_C2S` → 3621**：`{1: heroId, 2: uniqueId(int64), 3: teamType(RaidPresetTeamType), 4: heroIndex}` —— 英雄穿戴装备（uniqueId=装备实例 + 队伍/位置）。
  - **3618 `DecomposeArms_C2S {1: coreItem ItemArray}` → 3619 `{1: itemRet ItemArray}`** —— 装备分解返还。
  - **3659 `ResetArms_C2S {1: armsId(int64)}` → 3660 `{1: itemRet, 2: itemRetRefining}`** —— 装备重置（返还材料/精炼）。
  - **3655 `InheritArm_C2S {1: srcId, 2: targetId, 3: itemCore}` → 3656** —— 装备拓印。
  - **3607 `ForgeArms_C2S {1: poolId, 2: cnt}` → 3608 `{1: repeated int64 armsGet}`** —— ForgeArms（另一锻造入口；实机装备锻造当前发 492，详见 R149/R150）。
  - **3649 `StartCurve {1: armId}` → 3650 `{2: mapId}`；3651 `ChooseCurveProperty {1: armId, 2: propId, 3: subsId}` → 3652；3653 `CurvePoint {1: armId, 2: pointId}` → 3654** —— 装备属性曲线/精炼走向。
  - **3989 `GetShowTimeArms_C2S`（空）→ 3990 `{1: repeated int32 armsId}`** —— 装备 3D 展示轮询。
  - 武器招募意向/礼盒：**3663 `ChooseRecruitWeaponWish {1: poolId, 2: repeated WishSlotInfo}`**、**3669 `ChooseRecruitWeaponWishTimeLimitPool {1: poolId, 2: firstSlotRewardId, 3: secondSlotRewardId}`**、**3671 `GrantWeaponRecruitProgressReward {1: id}` → 3673 `{1: repeated ItemArray items}`**、**3695 `WeaponRecruitGetReward {1: isAutoDecomposed}` → 3696 `{1: reward, 2: decomposed, 3: newDecomposeItems}`**、**3700 `GetWeaponRecruitPoolCanBeChooseWish {1: poolId}` → 3701 `{1: repeated PackageInfo}`**、**3901 `GetWeaponRecruitPoolPreview {1: poolId}` → 3902 `{2: repeated PackageInfo}`**、**4017 `GrantWeaponRecruitGiftReward {1: repeated int32 id}` → 4018 `{1: repeated ItemArray items}`**。
  - 旧 `2966/2968`（`{1: heroId, 2: equipmemtId}`）与 `2964/2970`（`LevelUpEquipmemt {1: equipmemtId}`、`AddNewEquipmemt {1: equipmentConfId}`）属于 Equipmemt 旧/另一套协议；`proto_Hero` 55 `equipmentId` / 57 `equipmentDetail(proto_HeroEquipment{1:uniqueId,2:confId,3:level,4:lvUpfailTimes,5:equipHero,6:property})` 可能为兼容字段。**穿戴 UI 入口仍未定位**（R150：装备详情/英雄页/部队编辑均无装备槽；APK 有 `menu_selectheroequip_ugui.prefab.k`（`m_Equip`/`m_PicHeroHead`/`ListBox`）与 `menu_equipheroteam_ugui.prefab.k`（`Item_EquipCircui`/`HeroHead`）但触发未知）→ **3620/3618/3659/3655 未实机、未实现**。
- **3989→3990 已实现并实机**（`server/game_logic.py`）：
  - 实机 R150 窗口客户端在装备列表/详情/锻造场景轮询 3989 共 180 次（R151 窗口 15:11:10 再次出现），服务端原回 generic-empty 3990。
  - R151：`GetShowTimeArms` 按已拥有装备回 **confId 去重列表**（保持获得顺序）；日志去重（`_SHOWTIME_LAST` 防轮询刷屏）。
  - 实机（15:11:10，save 注入 arms 1–3：200052 凌天凤冠/200050 百里剑/200051 太阿剑）：`GetShowTimeArms -> 3990 armsId=[200052, 200050, 200051] (owned arms=3)`；打开 `Menu_Equipage`（装备列表）后客户端按 200050 尝试加载 `bundle/characters/a/object/weapon/p_ao_nc_weapon_bllxj.prefab.k`。
  - **资源缺口（如实）**：该 `p_ao_nc_weapon_bllxj.prefab.k` 在本地 APK、`analysis/puffer` 镜像、模拟器 IFS 中均**不存在**（puffer0 `characters/a/object/weapon` 仅 13 把其他武器：bgxyq/fcljt/fzlhq/htzjq/jwys/ldlyq/lqq/lzn/mg/qlyyd/sbg/ytj/zlj 的 prefab+art 26 文件；device puffer0 同集合）；`find` 仅找到 `puffer4/.../t_weapon_bllxj_da.webp.art.k` 与特效 `sm_fx_bllxj_*`。→ 客户端 `WeaponSceneCtrl.GetWeaponModel` 报「资源文件不存在」并回退占位铁砧展示（r2411 与 R149 r2357 相同）。要显示真实装备 3D 模型需补官方 puffer0 的 q4 装备武器 prefab（bllxj 等 6 件），当前不可得（外部资源缺口 ⚠️）。
  - 单测：`Round151ShowTimeArmsTests`（无装备→3990 空；注入 4 条含重复 confId→去重顺序 [200052,200050,200055]；与 552 190 同源 4 条）。
- **锻造等级 UI 新发现（Menu_EquipageMakeTactics，r2413）**：在装备锻造界面点左下「打铁学徒1」进度条（≈(280,895)）→ 打开 **「锻造等级」**：右上徽章「打铁学徒I」+ 晋升奖励文案（“解锁装备锻造，可以使用秘银和白云母锻造装备；解锁军械蛮族食铁恶徒，击败可获得秘银和白云母”），底部等级 1–5+（打铁学徒I/II/III、锤砧熟手I/II…），「当前」标记在 1。同时客户端点礼盒（≈(1780,180)）报 `Menu_EquipageMakeLottery.lua:619 OnClickBtnCollect: attempt to get length of a nil value (field 'allReward')` → 未发 C2S（礼盒领取被客户端 nil 阻断）。
- **552 weaponRecruit 语义探测（未对上，如实）**：把 `hero_recruit.weaponRecruit={'10001':{'recruitCnt':20,'rewardIdSet':[]}}`、`totalWeaponRecruitCnt=20`、`weaponRecruitGiftCount=20` 注入 save 后重登（552 已发；`GetShowTimeArms` 正常），装备锻造界面仍显示 **礼盒 0/20、打铁学徒I**（r2412）；点礼盒报 `allReward` nil；点「打铁学徒1」仍打开锻造等级但「当前」仍在 1。→ **客户端打铁学徒等级/礼盒计数不是（或不只是）由 552 field44/45/48 直接计算**，还依赖未还原的字段/配置（如 `allReward`、可能 `craftInfo(46)`/`rewardIdSet` 内容/其他表）⚠️。R148–R150 写的“552 44/45/48 已发并持久化”属实，但界面消费口径未验证成功。
- **3901→3902 预览**：实机 15:12:57 打开装备锻造时客户端发 `3901 {1:10001}`（池预览），服务端仍 generic-empty 3902（`PackageInfo{1:packageId,2:sequence}` 语义未还原；与奖池逐件概率同为 AOEPBIN 依赖）⚠️。

## 1. 服务端与测试

- `server/game_logic.py`：
  - 新增 `_SHOWTIME_LAST` 去重缓存；`if t == 3989` 分支：取 `player.hero_arms` 的 `confId` 去重（保持顺序），`Reply(3990, proto.packed_varints(1, ids))`；列表变化时 `log.info("GetShowTimeArms -> 3990 armsId=%s (owned arms=%d)", ...)`；无装备回空 3990。
- `server/tests/test_protocol.py`：新增 `Round151ShowTimeArmsTests` 1 项（187 项总）。
- 全量：`python -m unittest discover -s server\tests` → **Ran 187 tests … OK**；`run-tests.cmd` All tests passed。

## 2. 边界/未完成

- 装备穿戴 UI 入口仍未定位（3620 EquipArms 未实机）；2966/2968/2964/2970 与 3620 关系待 UI 触发后抓包确认。
- 装备列表 3D 模型：需补 `p_ao_nc_weapon_bllxj` 等 6 件 q4 装备武器 prefab（本地/APK/puffer 均无）——外部资源缺口（非协议问题）。
- 礼盒/打铁学徒进度显示与领取（4017/3671）未打通：客户端 `allReward` nil 与 552 字段语义未还原；3901/3902 池预览（AOEPBIN PackageInfo）未实现。
- 精炼（Curve 3649–3654）/分解（3618）/重置（3659）/拓印（3655）/武器意向（3663/3669/3700）未实现；限时池装备集、自动分解蓝装、工艺等级校验、结果卡片载荷（R150 遗留）仍待。
- 测试注入：`hero_arms` 1–3 + `weaponRecruit` 20/20（R151 探测）；收尾恢复 `analysis/_save_before_r151_showtime.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36、无 25031/25032；`wish_season.json=10087`）；客户端退出到主城（r2414）。
- 客户端日志边界：点礼盒 `allReward` nil、点锻造等级前 `OnClickBtnCollect` 栈；均未影响存档。

## 3. 证据

- 截图 `docs/screenshots/` **694–697**：
  694 装备列表（3989/3990 已回 armsId；3D 仍占位铁砧，缺 bllxj 模型资源；r2411）、695 装备锻造（注入 552 进度 20 后礼盒仍 0/20、打铁学徒I；r2412）、696 锻造等级 Menu_EquipageMakeTactics（r2413）、697 干净态主城（r2414）。
- 日志：`analysis/r151_arms_showtime_live_log.txt`（6 行：登录、3989→3990 armsId、3901→3902、552）、`analysis/r151_arms_showtime_live_logcat.txt`（4 行：allReward nil、Open Menu_EquipageMakeTactics、552）。
- 代码：`server/game_logic.py`（3989 分支 + `_SHOWTIME_LAST`）、`server/tests/test_protocol.py`（`Round151ShowTimeArmsTests`）；文档 `analysis/r151_update_docs.py`。

## 4. 下一批

D16 续：定位 3620 EquipArms 的 UI 触发（重点 `menu_selectheroequip_ugui`/`menu_equipheroteam_ugui` 调用方，可考虑 Frida 内存常量/dump），实现 3620/3659/3618/3655 + 552 152/190 联动；礼盒/进度 552 字段（allReward/craftInfo 语义）；puffer0 q4 装备武器模型资源；结果卡片载荷 → 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
