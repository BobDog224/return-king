# Round 148（2026-12-29）：D16 装备/锻造——入口定位（主城菜单→铁匠铺 3D 场景）+ Puffer-4/Puffer-0/Puffer-1 资源补齐 + 官方武器/装备表与协议勘查 + 1288/552/热更表武器池字段（装备锻造 UI 仍未闭环）

## 0. 结论

- **D16 入口/资源/协议/配置勘查完成，并打通铁匠铺 3D 场景与子菜单打开**：
  - 入口=主城右下展开菜单「**铁匠铺**」（铁砧图标）→ `Menu_EquipageIronShop`（3D 铁匠铺场景：熔炉/铁砧/装备锻造）；官方文本 `Menu_EquipageIronShop_TipsContent`：“可以在铁匠铺中通过锻造获得各种样式的装备，当英雄达到30级时，即可装配一件装备。击败军械蛮族中的食铁恶徒收集…”；建筑 239=铁匠铺（`CityBuildingBasicConfData`）。
  - **资源修复（I4）**：原铁匠铺只显示 2D 占位/黑屏，根因是客户端动态资源缺 **Puffer-4**（铁匠铺场景 170 文件，151MB）与 puffer0 `characters/a/object`（60 文件 19.2MB，含 `p_ao_nc_weapon_jwys.prefab`）、puffer1 `characters/a/soldier`（403 文件 386MB）/`ui/atlas/module`+`puffer`（1429 文件 223MB）。已按 R33 方式补推、`chown u0_a51`/`chmod a+rX`、删除并重建 `DynamicResIndexCache.txt`、冷启动客户端 → **铁匠铺 3D 场景与「装备锻造」入口正常渲染**（图 665/r2316）；官方 `com.tencent.tmaoe` 未触碰。
  - **官方配置/协议可读性**：`HeroTalentConfData` AOEPBIN 不可读（R147 已记）；装备/武器系统 **可读**：`HeroArmsConf` 61 行（装备 200000–200060：竹节弓/乌金枪/精铁剑…，f2 兵种 1–5、f4/f5、f6/f7 培养消耗 25034/25035、f9 品质、f22 精炼组 211000+、f23 名称/f24 描述/f16 属性）、`HeroArmsMiscConf`（1 行：等级上限 30、材料 25012/25015、重置/继承冷却 43200s 等）、`ArmsRefiningConfig` 59 行（精炼节点/消耗/属性）、`HeroWeaponConf` 32 行（100001+ 断钢剑等）、`HeroWeaponBlueprintConf` 4 行（10001→100001 等）、`HeroWeaponFetterConf` 17 行（不灭等套装）、`HeroWeaponPropConf` 36 行、`HeroWeaponRefineLevelConf` 17 行、`HeroWeaponTalentConf` 8 行（国士无双等）、`HeroWeaponTalentMatchingDegreeConf` 8 行、`WeaponRecruitRewardData` 18 行（打铁学徒 I–… 解锁装备锻造/食铁恶徒/秘宝盗贼）、`WeaponRecruitGiftData` 3 行、`WeaponLuckyModeConf` 2 行、`WeaponBuildViewConf` 5 行；`GeneralLotteryPoolConf/Control`、`LotteryMiscConf`、`OnlineLotteryConfData` 为 **AOEPBIN 不可读**。
  - **官方奖池行**：65535 `HeroRecruitGeneralPool` 的 **10001–10019（type 20 常驻锻造 / type 21 限时锻造）**：10001 善工利器（随机获得各种装备）、10002 大匠用材（30次必得随机命定）、10003 断玉熔金、10004 踏天割云、10005 焰霄星河、10006 天火临渊、10007 天定无双、10008–10019 坐钓龙泉；消耗 `{1:15, 3:198, 4:928}`（单抽 198/五连 928）；图标 ui_n_menuequipage。
  - **协议**：`492 RecruitHero_C2S` 武器扩展字段 11 `ifAutomaticDecompositionByWeaponPoolBlueCard`、12 `weaponCostInfo`、13 `isFastWeaponRecruit`、15 `weaponWishSlotInfo`、16 `blueWeaponDecompose`；`RecruitHero_S2C` 4 `autoCost`/15 `weaponWishSlotInfo`/16 `blueWeaponDecompose`；装备/武器：`2628 EquipWeaponForHero`、`2630 UnEquipWeaponForHero`、`2660 EquipWeaponForAnotherHero`、`2545 ForgeWeapon`、`2595 RefineWeapon`、`2603 ResetWeapon`、`2605 DecomposeWeapon`、`2662–2669` 武器天赋候选/匹配；装备 `2964–2971`（升级/装备/卸下/新增）；`1288` field9/10 `WeaponRookiePoolInfo{1:recruitPoolId, 3:openTimeSpePoint, 4:durationTime, 5:isNeverEnd}`；`552` `heroRecruit.rookieWeaponPoolInfo(44) proto_RookieWeaponPoolInfo{1:poolId,3:recruitCnt,4:rewardIdSet}`、`totalWeaponRecruitCnt(45)`、`weaponRecruitGiftCount(48)`；`userAttr.heroArmsInfo(190) proto_HeroArmsInfo{arms[]: uniqueId/confId/equippedHeroId/curveInfo/attrGroup/refiningInfo/stoneInfo…}`、`heroWeaponInfo(152) proto_HeroWeapon{uniqueId/confId/level/equippedHeroId/propList/fetterList/talents}`；`proto_Hero` `equippedWeaponUniqueId(48)`、`equipmentId(55)`、`equipmentDetail(57)`。
- **服务端 R148 已实现的数据链路（单测覆盖，180 项 OK）**：
  1. `server/hotfix/HeroRecruitGeneralPool_replace.pbin` 由 119 行 → **138 行**（并入官方 10001–10019 原始行字节；原 26 心愿池/row500 英杰池等全部保留；备份 `analysis/r148_HeroRecruitGeneralPool_replace.r147.bak`，构建脚本 `analysis/r148_build_hotfix_pool.py`）→ 1379 热更推送 79,228B（实机日志 `ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)`）。
  2. `1288`：新增 **field 9** 武器常驻池（10001/10002，`isNeverEnd=1`）与 **field 10** 限时锻造池（10003–10019；开放时间/时长按“当前起 30 天”自建 ⚠️）；field 1 保持原 46 条英雄池（曾试将 10001–10019 加入 field1，招募页奖池数会 46→65 且未解决锻造，已回退）。
  3. `552 heroRecruit`：新增 **field 44** `rookieWeaponPoolInfo` 19 条（10001–10019，recruitCnt/rewardIdSet 由 `hero_recruit.weaponRecruit` 读取）、**field 45** `totalWeaponRecruitCnt`、**field 48** `weaponRecruitGiftCount`。
  4. 单测 `Round148WeaponEquipPoolTests.test_equip_pool_hotfix_and_1288_552_fields_round148`（179→180 OK）：验证热更表 138 行/10001–10019/原行保留、1288 field9/10 与 field1=46、552 field44 19 条 + 45/48 与 `weaponRecruit` 状态联动、1287→1288。
- **未闭环（如实）**：铁匠铺「装备锻造」（`Menu_EquipageMakeLottery`）开页瞬间仍报 `[mmmyyliu] 拉取奖池 服务器下发数据为空 防止卡死直接关闭界面` 并自行关闭（图 666/r2322 仍停在铁匠铺）；即使已补 1288 field9/10、552 field44/45/48、1379 热更表含 10001–10019，仍未解决 → **“奖池”数据源/读取字段尚未完全定位**（怀疑与 `GeneralLotteryPoolConf` AOEPBIN 或另一活动/奖池数据有关）；「装备列表」子页此前打开为黑屏（缺资源前）；补齐资源后本轮未再次单独验证。→ **D16 仍 ❌/⚠️：未实现装备锻造抽卡、装备/武器背包/B 装备/精炼/符文石/重置；不做假按钮/假成功。**
- **零副作用**：本轮未注入/未修改玩家存档（干净档：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit）；未触碰官方包；未改动心愿/天赋/招募既有逻辑（field1 回退后 180 项测试全绿）。

## 1. 入口与实机路径

1. 主城 → 右下展开菜单（箭头 (1684,998)）→ **铁匠铺**（预览(1385,510)→实际(1557,573)）；日志 `Open stack UI, UIName: Menu_EquipageIronShop`（r2295/r2313/r2307）。
2. 铁匠铺（资源未补前）：2D 占位菜单「装备锻造 / 符文石合成 / 装备列表」（r2297）；点「装备锻造」→ `Menu_EquipageMakeLottery` 打开后立即关闭并报“拉取奖池 服务器下发数据为空”；同时日志 `Open scene fail, path:assets/bundleresources/scenes/p_blacksmith_shop_armaments.prefab`、`资源文件不存在 bundle/scenes/blacksmith_shop/t_blacksmith_booktex01.webp.art.k`、`p_blacksmith_shop_armaments.prefab.k`、`bundle/characters/a/object/weapon/p_ao_nc_weapon_jwys.prefab.k`。
3. 资源补齐（Puffer-4 + puffer0 object + puffer1 soldier/atlas）→ 冷启动后：铁匠铺 **3D 场景**（熔炉/铁砧/图纸/铁锤）与「装备锻造」图标正常渲染（r2316/r2318）；点装备锻造仍报同一“奖池为空”错误并关闭（r2319/r2322；日志见 `r148_equip_weapon_live_logcat.txt`）。
4. 退出铁匠铺（返回 (95,49)）→ 主城（r2323/r2324 干净态）；`Close stack UI Menu_EquipageIronShop`。

## 2. 资源推送（I4；本机模拟器 IFS，只增不改、chown/chmod、重建索引）

- 目标：`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/dynamic/`
- `analysis/puffer/dynamic/puffer4` → `dynamic/puffer4`（267 文件 151MB；`bundle/scenes/blacksmith_shop` 170 文件、`p_blacksmith_shop.prefab.k`、`p_blacksmith_shop_armaments.prefab.k`、`p_blacksmith_shop_armaments.prefab.art.k`、`bundle/environment/blacksmith_shop` 等）
- `analysis/puffer/dynamic/puffer0/bundle/characters/a/object` → `dynamic/puffer0/bundle/characters/a/object`（60 文件 19.2MB；weapon 26 文件 10.7MB）
- `analysis/puffer/dynamic/puffer1/bundle/characters/a/soldier` → `.../puffer1/bundle/characters/a/soldier`（403 文件 386MB）
- `analysis/puffer/dynamic/puffer1/bundle/ui/atlas/{module,puffer}` → `.../puffer1/bundle/ui/atlas/{module,puffer}`（module 14 目录 1063 文件；puffer 366 文件）
- 注意：`adb push <localdir> <remote>/` 会**把目录内容平铺**到 remote 而不是创建子目录；本轮第一次推 soldier/atlas 被平铺后已在设备上 `mv` 归位（`characters/a` 直下文件→`soldier/`；`atlas` 直下目录→`module/`、直下文件→`puffer/`）。后续推送应先 `mkdir -p` 目标目录再 `adb push localdir/. remote/`。
- 验证：`find dynamic/puffer4 ... | wc -l` 267；`blacksmith_shop` 170；`R/blacksmith` 资源不再报缺失（后续只余 `WeaponSceneCtrl.peek` 因奖池为空自关后的连带 nil）。

## 3. 服务端改动（R148）

| 文件 | 改动 |
|---|---|
| `server/hotfix/HeroRecruitGeneralPool_replace.pbin` | 119→138 行；追加官方 65535 的 10001–10019 原始行（type 20×2 / 21×17）；XOR 重加密；原文件备份 `analysis/r148_HeroRecruitGeneralPool_replace.r147.bak`。 |
| `server/hero_recruit.py` | `build_time_limit_pool_s2c` 末尾：field 9（10001/10002，isNeverEnd=1）、field 10（10003–10019，open=now*1000、duration=30天、isNeverEnd=0）；field 1 保持 46 条（R148 试加 19 条后回退）。 |
| `server/player_data.py` | `_hero_recruit_attr` 末尾：field 44 19 条 `RookieWeaponPoolInfo`（由 `hero_recruit.weaponRecruit` 读取 recruitCnt/rewardIdSet）、field 45 totalWeaponRecruitCnt、field 48 weaponRecruitGiftCount。 |
| `server/tests/test_protocol.py` | 新增 `Round148WeaponEquipPoolTests`（1 项）→ 180 项 OK。 |
| `analysis/r148_build_hotfix_pool.py` | 热更表合并脚本（可重跑/幂等；已含 10001 行则不再追加）。 |

## 4. 边界（如实）

1. **装备锻造未闭环**：`Menu_EquipageMakeLottery` 仍“拉取奖池数据为空”。已排除/尝试：1288 field1（46 条正常招募池仍正常）、field9/10、552 field44/45/48、1379 热更表补齐 10001–10019；仍未定位其读取源（可能为 `GeneralLotteryPoolConf` AOEPBIN 或另一活动奖池推送；客户端 Lua 在 `modbundle_weapon.tba` 中为混淆字节码，明文串不可读）。
2. **未实现**：492 武器/装备锻造抽卡（消耗 198/928、奖励装备/材料、保底/命定/幸运值）、装备背包 `heroArmsInfo(190)`、装备/卸下（2628/2630 或 2966/2968）、精炼 2545/2595/ArmsRefiningConfig、符文石 ArmsStone*、重置 2603/冷却、分解 2605、武器天赋 2662–2669、武器招募 3663–3701/3901/4017、坐骑/皮肤/觉醒/神兵；`GeneralLottery*` 等 AOEPBIN 不可读 → 官方概率/保底 ⚠️。
3. **本地模拟器资源变更（仅测试机）**：puffer4（267）、puffer0/object（60）、puffer1/soldier（403）、puffer1/ui/atlas（1429）；未修改仓库内官方 APK/Puffer 源；未触碰 com.tencent.tmaoe。`DynamicResIndexCache.txt` 重建后由客户端重新生成。
4. 客户端仍残留旧 `Menu_EquipageMakeLottery` 实例的 `OnUpdate`（`ctrlData` nil）报错刷屏；为自关后未销毁的客户端边界，重启客户端即清。
5. 未注入/未改玩家存档；干净档验证：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit；`wish_season.json=10087`。

## 5. 证据

- 截图：`docs/screenshots/663–667`（663 主城菜单-铁匠铺入口 r2295；664 铁匠铺三入口 2D r2297；665 铁匠铺 3D 场景渲染 r2316；666 资源补齐后锻造仍失败界面 r2322；667 退出后主城干净态 r2323）。
- 日志：`analysis/r148_equip_weapon_live_log.txt`（117 行：13:46–14:10 服务器；含 1287/1288、1379 79228B、1379 ClientLogReport、Login）；`analysis/r148_equip_weapon_live_logcat.txt`（40 行客户端关键：`拉取奖池…为空`、`Open scene fail`、缺失资源）。
- 代码/数据：`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（138 行）、`analysis/r148_build_hotfix_pool.py`、`analysis/r148_HeroRecruitGeneralPool_replace.r147.bak`、`server/hero_recruit.py`、`server/player_data.py`、`server/tests/test_protocol.py`。
- 文档：清单 D16/§CS Round 148、README §119、update-record §144。

## 6. 下一批

D16 续：定位 `Menu_EquipageMakeLottery` 奖池数据源（可尝试：抓包对照/客户端日志细读/从运行内存 dump `modbundle_weapon.tba` 解密后的 Lua 常量；或先做不依赖该 UI 的 **武器状态 552 `heroWeaponInfo(152)` + 2628/2630 装备/卸下** 与 **装备列表** 验证）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余（1346、1948/2936/1219/1905、5999）。
